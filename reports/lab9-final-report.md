# SWAPD 451 Lab 9 — Final Consolidated Report

## Part 1 — Baseline

The baseline had 4 passing tests, average CC 2.2991, average MI 69.52,
14 Flake8 findings, and Pylint 7.67/10. Evidence is in
[evidence/baseline](../evidence/baseline).

## Part 2 — Refactoring

`create_app` in [app/__init__.py](../app/__init__.py) was refactored from CC
10 to CC 2 using extraction, variable cleanup, renaming, and documentation.

| Check | Result |
|---|---:|
| Flake8 baseline | 14 findings |
| Flake8 current | 12 findings |
| Pylint baseline | 7.67/10 |
| Pylint current | 7.76/10 |

Linting matters because it exposes style, maintainability, and defect-risk
patterns before they become runtime failures; using both tools gives broader
coverage than either tool alone.

## Part 3 — Quality analysis

Radon, Flake8, Pylint, and Pytest reports were created and preserved in the
Stage 1 and Stage 2 evidence directories.

## Part 4 — SonarLint findings and fixes

The live Problems query analyzed **53 files** across application Python,
templates, migrations, tests, configuration, Dockerfile, and the available
repository entry points. Before the latest suppression it returned five
findings: four S4502 API CSRF exemption warnings and one S4790 Gravatar MD5
warning. After the narrow `# NOSONAR` suppression, four S4502 warnings remain;
no S1192 warning is present.

| Rule | File/line | Type/severity | Current state |
|---|---|---|---|
| S4502 | `app/api/tokens.py:7` | Security / supplied High | Remains; stateless Basic-auth token issuance. |
| S4502 | `app/api/tokens.py:16` | Security / supplied High | Remains; stateless token revocation. |
| S4502 | `app/api/users.py:46` | Security / supplied High | Remains; public JSON account creation. |
| S4502 | `app/api/users.py:66` | Security / supplied High | Remains; token-authenticated user update. |

| Server scan state | Count |
|---|---:|
| Initial scan | 11 |
| After repository fixes | 4 |
| After S4502 triage as false positive | 0 reported issues |

Three S1192 findings were previously fixed, and S4790 was narrowly suppressed
with its compatibility justification. Thus **four confirmed findings are
addressed**, not ten. No Pylint/Flake8 finding was counted as SonarLint.
The full inventory and raw result are in
[part4-full-inventory.txt](../evidence/lab9/part4-full-inventory.txt) and
[part4-current-problems-after-suppression.txt](../evidence/lab9/part4-current-problems-after-suppression.txt).

No extra Connected Mode findings can be listed without the server quality
profile output. The required next action is to sync the server profile and
record any newly returned rules, descriptions, types, and severities.

The local SonarQube server later reported seven targeted findings. Five were
fixed safely: Docker S6471, Web S5256 twice, PageWithoutTitleCheck, and Web
S5254. The two S6663 reports in `app/errors/handlers.py:8-9` were refactored
to `MIMEAccept.best_match(...)` with an empty-header fallback that preserves
the original tie behavior. S6663 was a Sonar false positive, but the code was
refactored anyway for idiomatic code. The resulting total is **10 addressed
items**: 3 S1192 fixes, 5 genuine server fixes, and 2 S6663 refactorings.
The exact server finding details and outputs are in
[server-fixes-evidence](../evidence/lab9/server-fixes-summary.md).

Part 8 rule customization was then applied. S3776 was changed from off to on
with threshold 8, and S1135, S125, S107, S100, S116, S117, S1481, S1172,
S5754, S1066, and S1192 were set to on in both configuration files. The lab
example turns S3776 off, but this run deliberately enables it to make the
threshold-8 experiment observable. The post-customization query still
returned exactly **4 findings**, all S4502; no requested extra rule produced a
finding. The accessible extension metadata does not expose a rule catalog or
version, so availability was checked only through the IDE Problems response.

## Part 5 — Connected Mode

