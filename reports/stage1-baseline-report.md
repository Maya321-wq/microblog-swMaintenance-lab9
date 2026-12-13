# Stage 1 Baseline Report

## Scope

This report records the unmodified baseline of `Maya321-wq/microblog-swMaintenance-lab9` before any refactoring. No application source files were changed.

## Repository and environment

- Repository: `Maya321-wq/microblog-swMaintenance-lab9`
- Workspace: `/workspaces/microblog-swMaintenance-lab9`
- Branch at baseline: `main` (`origin/main`)
- Application language: Python/Flask
- Requested environment: Python 3.12.16 with the existing `.venv`
- Runtime used for reproducible execution: `/usr/bin/python3.12`, Python 3.12.3
- Existing packages were reused from `.venv/lib/python3.12/site-packages`; no dependencies were installed.
- Installed tool versions observed: Flask 3.0.0, pytest 9.2.0, Radon 6.0.1, Flake8 7.5.0, Pylint 4.2.0.

The `.venv/bin` launchers currently point to `/home/codespace/.local/share/uv/python/cpython-3.12-linux-x86_64-gnu/bin/python3.12`, which is absent. Therefore direct `.venv/bin/*` execution fails before startup. The existing site-packages and a system Python 3.12.3 interpreter were used through `PYTHONPATH`; this is documented in [commands.txt](../evidence/baseline/commands.txt) and [environment.txt](../evidence/baseline/environment.txt). This interpreter/version discrepancy is an environment issue, not an application test failure.

## Application architecture

The application is a Flask microblog based on the Flask Mega-Tutorial structure:

- `app/__init__.py` provides the application factory and initializes SQLAlchemy, migrations, login, mail, Moment, Babel, Elasticsearch, Redis, and RQ.
- `app/main/` contains the primary web routes and WTForms for timelines, profiles, follows, messages, search, translation, notifications, and post export.
- `app/auth/` contains login, registration, password-reset routes, forms, and email support.
- `app/api/` exposes token-authenticated JSON endpoints for users, followers, following, posts, and tokens.
- `app/models.py` contains the SQLAlchemy domain model, relationships, pagination mixin, search hooks, tokens, notifications, messages, and task records.
- `app/errors/` contains web/API error handlers; `app/cli.py` contains CLI commands.
- `app/search.py`, `app/translate.py`, `app/email.py`, and `app/tasks.py` integrate Elasticsearch, Microsoft Translator, email, and RQ background jobs.
- `app/templates/` and `app/static/` provide the server-rendered UI assets.
- `migrations/` contains Alembic/Flask-Migrate database history.
- `tests.py` is a `unittest.TestCase` suite discovered and run successfully by pytest.

## Test execution

Command:

```text
PYTHONPATH="$PWD/.venv/lib/python3.12/site-packages" /usr/bin/python3.12 -m pytest -q tests.py
```

Result: **4 passed, 0 failed, 0 skipped** in 1.97 seconds. The tests cover password hashing, avatar generation, follow/unfollow behavior, and followed-post ordering. There are no pre-existing test failures to explain. The test output is preserved in [tests.txt](../evidence/baseline/tests.txt), with status 0 in [tests.exit](../evidence/baseline/tests.exit).

## Complexity metrics

Radon command: `radon cc app -s -a`.

- 107 functions, methods, and classes analyzed.
- Average cyclomatic complexity: **2.30 (A)**.
- Highest result: `create_app` in `app/__init__.py`, **10 (B)**.
- Other B-rated results: `User.from_dict`/`SearchableMixin.after_commit` at 7, `update_user` at 8, `login` at 7, and `create_user` at 6.
- All remaining analyzed blocks were A-rated.

The overall average is low, but the B-rated functions identify concentrated branching and integration logic worth reviewing. The application factory and API/auth flows are the most evident complexity candidates. Full output is in [radon-cc.txt](../evidence/baseline/radon-cc.txt).

## Maintainability metrics

Radon command: `radon mi app -s`.

