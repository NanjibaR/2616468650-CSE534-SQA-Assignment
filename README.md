# SecureBank QA Project: Comprehensive Software Testing and Quality Evaluation

| | |
|---|---|
| **Name** | Nanjiba Rahman Dristy |
| **Student ID** | 2616468650 |
| **Course** | CSE534 - Software Quality Assurance |
| **Application under test** | SecureBank (QA Playground Bank Demo) - <https://qaplayground.com/bank/login> |
| **Language / tools** | Python · pytest · pytest-cov · requests · Flask · Selenium WebDriver 4 · Playwright · axe-core |
| **Project repository** | https://github.com/NanjibaR/2616468650-CSE534-SQA-Assignment.git |
| **Video presentation** | https://drive.google.com/drive/folders/1R9Q0KwQ1YOsgsaEAM74uMouEgQLn1vS3?usp=drive_link|

---

## 1. Application details

| Item | Value |
|---|---|
| Name / URL | SecureBank, QA Playground - https://qaplayground.com/bank/login |
| Technology | Next.js (React) single-page app served through Cloudflare. All data is kept in the browser (`localStorage["bank-app-v4"]`). |
| Version / commit | No public version number or source repository. Version under test = the live build observed on **27 Nov 2026** and re-tested on **03 Dec 2026**. |
| Source code used for unit / API tests | The site is closed-source. Its business rules were re-implemented from observed behaviour as an executable specification in `src/securebank` (unit-test target and test oracle) and exposed as a local Flask REST API in `src/securebank_api` (API-test target). The assignment allows "multiple application sources". The live site itself is tested by the integration, Selenium, Playwright, live-HTTP and non-functional suites. |
| Functional areas | Authentication, Dashboard, Accounts, Transfer, Send Money & Payees, Bill Pay, Transactions, Apply Loan, Profile & Notifications |
| Test accounts | Public demo users printed on the login page: `standard_user`, `locked_user`, `frozen_user`, `overdraft_user`, `slow_user`, `error_user`, `admin_user`. Passwords are read from `config/settings.py` (or the environment variables `BANK_PASSWORD` / `BANK_ADMIN_PASSWORD`). They are the public demo passwords shown on the login page and are never printed in reports. |

## 2. Test suite overview

| Suite | Folder | Test IDs | pytest cases | Result (01 Dec 2026) |
|---|---|---|---|---|
| Unit | `tests/unit` | 76 (UT-01…76) | 120 | 120 pass |
| API | `tests/api` | 34 (API-01…34) | 53 | 52 pass, 1 fail |
| Integration | `tests/integration` | 18 (INT-01…18) | 19 | 17 pass, 2 fail |
| Selenium functional | `tests/selenium` | 15 (SE-01…15) | 15 | 13 pass, 2 fail |
| Playwright functional | `tests/playwright` | 15 (PW-01…15) | 15 | 13 pass, 2 fail |
| Non-functional | `non_functional` | 20 checks, 5 attributes | 20 | 19 pass, 1 fail |
| **Total** | | **178** | **242** | **234 pass, 8 fail** |

Execution rate = 242 / 242 = **100.0%** · Pass rate = 234 / 242 = **96.7%** · Unit-test coverage = **95.8% lines, 89.5% branches**

## 3. Project structure

```
2616468650_SQA_Project/
├── README.md                  <- this file
├── TestPlan.pdf               <- test plan (objectives, scope, environment, risks, strategy)
├── FinalReport.pdf            <- final QA report
├── defect-register.xlsx       <- 11 defects with steps, severity, priority, evidence
├── requirements.txt           <- Python dependencies
├── run_all.py                 <- runs every suite and rebuilds all reports
├── pytest.ini, conftest.py    <- markers, test-ID tagging, live-site check, failure screenshots
├── config/settings.py         <- site URL, demo users, timeouts, student name
├── src/securebank/            <- business-rule model (unit-test target and oracle)
├── src/securebank_api/        <- local REST API (API-test target)
├── tests/
│   ├── unit/                  <- unit tests (clock and random generator mocked)
│   ├── api/                   <- local API tests + live-site HTTP tests
│   ├── integration/           <- service-layer and UI <-> data store <-> pages tests
│   ├── selenium/              <- Selenium tests + Page Objects
│   └── playwright/            <- Playwright tests + Page Objects
├── non_functional/            <- performance, accessibility, compatibility, reliability, usability
│   └── results/               <- JSON measurements and axe-core reports
├── test-results/              <- JUnit XML, HTML reports, logs, coverage, metrics
├── evidence/
│   ├── screenshots/           <- defect screenshots (DEF-xx) and automatic failure screenshots
│   └── exploratory/           <- exploratory testing session log
├── docs/                      <- Markdown sources of the plan and report
└── tools/                     <- defect catalogue and report generator
```

