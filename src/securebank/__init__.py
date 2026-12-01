"""securebank - executable specification of the QA Playground SecureBank rules.

The SecureBank demo (https://qaplayground.com/bank) is a closed-source
Next.js front-end; its source code is not published. This package is a
Python *reference model* of the business rules, written from the
application's observable behaviour (validation messages, limits, totals,
filters) recorded during exploratory testing on 2026-11-27.

It serves two purposes in the project:
  1. Unit-test target: each rule is tested in isolation with pytest.
  2. Test oracle: integration/UI tests compare live results against it.

Where the live app behaves differently from a sensible specification the
model follows the *specification*, and the difference is logged as a defect
(see defect-register.xlsx).
"""

__version__ = "1.0.0"
