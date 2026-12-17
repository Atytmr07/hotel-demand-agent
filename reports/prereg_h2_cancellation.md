# Pre-registration: cancellation information and the forecast (A6)

Written before `h2_cancellation.py` was run.

Design. Real-data backtest (same 4 x 28-day folds, walk multiple 1.5, capacity = 90th percentile). The optimiser gets
two kinds of information about each future day:
- demand (gross) information: model forecast | oracle (realised gross demand)
- show-rate information: pooled history (current system) | forecast of the daily show rate (selected model, validation residuals as noise) | oracle (realised show rate)
This gives a 2 x 3 table of realised revenue. Limits are solved with the exact enumeration solver (equal to the MILP).

Hypotheses.
- C1: moving show-rate information from pooled history to the oracle changes revenue by more than 1% in at least one hotel.
- C2: moving demand information from the model forecast to the oracle changes revenue by less than 1% (already seen in E1: -0.5%).
- C3: the show-rate forecast beats a pooled-mean forecast in MAPE.
Results are reported whichever way they fall.
