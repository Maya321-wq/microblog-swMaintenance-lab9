# Stage 3 Security Remediation and Maintainability Refactoring

## Objective

This stage implemented the safe CSRF correction identified during the
investigation, extracted meaningful repeated endpoint strings, preserved the
Gravatar MD5 implementation, and added regression tests. Previous-stage
reports and evidence were read and were not overwritten.

## CSRF endpoint audit

The audit covered every POST, PUT, PATCH, and DELETE route:

| Endpoint group | Authentication | CSRF treatment | Rationale |
|---|---|---|---|
| `/auth/*` form POSTs | Browser session/public form | Global CSRF protection | Flask-WTF forms validate hidden CSRF fields. |
| `/`, `/index`, `/edit_profile`, `/follow/*`, `/unfollow/*`, `/send_message/*` | Flask-Login browser session | Global CSRF protection | Existing forms use `hidden_tag()` or `quick_form`. |
| `/translate` | Flask-Login browser session | Global CSRF protection plus `X-CSRFToken` header | JSON fetch is now protected without changing its response contract. |
| `/api/tokens` POST | HTTP Basic authentication | Individual handler exemption | Stateless API authentication, not browser-session authentication. |
| `/api/tokens` DELETE | HTTP token authentication | Individual handler exemption | Stateless token-authenticated operation. |
| `/api/users` POST | Public JSON API | Individual handler exemption | Account creation has no victim browser session or cookie-authenticated state. |
| `/api/users/<id>` PUT | HTTP token authentication | Individual handler exemption | Stateless token-authenticated operation. |

Each current unsafe API handler is individually exempted; the prior
blueprint-wide exemption was removed. This does not remove Basic or token
authentication. The GET-only search form retains its existing `csrf=False`
configuration.

The detailed audit is preserved in [endpoint-audit.txt](../evidence/stage3/security-remediation/endpoint-audit.txt).

## Exact changes and rationale

### CSRF protection

1. Added a shared `CSRFProtect` instance and initialized it from the Flask
   application factory in [app/__init__.py](../app/__init__.py).
2. Exempted only the current unsafe stateless API handlers after their
   authentication boundaries were verified.
3. Added a CSRF token meta tag to [base.html](../app/templates/base.html).
4. Added the token as the `X-CSRFToken` header to the browser translation
   request.
5. Converted logout from a state-changing GET route to a CSRF-protected POST
   using `EmptyForm`, and changed the navigation link to submit that form.
   Successful logout still redirects to the existing `main.index` target.

This keeps all browser-session mutating routes protected, while preserving the
existing stateless API contract and GET search behavior. It also prevents
logout actions from being triggered by a cross-site GET request.

### S1192 repeated strings

Added descriptive module constants and replaced repeated endpoint literals:

- [app/auth/routes.py](../app/auth/routes.py): `AUTH_LOGIN_ENDPOINT` and
  `MAIN_INDEX_ENDPOINT`.
- [app/main/routes.py](../app/main/routes.py): `MAIN_EXPLORE_ENDPOINT`,
  `MAIN_INDEX_ENDPOINT`, and `MAIN_USER_ENDPOINT`.

Exact route names and URL behavior remain unchanged. Generic `GET`, `POST`,
`page`, and configuration-key strings were left inline because constants would
reduce clarity.

### S4790 MD5

The Gravatar-compatible MD5 implementation in [app/models.py](../app/models.py)
was not modified. It hashes a normalized email only to form a Gravatar URL;
it is not used for passwords, tokens, authentication, or integrity checks.
Replacing it would change existing avatar URLs and break the current exact URL
test and external-service compatibility.

## Final CSRF audit

The final audit confirmed that:

- `GET /auth/logout` is no longer accepted; logout is POST-only.
- POST logout without a valid CSRF token is rejected.
- POST logout with a valid token succeeds, redirects to `/index`, and clears
  the authenticated session.
- The navigation control submits `EmptyForm.hidden_tag()` rather than using a
  state-changing anchor.
- The API blueprint-wide exemption was narrowed to individual unsafe handlers:
  token issuance, token revocation, public JSON user creation, and
  token-authenticated user update.
- API read routes have no explicit exemption, and no API mutation relies on
  Flask-Login session cookies.
- The IDE Problems recheck still reports “Make sure disabling CSRF protection
  is safe here” on the two `app/api/users.py` exemptions. These remain
  unresolved, intentionally justified findings pending SonarQube-for-IDE
  review; they were not suppressed.

Detailed final-audit source snippets, API audit, command outputs, and exit
codes are in [evidence/stage3/security-remediation/final-audit](../evidence/stage3/security-remediation/final-audit).

## Tests added and results

The original test suite had four model tests. Nine focused security/API tests
were added to
[tests.py](../tests.py):