The repository is prepared for the existing IDE connection. Manual binding,
profile synchronization, and screenshot evidence remain required.

**SCREENSHOT Lab 9.pdf NEEDED: connected project and synchronized profile.**

## Part 6 — Improvement summary

Current tests remain at 13 passing. Current Pylint is 7.76/10; Flake8 reports
12 findings; average CC is 2.3056 after the S6663 refactor. Maintainability and readability improved
through lower target complexity, named endpoint constants, explicit CSRF
boundaries, and regression tests. Extensibility improved because new browser
mutations inherit CSRF protection. Defect risk decreased for CSRF/logout
regressions, while fallback-secret and task/translation candidates remain.

## Part 7 — Issue types

| Type | File | Line | Description | Why it matters | Fix proposal |
|---|---|---:|---|---|---|
| Bug | `app/errors/handlers.py` | 8 | `python:S6663` flagged string-key access on `MIMEAccept`. | Incorrect indexing guidance could obscure content-negotiation behavior. | Refactor to `best_match()` while preserving empty-header and tie behavior. |
| Bug | `app/errors/handlers.py` | 9 | Second line of the same `python:S6663` report. | The original comparison was less idiomatic and triggered the analyzer. | Use the same `best_match()` refactoring; S6663 was a Sonar false positive in this context. |
| Bug | `app/templates/_post.html` | 1 | `Web:S5256` reported a table without header cells. | Assistive technology cannot identify table columns reliably. | Add visually hidden scoped `<th>` headers. |
| Bug | `app/templates/user.html` | 4 | `Web:S5256` reported a table without header cells. | The profile table lacks semantic column headings. | Add visually hidden scoped `<th>` headers. |
| Bug | `app/templates/email/reset_password.html` | 2 | `Web:PageWithoutTitleCheck` reported a missing title. | The document has no meaningful browser/document title. | Add a translated `<title>`. |
| Bug | `app/templates/email/reset_password.html` | 2 | `Web:S5254` reported missing language metadata. | Screen readers cannot reliably determine document language. | Add `lang="en"` and charset metadata. |
| Vulnerability | `Dockerfile` | 1 | `docker:S6471` reported root container execution. | A container compromise could grant root privileges. | Create/chown a non-root user and add `USER microblog`. |
| Vulnerability | `app/api/tokens.py` | 7, 16 | `python:S4502` flags CSRF exemptions on token API handlers. | Broad exemptions can enable browser-session CSRF. | Keep exemptions individual and require stateless authentication; triage as false positive. |
| Vulnerability | `app/api/users.py` | 46, 66 | `python:S4502` flags CSRF exemptions on public/token-authenticated API handlers. | Browser-session state must not be trusted by API mutations. | Preserve stateless/public boundaries and triage as false positive. |
| Code smell | `app/auth/routes.py` (original) | 17 | `python:S1192` duplicated `main.index` literal. | Repeated endpoint strings increase drift risk. | Use `MAIN_INDEX_ENDPOINT`. |
| Code smell | `app/auth/routes.py` (original) | 24 | `python:S1192` duplicated `auth.login` literal. | Repeated login endpoint strings reduce consistency. | Use `AUTH_LOGIN_ENDPOINT`. |
| Code smell | `app/main/routes.py` (original) | 40 | `python:S1192` duplicated `main.index` literal. | Route changes would require multiple edits. | Use `MAIN_INDEX_ENDPOINT`. |

S6663 was a Sonar false positive that was refactored anyway for idiomatic
code. The original S1192 locations are taken from `HEAD` and the preserved
Stage 3 source evidence; the literals no longer appear at those lines after
the fixes.

## Part 8 — Rule configuration

The requested [.sonarlint/settings.json](../.sonarlint/settings.json) and
[.vscode/settings.json](../.vscode/settings.json) were created. Security rules
S4502 and S4790 remain enabled; S3776 is on with threshold 8, despite the lab
example showing it off, because the goal here is to surface additional real
findings. The requested maintainability rules are also on. The `.sonarlint`
file still requires IDE validation because the extension version/schema was
not exposed.

