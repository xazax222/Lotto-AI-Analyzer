"""Reproducible, local, exploratory research. No bets or paid services."""
from __future__ import annotations
import json
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
import core

VERSION = "1.1.0"
DEFAULT_MODELS = tuple(core.ML)


def holm(pvalues):
    """Holm adjusted p-values, in input order."""
    order = sorted(range(len(pvalues)), key=lambda i: pvalues[i])
    adjusted = [0.0] * len(order)
    previous = 0.0
    for rank, i in enumerate(order):
        previous = max(previous, min(1.0, (len(order)-rank)*float(pvalues[i])))
        adjusted[i] = previous
    return adjusted


def audit(rows, source):
    meta = core.metadata(rows)
    complete = bool(meta.get("count") and meta.get("first_id") == 1
                    and meta.get("first") == "1957-01-27"
                    and meta.get("missing_ids") == 0)
    return {**meta, "source": source, "complete_numbering_from_1957": complete,
            "officially_cross_checked": False,
            "note": "Sprawdzenie formatu i numeracji nie potwierdza autentyczności ani aktualności archiwum."}


def analyze(rows, source, holdout=500, validation=500, seed=41, models=None, progress=None):
    requested = list(dict.fromkeys(models or []))
    if any(m not in core.ML for m in requested):
        raise ValueError("Nieznany model.")
    started = time.perf_counter()
    result = core.backtest(rows, holdout, validation, seed, requested, progress)
    candidates = [m for m in result["models"] if m["name"] != "Losowy"]
    # Descriptive multiplicity adjustment across all successfully evaluated candidates.
    # This does NOT correct for repeated experiments, tuning or other unreported models.
    for model, p in zip(candidates, holm([m["test"]["p"] for m in candidates])):
        model["test"]["p_holm"] = p
    elapsed = time.perf_counter() - started
    result.update(version=VERSION, elapsed_seconds=round(elapsed, 3),
                  protocol={"validation": validation, "holdout": holdout, "seed": seed,
                            "requested_ml": requested, "selection": "validation_mean",
                            "training": "walk-forward; refit ML every 250 draws",
                            "status": "exploratory; no prospective preregistration"},
                  data_audit=audit(rows, source),
                  environment={"python": platform.python_version(),
                               "platform": platform.platform(),
                               "frozen": bool(getattr(sys, "frozen", False))},
                  created_utc=datetime.now(timezone.utc).isoformat())
    result["all_requested_models_ok"] = not result["errors"] and set(requested).issubset(
        {m["name"] for m in result["models"]})
    return result


def write_report(path, result, stats):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps({"statistics": stats, "backtest": result},
                              ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    tmp.replace(path)
    return path
