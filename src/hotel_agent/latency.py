"""B4: cold / warm-disk / hot latency of every tool, each in a fresh process. Run: python -m hotel_agent.latency -> reports/latency.json
cold = no disk cache, new process; warm_disk = disk cache present, new process; hot = second call in the same process.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CALLS = [("get_forecast", {"hotel": "city"}), ("recommend_limits", {"hotel": "city"}),
         ("compare_policies", {"hotel": "city"}), ("sensitivity_table", {"hotel": "city"})]
CODE = """
import json, sys, time
sys.path.insert(0, 'src')
from hotel_agent import tools as T
name, args = sys.argv[1], json.loads(sys.argv[2])
out = {}
for k in ('first', 'second'):
    t = time.time(); T.TOOLS[name](**args); out[k] = round(time.time() - t, 2)
print(json.dumps(out))
"""


def run(name, args, env):
    r = subprocess.run([sys.executable, "-c", CODE, name, json.dumps(args)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=1800)
    return json.loads(r.stdout.strip().splitlines()[-1])


if __name__ == "__main__":
    res = {}
    for name, args in CALLS:
        cache = ROOT / ".cache"
        shutil.rmtree(cache, ignore_errors=True)
        env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
        cold = run(name, args, env)
        warm = run(name, args, env)
        res[name] = {"cold_s": cold["first"], "warm_disk_s": warm["first"], "hot_s": warm["second"]}
        print(name, res[name], flush=True)
    (ROOT / "reports" / "latency.json").write_text(json.dumps(res, indent=2))
