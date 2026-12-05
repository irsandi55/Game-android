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
- Current translation rows: 4,923
- Untranslated rows: 10,016
- Coverage: 32.95%
- Malformed CSV rows: 0 after restoring 14 missing record separators at retrieval chunk boundaries.
- Control-token mismatches: 0 in the current bank.
- Editable column: `translation` only. Preserve `id`, `asset`, `path_id`, `resource_global_offset`, `original`, and every game control token.

## Translation commits

- `df269ea549a802e02eb357fd3a5814fcd7d497b3` — 60 dialogue entries.
- `31f2a63e8940170bbf8b032981c0072167451efb` — 60 dialogue entries.
- `c2f8643f19dff76a51035a742302dd70104fd40e` — restored 14 record separators.
- `4c1045af7816ff3b72d8f3d34b54c0ef908f4594` — 60 dialogue entries.
- `9ac8df42e2bb9e427d01013e566a1dbbd90d999d` — 60 dialogue entries.
- `41e9cf0de4ff2a221c392073e068d50a7b59a366` — 60 Kokiriko town dialogue entries.
- `a37425e88ef1bbe2592e9678ff62819edd70a2bd` — 60 townspeople dialogue entries.
- `6f6bab4527730d8523454388bc47ec2e90b2f5bd` — 60 additional town dialogues.
- `57d14bff36f943c18d8d22181bc8a2b203007a60` — 60 Arena/town dialogues.
- `3abd765b64020a91c1f6dc973cc0ea543b7319d2` — 60 rank/Arena dialogue entries.
- `efc67b6320994018992c031fcf7e86bac377cb0d` — 60 story dialogue entries.
- `3687489aa5909afa07ddab63ba1b8f14ed9828c0` — 60 story dialogue entries.
- `37aca0ed06bd0b984eab3d922952434839c43f50` — 60 carriage/quest dialogues.
- `588b2abe34ca4045344b0cbdd030c8b622729a03` — 60 Ulette/quest dialogues.
- `c8e7771341038e06bde74636d7ca86eaf484e29e` — 60 Ulette/story entries.
- `1f9562be59f5fa006424bee53a2cca30aeec35ee` — 60 Ulette/route/story entries.
- `f85a9f2e20a7655f57f3d8ef37a50f0a549d7e6a` — 60 carriage/territory dialogue entries.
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

1. Resume from the first blank row after `emstr_003:294620`; continue translating remaining rows in context-aware batches and preserve every control token and placeholder.
2. Rerun the full-bank audit after each translation batch.
3. Obtain the APK in a way accessible to GitHub Actions or the local build environment.
4. Run APK inspection, complete translation build, alignment/signature verification, then test startup, dialogue, choices, quests, scene changes, and save/load.
5. Do not label the localization complete until all text entries pass audit and in-game testing.
