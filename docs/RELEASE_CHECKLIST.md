# Release gates

- [x] Record the confirmed MIT copyright notice for 430amyui-ctrl.
- [ ] Verify remote access, public package name availability, assets and public contact.
- [ ] Confirm the intended tag matches pyproject.toml, CLI, SDK metadata and changelog.
- [x] Record the hosted matrix results. Windows and Ubuntu passed. macOS is unverified after runner allocation cancellations. The owner approved proceeding without this platform result.
- [ ] Review public file list and archive contents, update dependency advisories and license inventory. Exclude histories and backups.
- [ ] Check metadata with python -m twine check --strict dist/* in a clean build and verify package checksums and independent installations.
- [ ] Approve release explicitly. Review the inactive [template](templates/release.yml) before placing it in .github/workflows.
- [ ] Confirm the GitHub environment pypi and match the registered Trusted Publisher to 430amyui-ctrl/contextdocket and release.yml. Restrict allowed tags to v0.1.0. The publish job alone receives OIDC permission.
- [ ] After final approval, manually dispatch release.yml at v0.1.0. TestPyPI is optional for this release. Confirm published metadata, then install the version into a clean environment and check the CLI.
- [ ] On failure, stop. Compare digest, tag, Trusted Publisher settings and environment. Review any uploaded filename before retrying. Bump the release version for replacement files under the index's immutability rules.

[PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/using-a-publisher/) · [Python Packaging User Guide](https://packaging.python.org/en/latest/guides/publishing-package-distribution-releases-using-github-actions-ci-cd-workflows/)
