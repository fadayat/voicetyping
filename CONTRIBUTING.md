# Contributing

Thank you for helping improve VoiceTyping.

## Before opening an issue

- Search existing issues and review [CHANGELOG.md](CHANGELOG.md) or [android/CHANGELOG.md](android/CHANGELOG.md).
- Remove API keys, private recordings, transcripts, device identifiers, and personal paths.
- Report security issues privately via [SECURITY.md](SECURITY.md).

## Local checks

- **Desktop (Linux / Windows):** Python 3.10+ and `uv`
  ```bash
  uv venv --python "$(command -v python3)" --system-site-packages
  uv sync --locked
  uv run --locked python scripts/release_harness.py source
  ```
- **Android:** JDK 17 or 21 and Android SDK 34
  ```bash
  cd android
  ./gradlew testDebugUnitTest lintDebug assembleDebug
  ```

No Gemini API key is required for automated tests.

## Pull requests

- Keep each PR focused on one change and explain how it was verified.
- Preserve the privacy boundaries in [PRIVACY.md](PRIVACY.md) and [android/PRIVACY.md](android/PRIVACY.md): no audio/transcript logging, no automatic `Enter` on desktop, and no Accessibility, overlay, clipboard, or editor-reading access on Android.
- Desktop contributions are licensed under [MIT](LICENSE); `android/` contributions are licensed under [Apache 2.0](android/LICENSE).
