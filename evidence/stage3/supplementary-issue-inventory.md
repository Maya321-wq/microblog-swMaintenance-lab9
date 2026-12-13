# Stage 3 issue inventory

SonarLint findings: **0 confirmed** because SonarLint/SonarQube for IDE was
not available in this environment. The following 13 issues are genuine
findings from the preserved Pylint/Flake8 outputs and are explicitly
supplementary, not SonarLint findings. Neither analyzer supplied a severity
field, so severity is recorded as “not provided”. Locations are from the
initial Stage 3 analysis before fixes.

| # | Category | File:line | Supplementary rule | Severity | Analyzer explanation | Correction |
|---:|---|---|---|---|---|---|
| 1 | Code smell | `app/models.py:26` | Pylint C0200 | Not provided | Iterating over `range(len(ids))` is less clear than directly enumerating the values. | Use `enumerate(ids)`. |
| 2 | Style | `app/models.py:132` | Pylint C0209 | Not provided | A regular string format can be expressed as an f-string. | Convert `User.__repr__` to an f-string. |
| 3 | Style | `app/models.py:300` | Pylint C0209 | Not provided | A regular string format can be expressed as an f-string. | Convert `Post.__repr__` to an f-string. |
| 4 | Style | `app/models.py:321` | Pylint C0209 | Not provided | A regular string format can be expressed as an f-string. | Convert `Message.__repr__` to an f-string. |
| 5 | Style | `app/models.py:218` | Flake8 E712 / Pylint C0121 | Not provided | Comparing a SQLAlchemy boolean expression with `False` using `==` is flagged as a singleton comparison/style issue. | Use SQLAlchemy’s `Task.complete.is_(False)`. |
| 6 | Style | `app/models.py:223` | Flake8 E712 / Pylint C0121 | Not provided | Same boolean comparison issue in the named-task query. | Use SQLAlchemy’s `Task.complete.is_(False)`. |
| 7 | Code smell | `app/models.py:167` | Pylint C0103 | Not provided | Local alias `Author` does not follow snake_case naming. | Rename to `author_alias`. |
| 8 | Code smell | `app/models.py:168` | Pylint C0103 | Not provided | Local alias `Follower` does not follow snake_case naming. | Rename to `follower_alias`. |
| 9 | Code smell | `app/models.py:189` | Pylint W0622 | Not provided | Local variable `id` shadows the Python built-in. | Rename to `user_id`. |
| 10 | Bug/reliability | `app/translate.py:14` | Pylint W3101 | Not provided | An HTTP request without a timeout can hang indefinitely. | Add a 10-second request timeout. |
| 11 | Style | `app/translate.py:16` | Pylint C0209 | Not provided | Regular string formatting can be expressed as an f-string. | Use an f-string for the translation URL. |
| 12 | Code smell | `app/cli.py:37` | Pylint W0622 | Not provided | CLI function `compile` shadows the Python built-in. | Rename the function to `compile_translations` while preserving the explicit CLI command name. |
| 13 | Code smell | `app/main/forms.py:47` | Pylint R1725 | Not provided | Python 3 permits `super()` without repeating the class and instance. | Use zero-argument `super()`. |

All 13 selected supplementary findings were corrected. The corresponding
initial analyzer output is preserved in [pylint-initial.txt](pylint-initial.txt)
and [flake8-initial.txt](flake8-initial.txt); final output is in
[pylint-final.txt](pylint-final.txt) and [flake8-final.txt](flake8-final.txt).
