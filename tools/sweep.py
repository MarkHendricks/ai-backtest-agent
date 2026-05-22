# tools/sweep.py
import sys, yaml, subprocess

param, *vals = sys.argv[1:]
orig = open("config.yaml").read()
for v in vals:
    cfg = yaml.safe_load(orig)
    keys = param.split(".")
    d = cfg
    for k in keys[:-1]: d = d[k]
    d[keys[-1]] = float(v)
    yaml.dump(cfg, open("config.yaml", "w"))
    out = subprocess.run(["uv", "run", "backtest.py"], capture_output=True, text=True)
    print(f"value={v}: {out.stdout.strip().split(chr(10))[-1]}")
open("config.yaml", "w").write(orig)