## 4. Requirements

* **Python 3.10 or newer** (tested with Python 3.14.0). On Windows, tick **"Add Python to PATH"** during installation.
* **Google Chrome** (used by Selenium).
* **Internet access** to https://qaplayground.com (needed by every suite except unit tests and the local API tests).
* About 1 GB of free disk space for the Playwright browsers.

No ChromeDriver download is needed: Selenium Manager downloads the driver that matches your Chrome automatically.

## 5. Setup (do this once)

Open a terminal **inside the project folder** (the folder that contains this README).

### Windows (PowerShell)

```powershell
python --version
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m playwright install
```

If PowerShell blocks the activation script, run this once and try again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### macOS / Linux

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m playwright install
```

`python -m playwright install` downloads Chromium, Firefox and WebKit (Firefox and WebKit are needed for the compatibility checks).

### Optional: student name on the generated reports

```powershell
# Windows PowerShell
$env:STUDENT_NAME="Nanjiba Rahman Dristy"; $env:STUDENT_ID="2616468650"
```

```bash
# macOS / Linux
export STUDENT_NAME="Nanjiba Rahman Dristy" STUDENT_ID="2616468650"
```

### Quick check that the setup works (no internet needed)

```bash
python -m pytest -m "not live" -q
```

All of these tests should pass.

## 6. Test data preparation

No manual test-data preparation is needed:

* **Browser tests** (integration, Selenium, Playwright, non-functional) open a **new browser profile/context for every test**. Its `localStorage` is empty, so SecureBank loads its own seed data (e.g. `standard_user` net worth $17,050.00). Tests therefore do not depend on each other and leave nothing behind.
* **Local API tests** start the SecureBank Service API automatically on a free local port and call `POST /api/reset` before every test.
* If you explore the live site by hand and change data, use **Profile → "Reset All My Data"** to restore the seed data.

## 7. Running the tests

Activate the virtual environment first (step 5). Run every command from the project folder.

### 7.1 Run everything and rebuild all reports (about 8-12 minutes)

```bash
python run_all.py
```

This runs all six suites one after another, saves logs, JUnit XML and HTML reports to `test-results/`, and regenerates `FinalReport.pdf`, `TestPlan.pdf`, `defect-register.xlsx`, `test-results/summary.md` and `test-results/metrics.json`.

```bash
python run_all.py --headed          # same, with visible browsers
python run_all.py unit api          # only the named suites
python run_all.py --reports-only    # rebuild reports from existing results, no tests run
```

### 7.2 Run one suite at a time

| Suite | Command |
|---|---|
| Unit + coverage | `python -m pytest tests/unit -v --cov=src/securebank --cov-branch --cov-report=term --cov-report=html:test-results/coverage_html` |
| API (local API + live HTTP) | `python -m pytest tests/api -v` |
| API, live site only | `python -m pytest tests/api/test_live_site_http.py -v` |
| Integration | `python -m pytest tests/integration -v` |
| Selenium | `python -m pytest tests/selenium -v` |
| Playwright | `python -m pytest tests/playwright -v` |
| Non-functional | `python -m pytest non_functional -v` |

The local API is started automatically by the API tests. To try it by hand (for example in Postman):

```bash
python src/securebank_api/app.py     # http://127.0.0.1:5005/api/health
```

### 7.3 Watch the browsers

```powershell
# Selenium - Windows PowerShell
$env:SELENIUM_HEADED="1"; python -m pytest tests/selenium -v
```

```bash
# Selenium - macOS / Linux
SELENIUM_HEADED=1 python -m pytest tests/selenium -v

