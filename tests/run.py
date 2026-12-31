"""All tests, spread over several processes. No game and no SDK needed, only Python 3.12 or newer.

    python -I tests/run.py                    # everything
    python -I tests/run.py soft wonders       # only test_soft.py and test_wonders.py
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
LONG = ("test_soft", "test_monkey", "test_rules", "test_wonders", "test_window")                              # one process for each of their tests, and first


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
        if wanted := {f"test_{name.removeprefix('test_').removesuffix('.py')}" for name in sys.argv[1:]}:
            if unknown := wanted - {file.stem for file in files}:
                sys.exit(f"no such test file: {', '.join(sorted(unknown))}")
            files = [file for file in files if file.stem in wanted]
        found = dict(zip((file.stem for file in files), pool.map(listed, files), strict=True))
        jobs = []
        for module, tests in found.items():
            parts = len(tests) if module in LONG[:4] else max(1, min(WORKERS, len(tests) // 3))
            jobs += [(module, tests[i::parts]) for i in range(parts)]
        jobs.sort(key=lambda job: LONG.index(job[0]) if job[0] in LONG else len(LONG))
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
