# SWAPD451 – Lab 10: Runtime Monitoring & Issue Tracking with Sentry

**Project:** Flask Microblog (continued from Lab 9)
**GitHub repository:** https://github.com/Maya321-wq/microblog-swMaintenance-lab9 (branch `lab10`: https://github.com/Maya321-wq/microblog-swMaintenance-lab9/tree/lab10)
**GitHub Codespace:** https://special-trout-7vpjp9x9vr5qhrjrp.github.dev (working directory `/workspaces/microblog-swMaintenance-lab9`)
**Environment:** GitHub Codespaces · Python 3.12.16 · Flask 3.0.0 · SQLAlchemy 2.0.23 · sentry-sdk 3.1.0
**Sentry project:** `microblog-lab10` (platform: Python → Flask; issue prefix `MICROBLOG-LAB10`)
**Date of implementation and verification:** 16 December 2026

> **Evidence convention used throughout this report.** Results marked **[verified]** were produced by commands run in the Codespace and are stored under `evidence/lab10/`. Results marked **[local SDK capture]** were produced by the real Sentry SDK running inside the real Flask app, but with an in-memory transport, so the events were built but **not** sent to sentry.io. Results marked **[delivered]** were sent to the real `microblog-lab10` project on 16 December 2026, and Sentry's ingest endpoint answered **HTTP 200 (accepted)** for each event (`evidence/lab10/live-send.txt`, Section 4.5). Results marked **[dashboard]** are visible in the Sentry web dashboard screenshots (`evidence/lab10/screenshots/`). Items marked **[pending dashboard]** have not been captured in a screenshot yet.

---

## 1. Introduction

### 1.1 Lab objective
The objective of this lab is to add runtime monitoring to the Microblog application with Sentry. That means capturing real exceptions with their stack traces and request context, adding breadcrumbs and user context, emitting custom events with tags, and comparing what runtime monitoring reveals with the static-analysis results from the earlier labs.

### 1.2 What Sentry does
Sentry is an application-monitoring and error-tracking service. An SDK embedded in the application captures unhandled exceptions, explicitly reported exceptions and messages, and performance traces. Each one is enriched with:
- the stack trace, including source context,
- the HTTP request (URL, method, headers),
- the user, environment, release and tags,
- a trail of breadcrumbs.

The SDK sends these events to a Sentry project. There, similar events are grouped into *issues* that can be searched, assigned, resolved and alerted on.

### 1.3 Purpose of runtime monitoring
Static analysis examines code without running it, while runtime monitoring observes the application as it actually executes. It surfaces failures that depend on specific inputs, data or environment state: for example, a missing JSON key, a database constraint violation or a missing row. It also records exactly where and under which request the failure happened. This shortens the time from "something broke" to "this line, with this input, broke".

---

## 2. Sentry Setup

### 2.1 Account and project setup (Part 0)
1. Create a free account at https://sentry.io.
2. Create a project: **Platform → Python → Flask**, project name **`microblog-lab10`**.
3. Copy the DSN from **Project Settings → Client Keys (DSN)**.

Status: the account and the `microblog-lab10` project were created by the student. **[dashboard]** The project's *Issues* feed lists all seven captured issues, `MICROBLOG-LAB10-1` to `MICROBLOG-LAB10-7` (screenshot S4, Section 4.4).

> **SCREENSHOT S1 — Sentry project dashboard.** *Pending:* a screenshot of *Projects* showing the `microblog-lab10` project card. The project's own Issues feed is shown in S4. If the DSN is visible on screen, blur or redact it.

### 2.2 DSN configuration (no secrets in code)
The DSN is read **only** from the `SENTRY_DSN` environment variable. The existing `config.py` already calls `load_dotenv('.env')`, so the variable can also live in a local `.env` file. As part of this lab, `.env` was added to `.gitignore`: it was **not** ignored before.

```bash
# .env  (git-ignored; never commit this file)
SENTRY_DSN=<paste-your-DSN-here>
LAB10_ENABLE_TEST_ROUTES=1
```

When `SENTRY_DSN` is absent, Sentry is simply disabled and the application starts normally **[verified: `evidence/lab10/live-run-routes.txt`]**. The real DSN does not appear in the source code, the tests, the evidence files or this report **[verified: `evidence/lab10/secret-scan.txt` — 0 DSN matches]**. The tests use the placeholder `https://public@example.invalid/1` (reserved `.invalid` domain) together with an in-memory transport, so they never contact any server.

### 2.3 SDK installation and version (Part 1)
```bash
source .venv/bin/activate
pip install --upgrade sentry-sdk          # -> Successfully installed sentry-sdk-3.1.0
```
`requirements.txt` was updated with the pinned version `sentry-sdk==3.1.0`, following the file's existing pinning style. No other packages were installed.

**Version check [verified: `evidence/lab10/part1-sdk-version.txt`]:**

| Command | Output |
|---|---|
| `python -c "import sentry_sdk; print(sentry_sdk.__version__)"` (handout command) | `AttributeError: module 'sentry_sdk' has no attribute '__version__'` |
| `python -c "import sentry_sdk; print(sentry_sdk.VERSION)"` | `3.1.0` |
| `pip show sentry-sdk` | `Version: 3.1.0` |

*Note:* sentry-sdk 3.x no longer exposes `__version__`, so the handout command fails with the current SDK. `sentry_sdk.VERSION` is the supported equivalent.

