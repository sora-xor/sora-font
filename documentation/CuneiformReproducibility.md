# Verifying a Sora Cuneiform release

The [release workflow](../.github/workflows/cuneiform-reproducibility.yml) runs when a
`cuneiform-v<version>` release or prerelease is published. The existing
[build checks](../.github/workflows/cuneiform.yml) still run on pushes and pull requests.

## Publishing

1. Tag the source commit containing this workflow, for example `cuneiform-v2.101`.
2. Follow the [build instructions](Cuneiform.md#build-and-test). Attach
   `Sora-Cuneiform.zip`, `Sora-Cuneiform-Variable.zip` and the other release assets
   to the draft before publishing. Leave the release editable so the workflow can
   attach the results. If supplied, both checksum files must match the downloads.
3. Publish the release. Follow the run in **Actions → Cuneiform release reproducibility**.

Each Linux and macOS runner reads one GitHub source archive (ZIP or tar.gz).
Only the workflow helpers come from the checkout. Every archived file must match
the tagged Git tree. The build uses a fresh virtual environment and excludes prebuilt
fonts. All four runners must pass the regression, build, shaping and outline checks.

A separate job compares each rebuilt font byte for byte and by SHA-256 against the
published package. It checks both variable desktop fonts in the smaller ZIP too.
After 208 successful comparisons the workflow refreshes the verification sections
in the release notes and QA report. Both link to the current run, all four jobs and
the tagged commit. The QA file lists download hashes. The workflow hashes that file
before writing the checksum list, then includes both final hashes in the notes.

The publisher checks the release ID, commit, existing notes and asset hashes again.
It stages the attachments, switches the checksum list last and verifies the public
downloads before updating the release body. A failed update rolls back the staged
changes. The tag, font packages and unrelated assets stay intact.

Keep manual edits outside the HTML comments `<!-- cuneiform-verification:start -->`
and `<!-- cuneiform-verification:end -->`. The workflow replaces the section between
them on subsequent runs. It also recognizes the original unmarked 2.100 verification
text and creates a QA report if the release has none.

| Attachment | Contents |
| --- | --- |
| `Sora-Cuneiform-<version>-verification.zip` | Report, workflow, run links, environment details, input hashes and results for each build |
| `font-comparison.tsv` | One row per font with the release hash and four rebuilt hashes |
| `Sora-Cuneiform-fonts.sha256` | Checksums for the 52 extracted fonts, created if absent |
| `Sora-Cuneiform-QA.md` | QA findings, current verification run and SHA-256 comparisons |
| `Sora-Cuneiform-SHA256SUMS` | SHA-256 of every release attachment except this file |

The GitHub-generated source archives are separate from release attachments. Their
hashes are in the report. To verify the downloads, put all attachments in one directory
and run `shasum -a 256 -c Sora-Cuneiform-SHA256SUMS`. To verify the extracted fonts, run
`shasum -a 256 -c ../Sora-Cuneiform-fonts.sha256` from the root of the extracted full ZIP.

## Rechecking an existing tag

Run the workflow on the default branch with the exact release tag. By default it
produces a `verified-release` Actions artifact with all five attachments and a
`release-notes.md` preview. The public release stays unchanged.

```sh
gh workflow run cuneiform-reproducibility.yml --ref master -f tag=cuneiform-v2.100
```

To publish the results after verification, also pass `-f publish=true`. Use a fresh
dispatch after correcting an incomplete upload or changing the release inputs.
If another workflow publishes a release using the repository's built-in
`GITHUB_TOKEN`, that workflow should dispatch this one with publication enabled
and `actions: write` permission. GitHub [suppresses the follow-up release event](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/trigger-a-workflow#triggering-a-workflow-from-a-workflow).

Run the offline regression tests with Python 3.12 and
`python -m unittest discover -s .github/scripts/cuneiform`.
