"""Monte Carlo of harvest-now-decrypt-later (HNDL) loss, in the spirit of Open FAIR.

For each trial:
1. Draw the year a cryptographically relevant quantum computer (CRQC) becomes
   available to your adversary, from your own belief: a cumulative curve of
   (year, probability) points.
2. For each data asset, data encrypted with quantum-vulnerable crypto in each
   year before your migration is complete may be captured. It becomes a loss if
   the CRQC arrives while that data is still sensitive: capture_year + shelf_life
   >= arrival year (Mosca's inequality, applied year by year).
3. Loss magnitude per exposed record is drawn from a lognormal fitted to your
   90% interval (FAIR calibrated estimates), times the chance the adversary
   actually decrypts and exploits it.
Losses are discounted to today. Output: expected loss, P90, P99, and how much
each year of earlier migration is worth.
"""
import math, random


def sample_arrival(rng, curve):
    """curve: [[year, cumulative_probability], ...] increasing. Returns year or None (never in horizon)."""
    u = rng.random()
    prev_y, prev_p = None, 0.0
    for y, p in curve:
        if u <= p:
            if prev_y is None:
                return float(y)
            return prev_y + (y - prev_y) * (u - prev_p) / (p - prev_p) if p > prev_p else float(y)
        prev_y, prev_p = y, p
    return None


def _lognormal_90(rng, lo, hi):
    if lo <= 0 or hi < lo:
        raise ValueError("value_per_record needs 0 < low <= high")
    if hi == lo:
        return lo
    mu = (math.log(lo) + math.log(hi)) / 2
    sigma = (math.log(hi) - math.log(lo)) / (2 * 1.6448536)
    return rng.lognormvariate(mu, sigma)


def _check_curve(curve):
    ys = [c[0] for c in curve]; ps = [c[1] for c in curve]
    if ys != sorted(ys) or ps != sorted(ps) or not all(0 <= p <= 1 for p in ps):
        raise ValueError("arrival curve must have increasing years and cumulative probabilities in [0, 1]")


def simulate(scenario, trials=20000, seed=1):
    _check_curve(scenario["arrival_curve"])
    rng = random.Random(seed)
    start, horizon = scenario["start_year"], scenario.get("horizon_year", 2060)
    rate = scenario.get("discount_rate", 0.0)
    assets = scenario["assets"]
    totals, per = [], {a["name"]: 0.0 for a in assets}
    hits = 0
    for _ in range(trials):
        y = sample_arrival(rng, scenario["arrival_curve"])
        # draw every asset's value each trial so scenarios share random numbers (fair comparisons)
        vals = {a["name"]: _lognormal_90(rng, *a["value_per_record"]) for a in assets}
        loss = 0.0
        if y is not None and y <= horizon:
            for a in assets:
                mig = a["migrated_year"]
                exposed = 0.0
                c = start - a.get("already_captured_years", 0)
                while c < min(mig, y):
                    if c + a["shelf_life_years"] >= y:
                        exposed += a["records_per_year"] * a.get("capture_prob", 1.0)
                    c += 1
                if exposed:
                    v = vals[a["name"]] * a.get("exploit_prob", 1.0)
                    l = exposed * v / (1 + rate) ** max(0.0, y - start)
                    per[a["name"]] += l
                    loss += l
        hits += loss > 0
        totals.append(loss)
    totals.sort()
    q = lambda p: totals[min(len(totals) - 1, int(p * len(totals)))]
    return {"trials": trials, "expected_loss": sum(totals) / trials, "p50": q(0.5), "p90": q(0.9), "p99": q(0.99),
            "prob_any_loss": hits / trials, "by_asset": {k: v / trials for k, v in sorted(per.items(), key=lambda kv: -kv[1])}}


def migration_value(scenario, asset, years=(0, 1, 2, 3), trials=20000, seed=1):
    """Expected loss if `asset` migrated k years earlier, for each k. Same random draws for a fair comparison."""
    out = []
    for k in years:
        sc = {**scenario, "assets": [dict(a, migrated_year=a["migrated_year"] - k) if a["name"] == asset else a
                                     for a in scenario["assets"]]}
        r = simulate(sc, trials, seed)
        out.append({"earlier_by": k, "expected_loss": r["expected_loss"], "p90": r["p90"]})
    base = out[0]["expected_loss"]
    for o in out:
        o["risk_reduction"] = base - o["expected_loss"]
    return out
