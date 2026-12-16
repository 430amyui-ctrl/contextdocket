# Candidates after publication

| Need | Related IDs | Scope and acceptance | Test | Effort |
|---|---|---|---|---|
| Verify macOS Unicode-path handling | WS-01, PS-05 | Reproduce with decomposed Unicode in a temporary path and preserve containment | Installed CLI and Unicode fixture | Medium |
| Validate Linux symlink boundaries | PS-01, PS-05, PS-07 | Exercise read and export targets, including a dangling link | Link regressions on a POSIX runner | Medium |
| Run public schema in a consumer tool | AU-06, HE-05 | Read a synthetic document with a non-Python Draft 2020-12 implementation | Identical results on valid and invalid fixtures | Small |
| Review Korean quick start | PR-01, HE-01 | Follow install and approval steps from a clean guest environment | Save both outputs and check the documented IDs | Small |
| Try the CI example in a consumer repo | AU-01, AU-05 | Prepare reviewed baseline and assert codes 0, 1, 3, 4 and 6 | Hosted runner with isolated synthetic workspace | Medium |
