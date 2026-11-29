import io
import json
import os
import sys
import tempfile
import threading
import time
import unittest
import wave
from pathlib import Path
from types import ModuleType, SimpleNamespace
from unittest import mock

import numpy as np

from voicetyping import app as vt


class FakePanel:
    def __init__(self):
        self.messages = []
        self.audio_signals = []
        self.closed = False

    def show(self, text, **kwargs):
        self.messages.append(text)

    def feed_audio(self, rms, peak, envelope):
        self.audio_signals.append((rms, peak, envelope))

    def close(self):
        self.closed = True


class FakeStream:
    def __init__(self, fail_start=False, fail_stop=False):
        self.fail_start = fail_start
        self.fail_stop = fail_stop
        self.started = False
        self.stopped = False
        self.closed = False

    def start(self):
        if self.fail_start:
            raise RuntimeError("device unavailable")
        self.started = True

    def stop(self):
        self.stopped = True
        if self.fail_stop:
            raise RuntimeError("stop failed")

    def close(self):
        self.closed = True


class FakeClient:
    def __init__(self, text="hello", error=None, gate=None):
        self.text = text
        self.error = error
        self.gate = gate
        self.calls = []
        self.closed = False
        self.closed_when_called = None
        self.models = self

    def generate_content(self, **kwargs):
        self.closed_when_called = self.closed
        self.calls.append(kwargs)
        if self.gate:
            self.gate.wait(2)
        if self.error:
            raise self.error
        return SimpleNamespace(text=self.text)

    def close(self):
        self.closed = True


def voiced_audio(seconds=0.3):
    return np.full((int(vt.SAMPLE_RATE * seconds), 1), 1000, dtype=np.int16)


class AudioValidationTests(unittest.TestCase):
    def test_rejects_empty_short_and_silent_audio(self):
        self.assertEqual(vt.validate_audio([])[1], "empty")
        self.assertEqual(vt.validate_audio([voiced_audio(0.1)])[1], "too_short")
        silent = np.zeros((int(vt.SAMPLE_RATE * 0.3), 1), dtype=np.int16)
        self.assertEqual(vt.validate_audio([silent])[1], "silence")

    def test_accepts_voice_and_encodes_wav(self):
        audio, reason = vt.validate_audio([voiced_audio()])
        self.assertIsNone(reason)
        wav = vt.encode_wav(audio)
        self.assertEqual(wav[:4], b"RIFF")

    def test_native_rate_controls_validation_wav_header_and_timeout(self):
        sample_rate = 48_000
        audio = np.full((int(sample_rate * 0.30), 1), 1000, dtype=np.int16)

        validated, reason = vt.validate_audio([audio], sample_rate)

        self.assertIsNone(reason)
        with wave.open(io.BytesIO(vt.encode_wav(validated, sample_rate)), "rb") as wav:
            self.assertEqual(wav.getframerate(), sample_rate)
            self.assertEqual(wav.getnframes(), len(audio))
            self.assertEqual(wav.getsampwidth(), 2)
            self.assertEqual(wav.getnchannels(), 1)
        self.assertEqual(vt.transcription_timeout_ms(sample_rate, sample_rate), 60_250)

    def test_native_rate_short_recording_is_not_validated_as_16_khz(self):
        native_rate_audio = np.full((4_800, 1), 1000, dtype=np.int16)

        self.assertEqual(
            vt.validate_audio([native_rate_audio], sample_rate=48_000)[1],
            "too_short",
        )

    def test_extracts_dedicated_audio_transcription_response(self):
        response = SimpleNamespace(
            candidates=[
                SimpleNamespace(
                    content=SimpleNamespace(
                        parts=[
                            SimpleNamespace(
                                audio_transcription=SimpleNamespace(text="  Voice typing works.  ")
                            )
                        ]
                    )
                )
            ],
            text=None,
        )
        self.assertEqual(vt.extract_transcription_text(response), "Voice typing works.")

    def test_long_audio_gets_bounded_extended_timeout(self):
        self.assertEqual(vt.transcription_timeout_ms(vt.SAMPLE_RATE), 60_250)
        self.assertLessEqual(
            vt.transcription_timeout_ms(vt.SAMPLE_RATE * vt.MAX_RECORDING_SECONDS), 180_000
        )

    def test_audio_signal_is_bounded_and_keeps_quiet_speech_visible(self):
        quiet = np.full((192, 1), 180, dtype=np.int16)
        loud = np.full((192, 1), 32767, dtype=np.int16)

        quiet_rms, quiet_peak, quiet_envelope = vt.normalize_audio_signal(quiet)
        loud_rms, loud_peak, loud_envelope = vt.normalize_audio_signal(loud)

        self.assertGreater(quiet_rms, 0.04)
        self.assertLess(quiet_rms, loud_rms)
        self.assertLessEqual(loud_peak, 1.0)
        self.assertEqual(len(quiet_envelope), 12)
        self.assertTrue(all(0.0 <= value <= 1.0 for value in loud_envelope))


