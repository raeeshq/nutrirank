# Deployment

NutriRank runs on AWS in one Region (`ap-southeast-2`, Sydney). One CloudFront distribution serves the frontend from S3 and sends API paths to the backend container on ECS Fargate, so the app and API share one HTTPS origin.

## Infrastructure

```mermaid
flowchart LR
    U[Browser] -->|HTTPS| CF[CloudFront]
    CF -->|default path| S3[S3 bucket<br/>frontend]
    CF -->|/chats*, /health*<br/>VPC origin| ALB[Internal<br/>load balancer]
    ALB --> ECS[ECS Fargate<br/>FastAPI container]
    ECS -->|pull image| ECR[ECR]
    ECS -->|read secrets| SM[Secrets Manager]
    ECS -->|logs| CW[CloudWatch Logs]
    ECS --> EXT[Supabase · OpenAI · Anthropic<br/>Cohere · Langfuse]
```

| Resource | Name | Purpose |
|---|---|---|
| CloudFront distribution | — | The public HTTPS URL. Sends pages to S3 and API paths to the load balancer |
| CloudFront origin access control | `nutrirank-s3-oac` | CloudFront's signed identity for reading the bucket |
| CloudFront VPC origin | `nutrirank-alb` | CloudFront's private path into the VPC |
| S3 bucket | `nutrirank-frontend-<account-id>` | Built frontend files |
| Application Load Balancer | `nutrirank-alb` (internal) | Health-checks the containers and sends them traffic |
| Target group | `nutrirank-api-tg` | The containers behind the load balancer (health check `/health`) |
| ECS cluster and service | `nutrirank` / `nutrirank-api` | Keeps one container running and replaces it if it fails |
| ECS task definition | `nutrirank-api` | Image, ARM64, 0.25 vCPU / 1 GB, env vars, secrets, logs |
| ECR repository | `nutrirank-api` | Backend images |
| Secrets Manager secret | `nutrirank/prod` | One JSON secret holding the 5 backend secrets |
| IAM role | `nutrirank-ecs-execution-role` | Lets ECS pull the image, read the secret and write logs |
| CloudWatch log group | `/ecs/nutrirank-api` | Container logs, kept 14 days |
| VPC | `nutrirank-vpc` | 2 public and 2 private subnets across 2 Availability Zones |

All resources are tagged `project=nutrirank` and were created manually with the AWS CLI (`aws`). The repository has no infrastructure-as-code.

## Network

```mermaid
flowchart TB
    subgraph VPC[nutrirank-vpc]
        subgraph Private[Private subnets, no internet route]
            ALB[Internal ALB<br/>port 80 from CloudFront only]
        end
        subgraph Public[Public subnets]
            T[Fargate task<br/>port 8000 from ALB only]
        end
    end
    CF[CloudFront] -->|VPC origin| ALB
    ALB --> T
    T -->|outbound only| IGW[Internet gateway] --> EXT[External APIs]
```

- **A dedicated VPC**, because CloudFront VPC origins need the load balancer in a private subnet, and every subnet in the default VPC is public.
- **The load balancer is internal.** It has no public address: CloudFront reaches it through the VPC origin, and its security group accepts port 80 only from CloudFront's managed prefix list.
- **Containers run in public subnets with a public IP**, so they can reach Supabase, the model APIs, ECR and Secrets Manager without a NAT gateway (about $35/month). Their security group only accepts port 8000 from the load balancer's security group, so nothing can connect in to them directly.
- **The database uses Supabase's session pooler** (IPv4). The direct database host is IPv6-only and can't be reached from this VPC.

## Security

