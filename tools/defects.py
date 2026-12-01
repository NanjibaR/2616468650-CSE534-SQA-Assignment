"""Defect catalogue - single source for defect-register.xlsx and the final report.

All defects were found on 2026-11-27/28 (Asia/Dhaka) during exploratory and
scripted testing of https://qaplayground.com/bank (build served by Next.js via
Cloudflare; no version number is published, so the observation date is used
as the version identifier). Passwords are never written here.
"""

ENVIRONMENT = ("https://qaplayground.com/bank (live build observed 2026-11-27); "
               "Windows/macOS laptop, Chrome 13x / Playwright Chromium; timezone Asia/Dhaka (UTC+6)")

DEFECTS = [
    {
        "id": "DEF-01", "area": "Apply Loan", "severity": "High", "priority": "P1",
        "summary": "Loan history 'Total (Active/Pending)' is wrong for error_user ($24,300 instead of $39,300)",
        "justification": "Severity High: a customer-facing financial total is wrong by $15,000 and misstates debt. "
                         "Priority P1: core figure on a money page; fix before release.",
        "preconditions": "Logged in as error_user (public demo account). Seed data.",
        "steps": "1. Log in as error_user\n2. Open Apply Loan\n3. Read the 'Total (Active/Pending)' row",
        "expected": "15,000 + 9,800 + 2,500 + 12,000 (pending/approved rows) = $39,300.00",
        "actual": "$24,300.00 is shown - the $15,000 pending Home loan is left out of the total",
        "evidence": "evidence/screenshots/DEF-01_error_user_loan_total.jpg",
        "tests": ["PW-14", "INT-18", "UT-59"],
    },
    {
        "id": "DEF-02", "area": "Apply Loan", "severity": "High", "priority": "P2",
        "summary": "Interest rate has no upper limit - a 1000% loan application is accepted",
        "justification": "Severity High: allows absurd/usurious contract terms to be submitted (data integrity, regulatory risk). "
                         "Priority P2: simple bound check, should be fixed in the next sprint.",
        "preconditions": "Logged in as standard_user (or any active user).",
        "steps": "1. Apply Loan > Apply for Loan\n2. Personal, $5,000, 12 months, Interest Rate 1000, Everyday Checking, purpose\n3. Click Review Application",
        "expected": "Validation error, e.g. 'Interest rate cannot exceed 36%' (testable assumption: 36% consumer APR ceiling)",
        "actual": "Confirm dialog shows 'Interest Rate 1000%' and the application can be submitted",
        "evidence": "evidence/screenshots/DEF-02_loan_interest_1000pct_accepted.jpg",
        "tests": ["SE-14", "UT-43", "API-24"],
    },
    {
        "id": "DEF-03", "area": "Send Money", "severity": "Medium", "priority": "P2",
        "summary": "Sub-cent amount $0.001 passes validation and is shown as '$0.00' on the confirm dialog",
        "justification": "Severity Medium: the confirmation misrepresents the amount and sub-cent values corrupt ledgers. "
                         "Priority P2.",
        "preconditions": "Logged in as standard_user.",
        "steps": "1. Send Money\n2. From Everyday Checking, payee Rahul Sharma, Amount 0.001\n3. Click Review & Send",
        "expected": "'Please enter a valid amount.' (minimum $0.01, max 2 decimals)",
        "actual": "Confirm Send Money dialog opens with Amount '$0.00' and a 'Confirm & Send' button",
        "evidence": "evidence/screenshots/DEF-03_send_money_0.001_shown_as_0.00.jpg",
        "tests": ["SE-15", "UT-07", "API-15"],
    },
    {
        "id": "DEF-04", "area": "Profile", "severity": "Medium", "priority": "P2",
        "summary": "Profile can be saved with an empty First Name ('Profile updated successfully.')",
        "justification": "Severity Medium: mandatory customer (KYC) data can be erased; greeting shows 'Welcome back, '. "
                         "Priority P2.",
        "preconditions": "Logged in as any active user.",
        "steps": "1. Profile > Edit\n2. Clear First Name\n3. Click Save",
        "expected": "Validation error 'First name is required.'; profile unchanged",
        "actual": "Success banner 'Profile updated successfully.' and First Name is blank",
        "evidence": "evidence/screenshots/DEF-04_profile_empty_first_name_saved.jpg",
        "tests": ["PW-15", "UT-47"],
    },
    {
        "id": "DEF-05", "area": "Transfer / Send Money / Bill Pay / Loans / Transactions", "severity": "Low", "priority": "P3",
        "summary": "Dropdowns show internal IDs (acc-savings-1, payee-001, 'all') instead of names after selection",
        "justification": "Severity Low: cosmetic/usability - the user cannot confirm which account was chosen. "
                         "Priority P3: affects every money form, cheap to fix.",
        "preconditions": "Logged in as standard_user.",
        "steps": "1. Send Money\n2. Choose From = Everyday Checking, Payee = Rahul Sharma\n3. Look at the closed dropdowns",
        "expected": "'Everyday Checking' and 'Rahul Sharma' are displayed",
        "actual": "'acc-checking-1' and 'payee-001' are displayed (same on Transfer, Bill Pay, Loan dialog; Transactions shows 'all')",
        "evidence": "evidence/screenshots/DEF-05_select_shows_raw_ids.jpg",
        "tests": [],
    },
    {
        "id": "DEF-06", "area": "Dates (Bill Pay, Transfer, references)", "severity": "Medium", "priority": "P2",
        "summary": "App uses the UTC date as 'today': for UTC+6 users between 00:00-06:00 dates are one day behind",
        "justification": "Severity Medium: wrong transaction dates/references and a past date ('yesterday') is offered as the "
                         "payment date for customers east of UTC. Priority P2: affects all Bangladeshi users daily for 6 hours.",
        "preconditions": "Browser timezone Asia/Dhaka, local time between 00:00 and 06:00 (reproduced 28 Nov 2026 00:48).",
        "steps": "1. Log in\n2. Open Bill Pay and read Payment Date (value and min)\n3. Compare with the local date",
        "expected": "Payment Date default/min = 2026-11-28 (customer's local date)",
        "actual": "Payment Date default/min = 2026-11-27; transfer confirm dialog and TXN reference also use 2026-11-27",
        "evidence": "evidence/screenshots/DEF-06_bill_pay_date_uses_utc.jpg",
        "tests": ["INT-16", "UT-74"],
    },
    {
        "id": "DEF-07", "area": "Transfer", "severity": "Low", "priority": "P3",
        "summary": "Insufficient funds is only reported after 'Confirm Transfer', not at 'Review Transfer'",
        "justification": "Severity Low: no money moves, but the review dialog presents an impossible $99,999 transfer for "
                         "confirmation although the available balance is shown under the field. Priority P3.",
        "preconditions": "Logged in as standard_user.",
        "steps": "1. Transfer: From High-Yield Savings, To Everyday Checking, Amount 99999\n2. Review Transfer\n3. Confirm Transfer",
        "expected": "Error at step 2 (before the confirm dialog)",
        "actual": "Confirm dialog shows $99,999.00; error appears only after Confirm",
        "evidence": "evidence/screenshots/DEF-07_insufficient_funds_after_confirm.jpg",
        "tests": [],   # PW-08 documents the current (late) behaviour
    },
    {
        "id": "DEF-08", "area": "Profile - Change Password", "severity": "Low", "priority": "P3",
        "summary": "New password identical to the current password is accepted",
        "justification": "Severity Low: weak password-policy enforcement. Priority P3.",
        "preconditions": "Logged in as standard_user.",
        "steps": "1. Profile > Change Password\n2. Enter the current password in all three fields\n3. Change Password",
        "expected": "'New password must be different from the current password.'",
        "actual": "'Password changed successfully.'",
        "evidence": "evidence/exploratory/session_2026-11-27.md (step P-4)",
        "tests": ["UT-48"],
    },
    {
        "id": "DEF-09", "area": "Profile - Change Password", "severity": "Low", "priority": "P4",
        "summary": "Submitting the change-password form with all fields empty says 'Current password is incorrect.'",
        "justification": "Severity Low: misleading message (nothing was entered). Priority P4: wording fix.",
        "preconditions": "Logged in as any active user.",
        "steps": "1. Profile > Change Password\n2. Leave all fields empty\n3. Click Change Password",
        "expected": "'Please fill in all password fields.' (required-field message)",
        "actual": "'Current password is incorrect.'",
        "evidence": "evidence/screenshots/DEF-09_empty_password_fields_message.jpg",
        "tests": ["UT-48"],
    },
    {
        "id": "DEF-10", "area": "Security - client storage", "severity": "Medium", "priority": "P3",
        "summary": "All demo users' passwords are stored in plain text in browser localStorage ('bank-app-v4')",
        "justification": "Severity Medium for a demo (would be Critical in a real bank: any XSS or shared computer exposes "
                         "every credential). Priority P3 because the app is a training sandbox.",
        "preconditions": "Any browser that has opened /bank/login.",
        "steps": "1. Open /bank/login\n2. DevTools > Application > Local Storage > qaplayground.com\n3. Inspect key 'bank-app-v4' > state.users",
        "expected": "No passwords (or only salted hashes) on the client",
        "actual": "users.<name>.password holds each password in clear text (values not reproduced here)",
        "evidence": "evidence/exploratory/session_2026-11-27.md (step S-1)",
        "tests": [],
    },
    {
        "id": "DEF-11", "area": "Security - HTTP headers", "severity": "Medium", "priority": "P2",
        "summary": "Bank pages are served without X-Frame-Options/CSP frame-ancestors and X-Content-Type-Options",
        "justification": "Severity Medium: pages can be framed (clickjacking) and MIME-sniffed. Priority P2: one-line "
                         "server/CDN configuration change.",
        "preconditions": "None.",
        "steps": "1. GET https://qaplayground.com/bank/login\n2. Inspect response headers",
        "expected": "X-Frame-Options: DENY (or CSP frame-ancestors 'none') and X-Content-Type-Options: nosniff",
        "actual": "Neither header present; 'X-Powered-By: Next.js' is disclosed",
        "evidence": "test-results/api.xml (API-33); evidence/exploratory/session_2026-11-27.md (step H-1)",
        "tests": ["API-33"],
    },
]
