# Sora 2.101 release follow-up

These are local drafts. The core package covers Latin, Vietnamese and Cyrillic. It has two variable fonts, an upright and an italic, each with a weight range of 100–800. Use the [core QA report](../../dist/QA.md) for the exact files and test results.

## Before a public update

1. Have the designers or project owner confirm the distributor. Microsoft assigns a vendor ID to a distributor. Look up the confirmed organization in the [vendor registry](https://learn.microsoft.com/en-us/typography/vendors/). If registration is needed, the distributor can request a four-character ID with its foundry name using [Microsoft's instructions](https://learn.microsoft.com/en-us/typography/vendors/register). Keep the inherited `NONE` value until an ID is confirmed.
2. Request permission to use Jonathan Barnbrook's preferred profile photograph and website in the [designer catalog](https://github.com/google/fonts/tree/main/catalog/designers). Preserve the two original designer credits. Keep the image separate from the Sora family artwork.
3. Obtain native-reader feedback on Cyrillic spacing and stress marks. Run the [Windows Office checks](../Office.md) on a clean desktop.
4. Freeze the reviewed sources in a published commit and pin its hash in the submission metadata. Rebuild from that checkout and compare the variable TTFs with the reviewed binaries. Include the article and the core OFL in the family directory. Keep the Office, full multilingual and self-hosted web packages separate.

## Registration materials

The [vendor request](registration/Vendor.md) uses `SORA` as a proposed ID for the distributor. The [designer profile draft](registration/designer/README.md) needs the studio’s review and an approved image. Neither has been submitted.

## Draft for the project owner

Which organization distributes the official Sora desktop fonts? If it already has a Microsoft vendor ID, could you confirm its exact four characters and capitalization? The current fonts use `NONE`. We also need Jonathan Barnbrook's preferred profile link and an approved photo for his Google Fonts catalog entry.

## Google Fonts discussion

The update is described in one comment on the [existing Sora discussion](https://github.com/google/fonts/issues/5827#issuecomment-8245536064). Edit that comment when the release changes instead of adding another.

## Validation after publication

Compare the published CSS and files with the [coverage list](../../dist/web-coverage.md). Check actual browser font selection on individual characters and combining sequences in both styles. The [self-hosted sample](../../dist/Sora-2.101-Web/test.html) provides a complete reference. Its results apply to the downloadable files only.