- **Nothing reachable directly.** The S3 bucket blocks all public access and only this distribution can read it (bucket policy on the distribution's ARN). The load balancer is internal, and the containers only accept traffic from it.
- **No stored credentials.** ECS pulls the image and reads secrets through an IAM execution role. The role can read exactly one secret, by ARN. The app has no task role, so the code itself has no AWS permissions (it never calls AWS).
- **Secrets in Secrets Manager.** Each key is injected into the container as an environment variable at start-up. Public configuration is set as plain env vars on the task definition, and `.dockerignore` keeps `.env` files out of the image.
- **Immutable, scanned images.** Images are tagged with the git commit, can't be overwritten, and are scanned for known vulnerabilities on push. The repository keeps the 10 newest.
- **Non-root container.** The image runs as an unprivileged `app` user, and the runtime stage has no build tools.
- **HTTPS everywhere.** HTTP redirects to HTTPS, and CloudFront adds security headers (HSTS, `X-Frame-Options`, `nosniff`, `Referrer-Policy`) through its managed policy. The load balancer drops invalid header fields.
- **Authenticated API.** Every `/chats` request needs a valid Supabase token, and every query is scoped to the caller's own chats.
- **One origin, no CORS.** The frontend and API share the CloudFront domain, so the browser never makes a cross-origin request. CORS stays limited to the configured origins (only `localhost:5173` by default).
- **No public API docs.** `/docs` and `/openapi.json` are served only when `ENVIRONMENT=development`.

## Configuration

Backend settings are environment variables (see [`backend/.env.example`](../backend/.env.example)).

| Variable | Source in production |
|---|---|
| `DATABASE_URL`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `COHERE_API_KEY`, `LANGFUSE_SECRET_KEY` | Secrets Manager `nutrirank/prod`, referenced by the task definition |
| `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY` | Plain env var (public values) |
| `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_BASE_URL` | Plain env var |
| `ENVIRONMENT` | `production` |
| `CORS_ORIGINS` | Not set (same origin) |

The frontend needs `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY` and `VITE_API_URL` at **build time**, because Vite inlines them into the bundle. In production, `VITE_API_URL` is empty, so the app calls `/chats` on its own domain.

Sign-up sends a confirmation link back to `window.location.origin`, so the CloudFront URL must be listed in Supabase under **Authentication → URL Configuration**.

## Container

| Setting | Value | Why |
|---|---|---|
| Platform | Fargate, ARM64 (Graviton) | About 20% cheaper than x86, and builds natively on Apple Silicon |
| Size | 0.25 vCPU, 1 GB | The app idles at about 160 MB |
| Desired count | 1 | One container, replaced automatically if it fails |
| Deployment | Rolling, 100% min / 200% max | The new container is healthy before the old one stops, so deploys have no downtime |
| Circuit breaker | Enabled with rollback | A version that never becomes healthy is rolled back automatically |
| Health check grace period | 60s | Time to start up before health checks count |
| Deregistration delay | 60s | Lets streamed answers finish during a deploy |
| CloudFront origin read timeout | 60s | Long enough for a streamed answer |

## Releasing

### Backend

Commit first, then from the project root:

```bash
REPO=<account-id>.dkr.ecr.ap-southeast-2.amazonaws.com/nutrirank-api
TAG=$(git rev-parse --short HEAD)

# 1. Apply any new database migrations
(cd backend && uv run alembic upgrade head)

# 2. Build the ARM64 image and push it to ECR
aws ecr get-login-password | docker login --username AWS --password-stdin ${REPO%%/*}
docker buildx build --platform linux/arm64 --provenance=false --tag $REPO:$TAG --push ./backend

# 3. Register a new task definition revision with the new image
aws ecs describe-task-definition --task-definition nutrirank-api --include TAGS --output json \
  | jq --arg img "$REPO:$TAG" '.tags as $t | .taskDefinition
      | .containerDefinitions[0].image = $img
      | del(.taskDefinitionArn, .revision, .status, .requiresAttributes, .compatibilities, .registeredAt, .registeredBy, .deregisteredAt)
      | .tags = $t' > taskdef.json
aws ecs register-task-definition --cli-input-json file://taskdef.json && rm taskdef.json

# 4. Roll it out and wait until it is stable
aws ecs update-service --cluster nutrirank --service nutrirank-api --task-definition nutrirank-api
aws ecs wait services-stable --cluster nutrirank --services nutrirank-api
```

ECS starts the new container, waits for it to pass the `/health` check, then drains and stops the old one.

**Roll back** by pointing the service at an earlier revision:

```bash
aws ecs update-service --cluster nutrirank --service nutrirank-api --task-definition nutrirank-api:<revision>
```

Add `--pull` to the build now and then to pick up patched `python:3.12-slim-trixie` base layers.

### Frontend

```bash
cd frontend && pnpm build
aws s3 sync dist/assets s3://<bucket>/assets --delete --cache-control "public,max-age=31536000,immutable"
aws s3 sync dist s3://<bucket> --delete --exclude "assets/*" --cache-control "no-cache"
```

Files in `assets/` have content hashes in their names, so they are cached for a year. `index.html` is `no-cache`, so a new deploy shows up right away with no CloudFront invalidation.

### Secrets and settings

- **A secret changed:** update `nutrirank/prod` with `aws secretsmanager put-secret-value`, then run `aws ecs update-service --cluster nutrirank --service nutrirank-api --force-new-deployment`. Secrets are read when a container starts.
- **A plain setting changed:** register a new task definition revision with the changed `environment` entry (same `jq` step as above), then update the service.

## Health checks

| Endpoint | Checks | Used by |
|---|---|---|
| `GET /health` | The process is running | Load balancer target group (every 15s) |
| `GET /health/ready` | The database is reachable (`503` if not) | Manual checks after a deploy |

```bash
curl https://<cloudfront-domain>/health/ready     # {"status":"ok"}
aws logs tail /ecs/nutrirank-api --follow           # live logs
```

## Cost

Roughly $31/month at idle in Sydney: the load balancer (about $18) costs the most, then Fargate (about $9) and the container's public IPv4 address (about $3.60). Secrets Manager, ECR, S3, CloudFront and CloudWatch cost cents. Model API usage is billed separately by each provider.

To pause the backend, set the service's desired count to 0. The load balancer still costs money while it exists.
