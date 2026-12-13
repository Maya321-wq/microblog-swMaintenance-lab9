# Stage 3 Security Findings Investigation

## Scope and constraints

This was an investigation-only pass. No application source file, existing
report, previous-stage evidence, or Git history was modified. The current
working tree already contained the Stage 2 and prior Stage 3 application
changes; the only new files from this investigation are under
[evidence/stage3/security-investigation](../evidence/stage3/security-investigation)
and this report.

## Finding 1 — `python:S4502` — CSRF protections should not be disabled

**Reported location:** [app/__init__.py:71](../app/__init__.py:71), severity High.

### Triggering code and exact source context

At the reported current line, the source is:

```python
app = Flask(__name__)
```

There is no `WTF_CSRF_ENABLED = False`, `csrf.exempt`, or equivalent disable
expression at that line or in [app/__init__.py](../app/__init__.py). The
complete local context is preserved in
[app-init-lines-68-86.txt](../evidence/stage3/security-investigation/app-init-lines-68-86.txt).

The only explicit CSRF disable found in the application is
[app/main/forms.py:46](../app/main/forms.py:46):

```python
kwargs['meta'] = {'csrf': False}
```

This occurs in `SearchForm.__init__`, which reads `request.args` for the GET
search page. It is not used as a state-changing form. The exact snippet is in
[main-forms-lines-35-52.txt](../evidence/stage3/security-investigation/main-forms-lines-35-52.txt).

### Actual CSRF behavior

- The application initializes `FlaskForm` subclasses but does not initialize
  the global `flask_wtf.csrf.CSRFProtect` extension in the factory.
- Flask-WTF 1.2.1 reports `FlaskForm.Meta.csrf` as enabled by default when
  `WTF_CSRF_ENABLED` is absent. Runtime inspection confirmed `PostForm` has
  `meta.csrf == True` and `SearchForm` has `meta.csrf == False`.
- State-changing HTML forms render `form.hidden_tag()`, including follow and
  unfollow forms. The relevant templates are preserved in
  [bootstrap-wtf-form-macro.txt](../evidence/stage3/security-investigation/bootstrap-wtf-form-macro.txt)
  and [user-follow-forms.txt](../evidence/stage3/security-investigation/user-follow-forms.txt).
- The POST route `/translate` does not use a Flask-WTF form. Its browser code
  sends JSON without a CSRF header, as shown in
  [base-translate-javascript.txt](../evidence/stage3/security-investigation/base-translate-javascript.txt).
- API routes use HTTP Basic or token authentication for protected operations;
  user creation is a JSON API operation without a browser session form.
- There is no global CSRF middleware check for non-form POST requests. The
  runtime route inventory and config values are in
  [csrf-runtime-inspection.txt](../evidence/stage3/security-investigation/csrf-runtime-inspection.txt).

### Assessment

This is **context-dependent**, not an immediately confirmed vulnerability at
the reported line. The line itself is Flask application construction, and the
explicit form-level bypass is for a read-only GET search form. The normal
state-changing HTML forms perform Flask-WTF form CSRF validation. However,
the absence of global `CSRFProtect` means non-form browser POST endpoints,
particularly `/translate`, do not receive the same defense. Whether that is a
security vulnerability depends on whether the endpoint is considered a
state-changing/session-sensitive action; it invokes an external translation
service but does not modify the application database.

### Safest correction recommendation

If the project requires uniform CSRF enforcement, the smallest safe design is
to initialize `CSRFProtect` in the application factory, keep the existing
Flask-WTF form tokens, and update the `/translate` JavaScript request to send
the CSRF token. Token-authenticated API routes should be explicitly exempted
only if their authentication contract is intentionally stateless; their API
authentication must remain mandatory. The `SearchForm` GET-only bypass can
remain because it does not submit a state-changing request.

Do not fix this warning by globally disabling CSRF or by removing form
validation. No code change was made during this investigation.

### Potential side effects and required tests

Enabling global middleware could reject existing JSON clients, the translation
JavaScript call, or API requests unless exemptions and headers are handled
deliberately. Required tests before implementation:

1. POST each state-changing HTML form without a token and assert rejection.
2. POST each state-changing HTML form with a valid token and assert the
   existing behavior remains successful.
3. Exercise `/translate` with the browser-style CSRF header and without it.
4. Verify token-authenticated API endpoints still work and are not silently
   converted to cookie-authenticated operations.
5. Verify the GET search form remains usable without a CSRF token.

## Finding 2 — `python:S4790` — Weak hashing algorithms should not be used

**Reported location:** [app/models.py:141](../app/models.py:141), severity High.

### Triggering code and purpose

The exact code is:

