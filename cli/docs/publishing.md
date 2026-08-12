# Publishing

The npm package name is `github-profile-screening` and the installed executable is `gh-profile-screen`.
The package publishes compiled JavaScript, declarations, source maps, documentation, and the license.
Source TypeScript, tests, local environment files, and build caches are excluded.

## Release checklist

1. Confirm that the package name is available in the npm registry.
2. Run `npm ci` from the `cli` directory.
3. Run `npm run prepack`.
4. Inspect the archive with `npm pack --dry-run`.
5. Verify the packed executable in a temporary installation.
6. Update the package version according to semantic versioning.
7. Publish with provenance from a trusted CI workflow.

Publishing is intentionally separate from implementation and is not performed automatically.
