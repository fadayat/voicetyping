# Changelog

All notable changes are documented here. This project follows [Semantic Versioning](https://semver.org/).

## [3.1.1]

This entry covers the 3.0–3.1.1 rewrite since the 2.0.2 beta. The release
build installs alongside the beta. Enable its keyboard, grant microphone
access and enter your API key again.

### Added

- Choose automatic detection or dictate in Azerbaijani, English, Turkish, Russian or Arabic. Switch between Verbatim and Smart modes and include English terms in mixed speech.
- Save up to 100 vocabulary terms for Verbatim transcription and the Gemini Flash fallback.
- Tap or hold to speak, watch the timer and waveform, and optionally preview the latest two lines of speech. Cancel during startup, recording or processing.
- Retry a failed recording from memory in the same field. Undo the last insertion, swipe the spacebar to move the cursor or use the new punctuation and editing keys.
- Verify the API key, try dictation and review monthly usage and cost estimates in the English or Azerbaijani setup app. Bluetooth microphone routing and automatic listening are opt-in.

### Changed

- Rebuilt microphone capture and Gemini Live streaming. If Live times out, the keyboard retries the full recording with batch transcription and can fall back to Gemini Flash.
- New installations keep the keyboard open after dictation. Tap Stay/Auto to change this, hold the comma to switch back or hold Back to open the keyboard picker.

### Fixed

- Fixed stalls on rapid restarts and slow connections, and reduced clipped endings and false silence detection for quiet speech.
- Kept the keyboard switch visible on narrow screens. Moving the cursor or changing the selection clears Undo, and late audio callbacks cannot carry a recording into another field.

## [2.0.2] - 2026-10-27

### Changed

- Accepted finalized post-stop Live transcripts after a 250 ms settle window instead of waiting up to 3 seconds for a missing `turnComplete` signal.
- Kept the existing 3-second protection and batch fallback when no finalized transcript arrives.
- Continued to keep interim/live transcript text out of the UI.

## [2.0.1] - 2026-10-27

### Changed

- Prepared the Gemini Live WebSocket while the voice keyboard is visible.
- Reduced audio chunks from 100 ms to 50 ms for lower streaming latency.
- Reduced the post-commit keyboard-switch delay from 450 ms to 100 ms.
- Added debug-only timing metrics without logging audio, transcripts, or credentials.
- Prevented a failed in-flight preconnect from opening a duplicate Live connection.
- Guarded delayed microphone callbacks with an editor and recording-session token.

Live interim transcription remains intentionally disabled.

## [2.0.0] - 2026-10-27

### Changed

- Replaced the floating overlay and Accessibility service with a standard Android input method.
- Inserted transcripts directly through `InputConnection.commitText`.
- Returned to the previous keyboard after successful transcription.
- Reduced declared app permissions to internet and microphone.
- Updated setup UI and documentation for the keyboard-based flow.

### Removed

- Display-over-other-apps permission and floating overlay service.
- Accessibility permission and paste service.
- Foreground microphone service, notification permission, and clipboard fallback.

### Security

- Blocked voice recording and transcript insertion in password fields.
- Removed screen-control and overlay capabilities that sensitive apps can treat as app-access risks.

## [1.0.4] - 2026-10-26

### Added

- Drag-to-close target for stopping the floating overlay service.
- Unit coverage for dismiss-target geometry.

### Changed

- Improved floating-orb drag behavior and close-target feedback.

## [1.0.3] - 2026-10-26

### Fixed

- Prevented the app from remaining indefinitely in the “preparing text” state.
- Accepted a finalized live transcript when the service omits `turnComplete`.
- Added bounded live connection, finalization, batch-call, and UI processing timeouts.

### Changed

- Started microphone capture and the Gemini Live connection in parallel.
- Queued early audio and sent it immediately after live setup completes.
- Retained batch transcription as a fallback for live-route failure.

## [1.0.0] - 2026-10-25

### Added

- Floating system-wide voice typing control.
- Azerbaijani Gemini transcription.
- Android Keystore-backed API key storage.
- Safe accessibility paste with password-field exclusion.
