"""hndl-fair: put a number on harvest-now-decrypt-later risk."""
import argparse, json, sys
from .model import simulate, migration_value


def main(argv=None):
    ap = argparse.ArgumentParser(prog="hndl-fair", description=__doc__)
    ap.add_argument("scenario", help="scenario JSON")
    ap.add_argument("--trials", type=int, default=20000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--accelerate", help="asset name: show value of migrating it 0-3 years earlier")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        sc = json.load(open(a.scenario))
        r = simulate(sc, a.trials, a.seed)
        mv = migration_value(sc, a.accelerate, trials=a.trials, seed=a.seed) if a.accelerate else None
    except (OSError, ValueError, KeyError) as e:
        print(f"error: {e}", file=sys.stderr); return 2
    if a.json:
        print(json.dumps({"risk": r, "migration_value": mv}, indent=2)); return 0
    c = sc.get("currency", "")
    print(f"{r['trials']} trials. chance of any HNDL loss: {r['prob_any_loss']:.0%}")
    print(f"expected loss {r['expected_loss']:,.0f} {c}; median {r['p50']:,.0f}; P90 {r['p90']:,.0f}; P99 {r['p99']:,.0f} (present value)")
    for k, v in r["by_asset"].items():
        print(f"  {k:<24} {v:>16,.0f}")
    if mv:
        print(f"value of migrating {a.accelerate} earlier:")
        for o in mv:
            print(f"  {o['earlier_by']} year(s) earlier: expected loss {o['expected_loss']:>14,.0f}, reduction {o['risk_reduction']:>14,.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
