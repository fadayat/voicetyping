<div align="center">

# VoiceTyping

**Speak once. Keep typing on Linux, Windows, and Android.**

Dictate with Gemini Live (plus batch fallback) directly into any focused app.

[Website](https://voicetyping1.vercel.app/) ·
[Desktop Releases](https://github.com/fadayat/voicetyping/releases/latest) ·
[Changelog](CHANGELOG.md)

</div>

[![VoiceTyping website preview](docs/website-preview.png)](https://voicetyping1.vercel.app/)

## Platforms

| Platform | Implementation | Install / Docs | License |
| --- | --- | --- | --- |
| **Linux** | Python, GTK3, PipeWire, X11 / Wayland (`F8`) | `.deb`, `AppImage`, or `./install.sh` · [docs/LINUX.md](docs/LINUX.md) | [MIT](LICENSE) |
| **Windows** | Python, Win32 hotkey/tray, Credential Manager (`F8`) | `setup.exe` or portable `.zip` · [docs/WINDOWS.md](docs/WINDOWS.md) | [MIT](LICENSE) |
| **Android** | Kotlin, Jetpack Compose, `InputMethodService` | `android/` (`v3.1.1`) · [android/README.md](android/README.md) | [Apache 2.0](android/LICENSE) |

## Desktop quick start

Requires your own [Gemini API key](https://aistudio.google.com/).

- **Windows:** Download the installer or ZIP from [Releases](https://github.com/fadayat/voicetyping/releases/latest).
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
- **Linux from source:**
  ```bash
  git clone https://github.com/fadayat/voicetyping.git && cd voicetyping
  ./install.sh
  ```

## Android quick start

VoiceTyping for Android lives in [`android/`](android/) (`v3.1.1` source; historical `v2.0.2` beta APK on [voicetyping-android](https://github.com/fadayat/voicetyping-android/releases/latest)).

```bash
cd android
./gradlew testDebugUnitTest lintDebug assembleDebug
```

See [android/README.md](android/README.md) and [android/docs/README.az.md](android/docs/README.az.md).

## Privacy and security

- Audio is sent to Google only for user-triggered recordings; successful captures are discarded.
- Desktop keys stay in `libsecret` / `config.json` (`0600`) or Windows Credential Manager ([PRIVACY.md](PRIVACY.md)).
- Android uses `InputMethodService` only (no Accessibility, overlay, or editor reading), blocks password fields, and encrypts keys in Android Keystore ([android/PRIVACY.md](android/PRIVACY.md)).

## Development

```bash
# Desktop
uv venv --python "$(command -v python3)" --system-site-packages && uv sync --locked
uv run --locked python scripts/release_harness.py source

# Android
cd android && ./gradlew testDebugUnitTest lintDebug assembleDebug
```

See [CONTRIBUTING.md](CONTRIBUTING.md) and [SECURITY.md](SECURITY.md).
