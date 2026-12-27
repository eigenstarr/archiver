"""All tests, several groups at a time. Run: python3 tests

One group: python3 tests test_safety.NothingIsLost. Many times over: set REPEAT=15."""
import concurrent.futures
import os
import pathlib
import re
import subprocess
import sys

here = pathlib.Path(__file__).parent
groups = [f"{f.stem}.{c}" for f in sorted(here.glob("test_*.py")) for c in re.findall(r"^class (\w+)\(Case\)", f.read_text("utf-8"), re.M)]


def run(group):
    return group, subprocess.run([sys.executable, "-B", "-m", "unittest", group], cwd=here, capture_output=True, text=True, encoding="utf-8", errors="replace")


sys.stdout.reconfigure(errors="replace")  # a Windows console may not know a character of a failed test
with concurrent.futures.ThreadPoolExecutor(os.cpu_count() or 2) as pool:
    results = list(pool.map(run, (sys.argv[1:] or groups) * int(os.environ.get("REPEAT", 1))))
total = sum(int(n) for _, r in results for n in re.findall(r"^Ran (\d+) test", r.stderr, re.M))
failed = [(g, r) for g, r in results if r.returncode]
for group, r in failed:
    print(f"\n{'=' * 20} {group}\n{r.stderr.strip()}")
print(f"\n{total} tests in {len(results)} groups, {len(failed)} groups with failures")
sys.exit(bool(failed))
