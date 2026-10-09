// The shared frame for the login and signup forms, styled like the home screen's heading and composer
export function AuthCard({
  title,
  description,
  footer,
  children,
}: {
  title: string
  description: string
  footer: React.ReactNode
  children: React.ReactNode
}) {
  return (
    <div className="flex flex-col gap-8">
      <div className="flex flex-col gap-2 text-center">
        <h1 className="text-3xl font-light tracking-tight text-balance">
          {title}
        </h1>
        <p className="text-sm text-muted-foreground">{description}</p>
      </div>
      <div className="rounded-3xl border bg-card p-6 shadow-[0_24px_32px_-24px_rgb(0_0_0/0.35)]">
        {children}
      </div>
      <p className="text-center text-sm text-muted-foreground">{footer}</p>
    </div>
  )
}
