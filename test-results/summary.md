# Test execution summary — generated 05 December 2026, 22:48



## Metrics
| Suite | Test IDs | Planned cases | Executed | Pass | Fail | Blocked | Not executed | Execution rate | Pass rate |
|---|---|---|---|---|---|---|---|---|---|
| Unit tests (pytest) | 76 | 120 | 120 | 120 | 0 | 0 | 0 | 100.0% | 100.0% |
| API tests (requests + pytest) | 34 | 53 | 53 | 52 | 1 | 0 | 0 | 100.0% | 98.1% |
| Integration tests | 18 | 19 | 19 | 17 | 2 | 0 | 0 | 100.0% | 89.5% |
| Functional - Selenium | 15 | 15 | 15 | 13 | 2 | 0 | 0 | 100.0% | 86.7% |
| Functional - Playwright | 15 | 15 | 15 | 13 | 2 | 0 | 0 | 100.0% | 86.7% |
| Non-functional checks | 20 | 20 | 20 | 19 | 1 | 0 | 0 | 100.0% | 95.0% |
| **Total** | 178 | 242 | 242 | 234 | 8 | 0 | 0 | **100.0%** | **96.7%** |

Execution rate = executed / planned = 242 / 242 = **100.0%**
Pass rate = passed / executed = 234 / 242 = **96.7%**
Blocked: 0 · Not executed: 0
Unit-test coverage of `src/securebank`: line 95.8%, branch 89.5%

## API results by group
| Group | Cases | Pass | Fail | Blocked | Not executed |
|---|---|---|---|---|---|
| Auth & accounts (local API) | 11 | 11 | 0 | 0 | 0 |
| Transfers, transactions, payees, bills, loans (local API) | 27 | 27 | 0 | 0 | 0 |
| Live site HTTP interface | 15 | 14 | 1 | 0 | 0 |

## Defects
| Severity | Count |  | Priority | Count |
|---|---|---|---|---|
| High | 2 |  | P1 | 1 |
| Medium | 5 |  | P2 | 5 |
| Low | 4 |  | P3 | 4 |
| **Total** | 11 |  | P4 | 1 |

| ID | Summary | Severity | Priority | Status | Linked tests |
|---|---|---|---|---|---|
| DEF-01 | Loan history 'Total (Active/Pending)' is wrong for error_user ($24,300 instead of $39,300) | High | P1 | Open | PW-14, INT-18, UT-59 |
| DEF-02 | Interest rate has no upper limit - a 1000% loan application is accepted | High | P2 | Open | SE-14, UT-43, API-24 |
| DEF-03 | Sub-cent amount $0.001 passes validation and is shown as '$0.00' on the confirm dialog | Medium | P2 | Open | SE-15, UT-07, API-15 |
| DEF-04 | Profile can be saved with an empty First Name ('Profile updated successfully.') | Medium | P2 | Open | PW-15, UT-47 |
| DEF-05 | Dropdowns show internal IDs (acc-savings-1, payee-001, 'all') instead of names after selection | Low | P3 | Open | exploratory |
| DEF-06 | App uses the UTC date as 'today': for UTC+6 users between 00:00-06:00 dates are one day behind | Medium | P2 | Open | INT-16, UT-74 |
| DEF-07 | Insufficient funds is only reported after 'Confirm Transfer', not at 'Review Transfer' | Low | P3 | Open | exploratory |
| DEF-08 | New password identical to the current password is accepted | Low | P3 | Open | UT-48 |
| DEF-09 | Submitting the change-password form with all fields empty says 'Current password is incorrect.' | Low | P4 | Open | UT-48 |
| DEF-10 | All demo users' passwords are stored in plain text in browser localStorage ('bank-app-v4') | Medium | P3 | Open | exploratory |
| DEF-11 | Bank pages are served without X-Frame-Options/CSP frame-ancestors and X-Content-Type-Options | Medium | P2 | Open | API-33 |