## Part 9 — Suppression

The Gravatar MD5 line uses the Python analyzer’s `# NOSONAR` mechanism. The
lab’s `# sonar-ignore` example is not valid for SonarLint Python. The
suppression is line-scoped, does not alter the digest, and preserves external
Gravatar compatibility. The before/after Problems results are in
[part4-current-problems-after-suppression.txt](../evidence/lab9/part4-current-problems-after-suppression.txt).
Exact line: `app/models.py:141`. One-line revert: remove the trailing
`# NOSONAR` comment from that line, then rerun the IDE analysis.
No second non-hotspot SonarLint finding exists in the full 53-file result, so
no additional suppression was added.

## Part 10 — Security hotspots

S4790 has low practical risk in this context because the digest is an avatar
identifier, but high risk if reused for authentication; keep it isolated and
review the hotspot. S4502 has high potential impact if a browser-session route
is exempted, but the four current handlers are stateless/public or
Basic/token-authenticated; keep exemptions individual and review them in
Connected Mode.

S4502 false-positive justification: These four exemptions apply only to
stateless/public API operations and do not trust Flask-Login session cookies.
Basic or token authentication remains enforced where required, so browser
session CSRF is not the authentication mechanism for these handlers.

**SCREENSHOT NEEDED: temporarily remove `# NOSONAR` at
`app/models.py:141`, run analysis, and capture S4790; restore the comment with
`# NOSONAR` after capture.**

**SCREENSHOT Lab 9.pdf NEEDED: hotspot review decisions for S4790 and S4502.**

## Part 11 — Connected Mode deep dive

The saved API evidence identifies the Python profile as **Sonar way core** with
**235 active rules** and 0 active deprecated rules. This count was verified
against `activeRuleCount: 235` in [part11-profile.txt](../evidence/lab9/part11-profile.txt).
The saved S4502 description is **“CSRF protections should not be disabled”**;
its rule metadata classifies it as a Python vulnerability with HIGH impact and
explains that bypassing CSRF can cause an authenticated browser to perform
unintended state-changing requests. No new server change was made. The
profile evidence also records the API response for the rule description.
After the user supplies `$TOKEN` if a fresh API refresh is required, record a
second rule description, then change a server rule such as Magic numbers,
re-sync, and capture the before/after profile.
Team-wide synchronization matters because it keeps local feedback and CI
quality gates aligned.

**SCREENSHOT NEEDED: `p11-profile.png` and `p11-rule-change.png`.**

## Part 12 — SonarLint, SonarQube, and Jenkins gate

Manual server-rule and Jenkins quality-gate instructions are in
[lab9-parts-5-11-12-instructions.md](lab9-parts-5-11-12-instructions.md).
The Jenkins pipeline is prepared in [Jenkinsfile](../Jenkinsfile), and the
unapplied smell/fix patches and exact commands are in
[part12-demo](../evidence/lab9/part12-demo). No demo patch was applied and no
commit was made.

**SCREENSHOT NEEDED: `p12-sonarlint.png`, `p12-sonarqube.png`,
`p12-jenkins-fail.png`, and `p12-jenkins-pass.png`.**

## Manual steps remaining

1. Validate the connected project, profile, and `.sonarlint/settings.json` in
   VS Code.
2. Capture the required Problems, rule-profile, hotspot, and Jenkins
   screenshots.
3. Perform the Part 11 server rule demonstration.
4. Apply/revert the Part 12 demo patch in a separate branch and record the
   Jenkins gate transitions.

Rescan command (keep the token out of shell history where possible):

```bash
PYTHONPATH="$PWD/.venv/lib/python3.12/site-packages" pysonar \
  --sonar-host-url http://localhost:9000 \
  --sonar-project-key microblog \
  --token "$SONAR_TOKEN" \
  -Dsonar.sources=app,migrations \
  -Dsonar.tests=tests.py
```
