# Lab 9 SonarQube Rule Configuration Report

## Investigation

No `sonar-project.properties`, `.sonarlint` project configuration, project key,
or SonarQube Cloud binding was found. The shell has no scanner executable, and
the available IDE Problems payload does not expose the SonarQube-for-IDE
version or supported project settings schema. Evidence is in
[analyzer-availability.txt](../evidence/lab9/analyzer-availability.txt),
[config-inventory.txt](../evidence/lab9/config-inventory.txt), and
[rule-configuration](../evidence/lab9/rule-configuration).

## Decision

The requested project files were added after the lab specification explicitly
required them: [.sonarlint/settings.json](../.sonarlint/settings.json) records
the lab rule decisions and [.vscode/settings.json](../.vscode/settings.json)
uses the real VS Code `sonarlint.rules` setting shape. S4502 and S4790 remain
enabled. S3776 is on with threshold 8, a deliberate deviation from the lab's
example of turning it off, so the lower-complexity experiment is observable.
S106 and the requested maintainability rules are explicitly on.
The extension version was not exposed by the available tool payload, so the
`.sonarlint/settings.json` file is retained as lab evidence and should be
validated in the IDE before relying on it as an extension-consumed file. The
complete post-change Problems query produced no findings for the added rules.

## Required Connected Mode follow-up

After binding the repository to the correct SonarQube Cloud project, inspect
the active quality profile in the IDE. Keep S4502, S4790, and all security rules
enabled. If maintainability rules need project-level customization, export or
use the exact format generated/documented by that connected SonarQube version,
then record the profile name, rule IDs, and rationale. Do not disable security
rules to reduce the issue count.
