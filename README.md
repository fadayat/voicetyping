<div align="center">

# VoiceTyping

**Speak once. Keep typing on Linux and Windows.**

Press `F8`, speak, press `F8` again. VoiceTyping streams speech to Gemini and pastes the finalized transcript into your focused field.

[Website](https://voicetyping1.vercel.app/) ·
[Releases](https://github.com/fadayat/voicetyping/releases/latest) ·
[Changelog](CHANGELOG.md) ·
[MIT License](LICENSE)

</div>

[![VoiceTyping website preview](docs/website-preview.png)](https://voicetyping1.vercel.app/)

## How it works

| Step | Behavior |
| --- | --- |
| **1. Capture** | `F8` starts/stops capture. Linux follows active PipeWire output; Windows uses default input. |
| **2. Transcribe** | Streams via Gemini Live with full-recording batch fallback on failure. |
| **3. Insert** | Copies and pastes with `Ctrl+V` (`Ctrl+Shift+V` in AT-SPI terminals). Never presses `Enter`. |

## Install

Requires Linux (`x86_64`) or Windows 10/11 (`x64`) and your own [Gemini API key](https://aistudio.google.com/).

- **Windows:** Download the setup executable or portable ZIP from [Releases](https://github.com/fadayat/voicetyping/releases/latest). See [docs/WINDOWS.md](docs/WINDOWS.md).
- **Ubuntu 24.04 (`.deb`):**
  ```bash
  sha256sum --check voicetyping_*_ubuntu24.04_amd64.deb.sha256
  sudo apt install ./voicetyping_*_ubuntu24.04_amd64.deb
  ```
- **Other Linux (`AppImage`):**
  ```bash
  sha256sum --check VoiceTyping-*-x86_64.AppImage.sha256
  install -Dm755 ./VoiceTyping-*-x86_64.AppImage ~/.local/bin/VoiceTyping.AppImage
  ~/.local/bin/VoiceTyping.AppImage
  ```
- **From source (Linux):**
  ```bash
  git clone https://github.com/fadayat/voicetyping.git && cd voicetyping
  ./install.sh
  ```

See [docs/LINUX.md](docs/LINUX.md) for system packages, PipeWire headset routing, Wayland/X11 compatibility, and JSON configuration options.

## Privacy and storage

- Audio is sent to Google only for recordings you trigger; successful recordings are deleted.
- Failed recordings stay in private owner-only recovery until retried or deleted. See [PRIVACY.md](PRIVACY.md).
- Keys stay in `libsecret` / `config.json` (`0600`) on Linux or Windows Credential Manager (`GEMINI_API_KEY` env supported).

## Development

```bash
uv venv --python "$(command -v python3)" --system-site-packages
uv sync --locked
uv run --locked python scripts/release_harness.py source
```

Build artifacts: `uv build --wheel --out-dir dist` (Linux) or `./packaging/windows/build.ps1` (Windows). Architecture notes live in [DESIGN.md](DESIGN.md), [HARNESS.md](HARNESS.md), and [PACKAGING_PLAN.md](PACKAGING_PLAN.md).

Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a PR and [SECURITY.md](SECURITY.md) for vulnerability disclosures. Licensed under [MIT](LICENSE).
