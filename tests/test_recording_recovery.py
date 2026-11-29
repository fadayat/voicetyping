import os
import tempfile
import threading
import time
import unittest
import wave
from pathlib import Path
from unittest import mock

import numpy as np

from voicetyping import app as vt
from voicetyping.recording_recovery import RecordingSpool, RecoveryStore


class FakePanel:
    def __init__(self):
        self.messages = []

    def show(self, message, **_kwargs):
        self.messages.append(message)

    def close(self):
        pass


class FakeClient:
    def close(self):
        pass


class RecoveryStoreTests(unittest.TestCase):
    def test_discard_removes_the_file_after_finish_already_returned(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            spool = store.start_spool()
            spool.offer(b"\x01\x00" * 800)
            raw = spool.finish()
            self.assertTrue(raw.is_file())

            spool.discard()

            self.assertFalse(raw.exists())

    def test_spool_open_collision_does_not_discard_existing_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory) / "existing.recording.pcm"
            raw.write_bytes(b"existing audio")
            spool = RecordingSpool(raw)

            with self.assertRaises(FileExistsError):
                spool.finish()
            spool.discard()

            self.assertEqual(raw.read_bytes(), b"existing audio")

    def test_spool_queues_audio_while_directory_preparation_is_slow(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            preparing = threading.Event()
            continue_preparing = threading.Event()

            def prepare_directory():
                preparing.set()
                if not continue_preparing.wait(timeout=2):
                    raise TimeoutError("directory preparation was not released")
                return RecoveryStore.ensure_directory(store)

            store.ensure_directory = prepare_directory
            started = time.monotonic()
            spool = store.start_spool()
            first = b"first chunk"
            second = b"second chunk"

            self.assertLess(time.monotonic() - started, 0.25)
            self.assertTrue(preparing.wait(timeout=1))
            spool.offer(first)
            spool.offer(second)
            self.assertFalse(spool.path.exists())

            continue_preparing.set()
            raw = spool.finish()

            self.assertEqual(raw.read_bytes(), first + second)
            self.assertEqual(os.stat(raw).st_mode & 0o777, 0o600)

    def test_spool_reports_directory_preparation_failure_without_leaking_thread(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            failure = OSError("recovery storage unavailable")

            def fail_preparing_directory():
                raise failure

            store.ensure_directory = fail_preparing_directory
            spool = store.start_spool()
            spool.offer(b"audio queued before storage failure")

            with self.assertRaisesRegex(OSError, "recovery storage unavailable"):
                spool.finish()

            self.assertFalse(spool._thread.is_alive())
            self.assertFalse(spool.path.exists())

    def test_discard_during_directory_preparation_skips_file_creation(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            preparing = threading.Event()
            continue_preparing = threading.Event()

            def prepare_directory():
                preparing.set()
                if not continue_preparing.wait(timeout=2):
                    raise TimeoutError("directory preparation was not released")
                return RecoveryStore.ensure_directory(store)

            store.ensure_directory = prepare_directory
            spool = store.start_spool()
            self.assertTrue(preparing.wait(timeout=1))
            with mock.patch.object(spool._thread, "join", lambda timeout=None: None):
                spool.discard()

            self.assertTrue(spool._thread.is_alive())
            continue_preparing.set()
            threading.Thread.join(spool._thread, timeout=1)

            self.assertFalse(spool._thread.is_alive())
            self.assertFalse(spool.path.exists())

    def test_discard_after_finish_timeout_removes_file_when_writer_closes(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            writing = threading.Event()
            continue_writing = threading.Event()

            def pause_fsync(_descriptor):
                writing.set()
                if not continue_writing.wait(timeout=2):
                    raise TimeoutError("file sync was not released")

            monotonic_calls = 0

            def advancing_monotonic():
                nonlocal monotonic_calls
                monotonic_calls += 1
                return 0.0 if monotonic_calls == 1 else float(monotonic_calls)

            with mock.patch("voicetyping.recording_recovery.os.fsync", pause_fsync), mock.patch(
                "voicetyping.recording_recovery.time.monotonic", advancing_monotonic
            ):
                spool = store.start_spool()
                spool.offer(b"audio queued before discard")
                self.assertTrue(writing.wait(timeout=1))
                with mock.patch.object(
                    spool._thread, "join", lambda timeout=None: None
                ):
                    spool.discard()

                self.assertTrue(spool._thread.is_alive())
                self.assertTrue(spool.path.exists())
                continue_writing.set()
                threading.Thread.join(spool._thread, timeout=1)

            self.assertFalse(spool._thread.is_alive())
            self.assertFalse(spool.path.exists())

    def test_permissions_and_interrupted_spool_recovery(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            spool = store.start_spool()
            spool.offer(b"\x01\x00" * 1600)
            raw = spool.finish()
            with mock.patch.object(store, "_pid_is_alive", return_value=False):
                pending = store.recover_incomplete_spools()
            self.assertFalse(raw.exists())
            self.assertEqual(len(pending), 1)
            self.assertEqual(os.stat(store.root).st_mode & 0o777, 0o700)
            self.assertEqual(os.stat(pending[0]).st_mode & 0o777, 0o600)
            with wave.open(str(pending[0]), "rb") as audio:
                self.assertEqual(audio.getframerate(), 16000)
                self.assertEqual(audio.getnframes(), 1600)

    def test_crash_recovery_keeps_capture_sample_rate(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            spool = store.start_spool(48000)
            spool.offer(b"\x01\x00" * 4800)
            spool.finish()
            with mock.patch.object(store, "_pid_is_alive", return_value=False):
                pending = store.recover_incomplete_spools()[0]
            with wave.open(str(pending), "rb") as audio:
                self.assertEqual(audio.getframerate(), 48000)

    def test_legacy_spool_timestamp_is_not_treated_as_sample_rate(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            store.ensure_directory()
            raw = store.root / "1794420446284008947.recording.pcm"
            raw.write_bytes(b"\x01\x00" * 800)

            pending = store.recover_incomplete_spools()

            self.assertEqual(len(pending), 1)
            self.assertFalse(raw.exists())
            with wave.open(str(pending[0]), "rb") as audio:
                self.assertEqual(audio.getframerate(), 16000)
                self.assertEqual(audio.getnframes(), 800)

    def test_out_of_range_spool_sample_rate_falls_back_safely(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            store.ensure_directory()
            raw = store.root / "123.999999999999.recording.pcm"
            raw.write_bytes(b"\x01\x00" * 80)

            pending = store.recover_incomplete_spools()

            with wave.open(str(pending[0]), "rb") as audio:
                self.assertEqual(audio.getframerate(), 16000)

    def test_save_and_manual_discard(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            path = store.save_audio(b"wav bytes")
            self.assertEqual(os.stat(path).st_mode & 0o777, 0o600)
            self.assertEqual(store.pending_files(), [path])
            store.discard(path)
            self.assertEqual(store.pending_files(), [])

    def test_complete_staging_wav_is_recovered_after_process_termination(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            store.ensure_directory()
            destination = store.root / "123.pending.wav"
            temporary = store.root / f".{destination.name}.{os.getpid() + 1}.tmp"
            temporary.write_bytes(vt.encode_wav(np.ones(800, dtype=np.int16)))
            temporary.chmod(0o644)

            with mock.patch.object(store, "_pid_is_alive", return_value=False):
                recovered = store.recover_incomplete_spools()

            self.assertEqual(recovered, [destination])
            self.assertFalse(temporary.exists())
            self.assertEqual(os.stat(destination).st_mode & 0o777, 0o600)
            with wave.open(str(destination), "rb") as audio:
                self.assertEqual(audio.getnframes(), 800)

    def test_invalid_staging_wav_is_removed_without_touching_unrelated_files(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            store.ensure_directory()
            temporary = store.root / f".broken.pending.wav.{os.getpid() + 1}.tmp"
            unrelated = store.root / ".notes.tmp"
            matching_symlink = (
                store.root / f".linked.pending.wav.{os.getpid() + 2}.tmp"
            )
            temporary.write_bytes(b"partial wav")
            unrelated.write_text("keep", encoding="utf-8")
            matching_symlink.symlink_to(unrelated)

            with mock.patch.object(store, "_pid_is_alive", return_value=False):
                self.assertEqual(store.recover_incomplete_spools(), [])

            self.assertFalse(temporary.exists())
            self.assertEqual(unrelated.read_text(encoding="utf-8"), "keep")
            self.assertTrue(matching_symlink.is_symlink())

    def test_live_process_staging_wav_is_not_touched(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            store.ensure_directory()
            temporary = store.root / f".active.pending.wav.{os.getpid()}.tmp"
            temporary.write_bytes(vt.encode_wav(np.ones(80, dtype=np.int16)))

            with mock.patch.object(store, "_pid_is_alive", return_value=True):
                self.assertEqual(store.recover_incomplete_spools(), [])

            self.assertTrue(temporary.exists())

    def test_impossible_pid_is_not_alive(self):
        self.assertFalse(RecoveryStore._pid_is_alive(10**100))


class RecoveryAppTests(unittest.TestCase):
    def test_transcription_failure_preserves_pending_wav(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            app = vt.VoiceTypingApp(FakeClient(), FakePanel(), recovery_store=store)
            app.state = "processing"
            app._batch_transcribe = mock.Mock(side_effect=RuntimeError("offline"))
            with mock.patch("voicetyping.app.copy_to_clipboard"):
                app._stop_and_transcribe(None, [np.full((4800, 1), 1000, dtype=np.int16)])
            self.assertEqual(len(store.pending_files()), 1)
            self.assertEqual(os.stat(store.pending_files()[0]).st_mode & 0o777, 0o600)
            app.shutdown()

    def test_failed_recording_preservation_and_copy_after_retry(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            app = vt.VoiceTypingApp(FakeClient(), FakePanel(), recovery_store=store)
            pending = app._preserve_failed_recording(
                vt.encode_wav(np.ones(4000, dtype=np.int16)), None, vt.SAMPLE_RATE
            )
            self.assertTrue(pending.exists())
            self.assertEqual(store.pending_files(), [pending])
            app._batch_transcribe = mock.Mock(return_value="Recovered words")
            # Recovery execution uses the app client and closes it after one pass.
            client = mock.Mock()
            app._recovery_client_factory = lambda: client
            with mock.patch("voicetyping.app.sf.read", return_value=(np.ones(4000, dtype=np.int16), 16000)):
                app._recovery_event.set()
                app._recovery_thread = threading.Thread(target=app._recovery_loop, daemon=True)
                app._recovery_thread.start()
                deadline = time.monotonic() + 2
                while pending.exists() and time.monotonic() < deadline:
                    time.sleep(0.01)
            self.assertFalse(pending.exists())
            self.assertEqual(app.last_recovered_text, "Recovered words")
            with mock.patch("voicetyping.app.copy_to_clipboard") as copy:
                self.assertTrue(app.copy_last_recovered_transcription())
            copy.assert_called_once_with("Recovered words")
            self.assertEqual(app._recovered_texts, [])
            self.assertIsNone(app.last_recovered_text)
            app.shutdown()

    def test_multiple_recoveries_remain_accessible_until_successful_copy(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            pending = [store.save_audio(value) for value in (b"first", b"second")]
            app = vt.VoiceTypingApp(FakeClient(), FakePanel(), recovery_store=store)
            app._batch_transcribe = mock.Mock(side_effect=["First text", "Second text"])
            app._recovery_client_factory = lambda: FakeClient()
            app._recovery_event.set()
            with mock.patch(
                "voicetyping.app.sf.read",
                return_value=(np.ones(4000, dtype=np.int16), 16000),
            ):
                app._recovery_thread = threading.Thread(
                    target=app._recovery_loop, daemon=True
                )
                app._recovery_thread.start()
                deadline = time.monotonic() + 2
                while any(path.exists() for path in pending) and time.monotonic() < deadline:
                    time.sleep(0.01)

            self.assertFalse(any(path.exists() for path in pending))
            self.assertEqual(app._recovered_texts, ["First text", "Second text"])
            self.assertEqual(app.last_recovered_text, "Second text")
            with mock.patch("voicetyping.app.copy_to_clipboard") as copy:
                self.assertTrue(app.copy_last_recovered_transcription())
            copy.assert_called_once_with("First text\n\nSecond text")
            self.assertEqual(app._recovered_texts, [])
            self.assertIsNone(app.last_recovered_text)
            app.shutdown()

    def test_clipboard_failure_keeps_recovered_text_queued(self):
        with tempfile.TemporaryDirectory() as directory:
            app = vt.VoiceTypingApp(
                FakeClient(),
                FakePanel(),
                recovery_store=RecoveryStore(Path(directory) / "recovery"),
            )
            app._recovered_texts = ["Keep this text"]
            app.last_recovered_text = "Keep this text"

            with mock.patch(
                "voicetyping.app.copy_to_clipboard",
                side_effect=RuntimeError("clipboard unavailable"),
            ):
                self.assertFalse(app.copy_last_recovered_transcription())

            self.assertEqual(app._recovered_texts, ["Keep this text"])
            self.assertEqual(app.last_recovered_text, "Keep this text")
            app.shutdown()

    def test_retry_pause_prevents_removing_pending_audio(self):
        with tempfile.TemporaryDirectory() as directory:
            store = RecoveryStore(Path(directory) / "recovery")
            pending = store.save_audio(b"fake-wav")
            app = vt.VoiceTypingApp(FakeClient(), FakePanel(), recovery_store=store)
            app._recovery_pause.set()
            app._recovery_client_factory = lambda: FakeClient()
            app._recovery_event.set()
            app._recovery_thread = threading.Thread(target=app._recovery_loop, daemon=True)
            app._recovery_thread.start()
            time.sleep(0.05)
            self.assertTrue(pending.exists())
            app.shutdown()


if __name__ == "__main__":
    unittest.main()
