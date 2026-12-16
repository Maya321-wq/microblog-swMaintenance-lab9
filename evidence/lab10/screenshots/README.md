# Lab 10 screenshots

Captured (genuine Sentry dashboard screenshots, 16 Dec 2026): S3, S4 (+S4b/c/d), S5 (user
context) and S6 (+S6b, events). Still pending: S1, S2, an expanded-breadcrumbs shot and a
Tags-panel shot. Extra screenshots for the same item can be named S5b_..., S6c_..., and so on.

Save each one in this folder using the exact file name below, then run
`python scripts/build_lab10_report.py`. The Word report embeds every screenshot it finds
here, at the matching "SCREENSHOT S<n>" placeholder.

Before you save a screenshot, blur any DSN that is visible on screen.

| File name | What must be visible |
|---|---|
| `S1_sentry_project.png` | The `microblog-lab10` project in the Sentry project list or its Issues page |
| `S2_sdk_version.png` | Terminal: `python -c "import sentry_sdk; print(sentry_sdk.VERSION)"` printing `3.1.0`, plus `pip show sentry-sdk` |
| `S3_zero_division_event.png` | ZeroDivisionError issue: title, stack trace with `app/lab10.py in trigger_error`, Request section with `GET` and `/sentry-debug` |
| `S4_sentry_events_list.png` | Issues list (`environment:lab`) with ZeroDivisionError, KeyError, IntegrityError, Lab10CustomError and AttributeError |
| `S5_breadcrumbs.png` | Event detail (scenario 5 or 3) with Breadcrumbs expanded: `navigation`, `query` and `lab10` entries |
| `S6_custom_events_tags.png` | Search `version:v1.0-lab10`: both custom events, and the Tags panel with `version`, `environment` and `event_type` |
| `S7_slack.png` (optional) | Slack integration settings and a Sentry alert message in Slack |
