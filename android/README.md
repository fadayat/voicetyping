# VoiceTyping for Android

[![Android](https://img.shields.io/badge/Android-8.0%2B-3DDC84?logo=android&logoColor=white)](https://developer.android.com/about/versions/oreo)
[![Kotlin](https://img.shields.io/badge/Kotlin-2.0.21-7F52FF?logo=kotlin&logoColor=white)](https://kotlinlang.org/)
[![License](https://img.shields.io/badge/License-Apache--2.0-blue.svg)](LICENSE)

Android module (`v3.1.1`) of [VoiceTyping](../README.md), built on `InputMethodService` and Gemini Live. [Azərbaycan dilində təlimat](docs/README.az.md).

<p align="center">
  <img src="docs/images/voice-keyboard.png" alt="VoiceTyping setup screen and Azerbaijani voice keyboard on Android" width="300">
</p>

## Download & setup

- **Public beta (`v2.0.2`):** [Archived Android releases](https://github.com/fadayat/voicetyping-android/releases/latest) (`az.fadayat.voicetyping.debug`).
- **v3.1.1 source (`android/`):** Uses `az.fadayat.voicetyping` with a separate signing key and can coexist with `v2.0.2`.

1. Install the APK, open **VoiceTyping**, and save your own [Gemini API key](https://aistudio.google.com/).
2. Grant microphone permission and enable **VoiceTyping səsli klaviatura** in Android keyboard settings (keep Gboard enabled).
3. Switch to VoiceTyping in any normal text field, tap **Danış**, speak, then tap **Dayandır**.

## Architecture and privacy

- **Standard IME only:** Uses `InputMethodService` and `InputConnection.commitText`; never requests Accessibility, overlay, or clipboard access, and never reads existing editor text.
- **3-tier transcription:** Streams 16 kHz mono PCM to Gemini Live with batch fallback; keeps failed audio in volatile RAM for single-field retry only.
- **Key & field safety:** Encrypts keys with Android Keystore AES-GCM and disables recording/insertion in password fields. See [PRIVACY.md](PRIVACY.md).
- **Stack:** Kotlin, Jetpack Compose, Hilt, Coroutines/Flow, OkHttp WebSocket.

## Build from source

Requires Android SDK 34 and JDK 17 or 21 (no API key needed for tests):

```bash
./gradlew testDebugUnitTest lintDebug assembleDebug
```

Output APK: `app/build/outputs/apk/debug/app-debug.apk`.

See [../CONTRIBUTING.md](../CONTRIBUTING.md) and [../SECURITY.md](../SECURITY.md). Licensed under [Apache 2.0](LICENSE).
