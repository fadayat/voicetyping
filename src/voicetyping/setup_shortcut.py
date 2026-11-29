#!/usr/bin/env python3
"""Set up VoiceTyping's GNOME custom keyboard shortcut."""

import ast
import json
import os
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

from .shortcuts import parse_shortcut

CONFIG_FILE = os.path.expanduser("~/.config/voicetyping/config.json")
MEDIA_KEYS = "org.gnome.settings-daemon.plugins.media-keys"
CUSTOM_PREFIX = f"/{MEDIA_KEYS.replace('.', '/')}/custom-keybindings/"
VOICE_TYPING_PATH = f"{CUSTOM_PREFIX}voicetyping/"
SHORTCUT_ACTIVE = "active"
SHORTCUT_COLLISION = "collision"
SHORTCUT_NOT_GNOME = "not_gnome"
SHORTCUT_ERROR = "error"


def get_shortcut():
    try:
        with open(CONFIG_FILE, encoding="utf-8") as config_file:
            shortcut = json.load(config_file).get("shortcut")
            if isinstance(shortcut, str) and shortcut.strip():
                return parse_shortcut(shortcut).to_gnome_binding()
    except (OSError, ValueError, TypeError):
        pass
    return "F8"


def find_owned_binding(current_list, entries):
    """Return the configured path of an existing VoiceTyping binding, if any."""
    for path in current_list:
        _name, command, _binding = entries.get(path, ("", "", ""))
        try:
            arguments = shlex.split(command)
        except ValueError:
            arguments = []
        script_names = {os.path.basename(argument) for argument in arguments}
        targets_helper = (
            "voicetyping_toggle.py" in script_names
            or "voicetyping-toggle" in script_names
            or (
                "-m" in arguments
                and "voicetyping.voicetyping_toggle" in arguments
            )
        )
        targets_legacy = "voicetyping.py" in script_names and "--toggle" in arguments
        dedicated_path = path.startswith(f"{CUSTOM_PREFIX}voicetyping")
        if dedicated_path or targets_helper or targets_legacy:
            return path
    return None


def find_binding_collision(current_list, entries, target_binding, owned_path=None):
    """Find another custom shortcut already using the requested key."""
    def canonical(binding):
        try:
            return parse_shortcut(binding).to_xdg_trigger().casefold()
        except ValueError:
            return binding.casefold()

    wanted = canonical(target_binding)
    for path in current_list:
        if path == owned_path:
            continue
        binding = entries.get(path, ("", "", ""))[2]
        if canonical(binding) == wanted:
            return path
    return None