> **SCREENSHOT S2 — Terminal showing the SDK version.** *Pending.* The genuine terminal output is saved in `evidence/lab10/part1-sdk-version.txt`. To capture it, run `source .venv/bin/activate && python -c "import sentry_sdk; print(sentry_sdk.VERSION)" && pip show sentry-sdk | head -2` in the Codespace terminal and capture the output.

---

## 3. Flask Integration (Part 2)

### 3.1 Architecture and initialisation point
Microblog uses an **application factory**: `create_app()` in `app/__init__.py`, called from `microblog.py`. Sentry is therefore initialised inside the factory, immediately after the configuration is loaded and before any blueprint is registered. All Sentry code is isolated in one new module, `app/monitoring.py`, so the rest of the application only calls small helper functions.

| File | Change |
|---|---|
| `config.py` | `SENTRY_DSN`, `SENTRY_ENVIRONMENT` (default `lab`), `SENTRY_RELEASE` (default `microblog@v1.0-lab10`), `SENTRY_TRACES_SAMPLE_RATE` (default `0.1`), `LAB10_ENABLE_TEST_ROUTES` (default **off**) |
| `app/monitoring.py` (new) | `init_sentry()`, request breadcrumb and user context, `capture_custom_event()` |
| `app/__init__.py` | calls `init_sentry(app)` and `register_request_context(app)`; registers the lab blueprint only when the flag is on |
| `app/lab10.py` (new) | `/sentry-debug` and the `/lab10/*` error-scenario routes |
| `app/auth/routes.py`, `app/main/routes.py` | custom events; fix for `/translate` |

```python
# app/monitoring.py (excerpt)
def init_sentry(app):
    dsn = app.config.get('SENTRY_DSN')
    if not dsn:
        app.logger.debug('Sentry disabled: SENTRY_DSN is not configured')
        return False
    transport = app.config.get('SENTRY_TRANSPORT')        # tests only
    client = sentry_sdk.get_client()
    if client.is_active() and transport is None and \
            client.options.get('dsn') == dsn:
        return True                                        # no duplicate init
    sentry_sdk.init(
        dsn=dsn,
        integrations=[FlaskIntegration()],
        environment=app.config.get('SENTRY_ENVIRONMENT', 'lab'),
        release=app.config.get('SENTRY_RELEASE'),
        traces_sample_rate=app.config.get('SENTRY_TRACES_SAMPLE_RATE', 0.1),
        data_collection={'user_info': False, 'http_bodies': [],
                         'database_query_data': False},
        attach_stacktrace=False,
        transport=transport,
    )
    return True
```

Design decisions:
- **Missing DSN → disabled, no crash.** The function returns early and logs nothing sensitive. The DSN is never printed.
- **No duplicate initialisation.** The factory can run more than once in a process (CLI commands, RQ workers, tests). The active client is reused when the DSN is unchanged. This is covered by a unit test.
- **`traces_sample_rate = 0.1`.** The handout example uses 1.0, but it also says to "adjust for performance". 10 % sampling is used for development and can be overridden with the `SENTRY_TRACES_SAMPLE_RATE` variable. Error events are not sampled, so every exception is still captured.
- **Privacy.** Request bodies are not collected, because the login and registration forms contain passwords. SQL parameter values are not collected, because they would contain the submitted username. IP and user information are not collected automatically.
- **SDK 3.x stack traces on messages.** SDK 3.x attaches a stack trace, with local variables, to *every* message event by default. The automated tests showed this leaking local variables into the invalid-login event, so `attach_stacktrace=False` is set. Exception events still carry full stack traces.

### 3.2 Debug route and the expected ZeroDivisionError
```python
# app/lab10.py
@bp.route('/sentry-debug')
def trigger_error():
    """Scenario 1: deliberately raise ZeroDivisionError."""
    division_by_zero = 1 / 0
    return str(division_by_zero)
```
**Restricted to lab use.** The `lab10` blueprint is registered only when `LAB10_ENABLE_TEST_ROUTES=1` **and** `SENTRY_ENVIRONMENT` is not `production`. With the flag off, `/sentry-debug` returns **404** **[verified: live server and unit tests]**.

**How to trigger it:** start the app with `LAB10_ENABLE_TEST_ROUTES=1 flask run`, then open `http://localhost:5000/sentry-debug`. In Codespaces, use the forwarded port-5000 URL followed by `/sentry-debug`.

**Expected event** [local SDK capture: `evidence/lab10/local-sdk-event-summaries.txt`]:

| Field | Value |
|---|---|
| Exception type | `ZeroDivisionError` |
| Message | `division by zero` |
| Mechanism | `flask`, handled = `False` (unhandled exception, HTTP 500) |
| Top in-app stack frame | `app.lab10.trigger_error`, line 39: `division_by_zero = 1 / 0` |
| Request URL | `http://<host>/sentry-debug` |
| HTTP method | `GET` |
| Transaction | `/sentry-debug` |
| Environment / release | `lab` / `microblog@v1.0-lab10` |
| User | `{"id": "anonymous"}`, or the numeric user id when logged in |
| Breadcrumbs | `[info] navigation: Accessing /sentry-debug` |

**Explanation of the event.** The view function `trigger_error` divides by zero. Flask turns the unhandled `ZeroDivisionError` into an HTTP 500 response, and the Flask integration captures the exception through Flask's `got_request_exception` signal. The top in-app frame points directly at line 39 of `app/lab10.py`. Below it are Flask's dispatch frames (`full_dispatch_request` → `dispatch_request`), which Sentry marks as not in-app. The event records the request as `GET /sentry-debug`.

**Live delivery [delivered]:** event `6038fcdac0b84769aad4a4ae0f8e2715`, sent at 2026-12-16 21:07:00 UTC, accepted by Sentry with HTTP 200.

