"""All tests, spread over several processes. No game and no SDK needed, only Python 3.12 or newer.

    python -I tests/run.py
"""

import os
import subprocess
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKERS = max(2, min(12, (os.cpu_count() or 4) - 2))


def names(suite: unittest.TestSuite) -> list[str]:
    return [name for item in suite for name in (names(item) if isinstance(item, unittest.TestSuite) else [item.id()])]


def listed(file: Path) -> list[str]:
    code = ("import sys, unittest, importlib; sys.path.insert(0, sys.argv[1]); sys.path.insert(0, sys.argv[2]); import run; "
            "print('\\n'.join(run.names(unittest.defaultTestLoader.loadTestsFromName(sys.argv[3]))))")
    out = subprocess.run([sys.executable, "-I", "-c", code, str(HERE), str(HERE), file.stem], capture_output=True, text=True, check=True)
    return out.stdout.split()


def shard(job: tuple[str, list[str]]) -> tuple[int, str]:
    module, tests = job
    run = subprocess.run([sys.executable, "-I", str(HERE / f"{module}.py"), *(name.split(".", 1)[1] for name in tests)],
                         capture_output=True, text=True)
    done = next((int(line.split()[1]) for line in run.stderr.splitlines() if line.startswith("Ran ")), 0)
    return done, "" if run.returncode == 0 else run.stderr


def main() -> int:
    begun = time.perf_counter()
    with ThreadPoolExecutor(WORKERS) as pool:
        files = sorted(HERE.glob("test_*.py"))
        found = dict(zip((file.stem for file in files), pool.map(listed, files), strict=True))
        jobs = []
        for module, tests in found.items():
            parts = max(1, min(WORKERS, len(tests) // 3))
            jobs += [(module, tests[i::parts]) for i in range(parts)]
        jobs.sort(key=lambda job: job[0] not in ("test_rules", "test_window", "test_monkey"))        # the long ones first
        results = list(pool.map(shard, jobs))
    expected, done = sum(map(len, found.values())), sum(count for count, _error in results)
    for _count, error in results:
        if error:
            print(error)
    failed = any(error for _count, error in results) or done != expected
    print(f"{'FAILED' if failed else 'OK'}: {done} of {expected} tests in {time.perf_counter() - begun:.1f} s")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
