# Lab 9 Stage 4 SonarQube Execution Report

## 1. Scope and authoritative requirements

The repository and accessible Codespaces filesystem were searched for the
original Lab 9 assignment. No authoritative assignment file was available;
only prior generated reports and the earlier setup guide were found. The
setup guide was not used as a substitute. This report records the Stage 4
work requested in the current task: use the existing SonarQube for IDE
integration, recheck known findings, review hotspot context, make only safe
necessary changes, and complete verification.

No installation, Connected Mode reconfiguration, Cloud project creation,
credential handling, commit, or push was performed.

## 2. Analysis performed

The existing IDE Problems integration was queried for the entire `app/`
directory. The raw result is preserved in
[current-problems.txt](../evidence/lab9/stage4/ide/current-problems.txt).
The API returned messages and locations but not rule metadata, severity,
extension version, quality profile, or screenshots. No screenshot is claimed.

## 3. Current findings and decisions

| Finding | Current result | Decision |
|---|---|---|
| S4502, `app/api/tokens.py:7,16` | Four current API exemption warnings include these two token handlers. | Remains as a justified review item. The handlers use Basic/token authentication and do not rely on Flask-Login cookies. Individual exemptions are narrower than a blueprint exemption. No safe additional code change identified. |
| S4502, `app/api/users.py:46,66` | Two current API exemption warnings. | Remains as a justified review item. POST user creation is public JSON account creation; PUT requires token authentication and matching user identity. Neither is browser-session authenticated. |
| S4790, `app/models.py:141` | MD5 warning remains. | Accepted as context-dependent for Gravatar-compatible avatar identification. It is not password, token, authentication, or integrity hashing. The algorithm must not change because the external URL contract would change. |
| S1192 | No message in the current Problems result. | Previously extracted endpoint constants are treated as resolved by the available analyzer output. |

The original S4502 factory/logout concerns are no longer reported. The four
remaining S4502 messages are not falsely marked fixed; they require human
review/acceptance in the connected SonarQube quality process.

## 4. API and hotspot review

The API audit confirms that unsafe API operations are limited to the four
individually exempted handlers above. Token issuance uses HTTP Basic
authentication; token revocation and user update use token authentication;
public account creation has no browser-session authentication. API read routes
are not exempted. No API mutation silently relies on Flask-Login session
cookies.

Hotspot candidates from the prior review remain candidates, not confirmed
vulnerabilities: fallback `SECRET_KEY` provisioning in `config.py`, outbound
translation credentials in `app/translate.py`, Redis configuration in
`app/__init__.py`, the Gravatar digest, and the stateless API exemptions.
The accessible Problems result did not expose a separate Security Hotspots
view, so no hotspot was marked reviewed or resolved.

## 5. Changes made in Stage 4

No application code was changed. The current source already contains the
focused Stage 3 corrections: global CSRF middleware, CSRF-bearing browser
requests, POST-only logout, individual API exemptions, and endpoint constants.
The Gravatar implementation was preserved exactly.

## 6. Verification

| Check | Result |
|---|---|
| `pytest -q tests.py` | 13 passed, exit 0 |
| `flake8 app` | 12 existing findings, exit 1 |
| `pylint app --score=y` | 7.76/10, exit 28 |
| `radon cc app -s -a` | average 2.2963 (A), exit 0 |
| `radon mi app -s` | completed, exit 0 |
| `radon raw app -s` | completed, exit 0 |
| `git diff --check` | clean, exit 0 |

Raw outputs and exit codes are in
[final-verification](../evidence/lab9/stage4/final-verification).

Compared with the preserved earlier measurements: tests increased from 4 to
13 passing tests; Flake8 findings decreased from 14 at Stage 1 to 12 current;
Pylint increased from 7.67/10 to 7.76/10; average Radon CC changed from 2.2991
to 2.2963; and average MI changed from 69.52 to 69.49. The MI decrease is
not claimed as an improvement and reflects the accumulated security plumbing
and regression tests. The Stage 2 direct target improvement remains intact:
`create_app` changed from CC 10 to CC 2.

## 7. Completion assessment

The current IDE evidence confirms three S1192 resolutions and five remaining
messages: four justified S4502 API exemption warnings and one context-dependent
S4790 warning. The assignment target of fixing ten confirmed SonarQube issues
cannot be claimed: only three confirmed S1192 issues are evidenced as fixed,
and the live integration does not provide ten distinct confirmed issues.
Pylint, Flake8, and manual review findings were not substituted for SonarQube
findings.

The earlier setup guide should not be read as proof of Connected Mode. A
manual IDE review is still required for hotspot status, quality profile,
binding/version metadata, and acceptance of the four S4502 exemptions and
Gravatar S4790. No application change is recommended before that review.
