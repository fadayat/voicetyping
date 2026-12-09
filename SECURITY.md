# Security Policy

## Supported Versions

Security fixes target the latest published release and the `main` branch.

## Reporting a Vulnerability

Do not open a public issue for a suspected security or privacy vulnerability. Use GitHub's **Report a vulnerability** option in the repository's Security tab and include:

- Affected version and platform (Linux distro/session or Windows version)
- Reproduction steps and impact
- Minimal sanitized proof of concept

Never include real Gemini API keys, private audio recordings, transcripts, or personal configuration files.

## Credential and Data Handling

- VoiceTyping never requires an API key in source files, tests, CI workflows, or packaged installers.
- On Linux, API keys are stored via `libsecret` (`secret-tool`) and optionally in `~/.config/voicetyping/config.json` (`0600`) unless `"keyring_only": true` is enabled.
- On Windows, API keys are stored in Windows Credential Manager.
- Failed-recording recovery files are temporary and restricted to owner-only permissions. See [PRIVACY.md](PRIVACY.md) for the complete data flow.

If a credential is accidentally committed or exposed, revoke it immediately in Google AI Studio; removing it in a later commit does not purge Git history.
