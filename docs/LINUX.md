# VoiceTyping on Linux

Detailed Linux system dependencies, PipeWire audio routing, desktop compatibility, and configuration options.

## System packages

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

## Source installer layout

`./install.sh` places VoiceTyping under `~/.local/bin/voicetyping`, adds an Applications menu entry and autostart entry, and configures the GNOME shortcut when it can do so without replacing an existing shortcut. Locked Python libraries live in a release-specific virtual environment with user site packages disabled; system GTK and audio libraries stay owned by the distribution package manager.

## PipeWire microphone routing

Before each recording, VoiceTyping selects the microphone belonging to the active PipeWire output device so wired, USB, and Bluetooth headsets follow your current output choice. WirePlumber switches a Bluetooth headset to its microphone profile during recording and restores its music profile afterward. If the selected source starts muted, VoiceTyping temporarily unmutes it and restores the prior mute state afterward.

Inspect the current routing decision without opening the microphone:

```bash
uv run python voicetyping.py --audio-info
```

## Desktop compatibility

| Environment | Behavior |
| --- | --- |
| **GNOME** | Installer configures `F8` when available. Wayland paste uses a temporary Mutter input session (with XDG Remote Desktop portal fallback); X11 uses X11 keyboard input. |
| **Other X11 desktops** | Listens for the configured shortcut and sends paste shortcuts directly. |
| **Other Wayland desktops** | Opens the tray and requests XDG Desktop Portal permission for global shortcuts and keyboard paste in the background; falls back to clipboard when unavailable or declined. |
| **Standalone terminals** | Recognized AT-SPI terminals (`Ptyxis`, `GNOME Console`, `GNOME Terminal`, `Konsole`, etc.) receive `Ctrl+Shift+V`. Non-AT-SPI Wayland terminals (`Alacritty`, `Kitty`, `Foot`) may require manual paste. |

Test portal permissions and paste on non-GNOME Wayland desktops without microphone or API key:

```bash
uv run python tests/manual_wayland_portal_smoke.py
```

## Settings

Add optional keys to `~/.config/voicetyping/config.json` and restart:

| Setting | Default | Purpose |
| --- | --- | --- |
| `"shortcut"` | `"F8"` | Global shortcut (`<Ctrl><Alt>F8` or `Ctrl+Alt+F8`) |
| `"auto_paste"` | `true` | Set `false` to leave transcript on clipboard only |
| `"live_transcription"` | `true` | Set `false` to use complete-recording batch mode only |
| `"language_codes"` | `["az-AZ", "en-US"]` | Speech recognition hint list; `[]` enables unrestricted auto-detection |
| `"custom_vocabulary"` | Built-in list | Bias recognition toward technical terms; `[]` disables it |
| `"restore_clipboard"` | `false` | Restore previous clipboard text briefly after auto-paste |
| `"keyring_only"` | `false` | Store Gemini key only in `libsecret` (`secret-tool`), skipping `config.json` fallback |

## Limits and fallback behavior

- Maximum recording duration: 7 minutes.
- Recordings under 0.25 s or detected as silence are rejected before copy or batch fallback.
- Switches to batch transcription if Live is unavailable, drops, overflows, or finalization exceeds 3 s (with a 60 s Live cooldown). Partial Live text is never pasted as final output.
- Clipboard integration requires `wl-clipboard` (Wayland) or `xclip` (X11).
- Never sends `Enter`; multiline terminal pastes remain subject to your shell's bracketed-paste settings.
