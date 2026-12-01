# Non-functional test records

Measured values are written by each check to `non_functional/results/<CHECK-ID>.json` (axe-core details go to `*-axe-report.txt`) and summarised in FinalReport.pdf §3.5. **Environment** for all checks: the laptop that runs `python run_all.py` (OS and Python version are recorded in every JSON file), home broadband, Playwright browsers, timezone Asia/Dhaka.

| Check | Attribute | Method | Criterion | Evidence | Limitations |
|---|---|---|---|---|---|
| NF-PERF-01 | Performance | 5 loads of /bank/login; Navigation Timing `domContentLoadedEventEnd` and `loadEventEnd` | median load < 3,000 ms | JSON: min/median/max | Single client and network; CDN cache state varies |
| NF-PERF-02 | Performance | 3 fresh contexts, time from Sign In click to visible net-worth card | median < 3,000 ms | JSON timings | Includes client rendering; not server time |
| NF-PERF-03 | Performance | Sidebar click → page's main component visible, 9 pages | each < 2,000 ms | JSON per page | Client-side navigation only |
| NF-PERF-04 | Performance | slow_user sign-in → dashboard (app simulates a 2.5 s delay) | < 5,000 ms | JSON elapsed | Delay is artificial (by design of the demo) |
| NF-A11Y-01 | Accessibility | axe-core scan of /bank/login | 0 critical/serious | JSON + axe report | Automated tools find only part of the WCAG issues |
| NF-A11Y-02 | Accessibility | axe-core scan of /bank/transfer (logged in) | 0 critical/serious | JSON + axe report | Same |
| NF-A11Y-03 | Accessibility | Keyboard-only login: Tab order, typing, Enter | login completes | JSON tab order | Does not test screen-reader output |
| NF-A11Y-04 | Accessibility | Every visible input on Transfer/Send Money/Profile has a label/aria-label | none missing | JSON list | Programmatic check only |
| NF-A11Y-05 | Accessibility | Icon-only buttons have accessible names; error banner `role=alert` | none unnamed | JSON list | |
| NF-A11Y-06 | Accessibility | First Tab stop is "Skip to content"; `<html lang="en">` | both true | JSON | |
| NF-COMP-01..03 | Compatibility | Login → dashboard → transfer on Chromium, Firefox, WebKit | completes on each | JSON engine + version | Engines, not branded browsers/real devices |
| NF-COMP-04 | Compatibility | 375×812 mobile emulation: hamburger menu, navigation, horizontal overflow | menu works, overflow ≤ 1 px | JSON overflow | Emulation, not a physical phone |
| NF-COMP-05 | Compatibility | 768×1024: 4 forms/tables, horizontal overflow | ≤ 1 px each | JSON per page | |
| NF-REL-01 | Reliability | 10 login/logout cycles, failures counted | 0 failures | JSON failures | Short run (not soak testing) |
| NF-REL-02 | Reliability | 5 × $10 transfers, final balances and row count | exactly 4,300/12,750 and 10 rows | JSON | |
| NF-REL-03 | Reliability | 10 dashboard reloads, distinct states | 1 distinct state | JSON | |
| NF-USA-01 | Usability | Heuristic "help users recover from errors": messages name the field/fix | all specific | JSON messages | Heuristic review by one evaluator |
| NF-USA-02 | Usability | Heuristic "error prevention": review dialog, Cancel has no side effects | summary complete, no change | JSON summary | |

A single page-load measurement is **not** a load test, and a clean axe scan does **not** establish WCAG conformance.
