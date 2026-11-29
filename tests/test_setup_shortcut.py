import os
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from voicetyping.setup_shortcut import (
    SHORTCUT_NOT_GNOME,
    build_shortcut_command,
    find_binding_collision,
    find_owned_binding,
    get_shortcut,
    setup_gnome_shortcut,
)


class ShortcutOwnershipTests(unittest.TestCase):
    def test_get_shortcut_normalizes_config_to_gnome_binding(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "config.json"
            config.write_text(json.dumps({"shortcut": "Control+Alt+F8"}))
            with patch("voicetyping.setup_shortcut.CONFIG_FILE", str(config)):
                self.assertEqual(get_shortcut(), "<Ctrl><Alt>F8")

    def test_invalid_shortcut_config_falls_back_to_default(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "config.json"
            config.write_text(json.dumps({"shortcut": "Ctrl+"}))
            with patch("voicetyping.setup_shortcut.CONFIG_FILE", str(config)):
                self.assertEqual(get_shortcut(), "F8")

    @patch.dict(os.environ, {"APPIMAGE": "/home/user/Voice Typing.AppImage"}, clear=True)
    def test_appimage_shortcut_uses_persistent_image_path(self):
        self.assertEqual(
            build_shortcut_command(),
            "'/home/user/Voice Typing.AppImage' --toggle",
        )

    def test_appimage_shortcut_stages_private_signal_launcher(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = Path(directory) / "runtime"
            runtime.mkdir(mode=0o700)
            appdir = Path(directory) / "mount"
            launcher = appdir / "usr/bin/voicetyping-launcher"
            launcher.parent.mkdir(parents=True)
            launcher.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            with patch.dict(
                os.environ,
                {
                    "APPIMAGE": "/home/user/Voice Typing.AppImage",
                    "APPDIR": str(appdir),
                    "XDG_RUNTIME_DIR": str(runtime),
                },
                clear=True,
            ):
                command = build_shortcut_command()

            staged_launcher = runtime / "voicetyping-toggle/voicetyping-toggle"
            self.assertEqual(
                command,
                "env 'APPIMAGE=/home/user/Voice Typing.AppImage' "
                f"/bin/sh {staged_launcher} --toggle",
            )
            self.assertEqual(
                staged_launcher.read_text(encoding="utf-8"),
                launcher.read_text(encoding="utf-8"),
            )
            self.assertEqual(staged_launcher.stat().st_mode & 0o777, 0o700)
            entries = {
                "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom8/": (
                    "VoiceTyping",
                    command,
                    "F8",
                )
            }
            self.assertEqual(
                find_owned_binding(list(entries), entries),
                next(iter(entries)),
            )

    def test_appimage_shortcut_rejects_symlink_runtime_subdirectory(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = Path(directory) / "runtime"
            appdir = Path(directory) / "mount"
            launcher = appdir / "usr/bin/voicetyping-launcher"
            external = Path(directory) / "external"
            runtime.mkdir(mode=0o700)
            external.mkdir(mode=0o700)
            launcher.parent.mkdir(parents=True)
            launcher.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            (runtime / "voicetyping-toggle").symlink_to(external, target_is_directory=True)
            with patch.dict(
                os.environ,
                {
                    "APPIMAGE": "/home/user/Voice Typing.AppImage",
                    "APPDIR": str(appdir),
                    "XDG_RUNTIME_DIR": str(runtime),
                },
                clear=True,
            ):
                command = build_shortcut_command()

            self.assertEqual(
                command,
                "'/home/user/Voice Typing.AppImage' --toggle",
            )
            self.assertEqual(list(external.iterdir()), [])

    @patch.dict(os.environ, {"APPIMAGE": "/home/user/Voice Typing.AppImage"}, clear=True)
    def test_appimage_shortcut_falls_back_when_runtime_directory_is_unavailable(self):
        self.assertEqual(
            build_shortcut_command(),
            "'/home/user/Voice Typing.AppImage' --toggle",
        )

    @patch.dict(
        os.environ,
        {"VOICETYPING_LAUNCHER": "/usr/bin/voicetyping"},
        clear=True,
    )
    def test_packaged_shortcut_uses_launcher(self):
        self.assertEqual(build_shortcut_command(), "/usr/bin/voicetyping --toggle")

    @patch.dict(os.environ, {}, clear=True)
    @patch("voicetyping.setup_shortcut.sys.executable", "/usr/bin/python3")
    def test_source_shortcut_uses_python_and_helper(self):
        self.assertEqual(
            build_shortcut_command(),
            "/usr/bin/python3 -m voicetyping.voicetyping_toggle",
        )

    def test_name_alone_does_not_claim_an_unrelated_binding(self):
        path = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom8/"
        entries = {path: ("VoiceTyping", "/opt/voice.py --toggle", "<Alt>F8")}

        self.assertIsNone(find_owned_binding([path], entries))

    def test_existing_voice_typing_binding_is_found_by_command(self):
        path = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom8/"
        entries = {path: ("My speech shortcut", "/opt/voicetyping.py --toggle", "F8")}

        self.assertEqual(find_owned_binding([path], entries), path)

    def test_package_toggle_binding_is_found_by_command(self):
        path = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom9/"
        entries = {
            path: (
                "VoiceTyping",
                "/usr/bin/python3 -m voicetyping.voicetyping_toggle",
                "F8",
            )
        }

        self.assertEqual(find_owned_binding([path], entries), path)

    def test_unrelated_f8_binding_is_a_collision_not_owned(self):
        path = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom0/"
        entries = {path: ("Launch browser", "firefox", "F8")}

        self.assertIsNone(find_owned_binding([path], entries))
        self.assertEqual(find_binding_collision([path], entries, "F8"), path)

    def test_collision_detection_normalizes_modifier_aliases(self):
        path = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom1/"
        entries = {path: ("Other app", "other-app", "<Control><Alt>F8")}

        self.assertEqual(find_binding_collision([path], entries, "Ctrl+Alt+F8"), path)

    def test_command_merely_mentioning_name_is_not_owned(self):
        path = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/custom2/"
        entries = {path: ("Reminder", "notify-send voicetyping", "F7")}

        self.assertIsNone(find_owned_binding([path], entries))

    def test_owned_path_is_excluded_from_collision_check(self):
        path = "/org/gnome/settings-daemon/plugins/media-keys/custom-keybindings/voicetyping/"
        entries = {path: ("VoiceTyping", "python3 voicetyping.py --toggle", "F8")}

        self.assertIsNone(find_binding_collision([path], entries, "F8", owned_path=path))

    @patch.dict(os.environ, {"XDG_CURRENT_DESKTOP": "XFCE"})
    @patch("voicetyping.setup_shortcut._gsettings")
    def test_non_gnome_desktop_skips_shortcut_setup(self, gsettings):
        self.assertEqual(setup_gnome_shortcut(), SHORTCUT_NOT_GNOME)
        gsettings.assert_not_called()


if __name__ == "__main__":
    unittest.main()
