"""Helpers that write measurements to non_functional/results/*.json so the
report generator can show the actual numbers (evidence), not just pass/fail."""
from __future__ import annotations

import json
import platform
import statistics
from datetime import datetime
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results"
RESULTS.mkdir(exist_ok=True)


def record(check_id: str, **data):
    data.update({"check": check_id, "recorded_at": datetime.now().isoformat(timespec="seconds"),
                 "os": f"{platform.system()} {platform.release()}", "python": platform.python_version()})
    (RESULTS / f"{check_id}.json").write_text(json.dumps(data, indent=2, default=str), encoding="utf-8")


def summary(values):
    return {"runs": len(values), "min": round(min(values)), "median": round(statistics.median(values)),
            "max": round(max(values))}
