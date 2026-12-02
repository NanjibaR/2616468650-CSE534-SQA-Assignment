# SecureBank QA Project: Comprehensive Software Testing & Quality Evaluation


**Application under test:** SecureBank QA Playground : <https://qaplayground.com/bank/login>
**Name:** Nanjiba Rahman Dristy
**Student ID:** 2616468650
**Course:** Software Quality Assurance (CSE534)
**Language & tools:** Python · pytest · requests · Selenium WebDriver 4 · Playwright · Flask · axe-core




Suite	                     Folder	       Test IDs	     cases
Unit	                     tests/unit      76 (UT-01…76)	   120
API	                     tests/api	    34 (API-01…34)	53
Integration	             tests/selenium    18 (INT-01…18)	19
Selenium functional	 tests/integration    15 (SE-01…15)	   15
Playwright functional   tests/playwright   15 (PW-01…15)	   15
Non-functional	         non_functional,    18 checks        20
                         5 attributes


---

## 1. Application details

| Item | Value |
|---|---|
| Name / URL | SecureBank (QA Playground), https://qaplayground.com/bank |
| Version / commit | No public version or repository. Tested build: live deployment observed **2026-11-27** (Next.js via Cloudflare). |
| Source for unit/API tests | `src/securebank`: an executable specification of the business rules, re-implemented from observed behaviour, because the site's source is not published. `src/securebank_api`: a local Flask REST API exposing the same rules. |
| Test accounts | Public demo users shown on the login page: `standard_user`, `locked_user`, `frozen_user`, `overdraft_user`, `slow_user`, `error_user`, `admin_user`. Passwords live in `config/settings.py` and can be overridden with `BANK_PASSWORD` / `BANK_ADMIN_PASSWORD`. |
| Test data | Seed data is restored automatically: each browser test uses a new profile, so localStorage is empty and the app re-seeds. The local API resets before every test. |

## 2. Project structure

```
StudentID_SQA_Project/
├── README.md                  ← you are here
├── TestPlan.pdf               ← generated from docs/TestPlan.md
├── FinalReport.pdf            ← generated from docs/FinalReport.md + real results
├── defect-register.xlsx       ← generated from tools/defects.py + latest results
├── requirements.txt
├── run_all.py                 ← runs every suite and rebuilds the reports
├── pytest.ini / conftest.py   ← markers, test-ID tagging, live-site gate, screenshots
├── config/settings.py         ← URL, users, timeouts, student name
├── src/securebank/            ← business-rule model (unit-test target and oracle)
├── src/securebank_api/        ← local REST API (API-test target)
├── tests/
│   ├── unit/                  ← 6 modules, mocks for clock and RNG
│   ├── api/                   ← local API tests and live HTTP tests
│   ├── integration/           ← service-layer and UI↔store↔pages integration
│   ├── selenium/              ← conftest (driver) + pages/ (Page Objects) + tests
│   ├── playwright/            ← pages/ (Page Objects) + tests
│   ├── pw_fixtures.py         ← shared Playwright fixtures
│   └── api_fixtures.py        ← shared API fixtures
├── non_functional/            ← performance, accessibility, compatibility, reliability, usability
│   └── results/               ← JSON measurements and axe reports written by the checks
├── test-results/              ← JUnit XML, HTML reports, logs, coverage (after running)
├── evidence/
│   ├── screenshots/           ← defect screenshots (DEF-xx) and automatic failure screenshots
│   └── exploratory/           ← exploratory session log
├── docs/                      ← Markdown sources, presentation script
└── tools/                     ← defects.py (defect catalogue), generate_reports.py
```

## 3. Setup (Windows, macOS or Linux)

1. Install **Python 3.10+** (tick "Add to PATH" on Windows) and **Google Chrome**.
2. Open a terminal in the project folder and create a virtual environment:
   ```bash
   python -m venv .venv
   # Windows PowerShell:   .venv\Scripts\Activate.ps1
   # Windows cmd:          .venv\Scripts\activate.bat
   # macOS / Linux:        source .venv/bin/activate
   pip install -r requirements.txt
   python -m playwright install          # Chromium, Firefox and WebKit (for compatibility checks)
   ```
   Selenium needs no driver download. Selenium Manager fetches the matching ChromeDriver automatically.
