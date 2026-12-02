"""Professor records.

ponytail: reads a JSON file (the repo sample by default) until the CS data is
loaded into Supabase (RES-31). Then only these two functions change.
"""

import json
import os
from functools import lru_cache
from pathlib import Path

DEFAULT_FILE = (
    Path(__file__).resolve().parents[3] / "sample_data" / "researchers_sample.json"
)


@lru_cache
def _by_id() -> dict[str, dict]:
    path = Path(os.environ.get("RESEARCHERS_FILE", DEFAULT_FILE))
    return {
        str(r.get("researcher_id") or r["id"]): r for r in json.loads(path.read_text())
    }


def get_researcher(researcher_id: str) -> dict | None:
    return _by_id().get(researcher_id)