## Non-functional
| Check | Attribute | Method / criterion | Result | Measured evidence |
|---|---|---|---|---|
| NF-A11Y-01 | accessibility | axe-core scan of /bank/login: no critical or serious violations. | Pass | {"tool": "axe-core", "url": "https://qaplayground.com/bank/login", "violations": []} |
| NF-A11Y-02 | accessibility | axe-core scan of the authenticated Transfer page: no critical or serious violations. | Pass | {"tool": "axe-core", "url": "https://qaplayground.com/bank/transfer", "violations": [{"id": "aria-allowed-role", "impact": "minor", "nodes": 1, "help": "ARIA role should be appropriate for the element"}, {"id": "landmark |
| NF-A11Y-03 | accessibility | WCAG 2.1.1 Keyboard: reach username, password and Sign In with Tab and submit with Enter. | Pass | {"tab_order_until_username": ["skip-to-content", "login-username"], "result": "login completed with keyboard only"} |
| NF-A11Y-04 | accessibility | WCAG 1.3.1 / 4.1.2: every visible input on Transfer, Send Money and Profile has a label or aria-label. | Fail | {"unlabeled_inputs": {"transfer": ["base-ui-_r_d_"]}} |
| NF-A11Y-05 | accessibility | WCAG 4.1.2/4.1.3: icon-only buttons have names; the login error banner uses role='alert'. | Pass | {"unnamed_icon_buttons": []} |
| NF-A11Y-06 | accessibility | WCAG 2.4.1 / 3.1.1: first Tab stop is 'Skip to content'; <html lang='en'>. | Pass | {"first_tab_stop": "Skip to content", "html_lang": "en"} |
| NF-COMP-04 | compatibility | 375x812 (iPhone-size): hamburger menu is shown, opens navigation, Transfer page is reachable. | Pass | {"viewport": "375x812", "horizontal_overflow_px": 0} |
| NF-COMP-05 | compatibility | 768x1024 (tablet): every money-movement form fits the width (no horizontal scrolling). | Pass | {"viewport": "768x1024", "horizontal_overflow_px": {"transfer": 0, "send-money": 0, "bill-pay": 0, "transactions": 0}} |
| NF-PERF-01 | performance | Login page DOMContentLoaded and load event, median of 5 cold loads < 3,000 ms. | Pass | {"metric": "login page timings (ms)", "domContentLoaded": {"runs": 5, "min": 161, "median": 1083, "max": 2639}, "load": {"runs": 5, "min": 163, "median": 1084, "max": 2640}, "threshold_ms": 3000} |
| NF-PERF-02 | performance | Time from clicking Sign In until the net-worth card is visible, median of 3 runs < 3,000 ms. | Pass | {"metric": "sign-in to dashboard ready (ms)", "timings": {"runs": 3, "min": 1242, "median": 1248, "max": 1787}, "threshold_ms": 3000} |
| NF-PERF-03 | performance | Sidebar navigation to each of 9 pages until its main component is visible: every page < 2,000 ms. | Pass | {"metric": "client-side navigation (ms)", "per_page": {"accounts": 309, "transfer": 534, "send-money": 547, "bill-pay": 363, "transactions": 336, "apply-loan": 300, "notifications": 319, "profile": 298, "dashboard": 328} |
| NF-PERF-04 | performance | slow_user (simulated 2.5 s backend delay): dashboard must still be usable within 5,000 ms. | Pass | {"metric": "slow_user sign-in to dashboard (ms)", "elapsed_ms": 3716, "configured_delay_ms": 2500, "threshold_ms": 5000} |
| NF-REL-01 | reliability | 10 consecutive login/logout cycles: 0 failures allowed. | Pass | {"cycles": 10, "failures": 0, "details": []} |
| NF-REL-02 | reliability | 5 x $10 savings->checking: balances end exactly at 4,300 / 12,750 with 10 new rows (no drift/duplicates). | Pass | {"transfers": 5, "final_balances": {"acc-checking-1": 4300, "acc-savings-1": 12750}, "new_rows": 10} |
| NF-REL-03 | reliability | 10 reloads of the dashboard: same net worth and same 5 recent rows every time. | Pass | {"reloads": 10, "distinct_states": 1} |
| NF-USA-01 | usability | Heuristic 'help users recover from errors': each validation message names the field to fix. | Pass | {"messages": {"transfer-empty": "Please select a From account.", "payee-routing": "Routing number must be exactly 9 digits.", "bill-empty": "Please select an account."}} |
| NF-USA-02 | usability | Heuristic 'error prevention': review dialog lists From/To/Amount; Cancel keeps data and moves no money. | Pass | {"review_summary": "From \| High-Yield Savings \| To \| Everyday Checking \| Amount \| $75.00 \| Date \| 2026-12-05"} |
| NF-COMP-01 | compatibility | Login + dashboard + transfer workflow completes on Chromium, Firefox and WebKit (Safari engine). | Pass | {"engine": "chromium", "version": "159.0.8154.6", "result": "workflow completed"} |
| NF-COMP-02 | compatibility | Login + dashboard + transfer workflow completes on Chromium, Firefox and WebKit (Safari engine). | Pass | {"engine": "firefox", "version": "159.0", "result": "workflow completed"} |
| NF-COMP-03 | compatibility | Login + dashboard + transfer workflow completes on Chromium, Firefox and WebKit (Safari engine). | Pass | {"engine": "webkit", "version": "27.2", "result": "workflow completed"} |
