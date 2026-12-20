"""Report sampled filesystem usage for a build, preserving its exit status."""
import os
from pathlib import Path
import shutil
import subprocess
import sys

# The checkout, Bazel output and temporary files may share a filesystem.
paths = (Path.cwd(), Path.home(), Path(os.environ.get("RUNNER_TEMP", "/tmp")))
mounts = {p.stat().st_dev: p for p in reversed(paths)}
start = {p: shutil.disk_usage(p) for p in mounts.values()}
peak = {p: usage.used for p, usage in start.items()}
minimum = {p: usage.free for p, usage in start.items()}
for path, usage in start.items():
    print(f"{path} starts with {usage.free / 2**30:.2f} GiB available", flush=True)

with subprocess.Popen(sys.argv[1:]) as child:
    while True:
        try:
            child.wait(timeout=2)
        except subprocess.TimeoutExpired:
            pass
        for path in start:
            usage = shutil.disk_usage(path)
            peak[path] = max(peak[path], usage.used)
            minimum[path] = min(minimum[path], usage.free)
        if child.returncode is not None:
            break

lines = ["### Build disk usage in GiB, sampled every two seconds",
         "| Path | Total | Initially free | Minimum free | Peak used | Peak increase |",
         "|---|---:|---:|---:|---:|---:|"]
for path, usage in start.items():
    values = (usage.total, usage.free, minimum[path], peak[path], peak[path] - usage.used)
    lines.append(f"| `{path}` | " + " | ".join(f"{v / 2**30:.2f}" for v in values) + " |")
report = "\n".join(lines)
print(report, flush=True)
if os.getenv("GITHUB_STEP_SUMMARY"):
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as summary:
        print(report, file=summary)
sys.exit(child.returncode)
