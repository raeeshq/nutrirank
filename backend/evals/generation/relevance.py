from anthropic import Anthropic

from evals.generation.judge import Verdict, judge


def check_relevance(
    anthropic: Anthropic, query: str, answer: str, answerable: bool
) -> Verdict:
    """Pass if the answer addresses the question that was asked."""
    content = (
        f"<question>{query}</question>\n\n"
        f"<answerable>{'yes' if answerable else 'no'}</answerable>\n\n"
        f"<answer>\n{answer}\n</answer>"
    )
    return judge(anthropic, "relevance", content)
