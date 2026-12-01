"""Root conftest: shared hooks for every suite.

* Tags each test in the JUnit XML with its case ID (tc marker), linked defect
  (defect marker) and docstring, so tools/generate_reports.py can build the
  traceability tables automatically.
* Skips live-site tests with a clear reason if qaplayground.com cannot be
  reached (e.g. no internet), instead of failing with a network error.
* Stores the test outcome on the item so browser fixtures can screenshot
  failures into evidence/screenshots/.
"""
from __future__ import annotations

import urllib.request
from pathlib import Path

import pytest
import time

from config import settings

pytest_plugins = ["tests.pw_fixtures", "tests.api_fixtures"]

ROOT = Path(__file__).resolve().parent
SHOTS = ROOT / "evidence" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)

_site_reachable: bool | None = None


def _check_site() -> bool:
    global _site_reachable
    if _site_reachable is None:
        try:
            req = urllib.request.Request(settings.LOGIN_URL, headers={"User-Agent": "Mozilla/5.0 SQA-Project"})
            with urllib.request.urlopen(req, timeout=15) as resp:
                _site_reachable = resp.status < 500
        except Exception:
            _site_reachable = False
    return _site_reachable


@pytest.fixture(autouse=True)
def _tag_and_gate(request, record_property):
    node = request.node
    tc = node.get_closest_marker("tc")
    if tc:
        record_property("tc", tc.args[0])
    defect = node.get_closest_marker("defect")
    if defect:
        record_property("defect", defect.args[0])
    nfr = node.get_closest_marker("nfr")
    if nfr:
        record_property("nfr", nfr.args[0])
    doc = (node.function.__doc__ or "").strip().splitlines()
    if doc:
        record_property("title", doc[0])
    if node.get_closest_marker("live"):
        record_property("live", "1")
    if node.get_closest_marker("live") and not _check_site():
        pytest.skip(f"Live site {settings.BASE_URL} not reachable from this machine")

def pause_between_tests():
    yield
    time.sleep(1)
def browser_context_args(browser_context_args):
    return {
        **browser_context_args,
        "slow_mo": 2000}

@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{rep.when}", rep)


def failed(request) -> bool:
    rep = getattr(request.node, "rep_call", None)
    return bool(rep and rep.failed)


def shot_path(request, tool: str) -> Path:
    tc = request.node.get_closest_marker("tc")
    name = (tc.args[0] if tc else request.node.name).replace("/", "_")
    return SHOTS / f"{tool}_{name}.png"
