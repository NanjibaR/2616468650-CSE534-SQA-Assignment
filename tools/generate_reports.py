"""Build FinalReport.pdf, TestPlan.pdf, defect-register.xlsx and
test-results/summary.md from the JUnit XML results.

Metrics follow the assignment definitions:
    Execution rate = executed / planned * 100      (executed = Pass + Fail)
    Pass rate      = passed  / executed * 100
    Blocked (errors in setup) and Not executed (skipped) are reported separately.
Every pytest case counts (a parametrised test contributes one case per data set);
the number of distinct test-case IDs is reported next to it.
"""
from __future__ import annotations

import base64
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter, OrderedDict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

from config import settings  # noqa: E402
from defects import DEFECTS, ENVIRONMENT  # noqa: E402

RESULTS = ROOT / "test-results"
DOCS = ROOT / "docs"
NF_RESULTS = ROOT / "non_functional" / "results"

SUITES = OrderedDict([
    ("unit", ("Unit tests (pytest)", "tests/unit")),
    ("api", ("API tests (requests + pytest)", "tests/api")),
    ("integration", ("Integration tests", "tests/integration")),
    ("selenium", ("Functional - Selenium", "tests/selenium")),
    ("playwright", ("Functional - Playwright", "tests/playwright")),
    ("non_functional", ("Non-functional checks", "non_functional")),
])


# ----------------------------------------------------------------------------- parsing
def collected_count(path: str) -> int:
    out = subprocess.run([sys.executable, "-m", "pytest", path, "--collect-only", "-q"], cwd=ROOT,
                         capture_output=True, text=True).stdout
    m = re.search(r"(\d+) tests? collected", out)
    return int(m.group(1)) if m else 0


def parse_suite(key: str) -> dict:
    title, path = SUITES[key]
    xml = RESULTS / f"{key}.xml"
    cases = []
    run_at = None
    if xml.exists():
        root = ET.parse(xml).getroot()
        suite = root if root.tag == "testsuite" else root.find("testsuite")
        run_at = suite.get("timestamp") if suite is not None else None
        for tc in root.iter("testcase"):
            props = {p.get("name"): p.get("value") for p in tc.iter("property")}
            if tc.find("failure") is not None:
                outcome, node = "Fail", tc.find("failure")
            elif tc.find("error") is not None:
                outcome, node = "Blocked", tc.find("error")
            elif tc.find("skipped") is not None:
                outcome, node = "Not executed", tc.find("skipped")
            else:
                outcome, node = "Pass", None
            msg = (node.get("message") or "") if node is not None else ""
            cases.append({"name": tc.get("name"), "classname": tc.get("classname"), "time": float(tc.get("time", 0)),
                          "outcome": outcome, "message": msg.strip().splitlines()[0][:160] if msg.strip() else "",
                          "tc": props.get("tc", ""), "defect": props.get("defect", ""), "title": props.get("title", ""),
                          "nfr": props.get("nfr", ""), "live": props.get("live") == "1"})
    planned = len(cases) if cases else collected_count(path)
    c = Counter(x["outcome"] for x in cases)
    executed = c["Pass"] + c["Fail"]
    return {"key": key, "title": title, "path": path, "cases": cases, "planned": planned,
            "passed": c["Pass"], "failed": c["Fail"], "blocked": c["Blocked"],
            "not_executed": c["Not executed"] + (planned - len(cases)), "executed": executed,
            "ids": len({x["tc"] for x in cases if x["tc"]}), "run_at": run_at,
            "exec_rate": 100 * executed / planned if planned else 0.0,
            "pass_rate": 100 * c["Pass"] / executed if executed else None}


def coverage() -> dict | None:
    xml = RESULTS / "coverage.xml"
    if not xml.exists():
        return None
    root = ET.parse(xml).getroot()
    files = []
    for cls in root.iter("class"):
        files.append((cls.get("filename"), float(cls.get("line-rate", 0)) * 100))
    return {"line": float(root.get("line-rate", 0)) * 100, "branch": float(root.get("branch-rate", 0)) * 100,
            "files": files}


