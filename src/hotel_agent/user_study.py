"""Summarise the pilot user study (docs/user_study_protocol.md). Run: python -m hotel_agent.user_study"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]


def summarize(tasks: pd.DataFrame, post: pd.DataFrame | None = None) -> dict:
    out = {
        "participants": int(tasks["participant"].nunique()),
        "tasks_completed": f"{int(tasks['completed'].sum())}/{len(tasks)}",
        "median_seconds": float(tasks["seconds"].median()),
        "mean_reformulations": float(tasks["reformulations"].mean()),
        "help_needed": f"{int(tasks['help_needed'].sum())}/{len(tasks)}",
    }
    if post is not None and len(post):
        out["trust_range"] = [int(post["trust_1_5"].min()), int(post["trust_1_5"].max())]
        out["assumption_clarity_range"] = [int(post["assumption_clarity_1_5"].min()), int(post["assumption_clarity_1_5"].max())]
    return out


if __name__ == "__main__":
    f = ROOT / "data" / "user_study_results.csv"
    if not f.exists():
        raise SystemExit("data/user_study_results.csv not found: the study has not been run (see docs/user_study_protocol.md)")
    g = ROOT / "data" / "user_study_post.csv"
    print(summarize(pd.read_csv(f), pd.read_csv(g) if g.exists() else None))
