# Stage 4 SonarQube Cloud Connected Mode Setup Guide

## Repository state

The repository remote is `Maya321-wq/microblog-swMaintenance-lab9`. No
`sonar-project.properties`, SonarQube project key, organization identifier, or
existing binding was found. No Cloud project was created and no credentials
were requested or logged.

## Recommended Codespaces steps

1. Open `/workspaces/microblog-swMaintenance-lab9` in the Codespaces VS Code
   window.
2. Install or enable **SonarQube for IDE** in the remote Codespaces extension
   host. Do not install a scanner or create infrastructure for this step.
3. Open the Command Palette and run **SonarQube: Connected Mode** or the
   extension’s equivalent **Bind to SonarQube Cloud** command.
4. Authenticate through the extension’s browser/device flow. Enter tokens
   only into the extension’s secure authentication UI; never paste or log
   them in chat, files, terminals, or reports.
5. Select the correct SonarQube Cloud organization and the existing project
   for `Maya321-wq/microblog-swMaintenance-lab9`. If no project exists, stop
   and obtain the project owner’s decision before creating one.
6. Confirm the binding in the SonarQube for IDE status/settings view and record
   only the non-secret organization/project identifiers.
7. Run **SonarQube: Analyze all files**. Capture the initial Problems panel,
   especially S4502, S4790, and S1192.
8. Review the active quality profile and supported project settings in
   Connected Mode before creating any configuration file. Preserve security
   rules and record any profile changes.
9. Re-run analysis after any approved changes and capture resolved and
   remaining findings plus the security-hotspot review.

## Configuration guidance

No scanner configuration is currently needed for the IDE binding. A
`sonar-project.properties` file should only be added if the team explicitly
chooses a supported scanner workflow and confirms the required project key,
organization, source/test exclusions, and server settings. Do not invent a
project key or add credentials. Do not claim Connected Mode is active until
the IDE shows the binding.

## Required handoff evidence

- Bound project/organization identifiers, excluding tokens.
- SonarQube for IDE and Connected Mode versions.
- Active quality profile name.
- Initial and post-remediation Problems screenshots.
- Hotspot review decisions and remaining accepted findings.