# ----------------------------------------------------------------------------- tables
def pct(v):
    return "n/a" if v is None else f"{v:.1f}%"


def md_table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(x).replace("|", "\\|").replace("\n", "<br>") for x in r) + " |")
    return "\n".join(out)


def metrics_table(suites):
    rows, tot = [], Counter()
    for s in suites:
        rows.append([s["title"], s["ids"] or "-", s["planned"], s["executed"], s["passed"], s["failed"], s["blocked"],
                     s["not_executed"], pct(s["exec_rate"]), pct(s["pass_rate"])])
        for k in ("planned", "executed", "passed", "failed", "blocked", "not_executed", "ids"):
            tot[k] += s[k]
    ex = 100 * tot["executed"] / tot["planned"] if tot["planned"] else 0
    pr = 100 * tot["passed"] / tot["executed"] if tot["executed"] else None
    rows.append(["**Total**", tot["ids"], tot["planned"], tot["executed"], tot["passed"], tot["failed"],
                 tot["blocked"], tot["not_executed"], f"**{ex:.1f}%**", f"**{pct(pr)}**"])
    headers = ["Suite", "Test IDs", "Planned cases", "Executed", "Pass", "Fail", "Blocked", "Not executed",
               "Execution rate", "Pass rate"]
    return md_table(headers, rows), tot, ex, pr


def grouped_results(suite):
    """One row per test-case ID (parametrised cases aggregated)."""
    groups = OrderedDict()
    for c in suite["cases"]:
        key = c["tc"] or c["name"]
        g = groups.setdefault(key, {"title": c["title"], "defect": c["defect"], "outcomes": Counter(), "msg": ""})
        g["outcomes"][c["outcome"]] += 1
        if c["outcome"] in ("Fail", "Blocked") and not g["msg"]:
            g["msg"] = c["message"]
        if c["outcome"] == "Not executed" and not g["msg"]:
            g["msg"] = c["message"]
    rows = []
    for key, g in groups.items():
        o = g["outcomes"]
        status = "Fail" if o["Fail"] else "Blocked" if o["Blocked"] else "Not executed" if o["Not executed"] and not o["Pass"] else "Pass"
        n = sum(o.values())
        rows.append([key, g["title"], f"{status}" + (f" ({o['Pass']}/{n})" if n > 1 else ""),
                     g["defect"] or "", g["msg"][:110]])
    return rows


def api_by_endpoint(suite):
    cats = OrderedDict([("Auth & accounts (local API)", "test_auth_accounts_api"),
                        ("Transfers, transactions, payees, bills, loans (local API)", "test_money_movement_api"),
                        ("Live site HTTP interface", "test_live_site_http")])
    rows = []
    for label, mod in cats.items():
        cs = [c for c in suite["cases"] if mod in c["classname"]]
        cnt = Counter(c["outcome"] for c in cs)
        rows.append([label, len(cs), cnt["Pass"], cnt["Fail"], cnt["Blocked"], cnt["Not executed"]])
    return md_table(["Group", "Cases", "Pass", "Fail", "Blocked", "Not executed"], rows)


def nfr_table(suite):
    rows = []
    for c in suite["cases"]:
        check = c["tc"] or c["name"]
        data_file = NF_RESULTS / f"{check}.json"
        measured = ""
        if data_file.exists():
            d = json.loads(data_file.read_text(encoding="utf-8"))
            d = {k: v for k, v in d.items() if k not in ("check", "recorded_at", "os", "python")}
            measured = json.dumps(d, ensure_ascii=False)[:220]
        if c["outcome"] == "Not executed":
            measured = "-"
        rows.append([check, c["nfr"], c["title"], c["outcome"], measured or c["message"][:120]])
    return md_table(["Check", "Attribute", "Method / criterion", "Result", "Measured evidence"], rows) if rows else \
        "_Non-functional suite not executed yet - run `python run_all.py non_functional`._"


