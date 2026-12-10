"""Offline combinatorics and exploratory walk-forward analysis of full Lotto systems.

No betting, purchases, monetary returns, or claims of predictive advantage.
"""
from __future__ import annotations
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import core
import research

SIZES = tuple(range(7, 13))
PRICE_PLN = 5
PLUS_PRICE_PLN = 6
PRICE_DATE = "2026-12-10"
PRICE_SOURCE = "https://www.lotto.pl/faq"
DENOMINATOR = math.comb(49, 6)


def validate_size(size):
    if type(size) is not int or size not in SIZES:
        raise ValueError("Pełny system Lotto: od 7 do 12 liczb.")
    return size


def choose(n, r):
    return math.comb(n, r) if 0 <= r <= n else 0


def hit_probabilities(size):
    validate_size(size)
    return [choose(size, h)*choose(49-size, 6-h)/DENOMINATOR for h in range(7)]


def combination_counts(size, hits):
    """Number of distinct six-number combinations with exactly j correct numbers."""
    validate_size(size)
    if type(hits) is not int or not 0 <= hits <= 6:
        raise ValueError("Liczba trafień od 0 do 6.")
    return [choose(hits, j)*choose(size-hits, 6-j) for j in range(7)]


def info(size):
    validate_size(size)
    count = math.comb(size, 6)
    probabilities = hit_probabilities(size)
    return {"size": size, "combinations": count,
            "price_per_combination_pln": PRICE_PLN,
            "cost_pln": count*PRICE_PLN, "cost_plus_pln": count*PLUS_PRICE_PLN,
            "price_date": PRICE_DATE, "price_source": PRICE_SOURCE,
            "expected_hits": size*6/49,
            "probabilities": probabilities,
            "any_prize_probability": sum(probabilities[3:]),
            "jackpot_probability": probabilities[6],
            "jackpot_one_in": DENOMINATOR/count,
            "expected_combinations_by_tier": [float(count*p) for p in core.PMF],
            "tiers": [{"system_hits": h, "combinations_by_hits": combination_counts(size,h)}
                      for h in range(7)]}


def catalog():
    return {"systems": [info(k) for k in SIZES],
            "note": "Ceny na jedno losowanie. Plus tylko w zestawieniu kosztu; test dotyczy Lotto, nie Lotto Plus. "
                    "Większy system zwiększa koszt i liczbę kombinacji, nie szansę pojedynczej kombinacji."}


def top_indices(scores, rng, size):
    validate_size(size)
    scores = np.asarray(scores)
    if scores.shape != (49,) or not np.isfinite(scores).all():
        raise ValueError("Nieprawidłowe oceny modelu.")
    return np.sort(np.lexsort((rng.random(49), scores))[-size:])


def summarize(hits, size):
    """Descriptive counts; no pooling correlated combinations as independent draws."""
    validate_size(size)
    h = np.asarray(hits, dtype=int)
    if not len(h) or np.any((h<0)|(h>6)):
        raise ValueError("Nieprawidłowe trafienia.")
    hist = np.bincount(h, minlength=7)
    by_tier = [int(sum(int(hist[k])*combination_counts(size,k)[j] for k in range(7)))
               for j in range(7)]
    theory = info(size)
    return {"draws": len(h), "mean_hits": float(h.mean()), "hits_hist": hist.tolist(),
            "draws_with_any_prize": int(hist[3:].sum()),
            "draws_with_all_six": int(hist[6]),
            "combinations_by_hits": by_tier,
            "expected_hist": [len(h)*p for p in theory["probabilities"]],
            "expected_combinations_by_hits": [len(h)*p for p in theory["expected_combinations_by_tier"]],
            "expected_mean_hits": theory["expected_hits"],
            "expected_draws_with_any_prize": len(h)*theory["any_prize_probability"]}


def analyze(rows, source, size, holdout=500, validation=500, seed=41, models=None, progress=None):
    """Rank the size-k set before each draw, never fit on that draw or future data."""
    validate_size(size)
    if not 20 <= holdout <= 3000 or not 20 <= validation <= 3000 or len(rows)<300+holdout+validation:
        raise ValueError("Potrzeba 300 wcześniejszych losowań i bloków 20–3000.")
    if type(seed) is not int or not 0 <= seed < 2**31:
        raise ValueError("Nieprawidłowe ziarno.")
    requested = list(dict.fromkeys(models or []))
    if any(m not in core.ML for m in requested):
        raise ValueError("Nieznany model.")
    started = time.perf_counter()
    a = core.matrix(rows)
    n = len(rows)
    start, cut = n-holdout-validation, n-holdout
    f = core.features(a)
    names = core.BASE + [m for m in core.ML if m in requested]
    results, errors = [], []
    for mi, name in enumerate(names):
        if progress:
            progress(f"System {size}: model {mi+1}/{len(names)}: {name}")
        model_started = time.perf_counter()
        rng = np.random.default_rng(seed+mi*1000)
        try:
            predictions = core.ml_scores(name,f,a,start,n,seed+mi) if name in core.ML else None
            hits = []
            for t in range(start,n+1):
                if name == "Losowy":
                    score = np.zeros(49)
                elif predictions is not None:
                    score = predictions[t]
                else:
                    score = core.fast_scores(f[t])[name]
                indices = top_indices(score,rng,size)
                if t<n:
                    hits.append(int(a[t,indices].sum()))
            results.append({"name": name, "validation": summarize(hits[:validation],size),
                            "test": summarize(hits[validation:],size),
                            "experimental_set": (indices+1).tolist(),
                            "elapsed_seconds": round(time.perf_counter()-model_started,3)})
        except Exception as exc:
            if name not in core.ML:
                raise
            errors.append(f"{name}: {type(exc).__name__}: {exc}")
    selected = max((m for m in results if m["name"]!="Losowy"),
                   key=lambda m: m["validation"]["mean_hits"])["name"]
    return {"version": research.VERSION, "system": info(size), "models": results,
            "selected_on_validation": selected, "errors": errors,
            "all_requested_models_ok": not errors and len(results)==len(names),
            "data_audit": research.audit(rows,source),
            "validation_range": [rows[start][1],rows[cut-1][1]],
            "test_range": [rows[cut][1],rows[-1][1]],
            "training_before": rows[start-1][1],
            "protocol": {"size": size, "holdout": holdout, "validation": validation,
                         "seed": seed, "requested_ml": requested,
                         "selection": "validation_mean_hits", "status": "descriptive exploratory analysis"},
            "elapsed_seconds": round(time.perf_counter()-started,3),
            "created_utc": datetime.now(timezone.utc).isoformat(),
            "note": "Każdy rozmiar systemu ma własny punkt odniesienia 6*k/49. "
                    "Trafione kombinacje jednego systemu są zależne. Nie jest to analiza zysku, "
                    "nie zawiera historycznych wypłat ani danych Lotto Plus. "
                    "Zestawy eksperymentalne nie mają potwierdzonej przewagi nad innymi zestawami."}


def write_report(path, result):
    path = Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    tmp = path.with_suffix(path.suffix+".tmp")
    tmp.write_text(json.dumps({"system_analysis":result},ensure_ascii=False,indent=2,allow_nan=False),encoding="utf-8")
    tmp.replace(path)
    return path
