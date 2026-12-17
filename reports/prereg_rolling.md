# Pre-registration: rolling-origin evaluation (A7)

Written before `rolling_origin.py` was run.

Design. 12 consecutive 28-day test windows (336 days) at the end of each hotel's series; the forecast model is chosen once
on data before the first window; each window uses only data before its start. Policies: MILP, show-rate rule, binomial
critical-ratio rule, no overbooking; walk multiples 0.5, 1.5, 3. 7-day block bootstrap (2000 draws) for MILP - rule.

Hypotheses.
- R1: the MILP-minus-rule revenue difference stays negative at walk multiple 1.5 in both hotels over 336 days (confirming H1's rejection beyond 112 days).
- R2: the sign of the difference is the same in summer (Jun-Sep) and in the rest of the year.
If R1 or R2 fails the main text is rewritten accordingly.
