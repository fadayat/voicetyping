<div align="center">

# VoiceTyping

**Speak once. Keep typing on Linux and Windows.**

Press `F8`, speak, then press it again. VoiceTyping transcribes the recording
with Gemini and pastes the final text into the field you kept focused.

[Website](https://voicetyping1.vercel.app/) ·
[Changelog](CHANGELOG.md) ·
[MIT license](LICENSE)

</div>

[![VoiceTyping website preview](docs/website-preview.png)](https://voicetyping1.vercel.app/)

VoiceTyping is an open-source desktop dictation utility for Linux and Windows.
It streams audio while you speak, keeps the complete recording as a fallback,
and inserts only the finalized transcript. Both platforms share one recording
and Gemini transcription core, with native desktop integration per platform.

## One shortcut, three steps

| Step | What VoiceTyping does |
| --- | --- |
| **1. Capture** | `F8` starts and stops a recording. Linux can follow the active PipeWire output; Windows uses its selected default input. |
| **2. Transcribe** | Gemini Live handles the active stream. The complete recording can use batch transcription if Live fails. |
| **3. Insert** | The final text is copied and pasted with `Ctrl+V`, or `Ctrl+Shift+V` in recognized standalone terminals. |

VoiceTyping never sends the Enter key. If automatic paste is unavailable, the
transcript remains on the clipboard.

## Install

You need a supported Linux distribution or Windows 10/11 x64, an internet
connection, and your own [Gemini API key](https://aistudio.google.com/).

### Download a ready package

Open the [latest published desktop release](https://github.com/fadayat/voicetyping/releases/latest).
For Linux, save the package and its matching `.sha256` file in a new directory,
then run the commands below from that directory.

**Windows 10/11 on x86_64:**

Download the Windows ZIP from a project release, verify `SHA256SUMS.txt`,
extract the complete folder, and run `VoiceTyping.exe`. See the
[Windows guide](docs/WINDOWS.md) for use, privacy, build, and verification
details.

**Ubuntu 24.04 on x86_64:**

```bash
sha256sum --check voicetyping_*_ubuntu24.04_amd64.deb.sha256
sudo apt install ./voicetyping_*_ubuntu24.04_amd64.deb
```

**Other modern x86_64 Linux distributions:**

```bash
sha256sum --check VoiceTyping-*-x86_64.AppImage.sha256
mkdir -p ~/.local/bin
install -m 0755 ./VoiceTyping-*-x86_64.AppImage ~/.local/bin/VoiceTyping.AppImage
~/.local/bin/VoiceTyping.AppImage
```

Keep the AppImage at that path after the first launch so the GNOME `F8`
shortcut continues to find it. Both packages still need your Gemini API key and
the desktop services listed in [Compatibility](#compatibility).

### Install from source

<details>
<summary>Install the required system packages</summary>

### Fedora

```bash
sudo dnf install wl-clipboard xclip portaudio python3-tkinter \
  python3-gobject python3-cairo gtk3 libappindicator-gtk3 \
  libayatana-appindicator-gtk3 gcc python3-devel kernel-headers
```

### Debian and Ubuntu

```bash
sudo apt update
sudo apt install xclip wl-clipboard libportaudio2 python3-tk python3-gi \
  python3-gi-cairo gir1.2-gtk-3.0 gir1.2-ayatanaappindicator3-0.1 \
  python3-venv build-essential python3-dev linux-libc-dev
```

### Arch Linux

```bash
sudo pacman -S --needed base-devel linux-api-headers python python-pip tk \
  python-gobject python-cairo gtk3 libappindicator portaudio libsndfile \
  wl-clipboard xclip
```

</details>

Clone the repository and run the installer as your regular user:

```bash
git clone https://github.com/fadayat/voicetyping.git
cd voicetyping
chmod +x install.sh
./install.sh
```

The installer places VoiceTyping under `~/.local/bin/voicetyping`, adds an
Applications menu entry and autostart entry, and configures the GNOME shortcut
when it can do so without replacing an existing shortcut. Locked Python
libraries go into a release-specific virtual environment with user site
packages disabled; system GTK and audio libraries stay owned by the distribution
package manager. On the first update from a flat source install, the installer
saves its application modules under `~/.local/bin/voicetyping/releases/` before
switching to the new release.

## Use VoiceTyping

1. Launch **VoiceTyping** from the Applications menu.
2. Enter your Gemini API key on first run.
3. Focus a text field and press your configured shortcut (`F8` by default).
4. Speak, then press the shortcut again. Keep the destination focused until the text is
   inserted.

The floating indicator grows with your voice, flows while the transcript is
finalized, and disappears when the text is ready. It stays click-through and
does not take keyboard focus.

Before each recording on PipeWire desktops, VoiceTyping prefers the microphone
belonging to the active output device. This lets wired, USB, and Bluetooth
headsets follow the desktop's current output choice. WirePlumber switches a
Bluetooth headset to its microphone profile for the recording and restores its
music profile afterward. VoiceTyping stops with a clear warning instead of
silently using the laptop microphone when an active headset has no input. If
the selected PipeWire source starts muted, VoiceTyping temporarily unmutes it
for the explicit recording and restores the previous mute state afterward.

Show the current non-sensitive routing decision without opening the microphone:

```bash
uv run python voicetyping.py --audio-info
```

## Compatibility

| Environment | Behavior |
| --- | --- |
| **Windows 10/11** | A native global shortcut, Windows Credential Manager, clipboard delivery, guarded automatic paste, tray controls, and optional startup are supported. |
| **GNOME** | The installer can add the configured global shortcut (`F8` by default). Wayland paste uses a temporary Mutter input session; X11 paste uses X11 keyboard input. |
| **Other X11 desktops** | With an active X11 display, VoiceTyping listens for the configured shortcut and can send the paste shortcut. |
| **Other Wayland desktops** | VoiceTyping opens the tray first, then requests XDG Desktop Portal permission for the configured shortcut and keyboard paste in the background. If the portal is missing or permission is declined, use the tray and paste from the clipboard. |
| **Standalone terminals** | Recognized AT-SPI terminals (`Ptyxis`, `GNOME Console`, `GNOME Terminal`, `Konsole`, etc.) receive `Ctrl+Shift+V` on Linux. Terminals without AT-SPI support (such as `Alacritty`, `Kitty`, or `Foot` on Wayland) or custom setups may need manual paste. |
| **Editors and ordinary fields** | Receive the standard `Ctrl+V` shortcut. |

GNOME automatic paste uses a private Mutter API with XDG Remote Desktop portal fallback when available, so a GNOME update or locked screen can still leave text on the clipboard. Other Wayland desktops depend on their Global Shortcuts and Remote Desktop portal implementations and the user's permission. The animation requires a composited desktop.

## Privacy and local data

- Audio is sent to Google only for recordings you start. A failed Live session
  may resend the complete recording through batch transcription, and a saved
  failed recording may be retried later after the original session has ended.
- Successful recordings are not archived. If transcription fails, VoiceTyping
  may temporarily keep a private recovery recording until retry succeeds or
  you delete it. Successfully recovered texts stay queued in memory until you
  copy them from the tray or exit. See [PRIVACY.md](PRIVACY.md) for details.
- VoiceTyping does not log audio, transcript text, or API keys.
- On Linux, when `secret-tool` (`libsecret`) is available, the API key is mirrored
  to your desktop keyring and also saved in `~/.config/voicetyping/config.json`
  (`0600`) as an early-boot fallback unless `"keyring_only": true` is set. On
  Windows, it is stored in Windows Credential Manager.
- Configuration files, environment files, recordings, and logs should remain
  local. This repository includes no API key.

## Settings

On Linux, the tray menu contains **Settings (API Key)**. On Windows, use the
settings window. You can also provide the key with the `GEMINI_API_KEY`
environment variable.

Add optional settings to the existing configuration JSON, then restart the app:

| Setting | Default | Purpose |
| --- | --- | --- |
| `"shortcut": "<Ctrl><Alt>F8"` | `"F8"` | Set the global shortcut. Accepts GNOME markup or plus-separated forms such as `Ctrl+Alt+F8`. |
| `"auto_paste": false` | `true` | Keep the transcript on the clipboard without sending a paste shortcut. |
| `"live_transcription": false` | `true` | Use the complete-recording batch path. |
| `"language_codes"` | `["az-AZ", "en-US"]` | Recognize Azerbaijani speech with embedded English words. Use `[]` for unrestricted automatic detection. |
| `"custom_vocabulary"` | Small developer-term list | Bias recognition toward terms such as `fallback`, `API`, and `GitHub`. A configured list replaces the built-in list; use `[]` to disable it. |
| `"restore_clipboard": true` | `false` | Restore the previous clipboard text briefly after automatic paste succeeds (Linux). |
| `"keyring_only": true` | `false` | Store the Gemini API key only in GNOME Keyring / `libsecret` without keeping a fallback copy in `config.json` (Linux). |

<details>
<summary>Recording limits and failure behavior</summary>

- A recording can run for up to seven minutes.
- Recordings shorter than 0.25 seconds and recordings detected as silence are
  rejected before copy or batch fallback.
- VoiceTyping switches to batch transcription when Live is unavailable, the
  connection breaks, audio buffering overflows, or finalization exceeds three
  seconds. Partial Live text is never used as the final result.
- Failed Live attempts have a 60-second cooldown.
- Clipboard support needs `wl-clipboard` on Wayland or `xclip` on X11.
- Multiline text pasted into a terminal may execute commands according to that
  terminal and shell's own settings, even though VoiceTyping never presses
  Enter.

</details>

## Development

```bash
uv venv --python "$(command -v python3)" --system-site-packages
uv sync --locked
uv run voicetyping
uv run python -m unittest discover -s tests
uv run --locked python scripts/release_harness.py source
```

Build one wheel with `uv build --wheel --out-dir dist`; release packages consume
that same wheel. Build and test the Windows ZIP on Windows x64 with
`./packaging/windows/build.ps1`. `requirements.txt` is generated with hashes
from `uv.lock` for Linux package builders. GTK3, Cairo, GObject, Tkinter,
PortAudio, and clipboard tools remain Linux system dependencies. See [DESIGN.md](DESIGN.md)
for the internal design, [HARNESS.md](HARNESS.md) for build checks, and
[PACKAGING_PLAN.md](PACKAGING_PLAN.md) for release gates.

On a non-GNOME Wayland desktop, `uv run python tests/manual_wayland_portal_smoke.py`
checks portal permission, the `F8` binding, and clipboard paste in a focused
test field. It uses a fixed test phrase and needs no microphone or API key.

## Contributing and security

Read [CONTRIBUTING.md](CONTRIBUTING.md) before opening an issue or pull request.
For security or privacy disclosures, follow [SECURITY.md](SECURITY.md) rather
than opening a public issue.

## License

VoiceTyping is available under the [MIT License](LICENSE).
