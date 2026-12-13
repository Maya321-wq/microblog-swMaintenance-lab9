# Lab 9 Parts 5, 11, and 12 — Manual Instructions

## Part 5 — Connected Mode and rule synchronization

1. In VS Code, open the repository and the SonarQube for IDE panel.
2. Confirm the connected organization/project and record only public project
   identifiers; never record a token.
3. Run **Analyze all files** and capture the Problems panel.
4. Open the active quality profile and synchronize rules.
5. Capture the profile name, synchronized rule state, and the remaining S4502
   findings.

**SCREENSHOT Lab 9.pdf NEEDED: Part 5 binding and synchronized rule profile.**

## Part 11 — SonarQube server rule change

1. In the bound SonarQube project, open the quality profile.
2. Change one non-security maintainability rule as required by the PDF.
3. Capture the profile change and timestamp.
4. Re-run IDE analysis and record the changed finding count.
5. Restore the intended profile after the demonstration.

**SCREENSHOT Lab 9.pdf NEEDED: Part 11 before/after quality-profile rule state.**

## Part 12 — Jenkins quality gate

1. Use the repository’s Jenkins job or create the lab-approved job using the
   existing SonarQube server binding.
2. Run the clean build and capture a passing quality gate.
3. Apply the harmless demo patch described in
   [part12-demo/README.md](../evidence/lab9/part12-demo/README.md).
4. Run Jenkins again and capture the deliberate quality-gate failure.
5. Revert the demo commit or apply the fix commit, rerun the job, and capture
   the passing gate.

**SCREENSHOT Lab 9.pdf NEEDED: Part 12 Jenkins pass, deliberate failure, and restored pass.**

No demo smell was applied to the application, and no commits were created.
