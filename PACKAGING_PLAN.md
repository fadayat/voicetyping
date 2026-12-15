# VoiceTyping packaging and release gates

## Release candidates on 2026-12-15

| Candidate | Source and packaging | Published download |
| --- | --- | --- |
| Desktop `v2.4.0` | Linux and shared Python code in [src/voicetyping/](src/voicetyping/), Windows integration in [src/voicetyping/windows/](src/voicetyping/windows/). Linux packages consume one tested wheel. Windows builds from the same commit with the Windows extra. | [v2.3.2](https://github.com/fadayat/voicetyping/releases/tag/v2.3.2) |
| Android `android-v3.1.1` | The Gradle project in [android/](android/) sets `versionName = "3.1.1"` and `versionCode = 16`. | [android-v2.0.2 beta APK](https://github.com/fadayat/voicetyping/releases/tag/android-v2.0.2) |

### Checks before the desktop draft

[Source and wheel checks](https://github.com/fadayat/voicetyping/actions/runs/49502942533),
[Windows packaging](https://github.com/fadayat/voicetyping/actions/runs/49502942713)
and [Android CI](https://github.com/fadayat/voicetyping/actions/runs/49502942556)
passed on [`baf2c43`](https://github.com/fadayat/voicetyping/commit/baf2c4315abc4c673019326e3f5397c97a9e888e).
This includes [the upgrade to `actions/download-artifact@v8`](https://github.com/fadayat/voicetyping/pull/11)
and the [Android 3.1.1 release notes](android/CHANGELOG.md).

The [manual artifact build](https://github.com/fadayat/voicetyping/actions/runs/49502944314)
on the same commit passed all four build jobs and skipped draft creation.
Both Linux jobs downloaded the same wheel archive with `download-artifact@v8`.
The Ubuntu 24.04 job checked the amd64 package contents, installation and
version. The Windows job tested installation, the packaged executable,
single-instance protection, reinstall, startup cleanup and uninstall.

All four downloaded archives matched GitHub's SHA-256 digests. The wheel,
AppImage, `.deb`, Windows ZIP and installer matched their checksum files.
The `.zsync` metadata matched the AppImage name, size and content, and
`SELFTEST.json` reported success. On Fedora 44 the isolated AppImage harness
verified normal and extract-and-run startup and the static ELF runtime.
Both launches reported `VoiceTyping 2.4.0`. These checks did not exercise a
live desktop session or microphone.

### Earlier checks on `75b0c23` (2026-12-14)

| Local gate | Result |
| --- | --- |
| `uv run --locked python scripts/release_harness.py source` | Lock and requirements export matched. Compilation and 237 application tests passed. The Windows suite ran 55 tests on Linux with 49 passes and 6 skips (4 Windows-only and 2 requiring a Tk display). |
| `uv build --wheel` and the `release_harness.py wheel` gate | A clean install passed module discovery, imports, `voicetyping --version` and `voicetyping-toggle --help`. Two installer runs in one temporary home preserved private configuration and two rollback releases. The archive also contained all seven Windows modules. |
| `cd android && ./gradlew --no-daemon testDebugUnitTest lintDebug assembleDebug` | JDK 21, SDK 34 and Gradle 8.11.1. All 78 JVM tests passed with zero skips. Lint reported 0 errors and 18 warnings. The build produced `3.1.1-debug` (code 16) in 1m 8s, with all 62 tasks executed. |

The wheel and Android build used a clean temporary export of the commit.
The harness received the new wheel's path through `--wheel`. This SHA-256
identifies only the local wheel. Each release run generates its own checksums.

```text
a15a58878706f6a3a834b21546fbb90e6f53bc304caf43edbbb9908d9ff5ab48  voicetyping-2.4.0-py3-none-any.whl
```

GitHub Actions passed [source and wheel checks](https://github.com/fadayat/voicetyping/actions/runs/48316314571),
[Windows packaging](https://github.com/fadayat/voicetyping/actions/runs/48316315002)
and [Android debug CI](https://github.com/fadayat/voicetyping/actions/runs/48316314642)
on this commit. Windows CI built the ZIP and installer and verified installation,
self-test, mutex protection, reinstall, startup cleanup and uninstall. The earlier
Ubuntu package check on `2caf4df` applies only to that older build.

### Desktop draft and publication

1. Confirm CI on the final commit before tagging. The
   [tag workflow](.github/workflows/release-tag.yml) checks the package version,
   rebuilds all packages and creates a **draft only**. Verify the new assets
   against the draft's own checksums. Earlier hashes identify earlier builds.
2. Before publication, test the packaged apps on real desktops. On Linux
   check tray and overlay, quick and held F8, built-in, USB and Bluetooth
   microphones, mute restoration, Azerbaijani and English dictation, terminal
   paste, offline recovery, shortcuts and autostart. On [Windows](docs/WINDOWS.md)
   check microphone capture, Live transcription and paste into the focused application.
3. Leave the draft unpublished until a maintainer reviews the
   [changelog](CHANGELOG.md), packages, checksums and interactive test results.

### Before tagging `android-v3.1.1`

On `f7a8245`, all 78 JVM tests and `lintVitalRelease` passed on JDK 21
without release signing configured. See the [Android verification record](android/PROJECT_STATE.md).

1. Confirm [Android CI](.github/workflows/android.yml) on the chosen commit.
   Run `connectedDebugAndroidTest` on Android 14. Configure signing privately
   and run `assembleRelease` in `android/` for a fresh signed build.
   Verify the minified APK's signature, package, version, IME declaration,
   permissions and SHA-256. Check for embedded credentials.
2. Follow the [device checklist](android/HARNESS.md) on the signed APK. Check
   setup alongside the beta, microphone and Bluetooth routing, Live dictation,
   cancellation, retry, editor-specific Undo, password fields and keyboard switching.
3. Review the [Android release notes](android/CHANGELOG.md), signed APK
   and checksum before approving the tag. Android CI builds debug
   only. The desktop `v*` workflow does not handle `android-*` tags, so Android
   packaging and publication require separate review.

## Historical desktop checkpoints

PR #5 merged in `baecb0a`. The following notes preserve the v2.3.0 work as
recorded at the time. The release gates above supersede the old action lists.

<details>
<summary>v2.3.0 implementation, packaging and pre-merge checks</summary>

## Historical v2.3.0 phase status

| Phase | Status | Checkpoint | Latest checkpoint commit | Next step |
| --- | --- | --- | --- | --- |
| 1. Protect existing work and select base | Complete | Dirty audio-routing and recovery work is preserved on separate branches; `feat/v2.3-unified` starts from `origin/main` at v2.2.0; audio routing is cherry-picked. | `f6f83c8` | Port recording recovery and correct route lifetime on the v2.2 streaming lifecycle. |
| 2. Integrate audio routing and recovery | Complete | Route lifetime now covers the full recording. Private spooling, pending retry, cancellation, RAM-only recovered text, and manual deletion behavior are covered by focused tests. | `8d13007` | Move the maintained modules into `src/voicetyping/` and make package imports relative. |
| 3. Create one installable Python package | Complete | All maintained modules now live under `src/voicetyping/`; imports are relative, the root launcher is thin, and the wheel exposes both console commands from `voicetyping.__version__`. | `fc5e291` | Regenerate the dependency lock/export, then make every installer consume the same wheel. |
| 4. Make wheel the source for all installers | Complete | `uv.lock` and the hash-pinned export agree. `install.sh`, AppImage, and `.deb` now validate and install one supplied wheel; the isolated installer passed twice while preserving two rollback releases. | `3a6084f` | Validate the release harness and finish the privacy, README, and changelog documentation. |
| 5. Add release harness and documentation | Complete | The isolated source and wheel harnesses pass, cover every packaged module and both entry points, and verify the installer twice without reading the user's app state. README, changelog, privacy, metainfo, and manual smoke steps describe v2.3 behavior. | `5b1b3a5` | Validate CI syntax and make PR, manual-artifact, and tag workflows consume the same tested wheel. |
| 6. Add CI and draft-release automation | Complete | PR/main runs source and wheel gates. Manual runs build AppImage and `.deb` from the tested wheel without publishing. Matching `v*` tags run both artifact harnesses, create checksums and `.zsync`, then prepare a draft release only. | `f505c9d` | Run the final local gates and leave desktop artifact smoke tests pending until CI produces release candidates. |
| 7. Release gates | Automated gates complete; interactive smoke pending | PR #5 passes source, wheel, AppImage, and Ubuntu `.deb` jobs. Downloaded checksums pass, and the AppImage passes normal launch, extract-and-run, version, and static-runtime checks on Fedora. | `9436f09` | Launch the candidate AppImage for tray, F8, headset, mixed-language, and recovery smoke tests. |
| 8. Stabilize rapid controls | Automated checks complete; live X11 smoke pending | Shortcut, tray, signal, and portal requests use one bounded controller. X11 repeat pairs are filtered, startup feedback is immediate, and provisional audio routes are restored safely during shutdown. | `4d3aaab` | Run the fixed developer source and verify that rapid or held F8 input cannot strand the tray icon or overlay. |
| 9. Preserve mixed-language terms | Developer runtime active; live speech result pending | Azerbaijani and English hints plus configurable technical vocabulary now reach both Live and batch transcription. Generic fallback prompts preserve code-switching. | `d551ea0` | Verify embedded terms such as `fallback`, `API`, and `GitHub` in Azerbaijani sentences. |
| 10. Restore muted headset capture | Complete | PipeWire sources that begin muted are temporarily unmuted only for an explicit recording, then restored on stop, error, or shutdown. The user confirmed a real Buds2 Pro recording and the source returned to `MUTED`. | `5d85ef1` | Keep this behavior in the wheel, `.deb`, and AppImage artifact smoke tests. |
| 11. Publish review branch | Complete | `feat/v2.3-unified` is available on `origin` with all v2.3 source, tests, documentation, and local checkpoints. | `4d1cd65` | Open a draft pull request for CI and review. |
| 12. Open review pull request | Complete | Draft PR #5 targets `main` from `feat/v2.3-unified`; its source-and-wheel check started automatically. | `feadc54` | Push this checkpoint, then run the authorized manual AppImage/`.deb` workflow from the same branch. |
| 13. Bootstrap pre-merge artifacts | Complete | GitHub cannot dispatch a new workflow before it reaches the default branch. The read-only artifact workflow now also accepts an explicit `build-release-artifacts` PR label, without enabling release publication. | `de54b89` | Push this checkpoint, apply the artifact label to PR #5, and inspect all resulting jobs and packages. |
| 14. Fix AppRun v2 bootstrap | Complete | Artifact run `43822116243` passed source, wheel, and `.deb`, but AppRun v2 rejected the shell launcher while selecting an ELF architecture. The recipe now uses bundled Python for builder setup, retains the launcher as the final runtime entry point, and passes all 210 local source tests. | `8b0eec5` | Push the fix, retrigger the label gate, and inspect the rebuilt artifacts. |
| 15. Validate review artifacts | Automated checks complete; interactive smoke pending | Run `43822778205` passes source, wheel, AppImage, and Ubuntu `.deb` validation while skipping release publication. All three downloaded checksums pass; the AppImage also passes the Fedora artifact harness. | `9436f09` | Start the downloaded AppImage and complete the user-visible desktop smoke test before merging or tagging. |
| 16. Launch AppImage candidate | Basic user smoke complete; extended cases pending | The developer service is stopped, the downloaded AppImage runs as `voicetyping-appimage-v2_3.service` without restarts, and the user confirms the candidate works interactively. | `2837496` | Keep the extended rapid-control, mixed-language, and recovery cases visible as post-merge release gates. |
| 17. Approve PR merge | Complete | The user explicitly authorizes merging PR #5 after the downloaded AppImage works locally. The latest source-and-wheel check and the full candidate artifact run pass. | `a7e0d3c` | Push this approval checkpoint, mark PR #5 ready, merge it into `main`, and record the resulting merge commit. |

## Decisions

- Keep one maintained source tree in `src/voicetyping/`. The root
  `voicetyping.py` remains a small developer-compatibility launcher.
- Use `voicetyping.__version__` as the runtime version. The package metadata,
  wheel, AppImage, `.deb`, and `v*` tag must agree.
- Keep `uv.lock` authoritative. Generate `requirements.txt` with hashes from
  that lock for builders that consume pip requirements.
- Build one wheel per CI/release run. Pass that exact wheel to AppImage and
  `.deb` builds.
- Keep user configuration, API-key storage, desktop shortcuts, autostart
  behavior, and release rollback directories intact.
- Support Python 3.10+, x86_64 AppImage, and Ubuntu 24.04 amd64 `.deb`.
- Use CI for AppImage toolchain installation. Do not add that toolchain to the
  Fedora developer host.
- Manual artifact builds upload workflow artifacts only. A `v*` tag may create
  a GitHub draft release after validation. Human review remains the publish
  gate. PyPI is out of scope.

## Release gates

- Source harness passes lock, export, compile, and offline unit checks.
- Wheel harness installs into a clean virtual environment and verifies every
  application module and both console commands.
- `install.sh` passes twice against one isolated home directory.
- AppImage checksum, normal launch, extract-and-run, and static runtime checks
  pass.
- `.deb` metadata, contents, clean Ubuntu install, and `--version` checks pass.
- AppImage and `.deb` both report the candidate version and contain the same wheel's package.
- Manual smoke test covers checksum, launch/tray, F8 start/stop, built-in and
  USB/Bluetooth microphones, successful transcription, offline failure and
  later recovery, autostart, and shortcut behavior.
- Review the draft release and its checksums before publishing it.

## Phase 7 local checkpoint

- `scripts/release_harness.py source` passes lock/export checks, compilation,
  and all 210 offline tests.
- The Fedora developer runtime starts with the distribution Python, GTK/Cairo
  modules, tray process, overlay process, and private legacy-spool migration.
- The previous `2.3.0` wheel and `.deb` checkpoint passed clean-environment
  imports, both console entry points, two isolated `install.sh` runs, Ubuntu
  24.04 build/install, version, and checksum checks. Repeat these gates after
  the developer smoke test because the legacy-spool runtime fix changed source.
- Shell syntax and all workflow YAML files parse successfully.
- Final review fixes cover AppImage toggle identity across transient mounts,
  fail-closed ELF inspection, exact `.deb` metadata comparison, recovery of
  interrupted WAV staging files, and FIFO access to every recovered text.
- AppImage artifact checks and the desktop smoke test remain pending. Draft PR
  #5 is open, and the authorized manual artifact workflow is the next phase.
  No tag or release action is authorized.

## Rapid-control checkpoint

- [x] Serialize shortcut, tray, signal, and portal toggle requests through one
  lifetime-scoped controller.
- [x] Preserve the requested start/stop intent across slow or failed device
  startup without creating delayed extra recordings.
- [x] Filter X11 release/press auto-repeat pairs while allowing a genuine key
  release and later press.
- [x] Show microphone preparation immediately and ignore input while a
  transcription is already processing.
- [x] Publish a provisional PipeWire route before changing the default input,
  make restoration thread-safe, and keep Quit bounded if a device backend is
  stuck.
- [x] Pass 84 focused lifecycle tests and all 206 offline source tests.
- [ ] Restart the Fedora developer runtime with commit `4d3aaab` and manually
  verify normal F8, quick double press, held F8, tray toggle, and input during
  transcription.
- [ ] Rebuild and rerun wheel and Ubuntu `.deb` gates after the live smoke test.

Next step: launch the fixed developer source for the manual rapid-control smoke
test. Draft PR #5 is open, and package CI is authorized. No tag or release
action is authorized.

## Mixed-language checkpoint

- [x] Default transcription hints include both `az-AZ` and `en-US` while an
  explicit empty language list still enables unrestricted auto-detection.
- [x] A small built-in developer vocabulary includes `fallback`, `API`, and
  other common technical terms; users can replace or disable it in config.
- [x] Live, primary batch, recovery retry, and generic batch fallback paths use
  the same language intent and preserve code-switching.
- [x] README, changelog, and privacy documentation describe vocabulary behavior
  and disclosure to Google.
- [x] Pass 94 focused transcription tests and all 208 offline source tests.
- [x] Restart the Fedora developer runtime with commit `d551ea0`; the tray and
  overlay processes are active from the unified source package.
- [ ] Manually verify Azerbaijani sentences containing `fallback`, `API`, and
  `GitHub`.
- [ ] Rebuild and rerun wheel and Ubuntu `.deb` gates after the live smoke test.

Next step: run the mixed-language speech smoke test from the active developer
service. Draft PR #5 is open, and package CI is authorized. No tag or release
action is authorized.

## Muted-headset checkpoint

- [x] Confirm the failing Buds2 Pro PipeWire source reported `Volume: 1.00
  [MUTED]` while recording startup itself succeeded.
- [x] Preserve the selected source's initial mute state before changing the
  default microphone.
- [x] Temporarily unmute only after the requested source becomes active.
- [x] Restore both the prior source mute and default-input state on stop,
  startup failure, concurrent shutdown, or normal completion.
- [x] Pass 80 focused routing/lifecycle tests and all 210 offline source tests.
- [x] Run commit `5d85ef1` from a persistent local developer environment and
  verify the real muted Buds2 Pro route becomes unmuted, then muted again.
- [x] Complete a real Buds2 Pro recording and confirm the source returns to its
  original `MUTED` state afterward.
- [ ] Verify `fallback`, `API`, and `GitHub` inside Azerbaijani speech.
- [ ] Rebuild and rerun wheel and Ubuntu `.deb` gates after the live smoke test.

Next step: keep the confirmed headset behavior in the rebuilt wheel, `.deb`,
and AppImage checks. Draft PR #5 is open, and package CI is authorized. No tag
or release action is authorized.

## Remote branch checkpoint

- [x] Push `feat/v2.3-unified` to `origin` after 210 offline tests and the
  user-confirmed Buds2 Pro recording smoke test.
- [x] Open draft PR #5 into `main`; its source-and-wheel check starts
  automatically.
- [x] Run the label-gated AppImage and Ubuntu `.deb` workflow from the review
  branch without publishing a release.
- [x] Download the wheel, AppImage, and `.deb`; verify every checksum and run
  the AppImage harness on Fedora.
- [ ] Complete the interactive AppImage desktop smoke test before any tag or
  draft release.

Next step: merge the user-approved PR while keeping the remaining interactive
release cases visible. No tag, draft release, or publication action is
authorized.

## Artifact workflow bootstrap checkpoint

- [x] Confirm the initial `workflow_dispatch` request fails with HTTP 404
  because `release-artifacts.yml` is not yet present on the default branch.
- [x] Keep `workflow_dispatch` for normal post-merge manual builds.
- [x] Add a read-only PR `labeled` trigger gated by the exact
  `build-release-artifacts` label.
- [x] Keep draft-release creation disabled for the PR-label path.
- [x] Push the checkpoint and apply the label to draft PR #5.
- [x] Pass source, wheel, and Ubuntu `.deb` validation in run `43822116243`.
- [x] Diagnose the AppImage failure as AppRun v2 rejecting a shell-script main
  executable during architecture selection.
- [x] Push the ELF bootstrap fix and retrigger the PR label gate.
- [x] Pass wheel, AppImage, and `.deb` validation in run `43822778205`; confirm
  the draft-release job is skipped.
- [x] Download all artifacts from run `43822778205`.
- [x] Verify all SHA-256 files and pass the AppImage harness on Fedora with
  version `2.3.0`, normal execution, extract-and-run, and static ELF checks.
- [ ] Complete tray, F8, headset, mixed-language, offline-recovery, shortcut,
  and autostart smoke tests interactively.

Next step: merge the user-approved PR while keeping the extended interactive
cases as release gates. No tag, draft release, or publication action is
authorized.

## AppImage desktop smoke checkpoint

- [x] Stop the transient developer service without changing the existing
  installed release or login autostart files.
- [x] Point the current GNOME F8 binding to the downloaded AppImage's
  `--toggle` command.
- [x] Start `voicetyping-appimage-v2_3.service`; confirm the application and
  overlay processes are active with zero service restarts.
- [x] Receive the user's confirmation that the downloaded AppImage works in
  the live desktop session.
- [ ] Verify normal F8 start/stop, quick double press, held F8, tray toggle, and
  input while transcription is processing.
- [ ] Verify Buds2 Pro capture and restoration of its original mute state.
- [ ] Speak Azerbaijani sentences containing `fallback`, `API`, and `GitHub`.
- [ ] Verify successful transcription plus offline failure and later recovery.
- [ ] Decide whether to keep the candidate running or restore the developer
  service after the smoke test.

Next step: perform the live F8, headset, and mixed-language checks in the
running AppImage. The old installed v2.2.0 login autostart remains unchanged;
PR #5 merge is authorized, but no tag, draft release, or publication action is
authorized.

## Merge approval checkpoint

- [x] Confirm PR #5 is cleanly mergeable into `main`.
- [x] Pass the latest PR source-and-wheel check at commit `a7e0d3c`.
- [x] Pass wheel, AppImage, and Ubuntu `.deb` jobs in artifact run
  `43822778205` and keep draft-release creation skipped.
- [x] Confirm the downloaded AppImage remains active with zero service
  restarts; receive the user's live success confirmation.
- [x] Receive explicit user authorization to merge PR #5.
- [x] Merge PR #5 into `main` in `baecb0a`.

</details>
