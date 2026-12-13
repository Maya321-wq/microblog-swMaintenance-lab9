# Lab 9 Issue-Type Deep Dive

Locations and snippets are preserved under
[evidence/lab9/issue-deep-dive](../evidence/lab9/issue-deep-dive). Only the
items explicitly marked IDE-confirmed are based on the available IDE Problems
output; the remaining items are source-code review observations.

## Bugs or potential bugs

### 1. Malformed JSON can cause an unhandled exception

- Category: Potential bug
- Location: [app/api/users.py:48](../app/api/users.py:48)
- Evidence: Source review
- Description: `request.get_json()` may return `None` or malformed data, after
  which membership tests and field access can raise `TypeError` or produce an
  uncontrolled error response.
- Why it matters: malformed external input should receive a controlled 400
  response rather than a 500 or traceback.
- Recommended correction: validate that the parsed body is a dictionary before
  checking required fields and return the existing `bad_request` response.
- Test: POST `/api/users` with no JSON body, invalid JSON, and incomplete JSON.

### 2. Translation response shape is trusted

- Category: Potential bug
- Location: [app/translate.py:19-21](../app/translate.py:19)
- Evidence: Source review
- Description: A successful HTTP status is followed by fixed indexing into
  `r.json()[0]['translations'][0]['text']` without validating JSON shape.
- Why it matters: an upstream contract/error-page change can produce
  `JSONDecodeError`, `KeyError`, or `IndexError` instead of a user-facing
  translation error.
- Recommended correction: validate the response shape and catch only the
  expected request/JSON exceptions, preserving the existing localized error
  response.
- Test: mock 200 responses with malformed JSON and missing translation fields.

## Security vulnerabilities or weaknesses

### 3. Stateless API CSRF exemptions require explicit review

- Category: Security weakness
- Locations: [app/api/tokens.py:7](../app/api/tokens.py:7),
  [app/api/tokens.py:16](../app/api/tokens.py:16),
  [app/api/users.py:46](../app/api/users.py:46),
  [app/api/users.py:66](../app/api/users.py:66)
- Evidence: **IDE-confirmed warning**, corresponding to supplied S4502.
- Description: These handlers use `@csrf.exempt`.
- Why it matters: an exemption can permit unsafe browser-session requests if
  an endpoint later begins relying on cookies or Flask-Login.
- Current assessment: all four handlers are currently stateless: Basic auth,
  bearer token auth, or public JSON account creation. The API blueprint-wide
  exemption was narrowed to these handlers.
- Recommended correction: retain only with Connected Mode review and tests
  enforcing the authentication boundary; never add browser-session state to
  these handlers without removing the exemption.

### 4. Predictable fallback Flask secret

- Category: Security weakness
- Location: [config.py:9](../config.py:9)
- Evidence: Source-code review; not confirmed by SonarQube.
- Description: If `SECRET_KEY` is absent, the application uses the public
  literal `you-will-never-guess`.
- Why it matters: Flask sessions and JWT reset tokens could be forged in a
  deployment that omits the environment variable.
- Recommended correction: fail fast outside testing when `SECRET_KEY` is
  missing, and require a securely provisioned deployment secret. Preserve a
  test-only configuration in tests.
- Residual status: not changed in this deliverable because deployment policy
  and migration impact require confirmation.

## Code smells

### 5. Broad exception handling in background export

- Category: Code smell
- Location: [app/tasks.py:52](../app/tasks.py:52)
- Evidence: Pylint/source review; not a SonarQube-confirmed finding.
- Description: `except Exception` catches all failures, logs them, and marks
  the task complete in the cleanup path.
- Why it matters: programming errors and infrastructure failures can be
  masked, and users may see a completed task after failure.
- Recommended correction: catch expected integration/database exceptions,
  preserve failure state, and log structured context.

### 6. User model has excessive responsibilities

- Category: Code smell
- Location: [app/models.py:98](../app/models.py:98)
- Evidence: Stage 1 MI **20.07** and Pylint model-size findings; not a direct
  SonarQube-confirmed finding.
- Description: `User` combines persistence, relationships, API serialization,
  token management, notifications, task scheduling, and feed queries.
- Why it matters: changes in authentication, API, or background tasks have a
  large coupling surface and are harder to test independently.
- Recommended correction: incrementally extract service/query objects while
  preserving model APIs and adding focused tests.

No changes were made for these six deep-dive items in this deliverable.
