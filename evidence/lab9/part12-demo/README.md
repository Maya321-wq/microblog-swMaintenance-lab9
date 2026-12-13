# Part 12 demonstration preparation

No deliberate smell was applied to application code. The following harmless
demo is prepared for the student to apply in a separate commit after the
current work is reviewed:

```diff
diff --git a/app/auth/email.py b/app/auth/email.py
@@
 def send_password_reset_email(user):
+    subject = 'Password Reset'
+    unused_demo_value = 'Part 12 demo'
     token = user.get_reset_password_token()
```

This introduces a local unused variable and can be detected by the configured
quality tools without changing the reset-token behavior. Apply it only for
the demonstration, run the analyzer and capture the failure screenshot, then
remove the two demo lines and run the analyzer again.

Suggested commands (do not run automatically):

```bash
git checkout -b lab9-part12-demo
git add app/auth/email.py && git commit -m "demo: introduce harmless quality smell"
# capture the failing quality-gate evidence
git revert <demo-commit>
# or remove the two demo lines, then commit the fix
git add app/auth/email.py && git commit -m "fix: remove demonstration quality smell"
```
