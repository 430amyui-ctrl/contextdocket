# GitHub Actions integration

Run [check.py](../examples/github-actions/check.py) with --synthetic to exercise a temporary project containing a real criterion and a recorded, fixed baseline. Use --project PATH for an explicitly prepared workspace. The script invokes fixed CLI commands with argv, no user-authored test commands. It prints numeric JSON summaries only. Adapt [the reusable workflow](../examples/github-actions/reusable.yml) by copying it to .github/workflows in the same checkout and calling it with uses: ./.github/workflows/reusable.yml. The sample installs the current checkout. Review a local wheel or reviewed source before adapting it to a consumer repo.

Prepare the workspace with reviewed exclusions, requirements and file criteria. Register each protected file against reviewed content from a trusted base commit in a separate disposable checkout. Carry that baseline into the disposable check workspace, then place candidate files in that workspace before checking. The synthetic example seeds a fixed literal. Never seed a baseline from a candidate before checking it. Keep the management database and backups out of Git and artifacts.

| Exit | Meaning |
|---|---|
| 0 | Checks completed and passed |
| 1 | A required verification failed |
| 2 | Input or setup is invalid |
| 3 | A protected path changed |
| 4 | Privacy inspection blocked the gate |
| 5 | Path or operational failure |
| 6 | Incomplete, pending or empty check |

The wrapper prioritizes 5, 4, 2, 3, 1, 6, then 0 across its commands. Empty rules or checks fail the gate. The test workflow runs the maintainer's own pytest suite, isolated from user-registered commands. GitHub-hosted runners process the checkout externally. PR jobs receive read-only repository access, pinned actions and time limits. No automatic document or source uploads. Windows, macOS and Ubuntu × Python 3.11–3.15 are configured. Local verification and runner provisioning are tracked separately.

[Workflow security reference](https://docs.github.com/en/actions/reference/security/secure-use) · [Python availability manifest](https://github.com/actions/python-versions/blob/main/versions-manifest.json)
