# RPG Isekai Rondo v1.1.8g — Indonesian localization

The current automation prepares and audits a separate relocation bank. It does **not**
yet modify the Unity runtime or produce an installable translated APK.

## Source data

- Text inventory: \`source_text_bank.csv\`
- Expected source entries: 14,939
- Extracted resource groups: 53 \`emstr_*\` assets
- Target language: Indonesian

Fill the \`translation\` column. Do not change \`id\`, \`asset\`, \`path_id\`,
\`resource_global_offset\`, or \`original\`.

Preserve control tokens exactly, including examples such as \`%L(0)%\`, \`%O(20)%\`,
\`%G0%\`, \`%c(MSG_UP=1)%\`, \`%C7%\`, \`\\E\`, and \`\\K\`.

## GitHub Actions

Open **Actions → Isekai Rondo Indonesian → Run workflow**.

- \`prepare_bank\`: allocates a UTF-8 slot for every source entry and creates a new
  relocation offset map.
- \`audit_translations\`: checks missing entries and exact control-token retention.
- \`inspect_apk\`: downloads an APK from a public HTTPS direct link and reports ZIP
  integrity, Unity data size, and SHA-256 hashes.

The run uploads \`isekai-rondo-relocation-work.zip\` as an Actions artifact.

## APK input

The source APK is about 169 MB and should not be committed as an ordinary Git file.
For inspection, upload it to a GitHub Release or another HTTPS location that permits
direct downloads, then pass that URL to \`apk_url\`. Do not publicly distribute a
copyrighted APK without permission.

## Rebuild limitation

A separate relocation bank is not automatically used by Unity. To make the game read
it, the Unity TextAsset/resource serialization and runtime lookup paths for
\`emstr_*\` strings must be mapped and patched. The \`resource_global_offset\` values
are analysis metadata, not confirmed raw offsets inside the APK's stored
\`data.unity3d\` entry. This workflow therefore does not perform byte-level replacement,
modify APK assets, or claim to create a translated APK. A validated Unity
resource/runtime adapter is still required.
