# Project State JSON

The [Draft 2020-12 schema](../schemas/project-state.schema.json) describes actual CLI output. [Example](../examples/PROJECT_STATE.json). The SDK uses a bundled copy and an offline registry. Validation errors do not return rejected values.

| Fields | Meaning |
|---|---|
| schema_version, generator, generated_at, handoff_id | Data format revision, tool identity, timezone-qualified ISO 8601 timestamp and workspace-local handoff ID |
| project, repository, current_state | Sanitized identity, eligible Git and stack metadata, counts and snapshot reference |
| tasks, validation | Task progress, independent current verification, criterion records and prior evidence |
| constraints, changes, next_steps | Active advisory rules, measured changes and existing open task IDs |
| limitations, privacy, export_settings | Inspection scope, omissions and chosen profile |
| guidance | Optional adapter text |

The schema gives required fields, types and enums. A null value indicates unknown or unavailable information. Optional fields can be absent for budget and profiles. Reported progress lives in status. Verification values are verified, partial, failed, unverified and stale. Evidence sources include observed, user_reported, human, imported and not_run where applicable. Check historical_only before treating an older result as current.

0.0.5 introduced schema 1. 0.0.6 published the contract and validator in the source tree. 0.1.0 keeps schema 1. Consumers should ignore unfamiliar optional fields. Removing fields, changing meaning or introducing mandatory fields requires a new data schema version. Unknown versions raise unsupported_schema_version. Existing files and database records stay in place.