class SampleRateSelectionTests(unittest.TestCase):
    def test_prefers_16_khz_when_input_settings_accept_it(self):
        check = mock.Mock()
        query = mock.Mock()

        sample_rate = vt.select_input_sample_rate(check, query)

        self.assertEqual(sample_rate, 16_000)
        check.assert_called_once_with(
            samplerate=16_000,
            channels=1,
            dtype="int16",
        )
        query.assert_not_called()

    def test_uses_default_input_rate_when_16_khz_is_rejected(self):
        check = mock.Mock(side_effect=RuntimeError("paInvalidSampleRate"))
        query = mock.Mock(return_value={"default_samplerate": 48_000.0})

        sample_rate = vt.select_input_sample_rate(check, query)

        self.assertEqual(sample_rate, 48_000.0)
        query.assert_called_once_with(kind="input")

    def test_rejects_invalid_default_input_rate_metadata(self):
        invalid_values = (None, "invalid", 0, -1, float("nan"), float("inf"))
        for value in invalid_values:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    vt.select_input_sample_rate(
                        mock.Mock(side_effect=RuntimeError("unsupported")),
                        mock.Mock(return_value={"default_samplerate": value}),
                    )


class AnimationPanelTests(unittest.TestCase):
    class FakePipe:
        def __init__(self):
            self.writes = []
            self.closed = False

        def write(self, value):
            self.writes.append(value)
            return len(value)

        def flush(self):
            pass

        def close(self):
            self.closed = True

    class FakeProcess:
        def __init__(self, exit_event=None):
            self.stdin = AnimationPanelTests.FakePipe()
            self.stdout = AnimationPanelTests.FakePipe()
            self.exit_event = exit_event
            self.alive = True
            self.terminated = False
            self.killed = False

        def poll(self):
            if self.exit_event is not None and self.exit_event.is_set():
                self.alive = False
            return None if self.alive else 0

        def wait(self, timeout=None):
            self.alive = False
            return 0

        def terminate(self):
            self.terminated = True
            self.alive = False

        def kill(self):
            self.killed = True
            self.alive = False

    @staticmethod
    def wait_for(predicate, timeout=1.0):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate():
                return True
            time.sleep(0.005)
        return predicate()

    @staticmethod
    def make_panel(state="recording"):
        panel = vt.NotificationPanel.__new__(vt.NotificationPanel)
        panel._audio_signals = vt.queue.Queue(maxsize=1)
        panel._commands = vt.queue.Queue()
        panel._panel_ready = threading.Event()
        panel._wake = threading.Event()
        panel._state_lock = threading.Lock()
        panel._desired_show = None
        panel._desired_deadline = None
        return panel

    def test_classifies_azerbaijani_status_messages(self):
        panel = vt.NotificationPanel.__new__(vt.NotificationPanel)
        cases = {
            "Mikrofon hazırlanır…": "starting",
            "Səs yazılır — dayandırmaq üçün F8": "recording",
            "Mətnə çevrilir…": "transcribing",
            "Hazırdır — Ctrl+V ilə yapışdırın": "copied",
            "Hazırdır — başlamaq üçün F8 basın": "ready",
            "Mikrofon əlçatan deyil": "error",
            "API açarı qəbul edilmədi — Parametrləri yoxlayın": "error",
            "Səs yazısı çox qısadır": "warning",
            "Yapışdırmaq üçün hazır mətn yoxdur": "warning",
        }
        for message, expected in cases.items():
            with self.subTest(message=message):
                self.assertEqual(panel._determine_state(message), expected)

    def test_show_queues_animation_without_spawning_desktop_notifications(self):
        panel = self.make_panel()
        panel._panel_ready.set()

        with mock.patch.object(vt.subprocess, "Popen") as popen:
            panel.show("Səs yazılır — dayandırmaq üçün F8")
            queued = panel._commands.get_nowait()
            self.assertEqual(queued[0], "show")
            self.assertEqual(queued[1], "recording")

            panel.show("Hazırdır — başlamaq üçün F8 basın")
            with self.assertRaises(vt.queue.Empty):
                panel._commands.get_nowait()
            self.assertEqual(panel._desired_show[0], "recording")
            popen.assert_not_called()

    def test_active_states_do_not_expire_from_transient_status_timeout(self):
        panel = self.make_panel()

        panel.show("Mətnə çevrilir — zəhmət olmasa gözləyin", hide_after=1500)

        self.assertEqual(panel._desired_show, ("transcribing", 1500))
        self.assertIsNone(panel._desired_deadline)

        panel.show("Mikrofon hazırlanır…", hide_after=1500)
        self.assertEqual(panel._desired_show, ("starting", 1500))
        self.assertIsNone(panel._desired_deadline)

    def test_audio_queue_is_latest_only_and_stays_bounded(self):
        panel = self.make_panel()
        for value in (0.15, 0.45, 1.8):
            panel.feed_audio(value, value, (value,) * 12)

        self.assertEqual(panel._audio_signals.qsize(), 1)
        self.assertEqual(panel._audio_signals.get_nowait(), (1.0, 1.0, (1.0,) * 12))

    def test_overlay_initialization_failure_does_not_block_voice_typing(self):
        with mock.patch.object(vt.subprocess, "Popen", side_effect=OSError("no display")) as popen:
            panel = vt.NotificationPanel()
            self.assertTrue(panel._ready.is_set())
            self.assertFalse(panel._panel_ready.is_set())
            panel.close()
            self.assertFalse(panel._thread.is_alive())
            self.assertLessEqual(popen.call_count, 2)

    def test_dead_overlay_is_restarted_and_latest_state_is_replayed(self):
        first_exit = threading.Event()
        first = self.FakeProcess(exit_event=first_exit)
        replacement = self.FakeProcess()
        with mock.patch.object(
            vt.NotificationPanel, "_spawn_overlay", side_effect=[first, replacement]
        ) as spawn, mock.patch.object(
            vt.NotificationPanel, "_wait_until_ready", return_value=True
        ), mock.patch.object(
            vt.NotificationPanel, "RETRY_INITIAL_SECONDS", 0.01
        ), mock.patch.object(
            vt.NotificationPanel, "RETRY_MAX_SECONDS", 0.02
        ):
            panel = vt.NotificationPanel()
            panel.show("Səs yazılır — dayandırmaq üçün F8")
            first_exit.set()
            panel._wake.set()

            self.assertTrue(self.wait_for(lambda: spawn.call_count == 2))
            self.assertTrue(self.wait_for(lambda: bool(replacement.stdin.writes)))
            replacement_commands = "".join(replacement.stdin.writes)
            self.assertIn('"show", "recording", 0', replacement_commands)

            calls_before_close = spawn.call_count
            panel.close()
            time.sleep(0.03)
            self.assertFalse(panel._thread.is_alive())
            self.assertFalse(replacement.alive)
            self.assertEqual(spawn.call_count, calls_before_close)

    def test_expired_transient_state_is_not_replayed(self):
        panel = vt.NotificationPanel.__new__(vt.NotificationPanel)
        panel._desired_show = ("copied", 3000)
        panel._desired_deadline = 10.0

        self.assertIsNone(panel._replay_command_locked(10.001))
        self.assertIsNone(panel._desired_show)

    def test_transcription_failure_is_not_reported_as_processing(self):
        self.assertEqual(vt.NotificationPanel._determine_state("Transcription failed"), "error")


