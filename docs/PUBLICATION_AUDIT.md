# Publication review

The proposed publication list is [PUBLIC_FILES.txt](PUBLIC_FILES.txt). It is a review scope for the future repository. Distribution archives have their own file rules. Run python tools/publication_audit.py in this checkout and inspect the summary. The local checker uses the Privacy Shield detector and common absolute-path patterns. A human review remains necessary before release.

## Blocked from publication

Exclude the management database, backups, local environments, build caches, local developer log, local agent instructions, internal start instructions and original milestone attachment. No Git history exists in the C drive project, so history inspection is pending if an actual Git history is later introduced. Brand assets supplied outside the tree are outside this review. Confirm rights before adding them. Synthetic examples contain no private application code. Retain the public sample as a separately reviewed artifact.

## v0.1.0 release candidate

The same 88 paths were checked for the Fast Track release candidate. Results matched the earlier scan, with 21 files flagged for the previously classified synthetic fixtures, tool rules, placeholders and terminology. The Wheel and source archive passed metadata and contents checks. The project owner confirmed 430amyui-ctrl. The updated local packages carry the MIT notice. Use the explicit manifest for the source upload after authorization. Do not include the entire working directory.

## Local inspection results

The explicit list has 88 files. The detector flagged 21 files for review after removal of the internal agent instructions. Findings came from synthetic fixtures and examples, detector rules, placeholder values, token-authentication terminology and generated metadata copied from the README. The path matcher also flagged the synthetic path used by a redaction test and its own pattern. No original values are included in this report. A scan of the produced UTF-8 archive members flagged 5 Wheel and 19 sdist files in the same categories. Review and sign off on the publication list after finalizing branding and support details.

## Metadata and dependencies

The build uses the contextdocket distribution name, Python >=3.11, Alpha status and local metadata. The owner supplied 430amyui-ctrl/contextdocket as the private repository. Remote authentication, public package name availability and the support channel still require verification. The packaged MIT notice names 430amyui-ctrl.

Direct runtime requirements are Typer, Rich, Pydantic and jsonschema. jsonschema validates Draft 2020-12 using the bundled schema. Development tools include pytest, Ruff, build, Twine and PyYAML. The advisory check submits only public runtime package names and pinned versions. No source or local database is sent. The following are installed Windows distribution metadata declarations, including runtime transitives.

| Package | Version | License declaration |
|---|---|---|
| annotated-doc | 0.0.7 | MIT |
| annotated-types | 0.8.0 | MIT |
| attrs | 26.1.0 | MIT |
| colorama | 0.4.6 | BSD License |
| jsonschema | 4.26.0 | MIT |
| jsonschema-specifications | 2025.9.1 | MIT |
| markdown-it-py | 4.3.0 | MIT License |
| mdurl | 0.1.2 | MIT License |
| pydantic | 2.14.4 | MIT |
| pydantic-core | 2.50.5 | MIT |
| pygments | 2.21.0 | BSD-2-Clause |
| referencing | 0.37.0 | MIT |
| rich | 15.0.0 | MIT License |
| rpds-py | 2026.9.1 | MIT |
| shellingham | 1.5.4 | ISC License |
| typer | 0.29.3 | MIT |
| typing-extensions | 4.16.0 | PSF-2.0 |
| typing-inspection | 0.4.5 | MIT |

pip-audit 2.10.1 reported no known findings for these 18 versions at the time of the PyPI advisory lookup on 2026-12-16. Platform-specific and development-only closures require their own scans. Dependencies are installed separately. The repository does not package their source or binary files into its distributions. Confirm any additional vendored code or brand assets separately before adding them.

[Release gates](RELEASE_CHECKLIST.md)
