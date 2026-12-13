# Local SonarQube server finding evidence

The scan metadata identified project `microblog` on local SonarQube. The server
was unavailable during the follow-up API query, so the supplied scan findings
and exact source locations are preserved here without inventing API output.

| Rule | Location | Result |
|---|---|---|
| docker:S6471 | Dockerfile:1 | Fixed: non-root `microblog` user, owned workdir, and `USER microblog`. |
| python:S6663 | app/errors/handlers.py:8 | Refactored to `best_match()` with empty-header fallback; false positive in context. |
| python:S6663 | app/errors/handlers.py:9 | Same multiline expression; refactored for idiomatic code. |
| Web:S5256 | app/templates/_post.html:1 | Fixed: scoped visually hidden table headers. |
| Web:S5256 | app/templates/user.html:4 | Fixed: scoped visually hidden table headers. |
| Web:PageWithoutTitleCheck | app/templates/email/reset_password.html:2 | Fixed: lang, charset, and title. |
| Web:S5254 | app/templates/email/reset_password.html:2 | Fixed: lang attribute and title metadata. |

Before targeted fixes: 7 supplied findings. After targeted fixes: all seven
targeted locations were addressed; the four S4502 findings from the earlier
analysis remain untouched. The two S6663 items are counted as refactorings,
not genuine defects, because they were false positives in this context.

Verification:

- `bash -n boot.sh`: passed.
- Docker static build check was attempted but Docker socket access was denied;
  no image build result is claimed.
- `pytest -q tests.py`: 13 passed.
- `flake8 app`: completed; existing findings remain.
- `pylint app --score=y`: 7.76/10.
- Radon CC average: 2.3056 (A); the small increase reflects the explicit
  empty-header behavior-preservation branch.
- `git diff --check`: clean.
