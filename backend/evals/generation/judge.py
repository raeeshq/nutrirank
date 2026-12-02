from pathlib import Path
from typing import Literal

from anthropic import Anthropic
from pydantic import BaseModel

PROMPTS_DIR = Path(__file__).parent / "prompts"
JUDGE_MODEL = "claude-sonnet-5-5"


class Verdict(BaseModel):
    reasoning: str
    answer: Literal["Pass", "Fail"]


def judge(anthropic: Anthropic, prompt_name: str, content: str) -> Verdict:
    """Ask the judge model for a Pass/Fail verdict using prompts/<prompt_name>.md."""
    prompt = (PROMPTS_DIR / f"{prompt_name}.md").read_text(encoding="utf-8").strip()
    response = anthropic.messages.parse(
        model=JUDGE_MODEL,
        max_tokens=16000,
        system=prompt,
        messages=[{"role": "user", "content": content}],
        output_format=Verdict,
    )
    if response.parsed_output is None:
        raise RuntimeError(
            f"Judge returned no verdict (stop_reason={response.stop_reason})"
        )
    return response.parsed_output
