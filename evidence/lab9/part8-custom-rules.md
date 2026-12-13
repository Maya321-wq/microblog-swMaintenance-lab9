# Part 8 custom-rule evidence

Both `.vscode/settings.json` and `.sonarlint/settings.json` retain the prior
entries and enable S1135, S125, S107, S100, S116, S117, S1481, S1172, S5754,
S1066, and S1192. S3776 is enabled with threshold 8. The lab example uses
S3776 off; this deliberate deviation is documented so the lower threshold
experiment can surface additional complexity findings.

The installed extension version and rule catalog were not exposed through the
available filesystem or Problems API. The complete Problems query was the
only available analyzer-side availability check. It analyzed 53 files and
returned four S4502 warnings, with no findings for the added rules.

| State | Files analyzed | IDE findings |
|---|---:|---:|
| Before custom rules | 53 | 4 remaining S4502 |
| After custom rules | 53 | 4 remaining S4502 |

No additional real finding was available to fix. Tests and supplementary
quality outputs are in the `part8-custom-rules-*` files in this directory.
