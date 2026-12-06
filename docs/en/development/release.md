---
type: How-to
language: en
title: Release
description: How the version of a file and of the platform changes, how hashes are recomputed and how the manifest is signed.
tags: [release, manifest, versioning, how-to]
---

# Release

[Русский](../../ru/development/release.md) · [English](release.md) · [中文](../../cn/development/release.md)

## Two levels of versions

| What | Where | When it changes |
| --- | --- | --- |
| The version of a file | `file_versions.json`, the file's record | On any edit of the file |
| The version of the platform | `core/version.py` | On a release |

The platform version is the **single source**: the manifest reads it from there
rather than keeping a second copy that could diverge.

## The version of a file

| Type of change | What to raise |
| --- | --- |
| A fix | patch (`1.0.0` → `1.0.1`) |
| New functionality without breaking contracts | minor |
| A breaking change | major |

For system prompts the version in the manifest matches the version in the file's
header.

## The order

1. **Edit the file.**
2. **Raise the version** of the record in `file_versions.json`.
3. **Recompute the hashes:**

   ```bash
   python3 scripts/verify_manifest.py --fix-hashes
   ```

4. **Verify:**

   ```bash
   python3 scripts/verify_manifest.py
   ```

   It must finish with code 0. Any error is a blocker.
5. **Recreate the signature:**

   ```bash
   python3 scripts/sign_release.py sign file_versions.json
   ```

## Why the signature is mandatory

Any change to the bytes of `file_versions.json` - including recomputing the
hashes - **invalidates the existing signature**.

On the `main` channel this is only a warning, but:

- an installation with `marketplace.require_signature = true` will refuse the
  update;
- a mirror of the `stable` channel will refuse it too.

That is why recreating the signature is part of the release, not an option.

## A new file

1. First the file enters the git history.
2. It is registered in the manifest:

   ```bash
   python3 scripts/verify_manifest.py --add path/to/file.md
   ```

3. Recompute the hashes and sign in the usual order.

A file tracked by git but absent from the manifest is an **error** that turns CI
red.

## The platform version

Changes on a release, not on every edit of a file:

| Scale | What to raise |
| --- | --- |
| A large batch of changes | The second digit (`3.6.1` → `3.7.0`) |
| A small batch | The third (`3.6.1` → `3.6.2`) |

After the version changes, the following are synchronized:

- the manifest (`app_version`);
- the version line in the README;
- the release notes (`release_note`).

## Release notes

`release_note` and `note` are updated when the **substance of the behaviour**
changes: they are visible in the updates interface. An edit the user will not
notice does not need a note.

## Local exceptions

Some files are kept only locally: the changelog and the internal instructions for
maintaining the copy. They end up neither in the manifest nor in the publication -
neither individually nor as a batch.

The exact list is in `.gitignore` and in the exceptions of the verifier script.

## Checklist

- [ ] The versions of the changed files are raised
- [ ] The hashes are recomputed
- [ ] `verify_manifest.py` finished with code 0
- [ ] The signature is recreated
- [ ] The platform version is raised (if this is a release)
- [ ] The release notes are updated
- [ ] The local exceptions did not get into the publication set
- [ ] The documentation is updated
- [ ] The project map is regenerated

## Related sections

- [Continuous integration](ci.md)
- [Updates](../operations/updates.md)
- [Code structure](code-layout.md)
