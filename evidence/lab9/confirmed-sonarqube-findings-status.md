# Confirmed SonarQube finding status

Rule IDs/severities below come from the supplied SonarQube findings. The
available IDE Problems payload supplied messages but did not expose IDs or
severity metadata.

| Finding | Original location supplied | Correction/status | Verification |
|---|---|---|---|
| python:S4502 | `app/__init__.py:71`, High; later two API warnings were supplied | Global CSRF middleware, token-bearing translation, POST logout, and individual stateless API exemptions. Original factory/logout locations no longer appear; current IDE output still flags four `@csrf.exempt` API handlers. | Not fully resolved; retain as justified pending Connected Mode review. |
| python:S4790 | `app/models.py:141`, High | No code change. MD5 remains only for Gravatar-compatible avatar URL generation. | Current IDE output still reports the hashing warning; accepted context requires review. |
| python:S1192 (three findings) | Files supplied: `app/auth/routes.py`, `app/main/routes.py`; exact Sonar line locations not available | Extracted endpoint constants while preserving exact route names and redirects. | Current repository-wide IDE Problems output contains no S1192 message; treated as resolved by available output. |

No additional SonarQube findings are inferred from Pylint, Flake8, or manual
review. The raw current Problems output is in
[sonarqube-ide-problems.txt](sonarqube-ide-problems.txt).
