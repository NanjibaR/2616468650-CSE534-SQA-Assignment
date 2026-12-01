"""API-27..API-34  HTTP interface of the LIVE application (https://qaplayground.com/bank).

These tests talk to the real deployment with `requests`, independently of any
browser: route status codes, HTTP methods, content types and response headers.
Only a handful of single GET/HEAD/POST requests are sent - no load is generated.
Expected values were recorded on 2026-11-27 (Next.js behind Cloudflare).
"""
import time

import pytest
import requests

from config import settings

pytestmark = pytest.mark.live
HEADERS = {"User-Agent": "Mozilla/5.0 (SQA course project; pytest+requests)"}
PUBLIC_ROUTES = ["/bank/login", "/bank/forgot-password", "/bank/dashboard", "/bank/transfer",
                 "/bank/send-money", "/bank/bill-pay", "/bank/transactions", "/bank/apply-loan"]


def get(path, **kw):
    return requests.get(settings.BASE_URL + path, headers=HEADERS, timeout=20, **kw)


@pytest.mark.tc("API-27")
@pytest.mark.parametrize("path", PUBLIC_ROUTES)
def test_bank_routes_return_200_html(path):
    """Every SecureBank route is served with 200 and text/html (auth is enforced client-side)."""
    r = get(path)
    assert r.status_code == 200
    assert r.headers["Content-Type"].startswith("text/html")
    assert "QA Playground" in r.text


@pytest.mark.tc("API-28")
def test_unknown_route_returns_404():
    """GET /bank/does-not-exist-xyz -> 404 Not Found (not a soft 200)."""
    assert get("/bank/does-not-exist-xyz").status_code == 404


@pytest.mark.tc("API-29")
def test_head_request_supported():
    """HEAD /bank/login -> 200 with HTML content type and no body."""
    r = requests.head(settings.LOGIN_URL, headers=HEADERS, timeout=20)
    assert r.status_code == 200 and r.headers["Content-Type"].startswith("text/html")
    assert r.text == ""


@pytest.mark.tc("API-30")
def test_post_to_page_route_rejected_with_405():
    """POST /bank/login (malformed request for a page route) -> 405 with Allow: GET, HEAD."""
    r = requests.post(settings.LOGIN_URL, data="x", headers=HEADERS, timeout=20)
    assert r.status_code == 405
    assert "GET" in r.headers.get("Allow", "")


@pytest.mark.tc("API-31")
def test_robots_and_sitemap_content_types():
    """/robots.txt is text/plain and /sitemap.xml is application/xml."""
    robots, sitemap = get("/robots.txt"), get("/sitemap.xml")
    assert robots.status_code == 200 and robots.headers["Content-Type"].startswith("text/plain")
    assert sitemap.status_code == 200 and "xml" in sitemap.headers["Content-Type"]
    assert "<urlset" in sitemap.text


@pytest.mark.tc("API-32")
def test_static_bundles_served_with_immutable_caching():
    """JS bundles referenced by /bank/login return 200, a JavaScript content type and
    'Cache-Control: ... immutable' (the form itself is rendered client-side by these bundles)."""
    import re
    html = get("/bank/login").text
    bundles = re.findall(r'/_next/static/[^"\']+?\.js', html)
    assert bundles, "no /_next/static/*.js bundle referenced"
    r = get(bundles[0])
    assert r.status_code == 200
    assert "javascript" in r.headers["Content-Type"]
    assert "immutable" in r.headers.get("Cache-Control", "")


@pytest.mark.tc("API-33")
@pytest.mark.defect("DEF-11")
def test_clickjacking_and_mime_sniffing_protection_headers():
    """Banking pages should send X-Frame-Options/CSP frame-ancestors and X-Content-Type-Options.
    Observed missing on 2026-11-27 -> DEF-11."""
    h = get("/bank/login").headers
    frame_protected = "X-Frame-Options" in h or "frame-ancestors" in h.get("Content-Security-Policy", "")
    assert frame_protected, "no X-Frame-Options / CSP frame-ancestors header"
    assert h.get("X-Content-Type-Options", "").lower() == "nosniff"


@pytest.mark.tc("API-34")
def test_login_page_response_time_under_2s():
    """Single GET of /bank/login completes in < 2 s (median of 3; not a load test)."""
    timings = []
    for _ in range(3):
        start = time.perf_counter()
        get("/bank/login").raise_for_status()
        timings.append(time.perf_counter() - start)
    assert sorted(timings)[1] < 2.0, f"timings: {timings}"
