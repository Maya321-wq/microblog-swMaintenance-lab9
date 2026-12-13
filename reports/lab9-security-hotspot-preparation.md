# Lab 9 Security Hotspot Preparation

No new security hotspot was invented or marked resolved. The following genuine
locations are candidates for Connected Mode review:

1. [config.py:9](../config.py:9) — predictable fallback `SECRET_KEY`.
   Review deployment secret provisioning, whether the fallback is reachable in
   production, and whether startup should fail when it is absent.
2. [app/models.py:141](../app/models.py:141) — MD5 used for Gravatar. Review
   the S4790 context, external compatibility, and project acceptance policy.
3. [app/api/users.py:46](../app/api/users.py:46) and
   [app/api/users.py:66](../app/api/users.py:66) — CSRF exemptions. Review
   whether public JSON creation and token-authenticated updates are genuinely
   stateless and whether the exemptions remain narrowly scoped.
4. [app/translate.py:11](../app/translate.py:11) — external API key placed in
   an outbound header. Review secret provisioning, logging behavior, and
   transport policy.
5. [app/__init__.py:86](../app/__init__.py:86) — Redis URL loaded from
   configuration. Review whether production credentials/TLS are required and
   whether connection errors expose sensitive information.

Connected Mode review should record the hotspot status, reviewer decision,
evidence, and any remediation. No hotspot screenshot or resolution is claimed
before Stage 4.
