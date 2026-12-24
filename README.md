# Hotel demand forecasting and overbooking: when does optimization beat a simple rule?

Research code for a paper by Süeda Yurdakonar and Emre Atay Tümer (Antalya Bilim University, IE 4023). Data: *Hotel booking demand datasets*
(Antonio, de Almeida, Nunes, Data in Brief 22, 2019, doi:10.1016/j.dib.2018.11.126), included in `data/raw/`.

Main findings (details and uncertainty in the manuscript): with all past show-up rates and a walk cost of 1.5 room prices, a scenario-based MILP that draws demand and
show-ups independently earns 2 to 4% less than a one-line show-rate rule over 336 days. The MILP is sound when its assumptions hold (simulation); the loss comes from hedging against
high show-up rates on high-demand days, which rarely coincide in the data. Using past days as (demand, show-up) pairs removes the loss. The size of every gain depends strongly on the assumed capacity.

## Setup
```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt      # Linux/macOS: .venv/bin/python
.venv\Scripts\python -m pytest -q                            # 50+ tests
```

## Reproduce the results (run from the repository root, `PYTHONPATH=src` or `cd src`)
| Output | Command | Writes |
|---|---|---|
| 112-day backtest, baselines | `python -m hotel_agent.backtest` | console |
| Walk-cost sensitivity | `python -m hotel_agent.sensitivity` | `reports/sensitivity.csv` |
| Forecast value, bootstrap, break-even (E1-E4) | `python -m hotel_agent.experiments` | `reports/experiments.json` |
| Simulation with known show-up law (A5) | `python -m hotel_agent.simulate 200` | `reports/sim_results.csv` |
| Show-rate information, 2x3 design (A6) | `python -m hotel_agent.h2_cancellation` | `reports/h2_cancellation.json` |
| Equal information, paired scenarios, capacity check | `python -m hotel_agent.information "Resort Hotel" 0.9` (also `"City Hotel"`; 0.7, 0.5) | `reports/information_*.json` |
| Dependence, demand information, duplicates, 28-day blocks | `python -m hotel_agent.robustness` | `reports/robustness.json` |
| Rolling origin, 12 windows (A7) | `python -m hotel_agent.rolling_origin` | `reports/rolling_origin.csv` |
| Figures and baselines table | `python -m hotel_agent.figures_final` | `reports/r3_*.png`, `reports/baselines.csv` |
| Router evaluation (117 questions) | `python -m hotel_agent.eval_router` | `reports/router_eval.json` |
| Safety / injection tests (36 prompts) | `python -m hotel_agent.eval_safety` | `reports/safety_eval.json` |
| Latency (cold / warm / hot) | `python -m hotel_agent.latency` | `reports/latency.json` |
| Manuscript (Word) | `python -m hotel_agent.build_manuscript` | `reports/manuscript_journal_format.docx` |
| Manuscript (LaTeX, Overleaf) | `python -m hotel_agent.build_latex` | `paper/latex/`, `paper/overleaf_upload.zip` |

Pre-registrations written before the corresponding code was run: `reports/prereg_sim.md`, `reports/prereg_h2_cancellation.md`, `reports/prereg_rolling.md`.
Outputs from before the 2026-12-24 corrections (tie-breaking, show-up forecast errors): `reports/archive_smallest_tie/`.
Reference verification (Crossref): `paper/references_verified.csv`, script `paper/verify_refs.py`.

## The app: Fullhouse
```
python app.py        # opens http://127.0.0.1:8000
```
Fullhouse tells a hotel how many bookings to take for one night. It works with the two sample hotels right away, and with your own hotel after four numbers.

- **Limit**: the suggested number, a slider with its effect on income, guests turned away and empty rooms, and a replay of past nights room by room.
- **Nights**: type the bookings received for tonight and the next 28 nights and see whether to take more; past nights are added to the history.
- **My data**: add past nights from a CSV file or paste them from Excel. Columns: date, bookings, guests who turned up.
- **Does it work?**: the test on 336 real nights, its limits, and questions to the tool-calling agent.

English and Turkish, phone and desktop, light and dark. Planning runs in the browser (`web/model.js`, the same function as `src/hotel_agent/planner.py`), and a hotel's
numbers are stored only on the device. `web/` also works on any static host; the question box then stays hidden. `python -m hotel_agent.planner` rebuilds `web/data/`.

The agent also runs from the command line: `python -m hotel_agent.agent "Recommend limits for the city hotel if walk cost is 3x"`.
It has five read-only tools and a Turkish/English keyword router; a Gemini backend is used when `GEMINI_API_KEY` is set (never commit the key) and has not been evaluated.
Calls are logged to `logs/agent_calls.jsonl`; slow model fits are cached in `.cache/` (`HOTEL_AGENT_NO_CACHE=1` disables this).

![Limit](docs/screenshots/1_limit.png)
![Nights](docs/screenshots/2_nights.png)

## Layout
`src/hotel_agent/` core code (data, forecast, optimize, backtest, simulate, experiments, tools, agent, evaluation, document builders) ·
`app.py`, `web/` the app · `tests/` pytest · `data/` raw data and evaluation question sets · `reports/` results and documents · `paper/` references · `prompts/`, `PLAN_final.md` working plan.
Capacity and walk cost are assumptions, not data: absolute revenue figures are not advice for a real hotel.
