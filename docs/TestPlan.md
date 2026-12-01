# Test Plan: SecureBank (QA Playground Bank Demo)

**Course:** {{COURSE}} · **Student:** {{STUDENT_NAME}} ({{STUDENT_ID}}) · **Document version:** 1.0 · **Generated:** {{GENERATED}}

---

## 1. Purpose and objectives

This plan describes how the SecureBank demo banking application is tested with a complete, evidence-based QA process, from unit level to non-functional quality attributes. The objectives are to:

1. Verify the business rules for login, transfers, send money, bill payment, loans, transactions and profile management.
2. Check that the service interface behaves correctly with valid, invalid, malformed and boundary requests.
3. Confirm that the UI, the client data store and the other pages stay consistent with each other (integration).
4. Automate realistic user workflows in both **Selenium WebDriver** and **Playwright**.
5. Measure performance, accessibility, compatibility, reliability and usability against stated criteria.
6. Log reproducible defects with severity and priority, calculate the metrics, and make evidence-based recommendations.

## 2. Application under test

| Item | Detail |
|---|---|
| Name | SecureBank, the Bank Demo App of **QA Playground** |
| URL | https://qaplayground.com/bank/login |
| Technology | Next.js (React) single-page application served through Cloudflare. All state is kept in the browser (`localStorage["bank-app-v4"]`). |
| Version identifier | No version number is published. The build observed on **2026-11-27** (HTTP `X-Powered-By: Next.js`) is the version under test. |
| Source code | The front-end source is not published. For unit testing, the business rules were re-implemented as an executable specification in `src/securebank` (derived from observed behaviour), and the same rules are exposed as a local REST service in `src/securebank_api`. The assignment allows multiple application sources. |
| Test accounts | Public demo users printed on the login page: `standard_user`, `locked_user`, `frozen_user`, `overdraft_user`, `slow_user`, `error_user`, `admin_user`. Passwords are read from `config/settings.py` / environment variables and are **not** reproduced in reports. |
| Functional areas (9) | Authentication · Dashboard · Accounts · Transfer · Send Money & Payees · Bill Pay · Transactions · Apply Loan · Profile & Notifications |

## 3. Scope

**In scope:** every page under `/bank/*`, the seven user roles, the client data store, the live HTTP interface (status codes, methods, headers), the local service API, and the five non-functional attributes listed in section 6.

**Out of scope:** load and stress testing of the public site (not authorised; only single requests and short repeated sequences are sent), penetration testing, real e-mail delivery for "forgot password", the admin-only screens beyond login, and cross-device native apps.

## 4. Test environment

| Component | Version / setting |
|---|---|
| OS | Windows 11 / macOS 14 laptop (any OS with Python 3.10+) |
| Python | 3.10 or newer (developed on 3.13) |
| Frameworks | pytest 8, pytest-cov, pytest-html, requests, Flask 3 (local API), Selenium 4 (Selenium Manager), Playwright 1.4x (Chromium, Firefox, WebKit), axe-core via axe-playwright-python |
| Browsers | Google Chrome (Selenium); Playwright Chromium, Firefox and WebKit |
| Network | Broadband internet; timezone Asia/Dhaka (UTC+6) |
| Test data | Seed data restored automatically: every test opens a new browser profile/context, so `localStorage` is empty and the app re-seeds. The local API is reset before every test. |

## 5. Test strategy

| Level | Tool | Minimum required | Planned | Technique |
|---|---|---|---|---|
| Unit | pytest + unittest.mock + pytest-cov | 8 | 76 test IDs (120 cases) | Equivalence partitioning, boundary-value analysis, error guessing. The clock and random number generator are mocked. |
| API | requests + pytest | 8 | 34 test IDs (53 cases) | Positive, negative, malformed JSON, boundary, auth, state change, CRUD, headers |
| Integration | pytest + requests / Playwright | 4 | 18 test IDs (19 cases) | Component hand-over: API → ledger → query; UI → store → other pages; oracle comparison |
| Functional (Selenium) | Selenium WebDriver 4 | 5 | 15 scenarios | Page Object Model, explicit waits, positive and negative, 2+ multi-step workflows |
| Functional (Playwright) | Playwright for Python | 5 | 15 scenarios | Page Object Model, auto-waiting `expect`, positive and negative, multi-step workflows |
| Non-functional | Playwright, Navigation Timing, axe-core | 4 checks, 2 attributes | 18 checks, 5 attributes | Repeated measurements against thresholds, WCAG-based checks, cross-browser runs, repetition |

**Test-case design.** Each test has an ID (`UT-`, `API-`, `INT-`, `SE-`, `PW-`, `NF-`) recorded in the JUnit XML. Defect-verification tests carry a `defect("DEF-xx")` marker for traceability. When the application has no written specification, the expected behaviour is stated as a *testable assumption* in the test docstring (for example, an interest-rate ceiling of 36% and customer-local dates).

**Selenium vs Playwright.** The two tools cover *different* scenarios so that together they test more of the app. Login validation and money movement appear in both, so the two approaches can be compared in the final report.

