# hndl-fair

Put a money figure on harvest-now-decrypt-later risk.

Boards fund what they can measure. "Adversaries are recording encrypted traffic to decrypt later" is true, but it does not compete with other risks on a budget. hndl-fair turns it into expected loss, P90 and P99 loss, per data asset, in the style of Open FAIR, and shows how much each year of earlier migration is worth.

For every trial it draws the year a cryptographically relevant quantum computer reaches your adversary from your own belief curve, works out which captured data is still sensitive at that moment (Mosca's inequality, year by year), draws loss per record from your calibrated 90% interval, and discounts to today.

```
hndl-fair examples/scenario.json
hndl-fair examples/scenario.json --accelerate patient-records     # value of migrating 1-3 years sooner
hndl-fair scenario.json --trials 100000 --json
```

Asset inputs: records per year, shelf life, chance traffic is captured, chance it is exploited, value per record (90% interval), year migration completes, and years already captured.

**The example beliefs and values are placeholders.** The arrival curve is a belief, not a forecast: take it from your own threat intelligence or published expert surveys, and test several.

## Install

```bash
pip install "git+https://github.com/devsoniclk/hndl-fair.git"
```

## Related work

pyCRQ is a general Open FAIR Monte Carlo library; browser calculators score HNDL exposure qualitatively. We found no open tool that models HNDL loss in money with arrival uncertainty and data shelf life.

MIT licensed. No dependencies.