def defect_status(defect, all_cases):
    linked = [c for c in all_cases if c["tc"] in defect["tests"] and c["live"]]
    failed = sorted({c["tc"] for c in linked if c["outcome"] == "Fail"})
    passed = sorted({c["tc"] for c in linked if c["outcome"] == "Pass"})
    if failed:
        return "Open", f"Reproduced by automated test(s) {', '.join(failed)} in the latest run."
    if passed and not failed:
        return "Retest", f"Linked test(s) {', '.join(passed)} passed in the latest run - verify whether fixed."
    return "Open", "Confirmed manually in the exploratory session 2026-11-27/28 (see evidence)."


# ----------------------------------------------------------------------------- outputs
def write_xlsx(rows, path):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Defect Register"
    headers = ["Defect ID", "Summary", "Functional area", "Severity", "Priority", "Severity/priority justification",
               "Environment / version", "Preconditions & test data", "Steps to reproduce", "Expected result",
               "Actual result", "Evidence", "Linked tests", "Status", "Retest notes", "Found on"]
    ws.append(headers)
    sev_fill = {"High": "F8CBAD", "Medium": "FFE699", "Low": "C6E0B4"}
    for d, (status, note) in rows:
        ws.append([d["id"], d["summary"], d["area"], d["severity"], d["priority"], d["justification"], ENVIRONMENT,
                   d["preconditions"], d["steps"], d["expected"], d["actual"], d["evidence"],
                   ", ".join(d["tests"]) or "exploratory", status, note, "2026-11-27/28"])
        ws.cell(ws.max_row, 4).fill = PatternFill("solid", fgColor=sev_fill[d["severity"]])
    widths = [10, 45, 18, 10, 9, 45, 35, 30, 40, 35, 40, 38, 18, 10, 40, 12]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="4B2E83")
    for row in ws.iter_rows(min_row=1):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "C2"
    ws.auto_filter.ref = ws.dimensions

    s = wb.create_sheet("Summary")
    s.append(["Count by severity", "", "", "Count by priority", ""])
    sev = Counter(d["severity"] for d, _ in rows)
    pri = Counter(d["priority"] for d, _ in rows)
    for i, (k, p) in enumerate(zip(["High", "Medium", "Low", "Total"], ["P1", "P2", "P3", "P4"])):
        s.append([k, sev[k] if k != "Total" else sum(sev.values()), "", p, pri[p]])
    s.append(["", "", "", "Total", sum(pri.values())])
    s.append([])
    s.append(["Severity = impact on the user/business; Priority = urgency of the fix (P1 highest)."])
    for cell in s[1]:
        cell.font = Font(bold=True)
    s.column_dimensions["A"].width = 20
    s.column_dimensions["D"].width = 20
    wb.save(path)