## 6. Non-functional criteria

| Attribute | Checks | Acceptance criterion |
|---|---|---|
| Performance | NF-PERF-01…04 | Login page load median < 3 s (5 runs); sign-in to dashboard < 3 s; in-app navigation < 2 s per page; slow_user < 5 s |
| Accessibility | NF-A11Y-01…06 | No critical/serious axe violations; complete login with the keyboard only; labelled inputs; named icon buttons; `role="alert"` errors; skip link and `lang` |
| Compatibility | NF-COMP-01…05 | Core workflow passes on Chromium, Firefox and WebKit; no horizontal scrolling at 375 px and 768 px |
| Reliability | NF-REL-01…03 | 10 login/logout cycles with 0 failures; 5 transfers with exact balances; 10 reloads with identical state |
| Usability | NF-USA-01…02 | Error messages name the field and the fix; a review step lets the user cancel with no side effects |

## 7. Entry and exit criteria

**Entry:** the site is reachable; demo accounts are available; dependencies and browsers are installed (`README.md`); unit and local API suites pass.

**Exit:** all planned suites executed (execution rate ≥ 95%, excluding environment-blocked cases); every failure is investigated and either linked to a logged defect or fixed in the test; metrics, defect register and report are generated from the final run.

## 8. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Closed-source front-end: no direct unit-test access | Unit tests cannot import the real code | Executable specification (`src/securebank`) built from observed behaviour; used as the oracle in integration tests |
| No server API (data lives in localStorage) | API testing has no target | Local REST service with the same rules, plus HTTP-level tests of the real site |
| Public site may change or be down | Flaky or blocked results | Stable `data-testid` locators, explicit and auto waits, reachability gate that marks tests as *not executed* rather than failed |
| Time-dependent behaviour (dates) | Results depend on when tests run | Playwright clock emulation and timezone pinning (INT-16); mocked clock in unit tests |
| Shared state between tests | Order-dependent failures | Fresh browser context and profile per test; API reset per test |
| Ethical/legal: load on a public site | Unauthorised load testing | Only single requests and short sequences (≤ 10 repetitions) |
| Cloudflare bot protection may block `requests` | Live HTTP tests blocked | Browser-like User-Agent; the tests are reported as *blocked*, not passed |

## 9. Schedule (3 weeks)

| Week | Days | Activities | Milestone |
|---|---|---|---|
| 1 | 1–4 | Select application, explore it, map `data-testid` hooks, write this plan, set up tools | |
| 1 | 5–7 | Unit, API and integration tests; first browser scenarios | **M1:** plan, environment, initial tests |
| 2 | 8–10 | Complete unit/API/integration; Selenium and Playwright scenarios | |
| 2 | 11–14 | Execute suites, non-functional checks, defect register, preliminary metrics | **M2:** code, results, defect register |
| 3 | 15–21 | Final runs, analysis, final report, video presentation | **M3:** archive, report, video |

## 10. Deliverables

`README.md` · `TestPlan.pdf` · `requirements.txt` · `tests/` (unit, api, integration, selenium, playwright) · `non_functional/` (tests and JSON measurements) · `test-results/` (JUnit XML, HTML reports, logs, coverage) · `defect-register.xlsx` · `evidence/` (defect screenshots, failure screenshots, exploratory log) · `FinalReport.pdf` · video link.

## 11. Traceability: functional areas to tests

| Functional area | Unit | API | Integration | Selenium | Playwright | Non-functional |
|---|---|---|---|---|---|---|
| Authentication | UT-15…25 | API-02…07 | INT-12, 13 | SE-01…05 | PW-01…06, 13 | NF-A11Y-03, NF-REL-01 |
| Dashboard / Accounts | UT-09, 10, 60, 68 | API-08…10 | INT-06, 17 | SE-02, 13 | PW-02 | NF-PERF-02, 04, NF-REL-03 |
| Transfer | UT-26…30, 49…53 | API-11…16 | INT-01, 05, 06, 10 | SE-06, 07, 12 | PW-07, 08 | NF-COMP-01…03, NF-REL-02, NF-USA-02 |
| Send Money / Payees | UT-31…34, 54, 55, 61 | API-19, 20 | INT-02, 07 | SE-08, 10, 15 | PW-09 | NF-USA-01 |
| Bill Pay | UT-35…38, 56, 57 | API-21, 22 | INT-08, 16 | SE-09 | PW-10 | |
| Transactions | UT-62…67 | API-17, 18 | INT-01, 06 | | PW-12 | NF-COMP-05 |
| Apply Loan | UT-39…44, 58, 59 | API-23, 24 | INT-03, 09, 18 | SE-14 | PW-11, 14 | |
| Profile / Notifications | UT-45…48, 69 | | INT-11, 14, 15 | SE-11 | PW-15 | NF-A11Y-04 |
| Platform / HTTP | UT-70…76 | API-01, 25…34 | INT-04 | SE-13 | | NF-PERF-01, 03, NF-A11Y-01, 02, 05, 06, NF-COMP-04, 05 |