```python
digest = md5(self.email.lower().encode('utf-8')).hexdigest()
return f'https://www.gravatar.com/avatar/{digest}?d=identicon&s={size}'
```

The source context is preserved in
[models-lines-134-146.txt](../evidence/stage3/security-investigation/models-lines-134-146.txt).

This MD5 digest is used only as the email identifier in a Gravatar URL. It is
not used for password storage, reset tokens, API tokens, authorization,
integrity verification, or session security. Passwords use Werkzeug’s
`generate_password_hash`/`check_password_hash`; reset tokens use JWT; API
tokens use `secrets.token_hex`. These usages were traced in the source and
captured in the investigation evidence.

### Assessment

This is a **contextual false positive for the application’s security model**.
MD5 is weak for security purposes, but the Gravatar protocol historically
requires the MD5 hash of the normalized email address for this URL format.
The application does not treat the digest as a secret or security proof.

The existing test asserts the exact Gravatar URL, including the MD5 digest, in
[tests.py:33](../tests.py:33). Replacing MD5 with SHA-256 would change the URL,
break compatibility with the current external service behavior, and fail that
behavioral expectation. A future migration could investigate a service and
URL format that supports a stronger identifier, but that is not a safe
drop-in maintenance fix.

### Recommendation and side effects

No application code change is recommended now. Document or mark this specific
finding as accepted/non-security use in the IDE’s issue workflow if that is
required by the project’s SonarQube process. Do not replace the digest with a
security hash without an external-service migration plan and compatibility
tests. If a migration is later approved, test avatar URL generation, existing
profile rendering, and fallback behavior for users with old URLs.

## S1192 — duplicated string literals

The exact SonarQube issue locations and rule metadata were not available to
this environment, so this section records the actual repeated literals found
in the two named files without claiming more precise Sonar findings than were
provided.

The AST count is preserved in
[repeated-string-counts.txt](../evidence/stage3/security-investigation/repeated-string-counts.txt).
The meaningful endpoint repetitions are:

- [app/auth/routes.py](../app/auth/routes.py): `main.index` (7 uses) and
  `auth.login` (4 uses).
- [app/main/routes.py](../app/main/routes.py): `main.index` (7 uses),
  `main.user` (8 uses), and `main.explore` (3 uses).

There are also repeated framework/configuration literals such as `GET`,
`POST`, `page`, and `POSTS_PER_PAGE`. Extracting those would generally reduce
readability and would not be a useful constant boundary. The endpoint names
could safely be extracted to module constants such as `MAIN_INDEX_ENDPOINT`,
`AUTH_LOGIN_ENDPOINT`, `MAIN_USER_ENDPOINT`, and `MAIN_EXPLORE_ENDPOINT`.
Replacing only the literal values with constants would preserve routing,
redirects, and `url_for` behavior, provided the constants remain unchanged.

Potential side effects are low but should be covered by route tests: login,
registration, reset-password redirects, index redirects, follow/unfollow
redirects, and user/profile links. No S1192 changes were made because this
turn was explicitly investigation-only.

## Test coverage and results

The correct command is:

```text
PYTHONPATH="$PWD/.venv/lib/python3.12/site-packages" /usr/bin/python3.12 -m pytest -q tests.py
```

It produced **4 passed, 0 failed, 0 skipped**. The output and exit code are in
[tests.txt](../evidence/stage3/security-investigation/tests.txt) and
[tests.exit](../evidence/stage3/security-investigation/tests.exit).

The suite contains four model tests: password hashing, Gravatar avatar URL,
follow/unfollow behavior, and followed-post ordering. Collection with the
explicit file path found all four tests in
[test-collection-tests-py.txt](../evidence/stage3/security-investigation/test-collection-tests-py.txt).
Running pytest without `tests.py` collected no tests because the project file
does not match pytest’s default `test_*.py`/`*_test.py` patterns. There are no
existing route-level CSRF, translation-request, or API-authentication tests,
so the recommended security corrections would require new regression tests.

## Final conclusions

- **S4502:** no explicit global disable exists, but CSRF is not globally
  enforced for non-form POSTs. The warning is context-dependent and warrants
  a design decision before code changes. The likely implementation files would
  be [app/__init__.py](../app/__init__.py), [app/main/routes.py](../app/main/routes.py),
  and [app/templates/base.html](../app/templates/base.html), plus focused
  tests. No change is made now.
- **S4790:** MD5 is used solely for Gravatar compatibility, not security. No
  code change is recommended; changing it would break current behavior.
- **S1192:** endpoint constants are a safe optional cleanup, but no change is
  made under the investigation-only boundary.
- Additional information needed before implementation: the actual SonarQube
  issue locations/explanations for the S1192 findings, the project’s policy on
  exempting stateless API routes, and confirmation that `/translate` should be
  protected by a browser CSRF token.
