# Lab 9 Suppression and Justification

## Candidate

- Rule: supplied `python:S4790`
- Location: [app/models.py:141](../app/models.py:141)
- Use: MD5 of normalized email solely for a Gravatar avatar URL.

## Decision

No suppression comment was added. The available analyzer integration did not
expose a verified Python-specific narrow suppression syntax or versioned rule
configuration. A generic `NOSONAR` comment would be unsupported by the
available evidence and would obscure the compatibility rationale.

The MD5 implementation remains unchanged because Gravatar-compatible avatar
URLs depend on this digest format. It is not used for password storage,
authentication, tokens, or integrity. The existing avatar regression test
continues to pass as part of the final 13-test suite.

## Residual risk

MD5 is unsuitable for security-sensitive hashing, and email-derived Gravatar
identifiers can be enumerated. The residual risk is limited to the external
avatar identifier use and is accepted only because replacing it would break
current URL compatibility. Connected Mode should record this as a narrowly
accepted contextual finding if the project policy requires it.
