"""Run every test suite, save the evidence, then rebuild the reports.

    python run_all.py                     # all six suites + reports
    python run_all.py unit api            # only some suites
    python run_all.py --headed            # watch the browsers (good for the video)
    python run_all.py --reports-only      # just rebuild PDFs/XLSX from existing results

Outputs (test-results/):
    <suite>.xml   JUnit XML (machine readable, used for metrics)
    <suite>.html  pytest-html report (open in a browser, screenshot for evidence)
    <suite>.log   full console output
    coverage_html/index.html, coverage.xml   unit-test code coverage
Then tools/generate_reports.py writes FinalReport.pdf, TestPlan.pdf,
defect-register.xlsx and test-results/summary.md.
"""
from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "test-results"

SUITES = {
    "unit": ["tests/unit", "--cov=src/securebank", "--cov-branch", "--cov-report=term",
             f"--cov-report=html:{OUT / 'coverage_html'}", f"--cov-report=xml:{OUT / 'coverage.xml'}"],
    "api": ["tests/api"],
    "integration": ["tests/integration"],
    "selenium": ["tests/selenium"],
    "playwright": ["tests/playwright"],
    "non_functional": ["non_functional"],
}
BROWSER_SUITES = {"integration", "playwright", "non_functional"}


def run_suite(name: str, headed: bool) -> int:
    args = [sys.executable, "-m", "pytest", *SUITES[name], "-v",
            f"--junitxml={OUT / (name + '.xml')}", f"--html={OUT / (name + '.html')}", "--self-contained-html"]
    env = dict(os.environ)
    if os.getenv("PW_BROWSER_CHANNEL") and name in BROWSER_SUITES:      # e.g. use installed Google Chrome
        args += ["--browser-channel", os.environ["PW_BROWSER_CHANNEL"]]
    if headed and name in BROWSER_SUITES:
        args += ["--headed", "--slowmo", "250"]
    if headed and name == "selenium":
        env["SELENIUM_HEADED"] = "1"
    print(f"\n{'=' * 70}\n  {name.upper()}  ->  {' '.join(args[3:])}\n{'=' * 70}", flush=True)
    with open(OUT / f"{name}.log", "w", encoding="utf-8") as log:
        log.write(f"# {name} run started {datetime.now():%Y-%m-%d %H:%M:%S}\n")
        proc = subprocess.Popen(args, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace")
        for line in proc.stdout:
            sys.stdout.write(line)
            log.write(line)
        return proc.wait()


def main(argv: list[str]) -> int:
    OUT.mkdir(exist_ok=True)
    headed = "--headed" in argv
    if "--reports-only" not in argv:
        chosen = [a for a in argv if not a.startswith("--")] or list(SUITES)
        unknown = set(chosen) - set(SUITES)
        if unknown:
            sys.exit(f"unknown suite(s): {', '.join(unknown)}; choose from {', '.join(SUITES)}")
        codes = {name: run_suite(name, headed) for name in chosen}
        print("\nExit codes (0 = all passed, 1 = some tests failed - expected where defects exist):", codes)
    return subprocess.call([sys.executable, str(ROOT / "tools" / "generate_reports.py")], cwd=ROOT)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
