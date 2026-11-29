# Changelog

## 2.4.0

### Added

- Continuous background PipeWire output/input monitoring (`pw-dump --monitor`), direct 16 kHz microphone stream open with native-rate fallback, and staged signal-only `--toggle` launchers across AppImage, `.deb`, and `install.sh` source installs.
- `gtk-launch` fallback in `voicetyping-toggle` when systemd user autostart units are unavailable on GNOME scopes.
- XDG Remote Desktop portal fallback for GNOME Wayland automatic paste when Mutter `RemoteDesktop` is unavailable while the screen is unlocked.
- Anti-aliasing prefilter in the live PCM resampler for native microphone sample rates above 16 kHz.
- Language (`language_codes`) and `custom_vocabulary` context hints in batch fallback prompts, with a streamlined 3-model `FALLBACK_MODELS` chain.
- Optional GNOME Keyring / `libsecret` (`secret-tool`) API key storage (`"keyring_only"`), dynamic state/recovery tray icon, and optional `"restore_clipboard"` restoration after successful Linux auto-paste.

### Fixed

- Pre-warmed GI bindings outside the 80 ms AT-SPI focus lookup budget and filtered desktop shell processes (`gnome-shell`, `mutter-x11-frames`, etc.) so focused AT-SPI terminals such as `Ptyxis` reliably receive `Ctrl+Shift+V`.
- Enabled line-buffered stdout/stderr in `voicetyping.app` and launchers so `journalctl` records diagnostics immediately.

## 2.3.2

### Added

- Per-user Windows x64 Inno Setup installer
  (`VoiceTyping-2.3.2-windows-x64-setup.exe`) alongside the portable
  `VoiceTyping-windows-x64.zip` archive, with `SHA256SUMS.txt` covering both
  artifacts and automated CI install/upgrade/mutex/uninstall verification.

## 2.3.1

### Added

- Windows 10/11 x64 desktop support with a native global shortcut, tray and
  settings UI, guarded automatic paste, startup control, and Credential Manager
  storage for the Gemini API key.
- A PyInstaller ZIP build with packaged self-test, optional real Gemini smoke
  test, dependency manifest, third-party notices, and SHA-256 checksum.
- Windows CI alongside the existing Linux source, AppImage, and Ubuntu package
  checks.

### Changed

- Linux and Windows now share audio validation, resampling, Gemini batch
  transcription, Live transcription, and crash-recovery storage logic.

## 2.3.0

### Added

- Private recovery for recordings whose transcription fails. Pending audio uses
  owner-only permissions and can be retried after connectivity returns.
- PipeWire microphone selection based on the active output device, with route
  restoration after recording.
- One installable Python package used by developer runs, the AppImage, and the
  Ubuntu package.
- A release harness for source, wheel, AppImage, and `.deb` checks, plus CI for
  manual artifact builds and tag-triggered draft releases.

### Fixed

- Legacy crash spools without an encoded sample rate now recover at 16 kHz
  instead of interpreting their timestamp as an invalid WAV sample rate.
- Developer environments use the distribution Python so GTK, Cairo, and
  GObject modules installed by the system package manager remain available.
- Rapid shortcut and tray presses are serialized through one bounded toggle
  controller, while X11 auto-repeat is ignored until the key is released.
- Microphone preparation now has immediate visual feedback, and repeated input
  during transcription no longer churns or strands the overlay state.
- Azerbaijani and English are hinted together, while Live and batch
  transcription share configurable vocabulary for embedded technical terms.
- Muted PipeWire headset microphones are temporarily unmuted only for an
  explicit recording, then their prior mute state is restored.

### Privacy

- Successful recordings are not archived. Failed recordings may remain in the
  private recovery folder until retry succeeds or the user deletes them.
- A successful recovery retry removes its audio and queues every recovered text
  in application memory until the user copies it from the tray.
- Complete temporary WAV files left by an interrupted atomic save are promoted
  to pending recovery files on the next start; invalid staging files are cleaned.
- See [PRIVACY.md](PRIVACY.md).

## 2.2.0

### Improved

- Repacked AppImages with a static type-2 runtime so they run without host
  `libfuse.so.2`.
- Made the AppImage shortcut send its toggle signal without starting Python,
  removing the noticeable delay after pressing the recording shortcut.
- Added native microphone sample-rate fallback when 16 kHz capture is
  unavailable, resampling native input for Gemini Live while retaining the
  original audio for batch fallback.
- Added a locked Python dependency set shared by development and package builds.
- Selected shortcut and paste behavior from the active desktop session.
- Added X11 keyboard injection for paste and kept unsupported Wayland sessions
  on the clipboard fallback.
- Added XDG portal shortcuts and permission-based keyboard paste for other
  Wayland desktops, with clipboard fallback when unavailable or declined.
- Unified custom shortcut parsing across GNOME, XDG portals, and X11.
- Moved Wayland permission requests to the background so the tray stays usable.
- Saved legacy flat source modules as a rollback snapshot on first migration,
  then switched the active release atomically.
- Closed failed Wayland keyboard sessions and disabled broken automatic paste.
- Installed both X11 and Wayland clipboard tools in Debian packages.

## 2.1.1

### Added

- Ready-to-install Ubuntu 24.04 `.deb` package with bundled Python libraries.
- Portable x86_64 AppImage with an embedded Python runtime and desktop metadata.
- Reproducible package build scripts and a GitHub Actions packaging workflow.
- A `--version` command for package smoke tests and support diagnostics.

### Improved

- GNOME shortcuts created from an AppImage now target the persistent AppImage
  file instead of its temporary mount path.
- Packaged installations use a stable launcher path for the GNOME F8 shortcut.

## 2.1.0

### Added

- Live transcription during F8 recordings, with manual start/stop boundaries and
  the complete-recording batch path retained as a fallback.
- A transparent, audio-reactive orb in an isolated GTK/Cairo renderer, without
  status text or desktop notifications.
- Automatic clipboard copy and paste after finalization. Recognized standalone
  terminals receive Ctrl+Shift+V; ordinary text fields keep Ctrl+V.
- Configuration options to disable Live transcription or automatic paste and
  to customize language hints. Azerbaijani is the default hint.
- Offline tests for recording lifecycle, streaming failures, clipboard ordering,
  terminal detection, animation, and global shortcut behavior.

### Improved

- Bounded audio buffering and per-recording session isolation, including capture
  of final microphone chunks and cancellation on shutdown.
- Standard-library F8 signal helper and startup toggle handling.
- Sanitized diagnostics without transcript, microphone content, or API-key logs.
- Installation of all runtime modules and documentation for Linux dependencies,
  setup, privacy, and compatibility limits.

### Compatibility and privacy

- Users provide their own Gemini API key. No shared or personal key is included.
- Audio is sent to Google during user-initiated recording. Failed Live sessions
  may resend the complete recording through batch transcription.
- GNOME Wayland automatic paste uses a private Mutter API and may vary across
  desktop versions. Unknown terminals and custom paste bindings may need manual
  paste. No fixed 0.2-second clipboard delay is added.
- Automatic paste never injects Enter. Multiline terminal text may still execute
  commands depending on the shell and terminal settings.
