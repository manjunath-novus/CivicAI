# Security advisories and remediation tracking

## Open: Pillow CVE-2026-137940

**Status as of 2026-12-30:** Remediation blocked pending a verified published
patched version. This is an open dependency finding, not a resolved
vulnerability.

The [main CI run on 2026-12-24](https://github.com/manjunath-novus/CivicAI/actions/runs/51514496633/job/159203501216)
reported CVE-2026-137940 for Pillow 13.0.0. The backend regression suite
passed, but the Python dependency audit failed. The required quality gate
correctly prevented container delivery.

The [upstream advisory](https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9)
identifies 13.1.0 as the intended patched version. The
[upstream release list](https://github.com/python-pillow/Pillow/releases)
still showed 13.0.0 as latest on 2026-12-30; the
[reviewed advisory](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)
did not list a published patched version. Verify availability again before
updating the dependency.

### Current controls and limitations

- The reviewed evidence decoder restricts accepted formats to JPEG, PNG and
  WebP, validates upload size and image dimensions, rejects animated images,
  and normalizes stored images without retaining source metadata.
- The evidence decoder does not use Pillow ImageMath. Regression tests cover
  TIFF and other unsupported image formats, including TIFF with a misleading
  filename and multipart MIME type.
- New attachment files are created with owner-only permissions on POSIX.
  Existing files and directories are not modified. Windows access control
  depends on its filesystem permissions.
- The default local storage directory is ignored by Git. If storage is
  configured elsewhere, keep that directory outside tracked source files.

These are defense-in-depth measures for the evidence path, not a package-level
fix or proof that the vulnerable functionality is unreachable through every
dependency. Keep the Python audit and quality gate fail-closed.

### Completion criteria

- [ ] Verify a published upstream patched version, or separately review and
      approve a reproducible upstream backport.
- [ ] Update the Pillow pin in backend/requirements.txt and check dependency
      consistency and supported image processing.
- [ ] Re-run backend tests, pip-audit, container integration, and Trivy.
- [ ] Require all checks to pass before merging dependent PRs or publishing
      new container images.

Do not downgrade blindly or suppress the vulnerability merely to make CI green.
