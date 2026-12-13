# Lab 9 screenshot checklist

No screenshots are fabricated. Capture each file in VS Code/SonarQube/Jenkins
at the indicated location. Missing files are intentionally represented as
missing in the DOCX report.

| Exact filename | Capture | Where |
|---|---|---|
| `p1-radon-cc.png` | Radon CC output and highest-complexity function | Terminal after `radon cc app -s -a` |
| `p1-radon-mi.png` | Radon MI output | Terminal after `radon mi app -s` |
| `p2-flake8.png` | Flake8 findings | Terminal after `flake8 app` |
| `p2-pylint.png` | Pylint score | Terminal after `pylint app --score=y` |
| `p3-before.png` | Original complex function | VS Code source view |
| `p3-after.png` | Refactored function | VS Code source view |
| `p3-radon-after.png` | Refactored CC | Terminal/IDE Radon output |
| `p4-sonar-before-11.png` | Initial 11 server issues | SonarQube project Issues page |
| `p4-sonar-after-4.png` | Four S4502 issues before triage | SonarQube project Issues page |
| `p7-bug-panel.png` | Bug issue/category evidence | SonarQube Issues page filtered to Bugs |
| `p7-vuln-panel.png` | Vulnerability issue/category evidence | SonarQube Issues page filtered to Vulnerabilities |
| `p7-smell-panel.png` | Code smell issue/category evidence | SonarQube Issues page filtered to Code Smells |
| `p8-settings.png` | Project rule settings | VS Code settings and `.sonarlint/settings.json` |
| `p9-nosonar.png` | Narrow NOSONAR suppression | VS Code at `app/models.py:141` |
| `p9-false-positive.png` | S4502 false-positive decision | SonarQube issue resolution dialog |
| `p10-hotspot-s4790.png` | S4790 hotspot review | SonarQube Security Hotspots |
| `p5-connected.png` | Connected Mode binding | SonarQube for IDE status/settings |
| `p5-synced.png` | Synchronized profile | SonarQube for IDE rules/profile |
| `p11-profile.png` | Profile name and active rule count | SonarQube profile page/API result |
| `p11-rule-change.png` | Server rule change, e.g. Magic numbers | SonarQube quality profile |
| `p12-sonarlint.png` | Demo smell in IDE | SonarQube for IDE Problems |
| `p12-sonarqube.png` | Demo issue on server | SonarQube project Issues page |
| `p12-jenkins-fail.png` | Failed quality gate | Jenkins build/quality gate |
| `p12-jenkins-pass.png` | Passing quality gate after fix | Jenkins build/quality gate |

## Ready-to-run terminal commands

```bash
PYTHONPATH="$PWD/.venv/lib/python3.12/site-packages" /usr/bin/python3.12 scripts/build_report.py
PYTHONPATH="$PWD/.venv/lib/python3.12/site-packages" /usr/bin/python3.12 -m radon cc app -s -a
PYTHONPATH="$PWD/.venv/lib/python3.12/site-packages" /usr/bin/python3.12 -m radon mi app -s
PYTHONPATH="$PWD/.venv/lib/python3.12/site-packages" /usr/bin/python3.12 -m flake8 app
PYTHONPATH="$PWD/.venv/lib/python3.12/site-packages" /usr/bin/python3.12 -m pylint app --score=y
PYTHONPATH="$PWD/.venv/lib/python3.12/site-packages" /usr/bin/python3.12 -m pytest -q tests.py
```