**In the dashboard [dashboard]:** issue **MICROBLOG-LAB10-7**, *ZeroDivisionError: division by zero*, event ID `6038fcda`. It is marked **Unhandled**, with:
- `handled = no`, `level = error`;
- transaction `/sentry-debug`;
- URL `http://localhost/sentry-debug`;
- user `anonymous`, release `v1.0-lab10`, environment `lab`.

The host is `localhost` because the live send used Flask's test client. The stack-trace frames and the request method (`GET`) are listed above from the SDK capture; they are below the visible area of screenshot S3.

> **SCREENSHOT S3 — ZeroDivisionError event detail.** Issue MICROBLOG-LAB10-7: title, Unhandled status, `handled`/`level`/`transaction` highlights and the request URL.

---

## 4. Runtime Errors (Part 3)

Five distinct, reproducible scenarios were implemented as isolated lab-only routes, plus one real defect found in the existing application. None of the lab routes changes existing application behaviour, and the IntegrityError scenario always rolls back. After it runs, `app.db` contains **0** rows for the lab username **[verified: `evidence/lab10/live-run-routes.txt`]**.

### 4.1 Scenario details

All triggers are GET requests.

| # | Trigger | Expected exception | Expected message | HTTP status | Captured by Sentry? |
|---|---|---|---|---|---|
| 1 | `/sentry-debug` | ZeroDivisionError | division by zero | 500 | Yes, unhandled |
| 2 | `/lab10/missing-field` (no `username` parameter) | KeyError | 'username' | 500 | Yes, unhandled |
| 3 | `/lab10/integrity-error` | IntegrityError (SQLAlchemy) | UNIQUE constraint failed: user.username | 409 | Yes, via `capture_exception` after rollback (handled) |
| 4 | `/lab10/custom-error` | Lab10CustomError | Lab 10 custom exception: simulated business-rule violation | 500 | Yes, unhandled |
| 5 | `/lab10/post/999999` | AttributeError | 'NoneType' object has no attribute 'id' | 500 | Yes, unhandled |

**What is not an exception event.** Ordinary HTTP errors such as a 404 for an unknown URL, or a 400 from validation, are *not* reported by the Flask integration. The fixed variants demonstrate this:
- `/lab10/post-fixed/999999` returns a plain 404 and produces **0** events.
- `/lab10/missing-field-fixed` returns 400 and sends a *warning message* rather than an exception.

All of this is **[verified]** by unit tests and the local SDK capture.

**Steps to reproduce (each scenario):**
1. `source .venv/bin/activate && flask db upgrade` (first run only; creates the git-ignored `app.db`).
2. `export SENTRY_DSN=...` (or put it in `.env`), then `LAB10_ENABLE_TEST_ROUTES=1 flask run`.
3. Open the URL from the table in a browser.
4. In Sentry, open *Issues*. Each scenario appears as a separate issue, titled by its exception type and message.
5. Open the issue and check the exception, the stack trace (top in-app frame in `app/lab10.py`), the *Request* section (URL and method), the *User* field and the breadcrumbs.

### 4.2 Locally captured event details [local SDK capture]

| # | Top in-app frame | Request | Breadcrumbs recorded |
|---|---|---|---|
| 1 | `app.lab10.trigger_error` line 39 | `GET /sentry-debug` | navigation |
| 2 | `app.lab10.missing_field` line 47: `username = submitted['username']` | `GET /lab10/missing-field` | navigation |
| 3 | `app.lab10.integrity_error` line 79: `db.session.flush()` | `GET /lab10/integrity-error` | navigation → lab10 "Inserting two users…" → 2 × SQL `INSERT` |
| 4 | `app.lab10.custom_error` line 91: `raise Lab10CustomError(` | `GET /lab10/custom-error` | navigation |
| 5 | `app.lab10.post_detail` line 103: `return {'id': post.id, …}` | `GET /lab10/post/999999` | navigation → SQL `SELECT post` → lab10 "Looked up post 999999" |

### 4.3 Real defect found in the existing application: `/translate`
While testing input-handling paths at runtime, a genuine defect was found in the existing `POST /translate` route. The route indexed the JSON body without checking for missing keys:

```python
# before (app/main/routes.py)
data = request.get_json()
return {'text': translate(data['text'], data['source_language'], data['dest_language'])}
```
A logged-in request with a valid CSRF token and the body `{"text": "Hello"}` raised `KeyError: 'source_language'` and returned **HTTP 500**. This was reproduced on the **unmodified** code (empty `git diff` for `app/`), and the Sentry SDK built a complete event for it: top frame `app.main.routes.translate_text` line 167, `POST /translate` **[verified: `evidence/lab10/part6-translate-keyerror-before-fix.txt`]**.

**Fix applied:**
```python
data = request.get_json(silent=True) or {}
required = ('text', 'source_language', 'dest_language')
if not all(isinstance(data.get(key), str) for key in required):
    return {'error': 'text, source_language and dest_language '
                     'are required'}, 400
```
After the fix the same request returns **400** and produces no exception event **[verified: unit test `test_translate_missing_keys_returns_400_not_500`]**.

### 4.4 Runtime-error summary table

