# Lab 9 Part 7 — Issue-Type Deep Dive

The live SonarQube for IDE result exposed security findings only. It exposed
no confirmed bug findings and no non-security code-smell findings. The table
therefore marks source-review candidates honestly rather than presenting them
as SonarQube findings.

| Type | File/line | Description | Why it matters | Proposal | Evidence |
|---|---|---|---|---|---|
| Bug candidate | `app/tasks.py:42` | Progress calculation divides by `total_posts`; an empty result set may cause division by zero. | A background export can fail for a user with no posts. | Handle zero posts explicitly and add an empty-export test. | Source review; not confirmed by SonarQube. |
| Bug candidate | `app/translate.py:21` | JSON response is indexed without validating the response shape. | A changed/malformed provider response can raise an unhandled exception. | Validate the expected keys and return the existing translation error. | Source review; not confirmed by SonarQube. |
| Vulnerability | `app/models.py:141` | MD5 is flagged by S4790. | MD5 is unsafe for security purposes, but here it is only a Gravatar identifier. | Preserve the algorithm for Gravatar compatibility; keep the narrow documented suppression and review hotspot status. | Confirmed IDE finding; context-dependent. |
| Vulnerability | `app/api/tokens.py:7,16` and `app/api/users.py:46,66` | S4502 flags individual CSRF exemptions. | A broad exemption could enable browser-session CSRF. | Keep exemptions individual and require Basic/token authentication; review in Connected Mode. | Confirmed IDE findings; justified design. |
| Vulnerability | `Dockerfile:1` | S6471 reported the image ran as root. | A container compromise would provide root privileges. | Create `microblog`, chown the application tree, and set `USER microblog`. | Confirmed local SonarQube finding; fixed. |
| Code smell/accessibility | `app/templates/_post.html:1`, `app/templates/user.html:4` | S5256 reported tables without header cells. | Screen readers cannot reliably identify table columns. | Add visually hidden scoped `<th>` headers. | Confirmed local SonarQube findings; fixed. |
| Code smell/accessibility | `app/templates/email/reset_password.html:2` | PageWithoutTitleCheck and S5254 reported missing title/lang metadata. | Document structure and language are ambiguous to browsers and assistive tools. | Add `lang`, charset, and translated `<title>`. | Confirmed local SonarQube findings; fixed. |
| Reported rule / false positive | `app/errors/handlers.py:8-9` | S6663 flagged string indexing of `request.accept_mimetypes`. | The rule is intended for sequence indexes, but this Flask object is a string-keyed MIME mapping. | Refactor to `best_match()` while retaining the empty-header tie fallback. | Confirmed report; false positive in context, refactored anyway. |
| Code smell | `config.py:9` | Predictable fallback secret key. | Production sessions/CSRF tokens could be forgeable if deployment configuration is missing. | Fail startup in production when `SECRET_KEY` is absent; retain development fallback only for development. | Source review; not confirmed by SonarQube. |
| Code smell | `app/tasks.py:52` | Broad `except Exception`. | It can hide programming errors and make failures harder to diagnose. | Catch expected exceptions separately and preserve task failure state. | Source review; not confirmed by SonarQube. |

The requested minimum of two bugs is not available as confirmed analyzer
output; the two closest potential bugs are included and labeled honestly.
