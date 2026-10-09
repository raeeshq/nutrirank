from collections.abc import Iterator
from pathlib import Path

import pandas as pd

CORPUS_PATH = Path(__file__).resolve().parents[2] / "data" / "corpus.parquet"


def load_corpus() -> pd.DataFrame:
    """Load all documents as a table of id, title, text."""
    return pd.read_parquet(CORPUS_PATH).rename(columns={"_id": "id"})


def embedding_texts(df: pd.DataFrame) -> list[str]:
    """Combine title and body into the text we embed."""
    return (df["title"] + "\n" + df["text"]).tolist()


def batches(df: pd.DataFrame, batch_size: int) -> Iterator[pd.DataFrame]:
    """Split the table into chunks of `batch_size` rows."""
    for start in range(0, len(df), batch_size):
        yield df.iloc[start : start + batch_size]