def _gsettings(*args):
    return subprocess.run(
        ["gsettings", *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def _read_custom_binding(path):
    schema_path = f"{MEDIA_KEYS}.custom-keybinding:{path}"
    return (
        _gsettings("get", schema_path, "name").strip("'\""),
        _gsettings("get", schema_path, "command").strip("'\""),
        _gsettings("get", schema_path, "binding").strip("'\""),
    )


def build_shortcut_command():
    """Return a persistent launcher command for source and packaged installs."""
    appimage_path = os.environ.get("APPIMAGE", "").strip()
    if appimage_path:
        launcher_path = stage_appimage_toggle_launcher()
        if launcher_path is not None:
            return shlex.join(
                ["env", f"APPIMAGE={appimage_path}", "/bin/sh", launcher_path, "--toggle"]
            )
        return shlex.join([appimage_path, "--toggle"])

    launcher_path = os.environ.get("VOICETYPING_LAUNCHER", "").strip()
    if launcher_path:
        return shlex.join([launcher_path, "--toggle"])

    return shlex.join([sys.executable, "-m", "voicetyping.voicetyping_toggle"])


def stage_appimage_toggle_launcher():
    """Copy the signal-only launcher into this session's private runtime directory."""
    appdir = os.environ.get("APPDIR", "").strip()
    runtime_dir = os.environ.get("XDG_RUNTIME_DIR", "").strip()
    if not appdir or not runtime_dir:
        return None

    source = Path(appdir) / "usr/bin/voicetyping-launcher"
    runtime = Path(runtime_dir)
    directory = runtime / "voicetyping-toggle"
    staged = directory / "voicetyping-toggle"
    temporary_path = None
    try:
        runtime_info = runtime.lstat()
        if (
            not stat.S_ISDIR(runtime_info.st_mode)
            or runtime_info.st_uid != os.getuid()
            or runtime_info.st_mode & 0o022
        ):
            return None
        directory.mkdir(mode=0o700, exist_ok=True)
        directory_info = directory.lstat()
        if (
            not stat.S_ISDIR(directory_info.st_mode)
            or directory_info.st_uid != os.getuid()
            or directory_info.st_mode & 0o077
        ):
            return None
        launcher = source.read_bytes()
        if not launcher:
            return None
        with tempfile.NamedTemporaryFile(
            dir=directory,
            prefix="voicetyping-toggle-",
            delete=False,
        ) as temporary:
            temporary_path = Path(temporary.name)
            temporary.write(launcher)
            temporary.flush()
            os.fchmod(temporary.fileno(), 0o700)
        os.replace(temporary_path, staged)
    except OSError:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                pass
        return None
    return str(staged)


def setup_gnome_shortcut():
    """Configure a dedicated GNOME binding and return a status string."""
    desktop = os.environ.get("XDG_CURRENT_DESKTOP", "")
    if "gnome" not in desktop.casefold():
        print("GNOME desktop not detected. Skipping GNOME shortcut setup.")
        return SHORTCUT_NOT_GNOME

    if not shutil.which("gsettings"):
        print("gsettings not found. Skipping GNOME shortcut setup.")
        return SHORTCUT_ERROR

    try:
        raw_list = _gsettings("get", MEDIA_KEYS, "custom-keybindings")
        current_list = ast.literal_eval(raw_list) if raw_list.startswith("[") else []
        if not isinstance(current_list, list):
            raise ValueError("GNOME returned an invalid custom-keybindings list")

        entries = {path: _read_custom_binding(path) for path in current_list}
        owned_path = find_owned_binding(current_list, entries)
        target_binding = parse_shortcut(get_shortcut()).to_gnome_binding()
        effective_binding = (
            entries[owned_path][2] or target_binding if owned_path is not None else target_binding
        )

        collision = find_binding_collision(
            current_list, entries, effective_binding, owned_path=owned_path
        )
        if collision and owned_path is None:
            owner = entries[collision][0] or collision
            print(
                f"⚠️ Shortcut {effective_binding} is already used by {owner}; "
                "VoiceTyping's shortcut was not changed."
            )
            return SHORTCUT_COLLISION
        if collision:
            owner = entries[collision][0] or collision
            print(
                f"⚠️ Shortcut {effective_binding} is also used by {owner}; "
                "the existing VoiceTyping shortcut remains active."
            )

        if owned_path is None:
            # Never commandeer custom0 (or any other unrelated binding).
            owned_path = VOICE_TYPING_PATH
            suffix = 1
            while owned_path in current_list:
                owned_path = f"{CUSTOM_PREFIX}voicetyping-{suffix}/"
                suffix += 1
            current_list.append(owned_path)
            _gsettings("set", MEDIA_KEYS, "custom-keybindings", repr(current_list))

        command = build_shortcut_command()
        schema_path = f"{MEDIA_KEYS}.custom-keybinding:{owned_path}"
        for key, value in (
            ("name", "VoiceTyping"),
            ("command", command),
        ):
            _gsettings("set", schema_path, key, value)
        if owned_path not in entries or not entries[owned_path][2]:
            _gsettings("set", schema_path, "binding", effective_binding)

        print(f"✅ Shortcut ({effective_binding}) configured for GNOME.")
        return SHORTCUT_ACTIVE
    except (OSError, subprocess.CalledProcessError, ValueError) as error:
        print(f"⚠️ Failed to set GNOME shortcut: {error}")
        return SHORTCUT_ERROR


if __name__ == "__main__":
    setup_gnome_shortcut()