# Playwright (any OS)
python -m pytest tests/playwright -v --headed --slowmo 400
```

### 7.4 Other useful options

```bash
python -m pytest -k "transfer" -v                  # only tests whose name contains "transfer"
python -m pytest -m "not live" -v                  # only tests that need no internet
```

```powershell
$env:SELENIUM_BROWSER="firefox"; python -m pytest tests/selenium -v   # Selenium on Firefox (or "edge")
```

## 8. Expected results: 8 tests are meant to fail

Tests marked `defect("DEF-xx")` assert the **correct** behaviour, so they **fail while the defect exists on the live site**. These failures are the evidence for the defects, not broken tests.

| Failing test | Suite | Reason | Defect |
|---|---|---|---|
| API-33 | API (live HTTP) | No X-Frame-Options / CSP frame-ancestors / nosniff headers | DEF-11 |
| INT-16 | Integration | Bill Pay uses the UTC date, not the customer's local date (Asia/Dhaka) | DEF-06 |
| INT-18 | Integration | error_user loan total shows $24,300 instead of $39,300 | DEF-01 |
| SE-14 | Selenium | 1000% interest rate is accepted | DEF-02 |
| SE-15 | Selenium | $0.001 is accepted and confirmed as $0.00 | DEF-03 |
| PW-14 | Playwright | error_user loan total shows $24,300 instead of $39,300 | DEF-01 |
| PW-15 | Playwright | Profile is saved with an empty First Name | DEF-04 |
| NF-A11Y-04 | Non-functional | One input on the Transfer page without a label; under triage, probably a false positive of the check (hidden Base UI input) | - |

At the end of `python run_all.py` the exit codes are therefore `unit: 0` and `1` for the other suites. Final metrics: **242 planned, 242 executed, 234 passed, 8 failed**.

Notes:

* Timing-based non-functional checks can vary with your network. Investigate any new failure using `test-results/<suite>.html` and the screenshot in `evidence/screenshots/`.
* If qaplayground.com cannot be reached, live tests are reported as **skipped (not executed)**, not failed.
* If the public site is changed by its owner, some results may differ from those above.

## 9. Where to find the results and evidence

| What | Where |
|---|---|
| Overall metrics | `test-results/summary.md`, `test-results/metrics.json` |
| HTML report per suite | `test-results/unit.html`, `api.html`, `integration.html`, `selenium.html`, `playwright.html`, `non_functional.html` |
| JUnit XML and console logs | `test-results/<suite>.xml`, `test-results/<suite>.log` |
| Code coverage | `test-results/coverage_html/index.html` |
| Failure screenshots | `evidence/screenshots/<tool>_<test-id>.png` |
| Defect screenshots | `evidence/screenshots/DEF-xx_*.jpg` |
| Non-functional measurements | `non_functional/results/*.json`, `*-axe-report.txt` |
| Exploratory session log | `evidence/exploratory/session_2026-11-27.md` |
| Defect register | `defect-register.xlsx` |
| Test plan / final report | `TestPlan.pdf`, `FinalReport.pdf` |

## 10. Commands to reproduce the results

 * python -m venv .venv
 * .venv\Scripts\Activate.ps1
 * python -m pip install -r requirements.txt
 *	python -m playwright install
 * python -m pytest tests/unit -v --cov=src/securebank --cov-branch --cov-report=term --cov-report=html:test-results/coverage_html
 * python -m pytest tests/api -v
 * python -m pytest tests/integration -v
 * $env:SELENIUM_HEADED="1"; python -m pytest tests/selenium -v
 * python -m pytest tests/playwright -v --headed --slowmo 400
 * python -m pytest non_functional -v
 * python run_all.py --headed
 * python run_all.py --reports-only


## 11. Troubleshooting

| Problem | Fix |
|---|---|
| `python` is not recognised | Reinstall Python with "Add to PATH", or use `py` (Windows) / `python3` (macOS/Linux). |
| `Activate.ps1 cannot be loaded` | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again. |
| `Executable doesn't exist` (Playwright) | Run `python -m playwright install` inside the activated venv. |
| Selenium cannot start Chrome | Install or update Google Chrome; Selenium Manager then downloads the matching driver. |
| Live tests skipped | Check the internet connection and that https://qaplayground.com/bank/login opens in a browser. |
| Many browser tests time out | Slow network: raise the waits, e.g. `$env:PW_TIMEOUT_MS="30000"; $env:SEL_TIMEOUT_S="30"`. |

## 12. Ethics and credentials

* Only the public demo accounts printed on the SecureBank login page are used; no real personal data is entered.
* No load, stress or security attacks are run against the public site. Performance checks are single page loads and short repeated sequences (10 repetitions at most).
* Reports and logs never print password values.

## 13. Attribution

* Application under test: SecureBank demo by QA Playground (https://qaplayground.com). This project contains only my own test code, the reference model and the setup instructions, not the application's source.
* Tools: pytest, pytest-cov, pytest-html, requests, Flask, Selenium, Playwright, axe-core (via axe-playwright-python), openpyxl.