3. (Optional) put your name on the reports:
   ```bash
   # PowerShell
   $env:STUDENT_NAME="Your Name"; $env:STUDENT_ID="2021-1-60-000"
   # macOS / Linux
   export STUDENT_NAME="Your Name" STUDENT_ID="2021-1-60-000"
   ```

## 4. Running the tests

Run everything and rebuild all reports (about 8–12 minutes):

```bash
python run_all.py
```

Run one suite at a time (useful while recording the video):

```bash
pytest tests/unit -v --cov=src/securebank --cov-branch --cov-report=term --cov-report=html:test-results/coverage_html
pytest tests/api -v
pytest tests/integration -v
pytest tests/selenium -v
pytest tests/playwright -v
pytest non_functional -v
```

Watch the browsers instead of running headless:

```bash
pytest tests/playwright -v --headed --slowmo 400          # Playwright
SELENIUM_HEADED=1 pytest tests/selenium -v                 # macOS/Linux
$env:SELENIUM_HEADED="1"; pytest tests/selenium -v         # PowerShell
python run_all.py --headed                                 # all suites, headed
```

Other options:

```bash
pytest -m "not live"                    # only tests that need no internet (unit + local API + service integration)
pytest -k "transfer" -v                 # any test whose name contains "transfer"
SELENIUM_BROWSER=firefox pytest tests/selenium
python run_all.py --reports-only        # rebuild PDFs/XLSX from the existing results
python src/securebank_api/app.py        # run the local API on http://127.0.0.1:5005 (try it in Postman)
```

## 5. Expected outcome: some tests are meant to fail

Tests marked with `defect("DEF-xx")` check the **correct** behaviour, so they **fail while the defect exists**. That failure is the evidence for the defect. At the time of writing these fail on the live site:

| Test | Defect |
|---|---|
| PW-14, INT-18 | DEF-01 wrong loan total for error_user |
| SE-14 | DEF-02 interest rate 1000% accepted |
| SE-15 | DEF-03 $0.001 accepted |
| PW-15 | DEF-04 empty first name saved |
| INT-16 | DEF-06 UTC date instead of local date |
| API-33 | DEF-11 missing security headers |

Non-functional checks (axe scans, timings) may pass or fail depending on what they measure on your machine. Either way it is a genuine result: investigate it, and log a defect if it is new. If the live site cannot be reached, live tests are reported as *skipped / not executed*, not as failed.

## 6. Where the evidence goes

| What | Where |
|---|---|
| Per-suite HTML reports (screenshot them for the report/video) | `test-results/<suite>.html` |
| JUnit XML used for the metrics | `test-results/<suite>.xml` |
| Console logs | `test-results/<suite>.log` |
| Coverage report | `test-results/coverage_html/index.html` |
| Metrics summary | `test-results/summary.md`, `test-results/metrics.json` |
| Screenshots of failing browser tests | `evidence/screenshots/<tool>_<test-id>.png` |
| Defect screenshots | `evidence/screenshots/DEF-xx_*.jpg` |
| Non-functional measurements | `non_functional/results/*.json`, `*-axe-report.txt` |

## 7. Step-by-step: completing the assignment

1. **Set up** (section 3). Run `pytest -m "not live" -q`; everything should pass.
2. **Read** `TestPlan.pdf` and `evidence/exploratory/session_2026-11-27.md` so you can explain the plan.
3. **Run** `python run_all.py`. It executes all six suites against the live site and regenerates `FinalReport.pdf`, `TestPlan.pdf`, `defect-register.xlsx` and `test-results/summary.md` with **your real results**.
4. **Review the failures.** Every failure should map to a DEF-xx in section 5. If something else fails (for example a timing on slow Wi-Fi), open `test-results/<suite>.html` and the screenshot in `evidence/screenshots/`, decide whether it is a real defect or an environment issue, and either add it to `tools/defects.py` or note it as a limitation. Re-run `python run_all.py --reports-only`.
5. **Fill in your name** (step 3 of setup) and rebuild the reports.
6. **Record the video** using `docs/Presentation_Script.md` (5–7 minutes).
7. **Zip** the folder as `StudentID_SQA_Project.zip`. You can delete `.venv/` and `__pycache__/` first. Submit it with the video link.

## 8. Credentials and ethics

* Only the public demo accounts published on the login page are used. No real personal data is entered.
* No load, stress or security attacks are run against the public site. Performance checks are single page loads and short repeated sequences (≤ 10).
* Reports never print password values.
