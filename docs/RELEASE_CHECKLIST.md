# Release gates

- [x] Record the confirmed MIT copyright notice for 430amyui-ctrl.
- [ ] Verify remote access, public package name availability, assets and public contact.
- [ ] Confirm the intended tag matches pyproject.toml, CLI, SDK metadata and changelog.
- [ ] Complete hosted runner matrix, security and filesystem review. Resolve or document failures before release.
- [ ] Review public file list and archive contents, update dependency advisories and license inventory. Exclude histories and backups.
- [ ] Check metadata with python -m twine check --strict dist/* in a clean build and verify package checksums and independent installations.
- [ ] Approve release explicitly. Review the inactive [template](templates/release.yml) before placing it in .github/workflows.
- [ ] Configure separate protected GitHub environments for testpypi and pypi. Match publisher owner, repository, workflow file and environment on each index. Require reviewer approval and restrict allowed tags. Grant OIDC only to the publishing job.
- [ ] After authorization, run the template on the reviewed tag with testpypi. Inspect the uploaded files, digest, metadata and clean install using vetted dependencies. Repeat review before choosing pypi.
- [ ] On failure, stop. Compare digest, tag, Trusted Publisher settings and environment. Review any uploaded filename before retrying. Bump the release version for replacement files under the index's immutability rules.

[PyPI Trusted Publishing](https://docs.pypi.org/trusted-publishers/using-a-publisher/) · [Python Packaging User Guide](https://packaging.python.org/en/latest/guides/publishing-package-distribution-releases-using-github-actions-ci-cd-workflows/)
