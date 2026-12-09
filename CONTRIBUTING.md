# Contributing

Thank you for helping improve VoiceTyping.

## Before opening an issue

- Search existing issues and review [CHANGELOG.md](CHANGELOG.md) and [PACKAGING_PLAN.md](PACKAGING_PLAN.md).
- Use the provided bug report or feature request template.
- Remove API keys, private recordings, transcripts, home directory paths, and personal device identifiers.
- For security vulnerabilities, follow [SECURITY.md](SECURITY.md) instead of opening a public issue.

## Local development

Requirements: Python 3.10+ (system Python on Linux for GTK/GObject/Cairo bindings) and `uv`.

```bash
uv venv --python "$(command -v python3)" --system-site-packages
uv sync --locked
uv run --locked python scripts/release_harness.py source
```

No Gemini API key is required to run the automated test suite or release harness. Keep real API keys in the desktop keyring, Windows Credential Manager, or local untracked configuration only.

## Pull requests

- Keep each pull request focused on a single problem or feature.
- Explain what changed, why it changed, and how it was verified.
- Preserve the privacy and security boundaries documented in [PRIVACY.md](PRIVACY.md): no audio/transcript logging, no automatic Enter keypress, and owner-only permissions on pending recovery files.
- Update [README.md](README.md), [CHANGELOG.md](CHANGELOG.md), or platform docs when user-visible behavior changes.
- Confirm that `uv run --locked python scripts/release_harness.py source` passes before submitting.

By submitting a contribution, you agree that it is licensed under the [MIT License](LICENSE).
