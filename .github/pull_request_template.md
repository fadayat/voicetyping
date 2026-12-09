## Summary

Describe what changed and why.

## Verification

- [ ] Desktop (`uv run --locked python scripts/release_harness.py source`) if Python/Linux/Windows code changed
- [ ] Android (`cd android && ./gradlew testDebugUnitTest lintDebug assembleDebug`) if `android/` changed

## Safety and privacy

- [ ] No API keys, private recordings, transcripts, signing files, or personal paths included
- [ ] Privacy guarantees (`PRIVACY.md` / `android/PRIVACY.md`) preserved
- [ ] Relevant documentation updated if user-visible behavior changed
