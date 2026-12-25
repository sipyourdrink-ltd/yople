# Yople releases

The [stable downloads](https://github.com/sipyourdrink-ltd/yople/releases) let a team pin a complete offline library or just the public catalog data. A build on [yople.org](https://yople.org/) shows the product version and the first eight characters of its Git commit in the footer. Follow the commit and change log links for the exact build. Pages can advance between stable releases. Use the tag and full commit in `release.json` for reproducibility.

## Use a specific version

Download all eight attached files for version 1.3.0 or later to an empty directory. Releases 1.0–1.2 have seven files. GitHub also generates two source archives, which are outside the release checksum list. On a machine with GitHub CLI and Node, try this example. It starts from the latest stable release. To use an earlier one, set `version` to its number without the `v`, and record the number you choose.

```sh
repo=sipyourdrink-ltd/yople
version=$(gh release view --repo "$repo" --json tagName --jq '.tagName[1:]')
gh release download "v$version" --repo "$repo"
sha=$(gh api "repos/$repo/git/ref/tags/v$version" --jq '.object.sha')
gh attestation verify SHA256SUMS --repo "$repo" --source-digest "$sha" \
  --signer-workflow "$repo/.github/workflows/release.yml"
shasum -a 256 -c SHA256SUMS
npm install --offline --ignore-scripts --no-audit --no-fund "./yople-$version.tgz"
node -p "require('@sipyourdrink-ltd/yople/library.json').snapshot"
```

Check the snapshot against `release.json`. For a browser and local MCP server, unpack `yople.zip`. The skill and press kit have separate ZIPs. `yople-agent-plugin.zip` contains the portable Agent Plugins 1.0 manifests, the same skill, notices and a `catalog-snapshot.json` receipt. Extract it into its own empty directory; `plugin.json` sits at that directory’s root. The plugin connects to the live hosted MCP, so compare the current tool result’s snapshot or record digest before mixing it with a pinned offline catalog. See the [client setup and evidence matrix](agent-plugins.md).

The npm tarball contains only the public reference records, their catalog, a README and licensing notices. It has no executable entry point, install scripts or dependencies.

If you already use [GitHub Packages for npm](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-npm-registry), set the scope in your project's `.npmrc` to `@sipyourdrink-ltd:registry=https://npm.pkg.github.com`. With authenticated package read access and `version` set as above, use `npm install --save-exact "@sipyourdrink-ltd/yople@$version"`. The same tarball is freely downloadable from the release.

## Cut a release

1. Select the next stable version. Use a patch for compatible corrections, minor for compatible additions and major for breaking changes to the distributed files or their consumer contract. Use `npm version patch --no-git-tag-version --ignore-scripts` or the appropriate bump in a release PR. Keep the root app private. Put a new `## vX.Y.Z · date` section first in [CHANGELOG.md](../CHANGELOG.md). Describe user-visible changes and migration steps. Protocol versions, schema versions and catalog snapshot hashes have separate lifecycles.
2. Have a second reviewer check the exact PR head. Merge after CI succeeds. CI builds twice, installs the generated package offline and keeps candidate artifacts for 14 days. Wait for the successful **main** CI run with Pages deployment. Confirm live footer links and downloads. Keep main at that revision through publication.
3. Use [Release](https://github.com/sipyourdrink-ltd/yople/actions/workflows/release.yml) on main. Set the approved version, full commit SHA and CI run ID. First leave **publish** unchecked. Inspect the summary and verify the intended release. With approval for this exact version, repeat with **publish** checked.

```sh
# Set VERSION, SHA and CI_RUN from the approved release and its main CI run.
gh workflow run release.yml --ref main -f version="$VERSION" -f commit="$SHA" -f ci_run="$CI_RUN" -f publish=false
# After successful verification and release approval
gh workflow run release.yml --ref main -f version="$VERSION" -f commit="$SHA" -f ci_run="$CI_RUN" -f publish=true
```

The workflow verifies the CI run and file digests, recomputes the assets from the tested distribution, then attests them. It pins a lightweight tag to the reviewed SHA and checks every draft asset. A separate job publishes the data tarball to GitHub Packages using only the workflow token. It checks the registry integrity or downloads a fresh copy for comparison. The last job publishes the verified draft. Record the release URL, CI and release runs, commit, snapshot and verification result.

## Recovery

Each staging or publication job looks up a pre-existing release once. After creation or discovery, it uses the exact release ID for reads, uploads and publication, and checks identity, draft state, metadata and every asset again. The jobs still perform separate initial lookups. An unavailable exact read stops the job; it is not treated as an absent release to create again.

A metadata failure names only failed checks, such as `release_present`, `id`, `tag_name`, `draft`, `prerelease`, `name`, `target_commitish`, `body`, `assets` or `upload_url`. `duplicate_tag` means the listing is ambiguous. `release_present` means that a required response did not contain a release object; it does not establish why. Values, remote asset names and release notes are not printed. Preserve the failed attempt, read the exact draft again and compare it with the approved inputs before choosing a recovery. No automatic retry, deletion, clobber or metadata overwrite is performed.

- For transient errors, inspect the failed job and rerun failed jobs with the same inputs while main and the artifacts still match. A matching uploaded file or package is reused. A conflicting asset, tag or package stops the run. Keep the draft until the package check passes.
- If CI artifacts expired before staging, rerun CI on the same current main revision, verify Pages and use the new run ID. If main changed or published bytes are wrong, stop and review a forward fix with a new version. Never repoint tags or replace published bytes.
- To restore a prior site, review and merge a targeted revert through CI and verify Pages. Pin consumers to the last known good download. A site rollback leaves existing tags, packages, API and Worker deployments intact.
