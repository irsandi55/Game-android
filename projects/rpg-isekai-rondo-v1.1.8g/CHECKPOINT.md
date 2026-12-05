# Checkpoint — RPG Isekai Rondo v1.1.8g Indonesian

Updated: 2026-12-05

## Repository and inputs

- Repository: https://github.com/irsandi55/Game-android
- Branch: `main`
- Project path: `projects/rpg-isekai-rondo-v1.1.8g/`
- Tool path: `tools/isekai_rondo/`
- Original package: `rpg-isekai-rondo-v1.1.8g.apk`
- Dropbox metadata reports 176,267,817 bytes and permits download. The APK was not materialized in the current working environment, so no APK inspection/rebuild has been claimed.

## Text-bank structure

- Source records: 14,939
- Translation-bank records: 14,939
- TextAsset groups: 53 (per project extraction notes)
- Source/translation IDs: exact match; no missing or extra IDs.
- Current translation rows: 3,952
- Untranslated rows: 10,987
- Coverage: 26.45%
- Malformed CSV rows: 0 after restoring 14 missing record separators at retrieval chunk boundaries.
- Control-token mismatches: 0 in the current bank.
- Editable column: `translation` only. Preserve `id`, `asset`, `path_id`, `resource_global_offset`, `original`, and every game control token.

## Translation commits

- `df269ea549a802e02eb357fd3a5814fcd7d497b3` — 60 dialogue entries.
- `31f2a63e8940170bbf8b032981c0072167451efb` — 60 dialogue entries.
- `c2f8643f19dff76a51035a742302dd70104fd40e` — restored 14 record separators.
- `4c1045af7816ff3b72d8f3d34b54c0ef908f4594` — 60 dialogue entries.
- `9ac8df42e2bb9e427d01013e566a1dbbd90d999d` — 60 dialogue entries.
- `dab9e29957f459d55a310171e399a1552a5c1502` — added full-bank audit to CI.
- `35c98e4a99109d52fe3bf066b7bc5a2a1e8b162b` — corrected CI shell invocation.

## QA and workflow status

- Previous tooling CI runs #1–#4 passed, but they only smoke-tested the tools and a sample token record.
- CI run #5 failed in the newly added audit command because its shell line continuation was escaped incorrectly.
- The workflow was corrected in commit `35c98e4a99109d52fe3bf066b7bc5a2a1e8b162b`; CI run #6 passed, including the complete token audit. CI run #7 was triggered by the latest translation-bank update and is in progress.
- CI now audits the cumulative translation bank on pushes to `main`. The audit permits blank rows while rejecting duplicate IDs and control-token mismatches.
- Final APK build remains blocked until every required text row is translated and the original APK is available to the build runner.
- The Unity TextAsset rewriter targets this exact UnityFS/SerializedFile layout. Full quest/dialogue behavior is not proven until the rebuilt APK is installed and tested on a device.

## Next work

1. Continue translating blank rows in context-aware batches; keep every control token and placeholder unchanged.
2. Rerun the full-bank audit after each translation batch.
3. Obtain the APK in a way accessible to GitHub Actions or the local build environment.
4. Run APK inspection, complete translation build, alignment/signature verification, then test startup, dialogue, choices, quests, scene changes, and save/load.
5. Do not label the localization complete until all text entries pass audit and in-game testing.