class ConfigTests(unittest.TestCase):
    def test_transcription_preferences_default_to_azerbaijani_english_and_terms(self):
        language_codes, vocabulary = vt.transcription_preferences({})

        self.assertEqual(language_codes, ("az-AZ", "en-US"))
        self.assertIn("fallback", vocabulary)
        self.assertIn("API", vocabulary)

    def test_transcription_preferences_allow_auto_detection_and_custom_terms(self):
        language_codes, vocabulary = vt.transcription_preferences(
            {
                "language_codes": [],
                "custom_vocabulary": [" fallback ", "fallback", "Kubernetes"],
            }
        )

        self.assertEqual(language_codes, ())
        self.assertEqual(vocabulary, ("fallback", "Kubernetes"))

    def test_appimage_native_library_is_resolved_from_bundle(self):
        with tempfile.TemporaryDirectory() as directory:
            library = Path(directory) / "usr/lib/x86_64-linux-gnu/libportaudio.so.2"
            library.parent.mkdir(parents=True)
            library.touch()
            with mock.patch.dict(os.environ, {"APPDIR": directory}):
                self.assertEqual(vt._bundled_appimage_library(library.name), str(library))

    def test_native_library_lookup_is_inactive_outside_appimage(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertIsNone(vt._bundled_appimage_library("libportaudio.so.2"))

    def test_version_mode_never_claims_pid_file(self):
        with mock.patch.object(vt, "acquire_pid_file") as acquire, mock.patch(
            "builtins.print"
        ) as print_message:
            self.assertEqual(vt.main(["--version"]), 0)
        acquire.assert_not_called()
        print_message.assert_called_once_with("VoiceTyping 2.4.0")

    def test_tray_recording_action_queues_toggle_without_blocking_tray(self):
        actions = {}
        fake_pystray = ModuleType("pystray")

        def menu_item(label, action):
            actions[label] = action
            return SimpleNamespace(label=label, action=action)

        class FakeIcon:
            def __init__(self, _name, _image, _title, _menu):
                pass

            def run(self):
                actions["Start/stop recording"](None, None)

        fake_pystray.MenuItem = menu_item
        fake_pystray.Icon = FakeIcon
        app = SimpleNamespace(
            request_toggle=mock.Mock(return_value=True),
            copy_last_transcription=mock.Mock(),
            copy_last_recovered_transcription=mock.Mock(),
            retry_saved_recordings=mock.Mock(),
            open_recovery_folder=mock.Mock(),
        )

        with mock.patch.dict(sys.modules, {"pystray": fake_pystray}):
            vt.run_tray(app)

        app.request_toggle.assert_called_once_with()

    def test_save_is_private_atomic_and_preserves_other_settings(self):
        with tempfile.TemporaryDirectory() as directory:
            config_dir = Path(directory) / "voicetyping"
            config_file = config_dir / "config.json"
            with mock.patch.object(vt, "CONFIG_DIR", config_dir), mock.patch.object(vt, "CONFIG_FILE", config_file):
                vt.save_config({"shortcut": "F9", "api_key": "secret"})
                self.assertEqual(os.stat(config_dir).st_mode & 0o777, 0o700)
                self.assertEqual(os.stat(config_file).st_mode & 0o777, 0o600)
                self.assertEqual(json.loads(config_file.read_text())["shortcut"], "F9")

                with mock.patch.object(vt, "_prompt_api_key", return_value="new-secret"):
                    self.assertEqual(vt.get_api_key(force=True), "new-secret")
                self.assertEqual(json.loads(config_file.read_text())["shortcut"], "F9")

    def test_pid_validation_rejects_an_unrelated_process(self):
        with mock.patch.object(vt, "is_pid_running", return_value=True), mock.patch.object(
            vt, "is_voicetyping_process", return_value=False
        ), mock.patch.object(vt.os, "kill") as kill:
            with tempfile.TemporaryDirectory() as directory:
                pid_file = Path(directory) / "voice.pid"
                pid_file.write_text("123")
                self.assertFalse(vt.send_toggle(pid_file))
        kill.assert_not_called()

    def test_process_validation_accepts_supported_launch_forms(self):
        launch_forms = (
            b"/usr/bin/python3\0/home/user/voicetyping.py\0",
            b"/home/user/.venv/bin/voicetyping\0",
            b"/usr/bin/python3\0-m\0voicetyping.app\0",
        )
        for command_line in launch_forms:
            with self.subTest(command_line=command_line), mock.patch.object(
                vt.Path, "read_bytes", return_value=command_line
            ):
                self.assertTrue(vt.is_voicetyping_process(123))

        with mock.patch.object(
            vt.Path, "read_bytes", return_value=b"/usr/bin/python3\0/tmp/unrelated.py\0"
        ):
            self.assertFalse(vt.is_voicetyping_process(123))
        with mock.patch.object(
            vt.Path,
            "read_bytes",
            return_value=b"/usr/bin/python3\0/tmp/unrelated.py\0/home/user/voicetyping.py\0",
        ):
            self.assertFalse(vt.is_voicetyping_process(123))

    def test_settings_mode_never_claims_pid_file(self):
        with mock.patch.object(vt, "get_api_key", return_value="key"), mock.patch.object(
            vt, "acquire_pid_file"
        ) as acquire:
            self.assertEqual(vt.main(["--settings"]), 0)
            acquire.assert_not_called()

    def test_non_gnome_wayland_starts_tray_before_requesting_portal_access(self):
        previous_handler = vt.signal.getsignal(vt.signal.SIGUSR1)
        environment = SimpleNamespace(is_wayland=True, is_gnome=False, is_x11=False)
        app = vt.VoiceTypingApp(FakeClient(), FakePanel())
        bootstrap = mock.Mock()

        with mock.patch.object(vt, "acquire_pid_file", return_value=True), mock.patch.object(
            vt, "release_pid_file"
        ), mock.patch("voicetyping.desktop_integration.setup_global_shortcut", return_value="not_gnome"), mock.patch(
            "voicetyping.desktop_environment.detect_desktop_environment", return_value=environment
        ), mock.patch("voicetyping.setup_shortcut.get_shortcut", return_value="<Ctrl>F9"), mock.patch.object(
            vt, "get_api_key", return_value="key"
        ), mock.patch.object(vt, "load_config", return_value={"auto_paste": True, "live_transcription": False}), mock.patch.object(
            vt, "create_client", return_value=FakeClient()
        ), mock.patch.object(vt, "NotificationPanel", return_value=FakePanel()), mock.patch.object(
            vt, "VoiceTypingApp", return_value=app
        ), mock.patch("voicetyping.desktop_integration.build_paste_action") as build_paste, mock.patch.object(
            vt, "_start_wayland_portal_bootstrap", bootstrap
        ), mock.patch.object(vt, "run_tray") as run_tray:
            self.assertEqual(vt.main([]), 0)

        bootstrap.assert_called_once_with(app, environment, "CTRL+F9", auto_paste=True)
        build_paste.assert_not_called()
        run_tray.assert_called_once_with(app)
        self.assertEqual(vt.signal.getsignal(vt.signal.SIGUSR1), previous_handler)

    def test_startup_toggle_is_buffered_and_cleanup_stays_signal_safe(self):
        previous_handler = vt.signal.getsignal(vt.signal.SIGUSR1)
        holder = {}
        cleanup_handlers = []

        class DummyApp:
            def __init__(self, client, panel, **kwargs):
                self.toggle_event = threading.Event()
                self.listener = None
                holder["app"] = self

            def request_toggle(self):
                self.toggle_event.set()
                return True

            def shutdown(self):
                cleanup_handlers.append(vt.signal.getsignal(vt.signal.SIGUSR1))

        def key_during_startup(*args, **kwargs):
            os.kill(os.getpid(), vt.signal.SIGUSR1)
            return "key"

        def run_tray(app):
            self.assertTrue(app.toggle_event.wait(1))

        def release_pid():
            cleanup_handlers.append(vt.signal.getsignal(vt.signal.SIGUSR1))

        with mock.patch.object(vt, "acquire_pid_file", return_value=True), mock.patch.object(
            vt, "release_pid_file", side_effect=release_pid
        ), mock.patch("voicetyping.desktop_integration.setup_global_shortcut", return_value="active"), mock.patch.object(
            vt, "get_api_key", side_effect=key_during_startup
        ), mock.patch.object(vt, "create_client", return_value=object()), mock.patch.object(
            vt, "NotificationPanel", return_value=FakePanel()
        ), mock.patch.object(vt, "VoiceTypingApp", DummyApp), mock.patch.object(
            vt, "run_tray", side_effect=run_tray
        ), mock.patch(
            "voicetyping.desktop_environment.detect_desktop_environment",
            return_value=SimpleNamespace(is_wayland=False, is_gnome=False, is_x11=False),
        ):
            self.assertEqual(vt.main([]), 0)

        self.assertTrue(holder["app"].toggle_event.is_set())
        self.assertTrue(all(handler != previous_handler for handler in cleanup_handlers))
        self.assertEqual(vt.signal.getsignal(vt.signal.SIGUSR1), previous_handler)


class AppStateTests(unittest.TestCase):
    def setUp(self):
        recovery_tmp = tempfile.TemporaryDirectory()
        self.addCleanup(recovery_tmp.cleanup)
        from voicetyping.recording_recovery import RecoveryStore

        recovery_factory = mock.patch(
            "voicetyping.app.RecoveryStore",
            side_effect=lambda: RecoveryStore(Path(recovery_tmp.name) / "recovery"),
        )
        recovery_factory.start()
        self.addCleanup(recovery_factory.stop)

    def test_late_portal_resources_are_closed_after_shutdown(self):
        app = vt.VoiceTypingApp(FakeClient(), FakePanel())
        app.state = "shutting_down"
        listener = mock.Mock()
        paste_action = mock.Mock()

        self.assertFalse(app.install_listener_if_running(listener))
        self.assertFalse(app.install_paste_action_if_running(paste_action))

        listener.stop.assert_called_once_with()
        paste_action.close.assert_called_once_with()

    def test_microphone_callback_records_and_feeds_compact_signal_to_panel(self):
        panel = FakePanel()
        app = vt.VoiceTypingApp(FakeClient(), panel)
        app.state = "recording"
        chunk = voiced_audio(0.02)

        app.microphone_callback(chunk, len(chunk), None, None)

        self.assertEqual(len(app.recordings), 1)
        self.assertEqual(len(panel.audio_signals), 1)
        rms, peak, envelope = panel.audio_signals[0]
        self.assertGreater(rms, 0.0)
        self.assertGreaterEqual(peak, rms)
        self.assertEqual(len(envelope), 12)

    def test_microphone_callback_does_not_use_app_control_lock(self):
        panel = FakePanel()
        app = vt.VoiceTypingApp(FakeClient(), panel)
        app.state = "recording"
        app._lock = mock.Mock()
        chunk = voiced_audio(0.02)

        app.microphone_callback(chunk, 320, None, "overflow")

        app._lock.acquire.assert_not_called()
        self.assertEqual(len(app.recordings), 1)
        np.testing.assert_array_equal(app.recordings[0], chunk)
        self.assertEqual(len(panel.audio_signals), 1)

    def test_microphone_start_failure_returns_to_idle_and_closes_stream(self):
        panel = FakePanel()
        stream = FakeStream(fail_start=True)
        app = vt.VoiceTypingApp(FakeClient(), panel, stream_factory=lambda **kwargs: stream)
        self.assertFalse(app.start_recording())
        self.assertEqual(app.state, "idle")
        self.assertTrue(stream.closed)
        self.assertIn("Mikrofon əlçatan deyil", panel.messages)

    def test_processing_blocks_overlapping_recording(self):
        gate = threading.Event()
        panel = FakePanel()
        client = FakeClient(gate=gate)
        stream = FakeStream()
        app = vt.VoiceTypingApp(client, panel)
        app.state = "recording"
        app.stream = stream
        app.recordings = [voiced_audio()]

        with mock.patch.object(vt, "copy_to_clipboard"):
            self.assertTrue(app.request_stop())
            self.assertEqual(app.state, "processing")
            self.assertFalse(app.toggle())
            gate.set()
            app.worker.join(2)

        self.assertEqual(app.state, "idle")
        self.assertEqual(len(client.calls), 1)
        self.assertTrue(stream.closed)

    def test_processing_toggle_does_not_churn_persistent_overlay_state(self):
        panel = FakePanel()
        app = vt.VoiceTypingApp(FakeClient(), panel)
        app.state = "processing"

        self.assertFalse(app.toggle())

        self.assertEqual(panel.messages, [])
        app.shutdown()

    def test_requested_toggles_serialize_slow_start_and_pending_stop(self):
        panel = FakePanel()
        app = vt.VoiceTypingApp(FakeClient(), panel)
        start_entered = threading.Event()
        release_start = threading.Event()
        stop_finished = threading.Event()
        calls = []

        def slow_start():
            calls.append("start")
            with app._lock:
                app.state = "starting"
            start_entered.set()
            release_start.wait(1)
            with app._lock:
                if not app._shutdown.is_set():
                    app.state = "recording"
            return True

        def stop():
            calls.append("stop")
            with app._lock:
                app.state = "processing"
            stop_finished.set()
            return True

        app.start_recording = slow_start
        app.request_stop = stop
        with mock.patch.object(vt, "TOGGLE_DEBOUNCE_SECONDS", 0):
            self.assertTrue(app.request_toggle())
            self.assertTrue(start_entered.wait(1))
            controller = app._toggle_thread
            self.assertTrue(app.request_toggle())
            self.assertIs(app._toggle_thread, controller)
            release_start.set()
            self.assertTrue(stop_finished.wait(1))

        self.assertEqual(calls, ["start", "stop"])
        app.shutdown()
        self.assertFalse(controller.is_alive())

    def test_pending_stop_does_not_restart_after_slow_start_failure(self):
        panel = FakePanel()
        app = vt.VoiceTypingApp(FakeClient(), panel)
        start_entered = threading.Event()
        release_start = threading.Event()
        calls = []

        def slow_failed_start():
            calls.append("start")
            with app._lock:
                app.state = "starting"
            start_entered.set()
            release_start.wait(1)
            with app._lock:
                app.state = "idle"
            return False

        app.start_recording = slow_failed_start
        with mock.patch.object(vt, "TOGGLE_DEBOUNCE_SECONDS", 0):
            self.assertTrue(app.request_toggle())
            self.assertTrue(start_entered.wait(1))
            self.assertTrue(app.request_toggle())
            release_start.set()
            with app._toggle_condition:
                self.assertTrue(
                    app._toggle_condition.wait_for(
                        lambda: app._toggle_active_action is None
                        and app._toggle_pending_action is None,
                        timeout=1,
                    )
                )

        self.assertEqual(calls, ["start"])
        self.assertEqual(app.state, "idle")
        app.shutdown()

    def test_reentrant_request_during_controller_start_uses_one_controller(self):
        panel = FakePanel()
        app = vt.VoiceTypingApp(FakeClient(), panel)
        original_start = threading.Thread.start
        controller_starts = []

        def reentrant_start(thread):
            if thread.name == "toggle-controller":
                controller_starts.append(thread)
                app.request_toggle()
            return original_start(thread)

        with mock.patch.object(vt, "TOGGLE_DEBOUNCE_SECONDS", 0), mock.patch.object(
            threading.Thread, "start", reentrant_start
        ):
            self.assertTrue(app.request_toggle())

        self.assertEqual(controller_starts, [app._toggle_thread])
        with app._toggle_condition:
            self.assertIsNone(app._toggle_pending_action)
        app.shutdown()
        self.assertFalse(app._toggle_thread.is_alive())

    def test_shutdown_waits_for_startup_route_cleanup(self):
        from voicetyping.audio_routing import ActiveInputRoute, AudioSelection

        panel = FakePanel()
        route_changed = threading.Event()
        release_activation = threading.Event()
        route_restored = threading.Event()
        shutdown_finished = threading.Event()

        class BlockingRouter(vt.SystemAudioRouter):
            def activate(self, on_route=None):
                selection = AudioSelection(
                    21,
                    "test_input",
                    "Test microphone",
                    "Test output",
                    "test",
                    "test",
                )
                route = ActiveInputRoute(selection, route_restored.set)
                if on_route is None or not on_route(route):
                    raise AssertionError("route owner rejected startup")

                def change_route():
                    route_changed.set()
                    release_activation.wait(1)

                route._activate(change_route)
                if route.cancelled:
                    route.restore()
                    raise vt.AudioRoutingError("activation cancelled")
                return route

        app = vt.VoiceTypingApp(
            FakeClient(),
            panel,
            stream_factory=lambda **kwargs: FakeStream(),
            audio_router=BlockingRouter(),
        )
        with mock.patch.object(vt, "TOGGLE_DEBOUNCE_SECONDS", 0):
            self.assertTrue(app.request_toggle())
        self.assertTrue(route_changed.wait(1))
        controller = app._toggle_thread

        def shut_down():
            app.shutdown()
            shutdown_finished.set()

        shutdown_thread = threading.Thread(target=shut_down)
        shutdown_thread.start()
        self.assertFalse(shutdown_finished.wait(0.05))
        release_activation.set()
        self.assertTrue(shutdown_finished.wait(1))
        shutdown_thread.join(1)

        self.assertTrue(route_restored.is_set())
        self.assertFalse(controller.is_alive())
        self.assertEqual(app.state, "shutting_down")

    def test_shutdown_restores_route_without_waiting_forever_for_stuck_stream(self):
        panel = FakePanel()
        stream_start_entered = threading.Event()
        release_stream = threading.Event()
        route_restored = threading.Event()

        class BlockingStream(FakeStream):
            def start(self):
                stream_start_entered.set()
                release_stream.wait(2)
                super().start()

        route = SimpleNamespace(
            selection=SimpleNamespace(
                source_description="Test microphone",
                reason="test",
                device_api="test",
            ),
            restore=route_restored.set,
        )
        router = SimpleNamespace(activate=lambda: route)
        app = vt.VoiceTypingApp(
            FakeClient(),
            panel,
            stream_factory=lambda **kwargs: BlockingStream(),
            audio_router=router,
        )
        with mock.patch.object(vt, "TOGGLE_DEBOUNCE_SECONDS", 0):
            self.assertTrue(app.request_toggle())
        self.assertTrue(stream_start_entered.wait(1))
        controller = app._toggle_thread

        try:
            with mock.patch.object(vt, "TOGGLE_SHUTDOWN_JOIN_SECONDS", 0.05):
                app.shutdown()

            self.assertTrue(route_restored.is_set())
            self.assertTrue(panel.closed)
            self.assertTrue(controller.is_alive())
        finally:
            release_stream.set()
            controller.join(1)

        self.assertFalse(controller.is_alive())
        self.assertEqual(app.state, "shutting_down")

    def test_success_uses_transcription_model_and_copies_once(self):
        panel = FakePanel()
        client = FakeClient(text="  Salam dünya.  ")
        app = vt.VoiceTypingApp(client, panel)
        app.state = "processing"

        with mock.patch.object(vt, "copy_to_clipboard") as copy:
            app._stop_and_transcribe(FakeStream(fail_stop=True), [voiced_audio()])

        copy.assert_called_once_with("Salam dünya.")
        self.assertEqual(client.calls[0]["model"], vt.TRANSCRIPTION_MODEL)
        transcription_config = client.calls[0]["config"].audio_transcription_config
        self.assertEqual(transcription_config.language_codes, ["az-AZ", "en-US"])
        self.assertIn("fallback", transcription_config.custom_vocabulary)
        self.assertEqual(app.last_text, "Salam dünya.")
        self.assertEqual(app.state, "idle")

    def test_quota_exhausted_falls_back_to_secondary_model(self):
        panel = FakePanel()
        calls = []

        class QuotaFallbackClient:
            def __init__(self):
                self.models = self
                self.closed = False

            def generate_content(self, **kwargs):
                calls.append(kwargs)
                if kwargs["model"] == vt.TRANSCRIPTION_MODEL:
                    error = RuntimeError("RESOURCE_EXHAUSTED quota exceeded")
                    error.code = 429
                    raise error
                return SimpleNamespace(text="Salam fallback.")

            def close(self):
                self.closed = True

        app = vt.VoiceTypingApp(QuotaFallbackClient(), panel)
        app.state = "processing"
        with mock.patch.object(vt, "copy_to_clipboard") as copy:
            app._stop_and_transcribe(FakeStream(), [voiced_audio()])

        copy.assert_called_once_with("Salam fallback.")
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0]["model"], vt.TRANSCRIPTION_MODEL)
        self.assertEqual(calls[1]["model"], vt.FALLBACK_MODELS[0])
        self.assertIn("code-switching", calls[1]["contents"][0])
        self.assertIn("az-AZ, en-US", calls[1]["contents"][0])
        self.assertIn("GitHub", calls[1]["contents"][0])
        self.assertEqual(app.last_text, "Salam fallback.")
        self.assertEqual(app.state, "idle")

    def test_empty_response_is_not_copied(self):
        panel = FakePanel()
        app = vt.VoiceTypingApp(FakeClient(text="  "), panel)
        app.state = "processing"
        with mock.patch.object(vt, "copy_to_clipboard") as copy:
            app._stop_and_transcribe(FakeStream(), [voiced_audio()])
        copy.assert_not_called()
        self.assertIn("Danışıq başa düşülmədi — yenidən sınayın", panel.messages)

    def test_clipboard_failure_keeps_last_text_for_retry(self):
        panel = FakePanel()
        app = vt.VoiceTypingApp(FakeClient(text="kept text"), panel)
        app.state = "processing"
        with mock.patch.object(vt, "copy_to_clipboard", side_effect=RuntimeError("clipboard")):
            app._stop_and_transcribe(FakeStream(), [voiced_audio()])
        self.assertEqual(app.last_text, "kept text")
        self.assertTrue(any("mətn yadda saxlanıldı" in message for message in panel.messages))

    def test_shutdown_closes_active_resources(self):
        panel = FakePanel()
        client = FakeClient()
        stream = FakeStream()
        app = vt.VoiceTypingApp(client, panel)
        app.state = "recording"
        app.stream = stream
        app.shutdown()
        self.assertEqual(app.state, "shutting_down")
        self.assertTrue(stream.stopped)
        self.assertTrue(stream.closed)
        self.assertTrue(client.closed)
        self.assertTrue(panel.closed)

    def test_shutdown_does_not_close_client_before_worker_uses_it(self):
        gate = threading.Event()
        panel = FakePanel()
        client = FakeClient(gate=gate)
        app = vt.VoiceTypingApp(client, panel)
        app.state = "recording"
        app.stream = FakeStream()
        app.recordings = [voiced_audio()]

        with mock.patch.object(vt, "copy_to_clipboard") as copy:
            self.assertTrue(app.request_stop())
            app.shutdown()
            gate.set()
            app.worker.join(2)

        self.assertFalse(client.closed_when_called)
        self.assertTrue(client.closed)
        copy.assert_not_called()


