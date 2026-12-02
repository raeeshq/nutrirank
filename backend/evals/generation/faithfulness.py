from anthropic import Anthropic

from app.retrieval.schemas import RerankResult
from evals.generation.judge import Verdict, judge


def check_faithfulness(
    anthropic: Anthropic, docs: list[RerankResult], answer: str
) -> Verdict:
    """Pass if every claim in the answer is supported by the retrieved documents."""
    documents = "\n".join(
        f'<document index="{i}">\n<source>{d.title}</source>\n'
        f"<document_content>\n{d.text}\n</document_content>\n</document>"
        for i, d in enumerate(docs, start=1)
    )
    content = f"<documents>\n{documents}\n</documents>\n\n<answer>\n{answer}\n</answer>"
    return judge(anthropic, "faithfulness", content)
