"""Versioned, atomic local settings. No browser history is persisted."""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path
import re
import secrets
import threading

DEFAULT_APPS = [
    "spotify.exe", "whatsapp.exe", "code.exe", "docker desktop.exe", "docker.exe",
    "powershell.exe", "pwsh.exe", "windowsterminal.exe", "cmd.exe", "conhost.exe",
    "ollama.exe", "ollama app.exe", "chrome.exe", "msedge.exe", "firefox.exe",
    "brave.exe", "opera.exe", "vivaldi.exe", "arc.exe", "zen.exe", "slimjet.exe",
    "codex.exe", "chatgpt.exe", "claude.exe", "antigravity.exe", "pawzura.exe", "msedgewebview2.exe",
    "python.exe", "pythonw.exe", "py.exe", "explorer.exe", "applicationframehost.exe",
    "searchhost.exe", "startmenuexperiencehost.exe", "shellexperiencehost.exe",
    "systemsettings.exe", "taskmgr.exe", "lockapp.exe", "credentialuibroker.exe",
    "securityhealthsystray.exe", "textinputhost.exe", "runtimebroker.exe",
]
BROWSERS = ["chrome", "edge", "firefox", "brave", "opera", "vivaldi", "arc", "zen", "slimjet"]
BROWSER_EXECUTABLES = {
    "chrome.exe": "chrome", "msedge.exe": "edge", "firefox.exe": "firefox",
    "brave.exe": "brave", "opera.exe": "opera", "vivaldi.exe": "vivaldi",
    "arc.exe": "arc", "zen.exe": "zen", "slimjet.exe": "slimjet",
}
# Display/product names may differ from the actual executable in packaged apps.
APP_ALIASES = ({"codex.exe", "chatgpt.exe"},)
# Rendering/driver/session helpers are never application-guardian targets.
GUARD_MODES = ("whitelist", "blacklist", "mixed")
PROTECTED_HELPERS = frozenset({
    "nvidia overlay.exe", "nvidia share.exe", "nvidia app.exe", "nvcontainer.exe", "nvdisplay.container.exe",
    "amdow.exe", "radeonsoftware.exe", "amdrsserv.exe", "amdrssrcext.exe",
    "igfxem.exe", "igfxcuiservice.exe", "rtss.exe", "rtsshooksloader.exe", "rtsshooksloader64.exe",
    "gamebar.exe", "gamebarftserver.exe", "gamebarpresencewriter.exe", "msedgewebview2.exe",
})


def expand_app_aliases(apps: list[str]) -> list[str]:
    from pathlib import PureWindowsPath
    names = {PureWindowsPath(name.strip().strip('"')).name.casefold() for name in apps}
    for group in APP_ALIASES:
        if names & group:
            names.update(group)
    return sorted(names)


def data_dir() -> Path:
    return Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local/share") / "Pawzura"


def default_character() -> dict:
    from .characters import LEGACY_DETAILS
    return {"seed": 0, "body": "#b8a4ed", "accent": "#f9ce80", "ears": "rabbit", "accessory": "scarf", "source": "random", **LEGACY_DETAILS}


def safe_character(raw) -> dict:
    from .characters import validate_character
    if not isinstance(raw, dict):
        return default_character()
    seed = raw.get("seed", 0)
    seed = seed if isinstance(seed, int) and 0 <= seed < 2**31 else 0
    if raw.get("kind") == "artwork":
        import math
        from .artwork import valid_art_id
        if not valid_art_id(raw.get("art_id")) or raw.get("art_model") not in ("sd15", "sdxl"):
            return default_character()
        coords = [raw.get(key) for key in ("mouth_x", "mouth_y")]
        if not all(type(value) in (int, float) and math.isfinite(value) and .05 <= value <= .95 for value in coords):
            return default_character()
        result = {**default_character(), "kind": "artwork", "source": "artwork", "seed": seed,
                "art_id": raw["art_id"], "art_model": raw["art_model"],
                "mouth_x": coords[0], "mouth_y": coords[1]}
        from .art_rig import safe_rig
        rig = safe_rig(raw.get("rig"))
        if rig is not None:
            result["rig"] = rig
        if valid_art_id(raw.get("animation_id")):
            result["animation_id"] = raw["animation_id"]
        if raw.get("representation") in ("2.5d_parallax", "2.5d_volumetric", "3d_mesh"):
            result["representation"] = raw["representation"]
        return result
    result = validate_character({**default_character(), **raw}, seed)
    result["source"] = raw.get("source") if raw.get("source") in ("qwen", "custom") else "random"
    if result["source"] == "qwen" or (result["source"] == "custom" and raw.get("model")):
        from .characters import MODEL, MODELS
        model = raw.get("model")
        model = model if isinstance(model, str) and model in MODELS else MODEL
        result.update(model=model, model_card=MODELS[model])
    return result


def profile_lists(data: dict) -> dict:
    """Only app/site lists belong to a profile, never credentials or guardian state."""
    return copy.deepcopy({"allowed_apps": data["allowed_apps"], "blocked_apps": data["blocked_apps"], "browsers": data["browsers"]})