| # | Route | Exception/error | Message | Capture status | Fix/status |
|---|---|---|---|---|---|
| 1 | `/sentry-debug` | ZeroDivisionError | division by zero | Captured: MICROBLOG-LAB10-7, 21:07:00 UTC | Intentional test route (lab-only, flag-gated) |
| 2 | `/lab10/missing-field` | KeyError | 'username' | Captured: MICROBLOG-LAB10-2, 21:07:00 UTC | Fixed pattern shown in `/lab10/missing-field-fixed` (400 + warning) |
| 3 | `/lab10/integrity-error` | sqlalchemy IntegrityError | UNIQUE constraint failed: user.username | Captured: MICROBLOG-LAB10-4 (handled), 21:07:00 UTC | Handled: rollback + `capture_exception` + 409 |
| 4 | `/lab10/custom-error` | Lab10CustomError | Lab 10 custom exception: simulated business-rule violation | Captured: MICROBLOG-LAB10-3, 21:07:00 UTC | Intentional (demonstrates custom exception grouping) |
| 5 | `/lab10/post/<id>` | AttributeError | 'NoneType' object has no attribute 'id' | Captured: MICROBLOG-LAB10-1 (2 events), 21:07:00 UTC | Fixed pattern shown in `/lab10/post-fixed/<id>` (404) |
| 6 | `POST /translate` (existing app) | KeyError | 'source_language' | SDK capture verified locally on the unmodified code (before the fix; not sent live) | **Fixed**: input validation, now 400 |

All times are 16 December 2026, UTC. Full event IDs are in Section 4.5.

### 4.5 Live delivery to the real Sentry project [delivered]
On 16 December 2026 at 21:07 UTC, `python scripts/lab10_live_check.py send` ran every scenario through the real application code and the real SDK HTTP transport, with the DSN of the `microblog-lab10` project. It used a temporary database, and the test account's random password was never printed. The *Delivery* column is the HTTP status that Sentry's ingest endpoint returned to the SDK for each event (source: `evidence/lab10/live-send.txt` and `live-events.json`).

| ID | Scenario (app response) | Event ID | Sent (UTC) | Delivery (HTTP) | Sentry issue |
|---|---|---|---|---|---|
| E1 | ZeroDivisionError (500) | 6038fcdac0b84769aad4a4ae0f8e2715 | 21:07:00 | 200 | LAB10-7 |
| E2 | KeyError 'username' (500) | 82f168a7c2b1450f912650931208999b | 21:07:00 | 200 | LAB10-2 |
| E3 | IntegrityError, rolled back (409) | 8ffb8e671efa407c8fb723c68c60ccba | 21:07:00 | 200 | LAB10-4 |
| E4 | Lab10CustomError (500) | 9cd07c77750946dd9e612dbc222ce215 | 21:07:00 | 200 | LAB10-3 |
| E5 | AttributeError, missing post (500) | 0ef5aced95614b1d948334bb03b04e07 | 21:07:00 | 200 | LAB10-1 |
| C1 | Invalid login, warning (302) | b9a0f5c5d0c14e71b4361ac94dccd8cd | 21:07:01 | 200 | LAB10-5 |
| C2 | Suspicious page parameter, info (200) | 0f87b1f816b144e89f53d47772dbb469 | 21:07:01 | 200 | LAB10-6 |
| B1 | AttributeError, logged in as user 1 (500) | d53b25d9fde842d19d9977cd8e923589 | 21:07:01 | 200 | LAB10-1 |

*Sentry issue* uses the project's issue prefix `MICROBLOG-`. The issue numbers and the 8-character event ID prefixes were read from the dashboard screenshots.

Millisecond timestamps are in `evidence/lab10/live-send.txt`.

Results:
- 8 of 8 events accepted by Sentry, 0 failures.
- 0 duplicate rows left after the IntegrityError scenario.

**Dashboard confirmation [dashboard].** The Sentry *Issues* feed of `microblog-lab10` shows **7 issues from the 8 events**:
- 5 runtime errors: AttributeError, Lab10CustomError, IntegrityError, KeyError and ZeroDivisionError;
- 2 custom message events.

**Grouping.** Sentry grouped E5 (anonymous) and B1 (user 1) into the **same issue**, MICROBLOG-LAB10-1. That issue shows *Events 2, Users 2*, and its user tag is split 50 % / 50 % between the two users. This is because both events share the same exception type and stack trace. Each other scenario became its own issue.

**Handled status.** The IntegrityError (LAB10-4) shows `handled = yes`, because it was reported with `capture_exception` after the rollback. The other four errors are marked **Unhandled**.

**Common fields.** Every event shows release `v1.0-lab10` and environment `lab`.

> **SCREENSHOT S4 — Issues list.** The `microblog-lab10` Issues feed with all seven issues, followed by the detail pages of the KeyError (LAB10-2), IntegrityError (LAB10-4, `handled: yes`) and Lab10CustomError (LAB10-3) issues.

---

## 5. Breadcrumbs and User Context (Part 4)

### 5.1 Implementation
```python
# app/monitoring.py
def _current_user_context():
    if current_user.is_authenticated:
        return {'id': str(current_user.id)}
    return {'id': 'anonymous'}


def add_request_context():
    """Attach user context and a navigation breadcrumb to this request."""
    sentry_sdk.set_user(_current_user_context())
    sentry_sdk.add_breadcrumb(
        category='navigation',
        message=f'Accessing {request.path}',
        level='info',
        data={'method': request.method},
    )


def register_request_context(app):
    app.before_request(add_request_context)
```
- The handler is registered with `app.before_request` *before* the blueprints, so it runs first on every request.
- **User context** uses Flask-Login's `current_user`, which the application already uses. No new authentication code was added. Only the numeric user id is sent, never the username, email, password or tokens. Anonymous visitors are reported as `anonymous`.
- **Breadcrumb**: category `navigation`, message `Accessing <path>`, level `info`. Only `request.path` is used, so query strings and form values are not recorded.
- The application also contains lab-specific breadcrumbs, for example `lab10: Looked up post 999999`. SQLAlchemy query breadcrumbs are added automatically by the SDK, with parameter values disabled.

