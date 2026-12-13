# Stage 2 Refactoring Report

## 1. Selected function and justification

The selected target was `create_app` in [app/__init__.py](../app/__init__.py). Stage 1 Radon evidence identified it as the highest-complexity block in the project: CC **10 (B)**. The function also initializes every extension, registers all blueprints, configures external integrations, and configures production logging. This made it a meaningful and safe candidate for responsibility extraction without changing the application’s public factory interface. The module’s MI was 45.93, while `app/models.py` had the lowest file MI; the function-level complexity and concentrated responsibilities made `create_app` the more direct Stage 2 target.

The original function is preserved in [create_app_before.py.txt](../evidence/stage2/create_app_before.py.txt), and the refactored region is in [create_app_after.py.txt](../evidence/stage2/create_app_after.py.txt).

## 2. Original complexity

Before refactoring:

- `create_app`: **10 (B)**
- Project average: **2.2991 (A)** across 107 blocks
- `app/__init__.py` MI: **45.93 (A)**
- Project average MI: **69.52 (A)**

The original complexity came primarily from nested production logging branches for mail handlers, stdout logging, and rotating-file logging.

## 3. Refactoring operations performed

The complete operation list is recorded in [refactoring-operations.txt](../evidence/stage2/refactoring-operations.txt).

1. **Extract method:** moved production logging setup into `_configure_logging(app)`.
2. **Extract variable:** assigned the Elasticsearch configuration to `elasticsearch_url` before the conditional client construction.
3. **Rename symbols:** renamed `auth` to `mail_credentials` and `secure` to `mail_security`.
4. **Improve docstrings:** documented both `create_app` and `_configure_logging`.

No public interface, route registration, configuration key, branch condition, or business rule was changed.

## 4. How the code changed

`create_app` now performs application construction, extension initialization, integration setup, blueprint registration, and one call to `_configure_logging`. The extracted helper retains the original production-only guard and all original mail/stdout/file logger behavior. The named configuration variable and renamed mail locals make the setup easier to read without changing values or control flow.

## 5. Tests and behavior preservation

Environment verification is recorded in [environment-check.txt](../evidence/stage2/environment-check.txt). The existing `.venv/bin/python` remains unusable because its target interpreter is absent, so the existing Python 3.12.3 interpreter and installed site-packages were reused.

The baseline rerun before editing produced **4 passed, 0 failed, 0 skipped** in [tests-before.txt](../evidence/stage2/tests-before.txt). The post-refactoring suite produced **4 passed, 0 failed, 0 skipped** in [tests-after.txt](../evidence/stage2/tests-after.txt). Exit statuses are stored alongside each output. No tests were removed or suppressed.

## 6. Before-versus-after metrics

The comparison uses the committed `HEAD` source for “before” and the working-tree source for “after”, with the requested `app`-only scopes for Flake8 and Pylint.

| Metric | Before | After | Change |
|---|---:|---:|---:|
| `create_app` CC | 10 (B) | 2 (A) | **-8** |
| Extracted `_configure_logging` CC | — | 9 (B) | New focused helper |
| Radon average CC | 2.2991 | 2.2870 | **-0.0120** |
| Radon analyzed blocks | 107 | 108 | +1 helper |
| `app/__init__.py` MI | 45.93 | 46.68 | **+0.75** |
| Average file MI | 69.52 | 69.56 | **+0.04** |
| Total LOC | 1,259 | 1,266 | +7 |
| Total SLOC | 1,046 | 1,048 | +2 |
| Total logical LOC | 903 | 907 | +4 |
| Flake8 findings | 14 | 14 | unchanged |
| Pylint score (`app`) | 7.54/10 | 7.56/10 | **+0.02** |

Raw before/after outputs are in [evidence/stage2](../evidence/stage2): `radon-cc-before-app.txt`/`radon-cc-after.txt`, `radon-mi-before-app.txt`/`radon-mi-after.txt`, `radon-raw-before-app.txt`/`radon-raw-after.txt`, `flake8-before-app.txt`/`flake8-after.txt`, and `pylint-before-app.txt`/`pylint-after.txt`.

## 7. Refactoring with the greatest complexity reduction

The extract-method operation reduced `create_app` by **8 CC points**, from B-rated 10 to A-rated 2. It had the largest direct effect because all logging branches were moved behind one call site. The extracted helper remains complex because it still owns the same three logging modes, but the application factory is now easier to understand and reason about.

## 8. Readability and maintainability improvements

- The factory’s top-level flow is now sequential and focused on application assembly.
- Logging behavior has a named responsibility and a production-specific docstring.
- `elasticsearch_url`, `mail_credentials`, and `mail_security` communicate intent more clearly than repeated lookups and generic names.
- The module MI increased by 0.75, and the project-average MI increased by 0.04.
- Pylint improved slightly because the new functions have docstrings.

## 9. Remaining issues

- Flake8 remains at 14 findings, dominated by intentional blueprint-registration imports and two existing `E712` comparisons in [app/models.py](../app/models.py).
- Pylint still reports a 7.56/10 score and many existing documentation, import-wiring, model-size, naming, and warning findings.
- The extracted logging helper is still B-rated at CC 9; further decomposition could reduce it, but that would expand the change beyond this focused refactoring.
- Raw LOC increased slightly because extraction adds a helper boundary and docstrings; this is expected and did not indicate a behavior change.
- The `.venv` interpreter symlink remains broken and was intentionally not recreated or repaired.

## Conclusion

Stage 2 applied multiple meaningful refactorings to the highest-complexity application function, preserved the existing test behavior, and produced measurable improvements in target complexity, module MI, average MI, and Pylint score. No requirements, tests, or unrelated application files were modified. No commit, push, SonarLint, or SonarQube integration was performed.
