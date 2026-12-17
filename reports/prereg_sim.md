# Pre-registration: simulation with a known show-up law (A5)

Written before `simulate.py` was run.

Question. On real data the scenario-based MILP trails the simple show-rate rule (H1 rejected). Is that because the
MILP formulation is poor, or because the scenarios built from real history do not describe the real show-up process?

World (stylised). Daily demand G_t ~ NegBin(mean = smoothed real gross demand, dispersion fitted to real residuals);
every accepted booking shows up independently with probability p. Capacity C = 183 (Resort), 223 (City).
p in {0.5, 0.6, 0.7, 0.8}; walk cost multiple in {0.5, 1, 1.5, 3, 5, 10}; 200 repetitions per cell.
The MILP/rule only see simulated history (365 days), never the true p.

Policies: MILP (40 scenarios from simulated history), show-rate rule, binomial critical-ratio limit with estimated p,
oracle (best constant-in-rep limit for the true law), no overbooking.

Hypotheses (fixed now).
- S1: when the world matches the MILP's assumptions (independent binomial show-up), MILP regret vs. oracle is within
  2 percentage points of the show-rate rule's regret at every walk multiple >= 1.5.
- S2: the MILP is not worse than the show-rate rule by more than 1 percentage point at walk multiple 1.5 for p in {0.6, 0.7}.
If S1/S2 fail, the formulation itself (not the real-data scenarios) is the weak point. Results are reported either way.
