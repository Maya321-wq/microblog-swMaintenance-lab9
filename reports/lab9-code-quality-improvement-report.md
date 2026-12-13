# Lab 9 Code Quality Improvement Report

## Scope and evidence status

This report consolidates the recorded Stage 1–3 evidence and the final
repository-wide IDE Problems query. It does not treat Pylint, Flake8, or
manual review as SonarQube findings.

## Complexity and maintainability

- Highest pre-refactoring function: `create_app` in [app/__init__.py](../app/__init__.py), CC **10 (B)**.
- After Stage 2 extraction: `create_app` CC **2 (A)**; the extracted logging helper is CC 9 (B).
- Current final project average CC: **2.2963 (A)** across 108 blocks.
- Stage 1 average MI: **69.52**.
- Stage 2 after refactoring average MI: **69.56**.
- Current final average MI: **69.49**.
- Current lowest file MI: [app/models.py](../app/models.py), **20.31**.

The target function’s direct complexity reduction is substantial. The small
current MI decrease reflects added CSRF middleware, explicit API boundaries,
logout handling, constants, and regression tests; it is not claimed as a
maintainability metric improvement.

## Pylint comparison

| State | Score |
|---|---:|
| Stage 1 baseline (`app` + tests) | 7.67/10 |
| Stage 2 app-only comparison | 7.56/10 |
| Stage 3 after supplementary fixes | 7.73/10 |
| Current final app-only run | **7.76/10** |

The current run has 175 Pylint messages. The remaining findings are primarily
documentation, import wiring, broad exception handling, and model-size issues.

## Confirmed SonarQube findings fixed

The supplied SonarQube findings were S4502, S4790, and three S1192 findings.

- **S1192:** endpoint constants were implemented in `app/auth/routes.py` and
  `app/main/routes.py`. The current IDE Problems query returned no S1192
  message. These are treated as resolved by the available analyzer output.
- **S4502:** browser/session routes are protected, logout is now POST-only,
  and API exemptions are narrowed to individual stateless handlers. The IDE
  still reports four CSRF exemption warnings, so S4502 is **not fully
  resolved**.
- **S4790:** the Gravatar MD5 warning remains intentionally present. It is not
  a security hash and was not changed.

Therefore, **four confirmed findings are addressed**: three S1192 findings
were fixed with constants and S4790 was narrowly suppressed on the justified
Gravatar compatibility line. This is not the same as fixing ten findings:
the four current S4502 warnings remain under review, and no additional genuine
SonarQube findings were available. The MD5 algorithm itself was not changed.

## Improvement assessment

- **Maintainability:** global CSRF initialization and explicit stateless API
  boundaries make authentication behavior easier to audit.
- **Readability:** endpoint constants, POST logout, named CSRF flow, and focused
  tests make route intent clearer.
- **Extensibility:** future browser mutations inherit CSRF protection; future
  stateless API mutations must opt into an explicit, reviewable exemption.
- **Defect risk:** CSRF regression tests cover missing/valid tokens, search,
  translation, logout, and API authentication. The predictable-secret and
  malformed-JSON risks documented in the deep dive remain unfixed.

## Limitations

No SonarQube Cloud Connected Mode project or binding exists in the repository,
and the shell has no scanner or project key. The available IDE Problems
integration exposes messages but not extension version, rule IDs, or
severity metadata. No screenshots were fabricated.
