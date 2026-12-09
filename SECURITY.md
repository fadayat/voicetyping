# Security Policy

## Supported Versions

Security fixes target `main` and the latest published Desktop and Android releases.

## Reporting a Vulnerability

Do not open a public issue for a security or privacy vulnerability. Use GitHub's **Report a vulnerability** option in the repository's Security tab with affected platform/version, steps to reproduce, and sanitized proof of concept.

Never attach real Gemini API keys, private recordings, transcripts, or signing keystores.

## Credential and Data Handling

- VoiceTyping never requires API keys in source files, tests, CI workflows, or packaged installers.
- **Linux:** Keys are stored in `libsecret` (`secret-tool`) and optionally `~/.config/voicetyping/config.json` (`0600`) unless `"keyring_only": true` is set.
- **Windows:** Keys are stored in Windows Credential Manager.
- **Android:** Keys are encrypted with Android Keystore AES-GCM; password fields block recording/insertion and failed audio stays only in volatile RAM for single-field retry.

If a credential is exposed, revoke it immediately in Google AI Studio.
