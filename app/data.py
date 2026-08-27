import json
from functools import lru_cache
from pathlib import Path


@lru_cache
def load_seed_data() -> dict:
    path = Path(__file__).resolve().parent.parent / "data" / "career_graph.json"
    return json.loads(path.read_text(encoding="utf-8"))
