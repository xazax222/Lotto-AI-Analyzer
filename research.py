"""Reproducible, local, exploratory research. No bets or paid services."""
from __future__ import annotations
import json
import platform
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
import core

VERSION = "1.3.0"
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


SEED_COUNTS = (5, 10, 20, 50)
SEED_LIMIT = 2**31


def seed_plan(base, count):
    """Fixed in advance, nested across counts; wrap safely at the allowed boundary."""
    if type(base) is not int or not 0 <= base < SEED_LIMIT:
        raise ValueError("Nieprawidłowe ziarno początkowe.")
    if type(count) is not int or count not in SEED_COUNTS:
        raise ValueError("Dozwolone liczby ziaren: 5, 10, 20, 50.")
    return [(base + i) % SEED_LIMIT for i in range(count)]


def dispersion(values):
    if not values:
        return {"mean": None, "min": None, "max": None, "std": None}
    return {"mean": statistics.mean(values), "min": min(values), "max": max(values),
            "std": statistics.pstdev(values)}


def multi_seed(rows, source, holdout=500, validation=500, seed=41, count=5,
               models=None, progress=None):
    """Repeated randomization on the SAME chronological evaluation windows.

    Summaries are descriptive, not independent replications or a way of selecting
    the best test seed. Do not pool hits, p-values, or select a winner by test.
    """
    seeds = seed_plan(seed, count)
    if not 20 <= holdout <= 3000 or not 20 <= validation <= 3000:
        raise ValueError("Zakres bloków: 20–3000 losowań.")
    if len(rows) < 300 + holdout + validation:
        raise ValueError("Za mało danych dla wybranych bloków.")
    requested = list(dict.fromkeys(models or []))
    if any(m not in core.ML for m in requested):
        raise ValueError("Nieznany model.")
    names = core.BASE + [m for m in core.ML if m in requested]
    started = time.perf_counter()
    runs = []
    audit_info = audit(rows, source)
    validation_range = [rows[-holdout-validation][1], rows[-holdout-1][1]]
    test_range = [rows[-holdout][1], rows[-1][1]]
    for i, current in enumerate(seeds, 1):
        prefix = f"Multi-Seed {i}/{count} (seed {current})"
        if progress:
            progress(prefix)
        def report(message):
            if progress:
                progress(f"{prefix}: {message}")
        result = analyze(rows, source, holdout, validation, current, requested, report)
        # Keep a compact audit trail without selecting or publishing a best seed.
        if (result["data_sha256"] != audit_info["sha256"]
                or result["validation_range"] != validation_range
                or result["test_range"] != test_range):
            raise RuntimeError("Niespójne dane lub podział czasowy w benchmarku.")
        runs.append({"seed": current, "selected_on_validation": result["selected"],
                     "errors": list(result["errors"]),
                     "all_requested_models_ok": result["all_requested_models_ok"],
                     "models": [{"name": m["name"], "validation_mean": m["validation"]["mean"],
                                 "test_mean": m["test"]["mean"], "elapsed_seconds": m["elapsed_seconds"]}
                                for m in result["models"]]})
    summaries = []
    reference = 36/49
    for name in names:
        observations = [m for run in runs for m in run["models"] if m["name"] == name]
        validation_values = [m["validation_mean"] for m in observations]
        test_values = [m["test_mean"] for m in observations]
        above = sum(v > reference for v in test_values)
        summaries.append({"name": name, "successful_seeds": len(observations),
                          "failed_seeds": count-len(observations),
                          "validation": dispersion(validation_values),
                          "test": dispersion(test_values),
                          "above_reference_count": above,
                          "above_reference_fraction": above/len(observations) if observations else None,
                          "selected_on_validation_count": sum(run["selected_on_validation"] == name for run in runs),
                          "mean_elapsed_seconds": statistics.mean(m["elapsed_seconds"] for m in observations)
                                                  if observations else None})
    return {"version": VERSION, "seed_count": count, "seeds": seeds,
            "completed_runs": len(runs), "models": summaries, "runs": runs,
            "all_requested_models_ok": all(run["all_requested_models_ok"] and not run["errors"] for run in runs)
                                       and all(m["successful_seeds"] == count for m in summaries),
            "errors": [{"seed": run["seed"], "messages": run["errors"]}
                       for run in runs if run["errors"]],
            "reference_mean": reference,
            "data_audit": audit_info, "data_sha256": audit_info["sha256"],
            "validation_range": validation_range, "test_range": test_range,
            "protocol": {"holdout": holdout, "validation": validation, "base_seed": seed,
                         "seed_rule": "(base + i) mod 2**31; i=0..count-1",
                         "requested_ml": requested, "selection": "validation_mean per seed",
                         "status": "descriptive sensitivity analysis on reused draws; not independent replication",
                         "std_definition": "population standard deviation of per-seed means",
                         "failed_runs": "omitted per model, denominators reported"},
            "elapsed_seconds": round(time.perf_counter()-started, 3),
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "environment": {"python": platform.python_version(),
                            "platform": platform.platform(),
                            "frozen": bool(getattr(sys, "frozen", False))}}


def write_benchmark(path, result):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps({"benchmark": result}, ensure_ascii=False,
                              indent=2, allow_nan=False), encoding="utf-8")
    tmp.replace(path)
    return path
