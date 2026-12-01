# RPG Isekai Rondo v1.1.8g — Indonesian localization

This project holds the extracted text bank, a separate relocation-bank generator,
and an APK rebuild tool for the supplied Unity build.

## Source data

- Text bank: \`source_text_bank.csv\`
- Source records: 14,939 from 53 TextAsset groups
- Target language: Indonesian
- Keep the control tokens in each translation exactly as in the source, including
  examples such as \`%L(0)%\`, \`%O(20)%\`, \`%G0%\`, \`%c(MSG_UP=1)%\`,
  \`%C7%\`, \`\\E\`, and \`\\K\`.
- Edit only the \`translation\` column. Do not change \`id\`, \`asset\`, \`path_id\`,
  \`resource_global_offset\`, or \`original\`.

The current source bank has empty translation cells. A final build is deliberately
blocked until all 14,939 rows are translated and pass the control-token audit.

## GitHub Actions

Open **Actions → Isekai Rondo Indonesian → Run workflow**.

- \`prepare_bank\`: allocate new UTF-8 slots for every text and write
  \`relocation_bank.bin\`, \`relocation_map.csv\`, and a report.
- \`audit_translations\`: check coverage and control-token preservation.
- \`inspect_apk\`: inspect the original APK and its UnityFS resources.
- \`rebuild_apk\`: require all translations, rebuild the TextAssets and object
  offsets in \`resources.assets\`, recompress the UnityFS bundle, align and sign the
  APK, then package it into a ZIP Actions artifact.

For \`inspect_apk\` or \`rebuild_apk\`, provide \`apk_url\` as a direct HTTPS download
URL for the original APK. The 169 MB original APK is not committed to this public
repository. Do not publish copyrighted game files unless you have permission.

## Relocation/rebuild design

The separate relocation bank is generated as an audit and reserved-capacity
artifact. The rebuild tool applies the translated text inside the corresponding
Unity TextAssets, adjusts each affected TextAsset script length, recalculates
SerializedFile object starts/sizes, updates the SerializedFile length, and
rebuilds the UnityFS block and node tables.

This implementation is verified for UnityFS v8 / Unity 6000.2.6f2 and the
\`resources.assets\` SerializedFile v22 layout found in this APK. It is specific to
this game build, not a general Unity APK patcher.

## Remaining runtime verification

The custom message interpreter and all possible script jump/reference operands
have not been fully reverse-engineered. The structural rewriter validates source
bytes, NUL boundaries, control tokens, object-table bounds, UnityFS block sizes,
and the output APK ZIP, but it cannot yet prove that every quest/dialog branch
works in-game. A rebuilt APK must be installed and tested on a device before it
can be called final.

Each \`rebuild_apk\` workflow run creates a temporary signing key. Android treats
that as a different signer from the original APK and from earlier workflow runs;
uninstall the previous signed build before installing this one. For stable
in-place updates, a persistent keystore and protected GitHub secrets would be
needed.