CSS = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
body { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10.5pt; line-height: 1.45; color: #1f1f2e; }
h1 { color: #4b2e83; font-size: 22pt; margin: 0 0 4px; }
h2 { color: #4b2e83; border-bottom: 2px solid #e4dcf5; padding-bottom: 3px; margin-top: 20px; font-size: 14pt; }
h3 { color: #333; font-size: 11.5pt; margin-top: 14px; }
table { border-collapse: collapse; width: 100%; margin: 8px 0 12px; font-size: 8.6pt; page-break-inside: auto; }
th { background: #4b2e83; color: #fff; text-align: left; padding: 4px 5px; }
td { border-bottom: 1px solid #ddd; padding: 3px 5px; vertical-align: top; }
td:first-child { white-space: nowrap; }
hr { border: 0; border-top: 3px solid #4b2e83; margin: 6px 0 14px; }
tr:nth-child(even) td { background: #faf8fe; }
code { background: #f2f0f7; padding: 1px 4px; border-radius: 3px; font-size: 9pt; }
pre { background: #f2f0f7; padding: 8px; border-radius: 4px; font-size: 8.5pt; white-space: pre-wrap; }
blockquote { border-left: 4px solid #c9b8ec; margin: 8px 0; padding: 4px 10px; color: #444; background: #fbfaff; }
.cover { border-bottom: 3px solid #4b2e83; margin-bottom: 14px; padding-bottom: 8px; }
.pagebreak { page-break-before: always; }
img { max-width: 100%; border: 1px solid #ccc; margin: 4px 0 10px; }
"""


def md_to_pdf(markdown_text: str, out_pdf: Path, title: str):
    import markdown
    body = markdown.markdown(markdown_text, extensions=["tables", "fenced_code", "sane_lists"])
    html = f"<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>{title}</title><style>{CSS}</style></head><body>{body}</body></html>"
    (RESULTS / (out_pdf.stem + ".html")).write_text(html, encoding="utf-8")
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception:
            browser = p.chromium.launch(channel="chrome")
        page = browser.new_page()
        page.set_content(html, wait_until="load")
        page.pdf(path=str(out_pdf), format="A4", print_background=True, display_header_footer=True,
                 header_template="<span></span>",
                 footer_template=f"<div style='font-size:7pt;width:100%;text-align:center;color:#888'>{title} - "
                                 f"page <span class='pageNumber'></span> of <span class='totalPages'></span></div>",
                 margin={"top": "16mm", "bottom": "16mm", "left": "14mm", "right": "14mm"})
        browser.close()


def fill(template: str, values: dict) -> str:
    for k, v in values.items():
        template = template.replace("{{" + k + "}}", str(v))
    return template


def evidence_gallery():
    parts = []
    for d in DEFECTS:
        img = ROOT / d["evidence"].split(" ")[0]
        if img.suffix.lower() in (".jpg", ".png") and img.exists():
            b64 = base64.b64encode(img.read_bytes()).decode()
            mime = "jpeg" if img.suffix.lower() == ".jpg" else "png"
            parts.append(f"**{d['id']} - {d['summary']}**\n\n<img src='data:image/{mime};base64,{b64}' style='max-width:80%'>\n")
    return "\n".join(parts)


def main():
    RESULTS.mkdir(exist_ok=True)
    suites = [parse_suite(k) for k in SUITES]
    by_key = {s["key"]: s for s in suites}
    table, tot, exec_rate, pass_rate = metrics_table(suites)
    all_cases = [c for s in suites for c in s["cases"]]
    cov = coverage()
    defect_rows = [(d, defect_status(d, all_cases)) for d in DEFECTS]
    sev = Counter(d["severity"] for d in DEFECTS)
    pri = Counter(d["priority"] for d in DEFECTS)
    executed_live = any(c["live"] and c["outcome"] in ("Pass", "Fail") for c in all_cases)

    def results_block(key):
        s = by_key[key]
        if not s["cases"]:
            return f"_Not executed yet - run `python run_all.py {key}`._"
        return md_table(["ID", "Test case", "Result", "Defect", "Failure / skip reason"], grouped_results(s))

    values = {
        "STUDENT_NAME": settings.STUDENT_NAME, "STUDENT_ID": settings.STUDENT_ID, "COURSE": settings.COURSE,
        "GENERATED": datetime.now().strftime("%d %B %Y, %H:%M"),
        "METRICS_TABLE": table,
        "TOTAL_PLANNED": tot["planned"], "TOTAL_EXECUTED": tot["executed"], "TOTAL_PASSED": tot["passed"],
        "TOTAL_FAILED": tot["failed"], "TOTAL_BLOCKED": tot["blocked"], "TOTAL_NOT_EXECUTED": tot["not_executed"],
        "EXEC_RATE": f"{exec_rate:.1f}%", "PASS_RATE": pct(pass_rate),
        "COVERAGE_LINE": f"{cov['line']:.1f}%" if cov else "n/a", "COVERAGE_BRANCH": f"{cov['branch']:.1f}%" if cov else "n/a",
        "COVERAGE_TABLE": md_table(["Module", "Line coverage"], [(f, f"{r:.0f}%") for f, r in cov["files"]]) if cov else "_not measured_",
        "API_TABLE": api_by_endpoint(by_key["api"]) if by_key["api"]["cases"] else "_API suite not executed yet._",
        "NFR_TABLE": nfr_table(by_key["non_functional"]),
        "DEFECT_TABLE": md_table(["ID", "Summary", "Severity", "Priority", "Status", "Linked tests"],
                                 [(d["id"], d["summary"], d["severity"], d["priority"], st, ", ".join(d["tests"]) or "exploratory")
                                  for d, (st, _) in defect_rows]),
        "DEFECT_COUNTS": md_table(["Severity", "Count", "", "Priority", "Count"],
                                  [("High", sev["High"], "", "P1", pri["P1"]), ("Medium", sev["Medium"], "", "P2", pri["P2"]),
                                   ("Low", sev["Low"], "", "P3", pri["P3"]), ("**Total**", len(DEFECTS), "", "P4", pri["P4"])]),
        "UNIT_RESULTS": results_block("unit"), "API_RESULTS": results_block("api"),
        "INT_RESULTS": results_block("integration"), "SEL_RESULTS": results_block("selenium"),
        "PW_RESULTS": results_block("playwright"), "NF_RESULTS": results_block("non_functional"),
        "SEL_SUMMARY": f"{by_key['selenium']['passed']} passed / {by_key['selenium']['failed']} failed / {by_key['selenium']['not_executed']} not executed",
        "PW_SUMMARY": f"{by_key['playwright']['passed']} passed / {by_key['playwright']['failed']} failed / {by_key['playwright']['not_executed']} not executed",
        "EXECUTION_NOTE": "" if executed_live else
            "> **Note:** the live-site suites (Selenium, Playwright, integration UI, live HTTP, non-functional) have not "
            "been executed on this machine yet, so they appear as *Not executed*. Run `python run_all.py` on a machine "
            "with internet access to execute them; this report is regenerated automatically with the real results.",
        "EVIDENCE_GALLERY": evidence_gallery(),
    }

    (RESULTS / "metrics.json").write_text(json.dumps({
        "generated": values["GENERATED"], "suites": [{k: v for k, v in s.items() if k != "cases"} for s in suites],
        "totals": dict(tot), "execution_rate": exec_rate, "pass_rate": pass_rate, "coverage": cov,
        "defects": {"by_severity": sev, "by_priority": pri}}, indent=2, default=str), encoding="utf-8")

    summary = fill((DOCS / "summary_template.md").read_text(encoding="utf-8"), values)
    (RESULTS / "summary.md").write_text(summary, encoding="utf-8")
    write_xlsx(defect_rows, ROOT / "defect-register.xlsx")
    md_to_pdf(fill((DOCS / "FinalReport.md").read_text(encoding="utf-8"), values), ROOT / "FinalReport.pdf",
              "SecureBank QA Final Report")
    md_to_pdf(fill((DOCS / "TestPlan.md").read_text(encoding="utf-8"), values), ROOT / "TestPlan.pdf",
              "SecureBank Test Plan")
    print(f"Planned {tot['planned']} | executed {tot['executed']} | pass {tot['passed']} | fail {tot['failed']} | "
          f"not executed {tot['not_executed']} | execution rate {exec_rate:.1f}% | pass rate {pct(pass_rate)}")
    print("Wrote FinalReport.pdf, TestPlan.pdf, defect-register.xlsx, test-results/summary.md, test-results/metrics.json")


if __name__ == "__main__":
    main()
