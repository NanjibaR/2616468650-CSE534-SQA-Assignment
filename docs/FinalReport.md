# Final QA Report: SecureBank (QA Playground Bank Demo)

**Comprehensive Software Testing and Quality Evaluation**

**Course:** {{COURSE}} · **Student:** {{STUDENT_NAME}} ({{STUDENT_ID}}) · **Report generated from test results on:** {{GENERATED}}

---

{{EXECUTION_NOTE}}

## 1. Executive summary

SecureBank is QA Playground's practice online-banking application (https://qaplayground.com/bank). I tested it at six levels: unit, API, integration, Selenium functional, Playwright functional and non-functional. Across all suites **{{TOTAL_PLANNED}} test cases** were planned. **{{TOTAL_EXECUTED}}** were executed (**execution rate {{EXEC_RATE}}**), and **{{TOTAL_PASSED}}** of them passed (**pass rate {{PASS_RATE}}**). Testing found **11 distinct defects**: 2 High, 5 Medium and 4 Low severity. The most important are:

* a wrong loan total for `error_user` ($24,300 instead of $39,300),
* no upper limit on loan interest (1000% is accepted),
* sub-cent payment amounts that the confirmation shows as $0.00,
* a profile that can be saved with an empty first name,
* use of the UTC date instead of the customer's local date, which is wrong for Bangladeshi users for six hours every day.

The core flows (login, transfers, payments, filters and session handling) behaved correctly and consistently.

## 2. Application and approach

| Item | Detail |
|---|---|
| Application | SecureBank, a Next.js single-page app; all data lives in browser `localStorage["bank-app-v4"]` |
| Version | Live build observed 2026-11-27 (no published version number) |
| Repository | Front-end source not published. Business rules were re-implemented as an executable specification (`src/securebank`) and a local REST service (`src/securebank_api`). The project repository holds all test code. |
| Test accounts | Seven public demo roles (standard, locked, frozen, overdraft, slow, error, admin) |
| Environment | Python 3.10+, pytest 8, Selenium 4 (Chrome), Playwright (Chromium/Firefox/WebKit), Flask 3, axe-core; timezone Asia/Dhaka |

**Method.** I started with an exploratory session of about 2 hours (log in `evidence/exploratory/`). It mapped every page, the `data-testid` hooks, every validation message and the data model. From that I wrote an executable specification of the rules. I unit-tested it, exposed it through an HTTP API for API testing, and used it as the **test oracle** that the live UI is compared with in integration tests. Browser tests use the Page Object Model and the app's stable `data-testid` hooks. Each test runs in a fresh browser profile, so every test starts from seed data and no test depends on another.

## 3. Results by test level

{{METRICS_TABLE}}

*Execution rate = executed ÷ planned; pass rate = passed ÷ executed (Pass/Fail only). Blocked (setup errors) and Not executed (skipped) are listed separately. Parameterised tests count once per data set; the "Test IDs" column gives the number of distinct test cases.*

### 3.1 Unit testing

The unit suite covers money parsing and formatting, authentication, all form validators, the ledger commands (transfer, send money, bill pay, loans), the read queries (filter, sort, pagination, running balance) and the date and reference rules. It uses equivalence classes and boundary values: 0.01 / 0 / −0.01, balance ±0.01, routing 8/9/10 digits, account 7/8/17/18 digits, loan 250,000 / 250,000.01, and yesterday / today. The clock and random-number dependencies are **mocked** (`unittest.mock`), so reference numbers and dates are deterministic. **Code coverage of `src/securebank`: {{COVERAGE_LINE}} lines, {{COVERAGE_BRANCH}} branches.**

{{COVERAGE_TABLE}}

### 3.2 API testing

The application has no JSON API of its own. API testing therefore has two parts: (a) **26 endpoint tests** against the local SecureBank Service API (status codes 200/201/204/400/401/403/404/405/422, JSON schema, headers, CRUD, state changes, malformed JSON, boundaries); (b) **8 tests of the live site's HTTP interface** (route status codes, 404 handling, HEAD, 405 for POST, content types, caching and security headers, response time).

{{API_TABLE}}

### 3.3 Integration testing

Two groups of integration tests check hand-overs between components. **Service layer:** API → ledger → query layer → per-user isolation (INT-01…04). **Live application:** UI form → client data store → other pages, compared with the oracle (INT-05…18). The tests show that a transfer made in the UI is written to the store with the same reference number as the UI shows. It then appears on the Accounts, Transactions and Dashboard pages. Rejected operations leave the store unchanged, scheduled bills are not debited, and logout clears the session. INT-16 freezes the browser clock at 02:00 Dhaka time to reproduce the date defect deterministically.

### 3.4 Functional browser automation: Selenium and Playwright

* **Selenium:** {{SEL_SUMMARY}}
* **Playwright:** {{PW_SUMMARY}}

Both suites contain positive and negative scenarios and several multi-step workflows. Examples are SE-06 transfer end-to-end, PW-07 transfer → confirmation → Accounts, and PW-09 add payee → send money. **Comparison:**