- 21 Python files analyzed.
- File-level MI average: **69.52**.
- Range: **20.07 to 100.00**.
- Lowest file: `app/models.py`, **20.07**.
- Other lower values: `app/main/routes.py`, **31.03**; `app/__init__.py`, **45.93**; `app/auth/routes.py`, **43.75**; and `app/api/users.py`, **42.88**.
- Radon classified every file as grade A, but the wide numerical range shows that the grade alone hides hotspots.

The lower MI in `models.py` reflects its size and broad domain responsibility. The route and factory modules also combine multiple concerns and are likely refactoring candidates. Full output is in [radon-mi.txt](../evidence/baseline/radon-mi.txt).

## Raw metrics

Radon raw metrics for `app/` report **1,259 LOC**, **1,046 SLOC**, **903 logical LOC**, **209 blank lines**, and only **4 single-line comments** across the analyzed source. No multi-line comments were reported. The low comment count is a documentation/readability consideration, particularly for model and integration code; it is not itself a reason to alter behavior. Full output is in [radon-raw.txt](../evidence/baseline/radon-raw.txt).

## Flake8 findings

Command: `flake8 app tests.py`. Flake8 returned exit status 1 with **14 findings**:

- 12 import-structure findings in package `__init__.py` files: expected registration imports are reported as unused (`F401`) and late (`E402`).
- 2 findings in `app/models.py`: comparisons to `False` are reported as `E712`.

The package initialization findings are related to Flask blueprint registration/import side effects. They should be evaluated carefully before changing imports. Full output is in [flake8.txt](../evidence/baseline/flake8.txt), with status 1 in [flake8.exit](../evidence/baseline/flake8.exit).

## Pylint findings

Command: `pylint app tests.py`. Pylint returned exit status 28 and rated the code **7.67/10**, below its default fail-under threshold of 10. The output contains **197 messages**: 145 convention (`C`), 26 refactor (`R`), and 26 warning (`W`) messages.

Important recurring findings include:

- Missing module, class, and function docstrings across most application modules.
- Import-outside-top-level and wrong-import-position messages caused by blueprint registration and import wiring.
- `app/models.py` has too many public methods, protected session attribute access, broad exception handling, and a lower-level complexity/maintainability hotspot.
- `app/main/routes.py` has repeated route-local names, unnecessary `else`/`elif` branches, and many undocumented handlers.
- `app/api/users.py` redefines the built-in name `id` and has branching in create/update operations.
- `app/translate.py` has no request timeout and uses older string formatting.
- `app/email.py` has too many function arguments; `app/tasks.py` catches a broad exception.
- Pylint reports cyclic imports while analyzing the package and test module; these are likely coupled to blueprint/model registration and should be validated before restructuring.

Full output is in [pylint.txt](../evidence/baseline/pylint.txt), with status 28 in [pylint.exit](../evidence/baseline/pylint.exit).

## Code smells and potential refactoring candidates

These are observations only; no refactoring was performed:

1. **Large, multi-responsibility model module:** `app/models.py` combines persistence models, search indexing hooks, API serialization, authentication tokens, notifications, and background tasks. It is the clearest MI hotspot.
2. **Application-factory concentration:** `create_app` initializes many extensions, integrations, blueprints, and logging paths in one function.
3. **Route-module concentration:** `app/main/routes.py` contains many unrelated user-facing workflows, with repeated pagination/redirect patterns.
4. **API validation duplication:** user creation and update paths repeat uniqueness checks and conditional validation.
5. **Import-side-effect coupling:** package `__init__.py` modules import route modules to register decorators, producing Flake8/Pylint import warnings and reported cycles.
6. **Integration robustness:** translation has no explicit HTTP timeout; task/email code uses broad exception handling and has several external-service responsibilities.
7. **Documentation gap:** the low Radon comment count and large number of Pylint docstring findings make public behavior harder to understand and maintain.

## Baseline summary

Functionally, the existing automated baseline is green: all four tests pass and no tests are skipped. Structurally, the code has low average cyclomatic complexity but has identifiable B-rated hotspots. Radon’s all-A MI grades should be read alongside the numerical range, especially the low score for `app/models.py` and the route/factory modules. Static analysis reports 14 Flake8 findings and a Pylint score of 7.67/10, dominated by missing documentation, import wiring, and maintainability warnings. These results establish the starting point for later maintenance work. Stage 1 is complete; no refactoring has been performed.