class ClipboardTests(unittest.TestCase):
    def test_copy_retries_once(self):
        with mock.patch.object(vt.pyperclip, "copy", side_effect=[RuntimeError("busy"), None]) as copy:
            with mock.patch.object(vt.time, "sleep"):
                vt.copy_to_clipboard("text")
        self.assertEqual(copy.call_count, 2)


class KeyringAndTrayTests(unittest.TestCase):
    def test_keyring_lookup_and_store_use_stdin_without_secret_in_argv(self):
        with tempfile.TemporaryDirectory() as directory:
            config_dir = Path(directory) / "voicetyping"
            config_file = config_dir / "config.json"
            calls = []

            def fake_run(args, **kwargs):
                calls.append((args, kwargs))
                if args[:2] == ["secret-tool", "lookup"]:
                    return SimpleNamespace(returncode=1, stdout="", stderr="")
                return SimpleNamespace(returncode=0, stdout="", stderr="")

            with mock.patch.object(vt, "CONFIG_DIR", config_dir), mock.patch.object(
                vt, "CONFIG_FILE", config_file
            ), mock.patch.object(vt, "_keyring_available", return_value=True), mock.patch.object(
                vt, "_prompt_api_key", return_value="top-secret-key"
            ), mock.patch.object(vt.subprocess, "run", side_effect=fake_run):
                vt.save_config({"keyring_only": True})
                result = vt.get_api_key(force=False)

            self.assertEqual(result, "top-secret-key")
            store_calls = [entry for entry in calls if entry[0][:2] == ["secret-tool", "store"]]
            self.assertEqual(len(store_calls), 1)
            store_args, store_kwargs = store_calls[0]
            self.assertNotIn("top-secret-key", " ".join(store_args))
            self.assertEqual(store_kwargs.get("input"), "top-secret-key")
            self.assertNotIn("api_key", json.loads(config_file.read_text(encoding="utf-8")))

    def test_dynamic_tray_image_reflects_state_and_recovered_badge(self):
        idle = vt.create_tray_image()
        recording = vt.create_tray_image(state="recording")
        processing = vt.create_tray_image(state="processing")
        badged = vt.create_tray_image(state="idle", has_recovered=True)

        self.assertEqual(idle.getpixel((32, 32))[:3], (137, 180, 250))
        self.assertEqual(recording.getpixel((32, 32))[:3], (243, 139, 168))
        self.assertEqual(processing.getpixel((32, 32))[:3], (249, 226, 175))
        self.assertEqual(badged.getpixel((50, 14))[:3], (166, 227, 161))


if __name__ == "__main__":
    unittest.main()