def prepare_browser_lists(browsers: dict):
    if not isinstance(browsers, dict):
        raise ValueError("Invalid browser lists")
    for browser in BROWSERS:
        entry = browsers.setdefault(browser, {"enabled": False, "allowed_sites": [], "blocked_sites": []})
        if (not isinstance(entry, dict) or not isinstance(entry.get("enabled"), bool)
                or not isinstance(entry.get("allowed_sites"), list)
                or not all(isinstance(rule, str) for rule in entry["allowed_sites"])):
            raise ValueError("Invalid profile site rules")
        blocked = entry.get("blocked_sites", [])
        if not isinstance(blocked, list) or not all(isinstance(rule, str) for rule in blocked):
            raise ValueError("Invalid profile blocked-site rules")
        entry.setdefault("blocked_sites", [])
        if not isinstance(entry.get("allow_settings_pages", True), bool):
            raise ValueError("Invalid browser settings-page option")
        entry.setdefault("allow_settings_pages", True)


def prepare_profiles(data: dict):
    prepare_browser_lists(data["browsers"])
    profiles = data.setdefault("profiles", {})
    active = data.setdefault("active_profile", "Default")
    if not isinstance(profiles, dict) or len(profiles) > 32 or not isinstance(active, str):
        raise ValueError("Invalid allowlist profiles")
    for name, profile in profiles.items():
        if not isinstance(name, str) or not name.strip() or len(name) > 64 or not isinstance(profile, dict):
            raise ValueError("Invalid profile name or lists")
        if not isinstance(profile.get("allowed_apps"), list) or not all(isinstance(app, str) for app in profile["allowed_apps"]):
            raise ValueError("Invalid profile applications")
        blocked = profile.get("blocked_apps", [])
        if not isinstance(blocked, list) or not all(isinstance(app, str) for app in blocked):
            raise ValueError("Invalid profile blocked applications")
        profile.setdefault("blocked_apps", [])
        prepare_browser_lists(profile.get("browsers"))
    if not active.strip() or len(active) > 64 or (profiles and active not in profiles):
        raise ValueError("Invalid active profile")
    # The existing live lists are authoritative during migration and ordinary saves.
    profiles[active] = profile_lists(data)


def safe_pet_position(value):
    """Only local logical-pixel coordinates; display bounds are checked at use."""
    if (isinstance(value, dict) and set(value) == {"x", "y"}
            and all(type(value[k]) is int and abs(value[k]) <= 1_000_000 for k in ("x", "y"))):
        return {"x": value["x"], "y": value["y"]}
    return None


def defaults() -> dict:
    return {
        "version": 1, "language": "en", "theme": "dark", "start_at_login": False,
        "advanced_models": False, "vram_tier": 0,
        "guard_enabled": False, "preview_only": True, "pet_visible": True, "walk_direction": "right",
        "walk_behind_windows": True,
        "pet_pinned": False, "pet_position": None,
        "guard_mode": "whitelist",
        "application_control_enabled": True, "browser_control_enabled": False,
        "allowed_apps": DEFAULT_APPS.copy(), "blocked_apps": [], "startup_apps": [],
        "browsers": {name: {"enabled": False, "allowed_sites": [], "blocked_sites": [], "allow_settings_pages": True} for name in BROWSERS},
        "bridge_token": secrets.token_urlsafe(32), "bridge_port": 47831,
        "character": default_character(),
        "character_history": [],
        "profiles": {}, "active_profile": "Default",
    }


