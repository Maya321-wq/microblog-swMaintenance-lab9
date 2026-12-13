# Part 12 demonstration steps

The demo smell is a direct `print()` call, intended to trigger Python S106
when that rule is active in the synchronized quality profile. It is not
applied to the current branch.

```bash
git checkout -b part12-demo
git apply evidence/lab9/part12-demo/smell.patch
git add app/auth/email.py
git commit -m "demo: introduce quality-gate smell"
git push -u origin part12-demo
```

Capture the SonarLint finding, the SonarQube issue, and the Jenkins failed
quality gate as `p12-sonarlint.png`, `p12-sonarqube.png`, and
`p12-jenkins-fail.png`.

```bash
git apply evidence/lab9/part12-demo/fix.patch
git add app/auth/email.py
git commit -m "fix: remove quality-gate demonstration smell"
git push
```

Capture the passing Jenkins gate as `p12-jenkins-pass.png`. Do not push the
demo branch until the instructor-approved demonstration is ready.