- Browser POST without a CSRF token is rejected.
- Browser POST with a valid form token succeeds.
- GET search remains usable without a CSRF token.
- Translation rejects missing CSRF and succeeds with `X-CSRFToken`.
- Public API user creation remains available without a browser CSRF token.
- Basic-auth token issuance and Bearer-authenticated API access remain
  available.
- GET logout is rejected.
- Logout without a CSRF token is rejected.
- Valid CSRF logout succeeds and ends the session.

Results:

- Pre-remediation: **4 passed, 0 failed, 0 skipped**.
- Post-remediation: **13 passed, 0 failed, 0 skipped**.

Outputs and exit codes are in [evidence/stage3/security-remediation](../evidence/stage3/security-remediation), including [tests-before.txt](../evidence/stage3/security-remediation/tests-before.txt) and [tests-after.txt](../evidence/stage3/security-remediation/tests-after.txt).

## Before/after source evidence

Before and after snippets are preserved for the application factory,
authentication routes, main routes, translation JavaScript, and tests:

- [app-init-before.txt](../evidence/stage3/security-remediation/app-init-before.txt) / [app-init-after.txt](../evidence/stage3/security-remediation/app-init-after.txt)
- [auth-routes-before.txt](../evidence/stage3/security-remediation/auth-routes-before.txt) / [auth-routes-after.txt](../evidence/stage3/security-remediation/auth-routes-after.txt)
- [main-routes-before.txt](../evidence/stage3/security-remediation/main-routes-before.txt) / [main-routes-after.txt](../evidence/stage3/security-remediation/main-routes-after.txt)
- [base-translate-before.txt](../evidence/stage3/security-remediation/base-translate-before.txt) / [base-translate-after.txt](../evidence/stage3/security-remediation/base-translate-after.txt)
- [tests-before-source.py](../evidence/stage3/security-remediation/tests-before-source.py) / [tests-after-source.py](../evidence/stage3/security-remediation/tests-after-source.py)

## Quality metric comparison

The remediation comparison starts from the verified Stage 3 pre-remediation
state and uses the required `app` scope for Flake8 and Pylint.

| Metric | Before remediation | After remediation | Change |
|---|---:|---:|---:|
| Tests | 4 passed | 13 passed | +9 regression tests |
| Flake8 findings | 12 | 12 | unchanged |
| Pylint score | 7.73/10 | 7.76/10 | +0.03 |
| Pylint messages | 175 | 175 | unchanged |
| Radon average CC | 2.2870 | 2.2870 | unchanged |
| Radon average MI | 69.57 | 69.53 | -0.04 |
| Raw LOC / SLOC / LLOC | 1,266 / 1,048 / 907 | 1,280 / 1,058 / 916 | increased for protection/tests |

The remaining Flake8 findings are the existing Flask blueprint-registration
imports. Radon CC did not change because the remediation added middleware and
token plumbing without changing the existing branching structure. MI and raw
metrics reflect the additional security and regression-test code; the small MI
decrease is not treated as an improvement. Full outputs are preserved as
`radon-cc-before.txt`/`radon-cc-after.txt`, `radon-mi-before.txt`/
`radon-mi-after.txt`, `radon-raw-before.txt`/`radon-raw-after.txt`,
`flake8-before.txt`/`flake8-after.txt`, and
`pylint-before.txt`/`pylint-after.txt` in the evidence directory.

## SonarQube findings and limitations

The code changes address the investigated S4502 protection gap and the S1192
literal duplication. The available IDE Problems recheck no longer reports the
original application-factory or logout locations, but it still reports the two
justified `@csrf.exempt` handlers in `app/api/users.py`. Therefore, S4502 is
not claimed as fully resolved until those API exemptions are reviewed in the
actual SonarQube-for-IDE panel.

S4790 remains intentionally present and documented as a context-dependent
Gravatar compatibility warning. It should not be replaced or suppressed
globally.

Manual VS Code verification required:

1. Run **SonarQube: Analyze all files** and capture the Problems panel showing
   the post-remediation S4502/S1192 state.
2. Confirm that the two API exemptions are accepted as intentional and that no
   new CSRF findings appear for browser routes or translation.
3. Capture the remaining S4790 finding as accepted/context-dependent if the
   IDE continues to report it.

## Final verification

- `pytest -q tests.py`: passed, 13 tests.
- `flake8 app`: exit 1 with 12 existing import-structure findings.
- `pylint app --score=y`: exit 28, score 7.76/10.
- `radon cc app -s -a`: exit 0, average 2.2870.
- `radon mi app -s`: exit 0, average 69.53.
- `git diff --check`: passed.
- No commit or push was performed, and previous reports/evidence were not
  overwritten.