class Settings:
    def __init__(self, path: Path | None = None):
        self.path = path or data_dir() / "settings.json"
        self.lock = threading.RLock()
        self.data = defaults()
        if self.path.exists():
            try:
                saved = json.loads(self.path.read_text(encoding="utf-8"))
                if not isinstance(saved, dict) or saved.get("version") != 1:
                    raise ValueError("Unsupported settings version")
                self.data.update(saved)
                if not isinstance(self.data["allowed_apps"], list) or not isinstance(self.data["browsers"], dict):
                    raise ValueError("Invalid allowlist")
                if self.data.get("guard_mode") not in GUARD_MODES:
                    self.data["guard_mode"] = "whitelist"
                if not isinstance(self.data.get("blocked_apps"), list):
                    self.data["blocked_apps"] = []
                for name in BROWSERS:
                    entry = self.data["browsers"].setdefault(name, {"enabled": False, "allowed_sites": []})
                    if isinstance(entry, dict) and not isinstance(entry.get("blocked_sites"), list):
                        entry["blocked_sites"] = []
                if "browser_control_enabled" not in saved:
                    self.data["browser_control_enabled"] = any(isinstance(entry, dict) and entry.get("enabled") is True
                                                               for entry in self.data["browsers"].values())
                self.data["allowed_apps"] = expand_app_aliases(self.data["allowed_apps"])
                self.data["blocked_apps"] = expand_app_aliases(self.data["blocked_apps"])
            except (ValueError, TypeError, KeyError) as error:
                # Never silently replace a damaged allowlist and begin closing windows.
                raise ValueError(f"Cannot load {self.path}: {error}") from error
        # A non-boolean such as "false" is truthy; only an explicit true may start closing windows.
        self.data["guard_enabled"] = self.data.get("guard_enabled") is True
        self.data["browser_control_enabled"] = self.data.get("browser_control_enabled") is True
        self.data["preview_only"] = self.data.get("preview_only") is not False
        # An empty or short saved token would let the bridge accept a missing X-Pawzura-Token header.
        token = self.data.get("bridge_token")
        if not (isinstance(token, str) and re.fullmatch(r"[A-Za-z0-9_-]{32,}", token)):
            self.data["bridge_token"] = secrets.token_urlsafe(32)
        port = self.data.get("bridge_port")
        if type(port) is not int or not 1024 <= port <= 65535:  # Same range the extension accepts.
            self.data["bridge_port"] = defaults()["bridge_port"]
        if self.data.get("theme") not in ("dark", "light"):
            self.data["theme"] = "dark"
        if self.data.get("walk_direction") not in ("left", "right"):
            self.data["walk_direction"] = "right"
        self.data["application_control_enabled"] = self.data["application_control_enabled"] is True
        raw_behind = self.data.get("walk_behind_windows", True)
        self.data["walk_behind_windows"] = raw_behind if type(raw_behind) is bool else True
        self.data["pet_pinned"] = self.data.get("pet_pinned") is True
        self.data["pet_position"] = safe_pet_position(self.data.get("pet_position"))
        self.data["advanced_models"] = self.data.get("advanced_models") is True
        if type(self.data.get("vram_tier")) is not int or self.data["vram_tier"] not in (0, 2, 4, 6, 8):
            self.data["vram_tier"] = 0
        from .characters import DETAIL_MODEL, models_for_vram
        choices = models_for_vram(self.data["vram_tier"], self.data["advanced_models"])
        selected = self.data.get("designer_model", self.data["character"].get("model") if isinstance(self.data["character"], dict) else None)
        self.data["designer_model"] = selected if selected in choices else DETAIL_MODEL
        self.data["character"] = safe_character(self.data["character"])
        history = self.data.get("character_history", [])
        self.data["character_history"] = [safe_character(item) for item in history[-20:]] if isinstance(history, list) else []
        prepare_profiles(self.data)

    def snapshot(self) -> dict:
        with self.lock:
            return copy.deepcopy(self.data)

    def save(self, updates: dict | None = None):
        from .artwork import asset_root
        if self.path.parent.resolve() == asset_root().parent.resolve():
            from .character_library import storage_lock
            with storage_lock():
                return self._save(updates, validate_changed_artwork=True)
        return self._save(updates)

    def _save(self, updates=None, validate_changed_artwork=False):
        with self.lock:
            candidate = copy.deepcopy(self.data)
            if updates:
                candidate.update(updates)
            if candidate.get("theme") not in ("dark", "light"):
                raise ValueError("Choose dark or light theme")
            if candidate.get("walk_direction") not in ("left", "right"):
                raise ValueError("Choose left or right walking direction")
            if type(candidate.get("application_control_enabled")) is not bool:
                raise ValueError("Choose whether to enable application control")
            if type(candidate.get("walk_behind_windows")) is not bool:
                raise ValueError("Choose whether the companion walks behind windows")
            if type(candidate.get("pet_pinned")) is not bool:
                raise ValueError("Choose whether to pin the companion")
            position = candidate.get("pet_position")
            if position is not None and safe_pet_position(position) is None:
                raise ValueError("Invalid companion position")
            from .characters import models_for_vram
            if type(candidate.get("vram_tier")) is not int or candidate["vram_tier"] not in (0, 2, 4, 6, 8) or type(candidate.get("advanced_models")) is not bool:
                raise ValueError("Choose a supported VRAM guide")
            if candidate.get("designer_model") not in models_for_vram(candidate["vram_tier"], candidate["advanced_models"]):
                raise ValueError("Choose a model available for this VRAM guide")
            if candidate.get("guard_mode") not in GUARD_MODES:
                raise ValueError("Choose whitelist, blacklist or mixed guard mode")
            candidate["allowed_apps"] = expand_app_aliases(candidate["allowed_apps"])
            candidate["blocked_apps"] = expand_app_aliases(candidate.get("blocked_apps") or [])
            candidate["character"] = safe_character(candidate["character"])
            if (validate_changed_artwork and candidate["character"].get("kind") == "artwork"
                    and candidate["character"] != self.data["character"]):
                from .character_library import validate_assets
                validate_assets(candidate["character"])
            history = candidate.get("character_history", [])
            candidate["character_history"] = [safe_character(item) for item in history[-20:]] if isinstance(history, list) else []
            prepare_profiles(candidate)
            self.path.parent.mkdir(parents=True, exist_ok=True)
            temporary = self.path.with_suffix(".tmp")
            temporary.write_text(json.dumps(candidate, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temporary, self.path)
            self.data = candidate