### 5.2 Example [local SDK capture]
The AttributeError event from scenario 5 contains this trail, oldest first:
```text
[info] navigation: Accessing /lab10/post/999999
[info] query:      SELECT post.id AS post_id, post.body AS post_body, ...
[info] lab10:      Looked up post 999999          data: {"found": false}
→ AttributeError: 'NoneType' object has no attribute 'id'
```
When the same error is triggered by a logged-in user, the event carries `user = {"id": "1"}` and the breadcrumb `UPDATE user SET last_seen=?` (written by the application's own `before_request`). The live logged-in version of this event is **B1**, `d53b25d9fde842d19d9977cd8e923589`, accepted by Sentry with HTTP 200 **[delivered]**.

**[dashboard]** In Sentry, B1 is shown under issue MICROBLOG-LAB10-1 with **user `1`**, while the earlier anonymous event in the same issue shows `anonymous`. This confirms the user context. The Breadcrumbs section of the suspicious-page event (LAB10-6, screenshot S6) lists its entry at *Dec 16, 9:07:01.310 PM UTC*, which matches the recorded send time.

The expanded breadcrumb list of B1 (`navigation`, `query`, `lab10`) has not yet been captured in a screenshot **[pending dashboard]**. Its contents are documented above from the SDK capture.

*Scope note:* Server-side breadcrumbs are kept per request, because the Flask integration isolates the scope of each request. They therefore describe the steps *within* the failing request. Breadcrumbs that span several page views would require Sentry's browser SDK, which is outside the scope of this lab.

> **SCREENSHOT S5 — User context (AttributeError, MICROBLOG-LAB10-1, event d53b25d9).** It shows 2 events and 2 users grouped in one issue, the user `1` for this event, release `v1.0-lab10` and environment `lab`. *Still pending:* the same event scrolled down to *Breadcrumbs* and expanded, showing the `navigation`, `query` and `lab10` entries.

### 5.3 Reflection
Breadcrumbs turn a single stack trace into a short story of what the application did immediately before it failed. In scenario 5, the trail shows that the request reached `/lab10/post/999999`, that the database query ran, and that it returned no row (`found: false`). That points straight to the missing `None` check, without reproducing the problem locally. Combined with the user context, the breadcrumbs also show whether a failure affects anonymous visitors or a specific logged-in account, which helps to prioritise and reproduce it.

---

## 6. Custom Events and Tags (Part 5)

### 6.1 Implementation
```python
# app/monitoring.py
def capture_custom_event(message, level, event_type, **extra_tags):
    tags = {
        'version': LAB10_VERSION_TAG,                                   # 'v1.0-lab10'
        'environment': current_app.config.get('SENTRY_ENVIRONMENT', 'lab'),
        'event_type': event_type,
    }
    tags.update(extra_tags)
    return sentry_sdk.capture_message(message, level=level, tags=tags)
```
The tags are passed as **event-scoped** keyword arguments (`capture_message(..., tags=...)`), so they apply only to that event. A unit test confirms that an exception captured after a custom event does **not** inherit the `event_type` tag. Global `set_tag()` calls would have leaked into unrelated events. The environment `lab` and the release `microblog@v1.0-lab10` are also set on every event through `sentry_sdk.init`.

**Event 1: invalid login (`app/auth/routes.py`, existing login flow)**
```python
if user is None or not user.check_password(form.password.data):
    # Lab 10 custom event; no username or password is recorded.
    capture_custom_event(
        'Custom event: user attempted invalid login', 'warning',
        'invalid_login', flow='auth.login')
    flash(_('Invalid username or password'))
```

**Event 2: suspicious page parameter (`app/main/routes.py`, existing explore flow)**
```python
def _report_suspicious_page_param():
    raw_page = request.args.get('page')
    if raw_page is None or (raw_page.isdigit() and int(raw_page) >= 1):
        return
    capture_custom_event(
        'Custom event: suspicious page parameter', 'info',
        'suspicious_parameter', flow='main.explore', parameter='page')
```
The application behaves exactly as before. The login still flashes "Invalid username or password", and `/explore` still falls back to page 1. The events only add visibility.

### 6.2 Custom-event table

| Event name | Event type/level | Trigger | Tags |
|---|---|---|---|
| Custom event: user attempted invalid login | message / `warning` | `/auth/login`: submit a wrong password or an unknown username | `version=v1.0-lab10`, `environment=lab`, `event_type=invalid_login`, `flow=auth.login` |
| Custom event: suspicious page parameter | message / `info` | Log in, then open `/explore?page=-1` (or `?page=abc`) | `version=v1.0-lab10`, `environment=lab`, `event_type=suspicious_parameter`, `flow=main.explore`, `parameter=page` |
| Lab 10: request with missing username field (extra) | message / `warning` | `/lab10/missing-field-fixed` | `version=v1.0-lab10`, `environment=lab`, `event_type=missing_field`, `route=lab10.missing_field_fixed` |

**Verification:**
- **[verified]** Unit tests check the message, level and every tag. They also check that a successful login and a valid `?page=2` produce **no** event, and that the invalid-login event contains neither the submitted password nor the username.
- **[local SDK capture]** All tags are visible in `evidence/lab10/local-sdk-event-summaries.txt`.
- **[delivered]** Both custom events were sent live and accepted with HTTP 200. Their tags, recorded at send time, match the table above:
  - C1 `b9a0f5c5d0c14e71b4361ac94dccd8cd` (warning, anonymous);
  - C2 `0f87b1f816b144e89f53d47772dbb469` (info, user id 1).
- **[dashboard]** Both custom events appear as their own issues:
  - **MICROBLOG-LAB10-5**, *Custom event: user attempted invalid login*: `level = warning`, `handled = --` (a message, not an exception), user `anonymous`, URL `/auth/login`.
  - **MICROBLOG-LAB10-6**, *Custom event: suspicious page parameter*: `level = info`, user `1`, URL `/explore`, with the message body shown in the *Message* section.
  - Both carry release `v1.0-lab10` and environment `lab`.
- **[pending dashboard]** The custom tags `version`, `event_type`, `flow` and `parameter` are visible under *View all tags* / *Tags* on each event, but are not in the current screenshots.

> **SCREENSHOT S6 — Custom events.** The invalid-login warning event (LAB10-5) and the suspicious-page info event (LAB10-6), each with level, user, URL, release and environment. *Still pending:* the *Tags* panel ("View all tags") showing `version = v1.0-lab10`, `environment = lab` and `event_type`.

---

## 7. Static Analysis versus Runtime Monitoring (Part 6)

### 7.1 Historical static-analysis baseline (Lab 9, not re-generated)
| Metric (Lab 9 final results) | Value |
|---|---|
| Passing tests | 13 |
| Flake8 findings | 12 |
| Pylint score | 7.76 / 10 |
| Radon cyclomatic complexity (average) | 2.2963 (grade A) |
| Maintainability Index | 69.49 |

For reference, the Lab 10 changes leave the Flake8 count at the same **12** (same scope: `flake8 app tests.py`). The new Lab 10 modules have 0 Flake8 findings and a pylint score of 10.00/10.

### 7.2 Issue found at runtime that static analysis missed
The `/translate` defect (Section 4.3) is a concrete, evidence-backed example. In the Lab 9 outputs for `translate_text` (`app/main/routes.py` lines 162–168):
- **Flake8** reported nothing.
- **Pylint** reported only `C0116 missing-function-docstring`.
- **Radon** rated the function `A (1)`, its lowest complexity.

At runtime, however, a request missing a JSON key crashed the route with `KeyError` and HTTP 500, and the Sentry SDK captured the exception with the exact line and request. **Severity:** medium. Any client that omits a field, whether through a front-end bug or a crafted request, gets a server error. No data is lost, but the endpoint is unreliable and the failure would be invisible without monitoring. Static analysis missed it because the code is syntactically and stylistically valid: whether `data['source_language']` exists depends entirely on the request body, which is only known at runtime.

Precision about the evidence: this defect was found and reproduced during Lab 10 runtime testing, using the Sentry SDK with an in-memory transport. It was not first seen in the Sentry dashboard. It was then fixed.

### 7.3 Comparison (required paragraph)
Static analysis tools such as SonarLint, Flake8, Pylint and Radon examine the source code without executing it. In Lab 9 they measured the code's style (12 Flake8 findings), quality (a Pylint score of 7.76/10), complexity (average CC 2.30) and maintainability (MI 69.49) across the whole codebase, including paths that are rarely executed. Runtime monitoring with Sentry instead observes the application while it handles real requests, capturing the actual exception, stack trace, request URL and method, user, breadcrumbs and custom events at the moment of failure. The two approaches find different classes of problems: the `/translate` route passed Flake8, received only a docstring warning from Pylint and was rated complexity A (1) by Radon, yet it crashed with a `KeyError` as soon as a request omitted a JSON field. Static analysis is therefore best used early and continuously, to prevent defects and keep the code maintainable, while runtime monitoring catches the input- and data-dependent failures that only occur in execution and shows their real frequency and impact. Used together, they form a feedback loop: runtime incidents reveal blind spots that can become new tests or static rules, and static checks reduce the number of defects that reach production in the first place.

---

## 8. Final Reflection

1. **How does Sentry help software maintenance?** It replaces vague bug reports with precise, grouped issues. Each issue gives the exception, the exact file and line, the request and the user context, plus how often it occurs and when it first appeared. Maintainers can prioritise by impact, and they can confirm that a fix worked when the issue stops recurring in a new release (`microblog@v1.0-lab10` is tagged on every event).
2. **How does runtime monitoring differ from static analysis?** Static analysis reasons about all code paths without running them and is good at style, complexity and known defect patterns. Runtime monitoring sees only the paths that actually execute, but with real inputs and state, so it catches data-dependent failures such as the `/translate` `KeyError`, constraint violations and missing rows.
3. **How does Sentry improve debugging and production reliability?** Stack traces with source context, breadcrumbs and user context usually make reproduction unnecessary. Grouping and alerting (for example, a Slack alert when an issue exceeds a frequency threshold) mean that failures are noticed in minutes rather than when users complain. Environment and release tags make it possible to see whether a deployment introduced or resolved a problem.
4. **What did this lab demonstrate?** That Sentry can be added to an existing Flask application factory with a small, isolated module. In this project, that meant:
   - credentials are kept out of the code;
   - the app runs normally without Sentry;
   - privacy defaults must be checked: SDK 3.x attaches local variables to message events unless configured otherwise, and the automated tests caught this;
   - runtime monitoring finds real defects that static tools rate as clean.

---

## 9. Testing Results

All commands were run in the Codespace with `source .venv/bin/activate` and **without** `SENTRY_DSN` set. Full outputs are in `evidence/lab10/`.

| Check | Command | Result |
|---|---|---|
| Full test suite | `pytest -v` | **33 passed**, 5 subtests passed (13 original + 20 new), exit 0 |
| Original Lab 9 suite | `pytest -q tests.py` | **13 passed**, exit 0 |
| Flake8, Lab 9 scope | `flake8 app tests.py` | **12 findings**, all pre-existing E402/F401 blueprint-import findings (same count as Lab 9) |
| Flake8, Lab 10 files | `flake8 app/monitoring.py app/lab10.py test_lab10_sentry.py config.py` | **0 findings** |
| Pylint, new modules | `pylint app/monitoring.py app/lab10.py` | **10.00/10** |
| Whitespace | `git diff --check` | clean, exit 0 |
| Secret scan | DSN pattern search over the diff and new files | **0** real DSNs; `.env` is git-ignored |

A `pytest.ini` was added (`python_files = tests.py test_*.py`) so that a plain `pytest` run collects both the original `tests.py` and the new `test_lab10_sentry.py`. Previously `pytest` had to be given `tests.py` explicitly. `TestConfig` in `tests.py` now sets `SENTRY_DSN = None`, so running the tests can never send events to the real project, even when `SENTRY_DSN` is exported.

**Integration verification:**

| Requirement | How it was verified | Result |
|---|---|---|
| App starts without DSN | live `flask run` + unit test | `/auth/login` → 200 |
| Sentry initialises with DSN | unit test (placeholder DSN, in-memory transport) | environment `lab`, release, sample rate 0.1 confirmed |
| No duplicate initialisation | unit test (patched `sentry_sdk.init`) | not called again for the same DSN |
| Debug route → ZeroDivisionError | live server (HTTP 500) + unit test + local capture | ✔ |
| Lab routes disabled when flag off | live server + unit tests | all `/lab10/*` and `/sentry-debug` → 404 |
| Lab routes disabled in `production` | unit test | 404 even with flag on |
| Breadcrumb logic | unit test + local capture | `navigation` / `Accessing /sentry-debug` / `info` |
| User context | unit tests | `anonymous` and `"1"` (logged in) |
| Both custom events via real flows | unit tests + local capture | correct message, level and tags |
| Tags event-scoped | unit test | no leakage into later events |
| Database rollback | unit test + live `app.db` check | 0 lab rows persisted |
| No passwords/usernames/bodies in events | unit test + local capture | none present |
| Live delivery to sentry.io | `lab10_live_check.py send` with the real DSN | **8/8 accepted (HTTP 200)**, Section 4.5 |
| Events visible and grouped in the dashboard | screenshots S3–S6 | **7 issues for 8 events** (E5 and B1 grouped); breadcrumb and tag panels not yet screenshotted |

Mocked and in-memory tests prove what the SDK *builds and hands to the transport*. The live send proves that Sentry accepted each event. Screenshots S1–S6 show how the events appear in the dashboard.

---

## 10. Conclusion
Sentry was integrated into the Microblog application factory through one isolated module, configured entirely from environment variables, with privacy-conscious defaults and a lab-only, flag-gated set of error routes. Five distinct runtime-error scenarios, request breadcrumbs, user context and two custom tagged events were implemented and verified with 20 new automated tests. The original 13 tests and the existing Flake8 results are unchanged. Runtime testing also uncovered and fixed a genuine input-validation defect in `/translate` that the Lab 9 static tools had rated as clean, which illustrates why static analysis and runtime monitoring are complementary. All eight live events (five runtime errors, two custom events and a logged-in breadcrumb event) were delivered to the real `microblog-lab10` Sentry project and accepted with HTTP 200. The Sentry dashboard shows them as seven issues, `MICROBLOG-LAB10-1` to `-7`.

---

## Appendices

### Appendix A – Files created and modified

| File | Status | Purpose |
|---|---|---|
| `app/monitoring.py` | new | Sentry initialisation, breadcrumbs and user context, custom events |
| `app/lab10.py` | new | Lab-only error-scenario routes |
| `test_lab10_sentry.py` | new | 20 tests with an in-memory Sentry transport |
| `pytest.ini` | new | Lets plain `pytest` collect both test files |
| `config.py` | modified | Sentry and lab-flag settings |
| `app/__init__.py` | modified | Calls Sentry init and context; flag-gated blueprint |
| `app/auth/routes.py` | modified | Invalid-login custom event |
| `app/main/routes.py` | modified | Suspicious-parameter event; `/translate` fix |
| `tests.py` | modified | `SENTRY_DSN = None` in `TestConfig` |
| `requirements.txt` | modified | `sentry-sdk==3.1.0` |
| `.gitignore` | modified | `.env`, `.env.local`, `.venv` |
| `scripts/build_lab10_report.py` | new | Builds the Word version of this report |
| `scripts/lab10_live_check.py` | new | Sends all scenario events to the real Sentry project and verifies them through the Sentry API (Appendix F) |

### Appendix B – Evidence files (`evidence/lab10/`)

| File | Content |
|---|---|
| `part1-pip-install.txt` | `pip install --upgrade sentry-sdk` output |
| `part1-sdk-version.txt` | Version checks (handout command failure + supported commands) |
| `part6-translate-keyerror-before-fix.txt` | `/translate` KeyError reproduced on the unmodified code; Lab 9 static-analysis lines |
| `local-sdk-event-summaries.txt` | Every scenario's event as built by the SDK (in-memory, not sent) |
| `live-run-routes.txt`, `live-server-flag-*.log` | Live `flask run` HTTP statuses with the flag on and off; rollback check |
| `db-upgrade.txt` | `flask db upgrade` output (new local `app.db`) |
| `tests-pytest.txt`, `tests-lab9-suite.txt` | Test outputs |
| `lint-flake8.txt`, `lint-pylint-lab10-modules.txt` | Lint outputs |
| `git-diff-check.txt`, `git-status-before.txt`, `git-status-after.txt` | Repository state |
| `secret-scan.txt` | DSN scan and `.gitignore` checks |
| `screenshots/README.md` | Where to save screenshots S1–S7 |
| `live-send.txt`, `live-events.json` | Live send to the real Sentry project: event IDs, timestamps, ingest status (8/8 HTTP 200) |
| `live-verification.txt` | Produced by `lab10_live_check.py verify` (not generated; needs a Sentry auth token) |

### Appendix C – Screenshot checklist

Screenshots are saved in `evidence/lab10/screenshots/` under the file names below. The Word build embeds each one automatically at its placeholder.

| ID | File | Where in Sentry | Report section | Status |
|---|---|---|---|---|
| S1 | `S1_sentry_project.png` | Projects → `microblog-lab10` | 2.1 | pending (project Issues feed shown in S4) |
| S2 | `S2_sdk_version.png` | Codespace terminal | 2.3 | pending (terminal output in `part1-sdk-version.txt`) |
| S3 | `S3_zero_division_event.png` | Issue LAB10-7 | 3.2 | **captured** (stack trace and method below the visible area) |
| S4 | `S4_sentry_events_list.png`, `S4b_keyerror_issue.png`, `S4c_integrityerror_issue.png`, `S4d_custom_error_issue.png` | Issues feed; issues LAB10-2, -4, -3 | 4.5 | **captured** |
| S5 | `S5_attributeerror_user_context.png` | Issue LAB10-1, event d53b25d9 | 5.2 | user context **captured**; expanded breadcrumbs pending |
| S6 | `S6_invalid_login_event.png`, `S6b_suspicious_page_event.png` | Issues LAB10-5, LAB10-6 | 6.2 | events **captured**; Tags panel pending |
| S7 | `S7_slack.png` (optional) | Settings → Integrations → Slack; Slack channel | Appendix D | optional |

### Appendix D – Optional extension: Slack notifications
Connecting Slack requires browser authentication and workspace approval, so it was left to the student.
1. In Sentry: **Settings → Integrations → Slack → Add Workspace**, then authorise the workspace in the browser.
2. Make sure the target channel exists (for example `#microblog-alerts`). For private channels, invite the Sentry app with `/invite @Sentry`.
3. **Alerts → Create Alert → Issues**, project `microblog-lab10`, environment `lab`.
   - *When:* "Number of events in an issue is more than **5** in **10 minutes**".
   - *Then:* "Send a Slack notification to workspace … channel `#microblog-alerts`".
   - Name it `Lab10 – frequent errors` and save.
4. Trigger the rule by opening `/sentry-debug` 6 or more times within 10 minutes. In a Codespace terminal: `for i in $(seq 7); do curl -s -o /dev/null http://127.0.0.1:5000/sentry-debug; done`.
5. Capture **S7**: the Slack integration settings page and the Slack message that Sentry posts.

### Appendix E – How to run the lab end-to-end
```bash
cd /workspaces/microblog-swMaintenance-lab9
source .venv/bin/activate
flask db upgrade                                   # first run only
echo 'SENTRY_DSN=<your DSN>' >> .env               # .env is git-ignored
LAB10_ENABLE_TEST_ROUTES=1 flask run               # Codespaces forwards port 5000
# Browser: /sentry-debug, /lab10/missing-field, /lab10/integrity-error,
#          /lab10/custom-error, /lab10/post/999999,
#          /auth/login with a wrong password, and (after logging in) /explore?page=-1
```
Register a user first via `/auth/register` for the logged-in scenarios.

### Appendix F – Live delivery and verification tool
`scripts/lab10_live_check.py` reproduces every scenario in a single command, against the real Sentry project.

```bash
python scripts/lab10_live_check.py send     # requires SENTRY_DSN
python scripts/lab10_live_check.py verify   # requires SENTRY_AUTH_TOKEN and SENTRY_ORG
```

**`send`** runs scenarios E1–E5, custom events C1–C2 and a logged-in breadcrumb event B1 through the real application code and the real SDK HTTP transport.
- It uses a temporary SQLite database, so `app.db` is not modified.
- The test account's password is random and is never printed.
- For each event it records the event ID, the timestamp, the response status and the HTTP status that Sentry's ingest endpoint returned (HTTP 200 = accepted).
- Output goes to `evidence/lab10/live-send.txt` and `live-events.json`.

**`verify`** reads every recorded event back through the Sentry REST API, using a read-only token (`project:read`, `event:read`). For each event it records the issue ID, the creation and reception times, the request, the top in-app frame, the user, the tags and the breadcrumbs, in `evidence/lab10/live-verification.txt`. This confirms delivery from Sentry's side.

The tool was tested against an unreachable placeholder DSN. It correctly reported all 8 events as `send failed (network error)` and exited with an error, so it does not report delivery that did not happen. Those dry-run outputs were deleted.

**Status:**
- `send` was run against the real project on 16 December 2026 at 21:07 UTC, with the DSN read from the git-ignored `.env` file. All 8 events were accepted (HTTP 200); see Section 4.5.
- `verify` has not been run, because no Sentry auth token was available. Dashboard confirmation therefore relies on screenshots S1–S6.