* Playwright's auto-waiting `expect` assertions and `get_by_test_id` locators made the tests shorter and more stable.
* Selenium needed explicit `WebDriverWait` conditions, and a JavaScript value setter for date/number inputs because typed dates depend on the OS locale.
* Playwright offered extra capabilities that Selenium lacks out of the box: clock and timezone emulation, multiple browser engines and isolated contexts.
* Selenium has the broader ecosystem and drives the user's real Chrome through Selenium Manager.
* Both tools located the custom Base-UI dropdowns reliably once options were scoped to their own `data-testid`.

### 3.5 Non-functional testing

{{NFR_TABLE}}

*Limitations:* timings come from a single laptop on a home connection and depend on network conditions. They are page-load measurements, **not a load test**. axe-core finds only part of the WCAG issues, so a clean scan does not prove conformance. Compatibility was checked with Playwright's browser engines, not with branded browsers on real devices.

## 4. Defect analysis

{{DEFECT_COUNTS}}

{{DEFECT_TABLE}}

The full reproducible descriptions are in `defect-register.xlsx`: environment, preconditions, steps, expected and actual results, severity and priority with justification, evidence and retest notes. *Severity* rates the impact on the customer or bank; *priority* rates how urgently the fix is needed. DEF-01 is P1 because a wrong financial total is shown to customers. DEF-05 is only Low severity (cosmetic) but still P3 because it affects every money form and is cheap to fix.

**Patterns.** Most defects are **missing or incomplete validation**: DEF-02, 03, 04, 07, 08 and 09. Two concern **data correctness**: DEF-01 and DEF-06. Two concern **security hygiene**: DEF-10 and DEF-11.

## 5. Why a high pass rate does not prove the application is defect-free

* A pass rate measures only the checks that were written. Several defects (DEF-05, DEF-10) were found by exploration, not by any scripted assertion.
* Unit-test coverage here measures the *reference model*, not the production JavaScript. Even 100% line coverage would not show that every *input combination* or *requirement* was tested.
* API success rates show that endpoints honour their contract, not that the UI uses them correctly.
* Browser tests confirm the paths they script on one machine, one network and one data set at one time of day. DEF-06 only appears between 00:00 and 06:00 in UTC+6, and DEF-01 only for one user role.
* Passing tests can hide weak oracles. For example, a test that only checks "a confirmation page appeared" would have passed with DEF-03's $0.00 amount.

## 6. Limitations and untested areas

* No access to the real source code. Unit tests verify a faithful model, and differences between model and app are reported as defects.
* No load, stress or security penetration testing, because the site is a public deployment.
* Not covered: admin-specific features beyond login, the "Edit" actions on accounts and loans, the CSV/statement download contents, the 2FA toggle (documented as UI-only), and the dark-mode visual design.
* Results reflect the build observed on 2026-11-27. The public site may change without notice.

## 7. Recommendations

1. **Fix the loan total aggregation (DEF-01)** and add a unit test that recalculates totals from the rows.
2. **Centralise amount validation (DEF-03, DEF-07):** minimum $0.01, at most 2 decimals, and the balance check at *review* time. Apply it to every money form.
3. **Add business limits (DEF-02):** an interest-rate range set per loan type.
4. **Make required profile fields mandatory (DEF-04)** and give a specific message when the password fields are empty (DEF-09). Reject reusing the current password (DEF-08).
5. **Use the customer's local date (DEF-06):** build dates from local date parts instead of `toISOString()`, and add timezone-pinned tests to CI.
6. **Show names, not IDs, in dropdowns (DEF-05)** by mapping the select value to its label.
7. **Security hygiene:** never store passwords on the client (DEF-10). Add `X-Frame-Options`/CSP `frame-ancestors`, `X-Content-Type-Options: nosniff`, and remove `X-Powered-By` (DEF-11).
8. **Process:** run this suite in CI on every deploy, including timezone variants, with axe scans and the performance budgets as quality gates.

## 8. Conclusion

SecureBank's main workflows are functionally sound and consistent across pages, browsers and repeated runs. Its quality risks lie in input validation, aggregate calculations, date handling and security configuration. The 11 logged defects are reproducible and backed by screenshots and automated tests. Fixing the five P1/P2 functional defects would remove every customer-visible financial inaccuracy found in this evaluation.

<div class="pagebreak"></div>

## Appendix A: Test case results

### A.1 Unit
{{UNIT_RESULTS}}

### A.2 API
{{API_RESULTS}}

### A.3 Integration
{{INT_RESULTS}}

### A.4 Selenium
{{SEL_RESULTS}}

### A.5 Playwright
{{PW_RESULTS}}

### A.6 Non-functional
{{NF_RESULTS}}

<div class="pagebreak"></div>

## Appendix B: Defect evidence (screenshots captured 2026-11-27/28)

{{EVIDENCE_GALLERY}}

## Appendix C: Reproducing the results

```
python -m venv .venv && .venv\Scripts\activate        (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python -m playwright install
python run_all.py            # runs all suites and regenerates this report
```
