"""Settings from olympos.toml (machine-specific, not in git; see olympos.example.toml)."""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

STAGES = ("idea", "active", "maintained", "paused", "archived")


class ConfigError(ValueError):
    pass


@dataclass
class Site:
    name: str
    url: str


@dataclass
class ProjectNote:
    stage: str = ""          # one of STAGES; empty = guessed from activity
    note: str = ""           # free text shown under the project
    hidden: bool = False


@dataclass
class Settings:
    roots: list[Path] = field(default_factory=list)
    units: list[str] = field(default_factory=list)
    mnemosyne_status: Path = Path("~/.local/state/mnemosyne/status.json").expanduser()
    backup_max_age_hours: float = 3.0
    check_max_age_days: float = 3.0
    cerberus_url: str = ""
    pythia_status: Path | None = None   # Pythia's status file; None = not watched
    aegis_status: Path | None = None    # Aegis's status file; None = not watched
    aegis_max_age_days: float = 2.0
    themis_status: Path | None = None   # Themis's status file; None = not watched
    themis_max_age_minutes: float = 30.0
    hestia_status: Path | None = None   # Hestia's status file; None = not watched
    hestia_max_age_minutes: float = 60.0
    iris_status: Path | None = None     # Iris's status file; None = not watched
    iris_max_age_minutes: float = 10.0
    chronos_status: Path | None = None  # Chronos's status file; None = not watched
    chronos_max_age_minutes: float = 90.0
    disks: list[Path] = field(default_factory=list)
    disk_warn_percent: int = 85
    sites: list[Site] = field(default_factory=list)
    github: bool = True
    github_cache_seconds: int = 300
    projects: dict[str, ProjectNote] = field(default_factory=dict)
    tasks_iris: str = ""                # Iris address for `olympos tasks --push`, e.g. http://127.0.0.1:8090
    tasks_lang: str = "en"              # language of the task texts: en | tr


LOOPBACK_HOSTS = ("127.0.0.1", "localhost", "::1")


def local_url(url: str, https_ok: bool = False, need_port: bool = False) -> bool:
    """http to this machine (or, with https_ok, any https address), judged by the parsed host:
    a prefix test would let http://127.0.0.1.example.com or http://127.0.0.1:80@example.com through."""
    try:
        u = urlsplit(url)
        port = u.port
    except ValueError:
        return False
    if u.username is not None or u.password is not None or not u.hostname:
        return False
    if https_ok and u.scheme == "https":
        return True
    return u.scheme == "http" and u.hostname in LOOPBACK_HOSTS and (port is not None or not need_port)


def default_path() -> Path:
    env = os.environ.get("OLYMPOS_CONFIG")
    if env:
        return Path(env).expanduser()
    here = Path(__file__).resolve().parent.parent / "olympos.toml"
    if here.exists():
        return here
    base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return base / "olympos" / "olympos.toml"


def _list(raw, key, kind=str):
    value = raw.get(key, [])
    if not isinstance(value, list) or not all(isinstance(v, kind) for v in value):
        raise ConfigError(f"{key} must be a list of {kind.__name__}s")
    return value


def load(path: Path | None = None) -> Settings:
    path = path or default_path()
    if not path.exists():
        raise ConfigError(f"no settings file at {path}; copy olympos.example.toml there and edit it")
    try:
        raw = tomllib.loads(path.read_text())
    except tomllib.TOMLDecodeError as exc:
        raise ConfigError(f"{path}: {exc}") from None
    return parse(raw)


def parse(raw: dict) -> Settings:
    s = Settings()
    s.roots = [Path(p).expanduser() for p in _list(raw, "roots")]
    s.units = _list(raw.get("services", {}), "units")
    b = raw.get("backups", {})
    if "mnemosyne_status" in b:
        s.mnemosyne_status = Path(b["mnemosyne_status"]).expanduser()
    s.backup_max_age_hours = float(b.get("max_age_hours", s.backup_max_age_hours))
    s.check_max_age_days = float(b.get("check_max_age_days", s.check_max_age_days))
    c = raw.get("cerberus", {})
    s.cerberus_url = str(c.get("url", "")).rstrip("/")
    if s.cerberus_url and not local_url(s.cerberus_url, need_port=True):
        # It is read without a token, which Cerberus only allows on the machine itself.
        raise ConfigError("cerberus.url must be a local address (http://127.0.0.1:PORT)")
    py = raw.get("pythia", {})
    if py:
        s.pythia_status = Path(py.get("status_file", "~/.local/state/pythia/status.json")).expanduser()
    ae = raw.get("aegis", {})
    if ae:
        s.aegis_status = Path(ae.get("status_file", "~/.local/state/aegis/status.json")).expanduser()
        s.aegis_max_age_days = float(ae.get("max_age_days", s.aegis_max_age_days))
    th = raw.get("themis", {})
    if th:
        s.themis_status = Path(th.get("status_file", "~/.local/state/themis/status.json")).expanduser()
        s.themis_max_age_minutes = float(th.get("max_age_minutes", s.themis_max_age_minutes))
    ir = raw.get("iris", {})
    if ir:
        s.iris_status = Path(ir.get("status_file", "~/.local/state/iris/status.json")).expanduser()
        s.iris_max_age_minutes = float(ir.get("max_age_minutes", s.iris_max_age_minutes))
    ch = raw.get("chronos", {})
    if ch:
        s.chronos_status = Path(ch.get("status_file", "~/.local/state/chronos/status.json")).expanduser()
        s.chronos_max_age_minutes = float(ch.get("max_age_minutes", s.chronos_max_age_minutes))
    he = raw.get("hestia", {})
    if he:
        s.hestia_status = Path(he.get("status_file", "~/.local/state/hestia/status.json")).expanduser()
        s.hestia_max_age_minutes = float(he.get("max_age_minutes", s.hestia_max_age_minutes))
    d = raw.get("disks", {})
    s.disks = [Path(p).expanduser() for p in _list(d, "paths")]
    s.disk_warn_percent = int(d.get("warn_percent", s.disk_warn_percent))
    for site in raw.get("sites", []):
        url = str(site.get("url", ""))
        if not url.startswith(("https://", "http://")):
            raise ConfigError(f"site {site!r}: url must start with http:// or https://")
        s.sites.append(Site(str(site.get("name", url)), url))
    g = raw.get("github", {})
    s.github = bool(g.get("enabled", True))
    s.github_cache_seconds = int(g.get("cache_seconds", s.github_cache_seconds))
    tk = raw.get("tasks", {})
    s.tasks_iris = str(tk.get("iris", "")).strip()
    if s.tasks_iris and not local_url(s.tasks_iris, https_ok=True):
        raise ConfigError("tasks.iris must be http://127.0.0.1:<port> (or https)")
    s.tasks_lang = str(tk.get("lang", "en")).strip()
    if s.tasks_lang not in ("en", "tr"):
        raise ConfigError('tasks.lang must be "en" or "tr"')
    for name, p in raw.get("projects", {}).items():
        stage = str(p.get("stage", ""))
        if stage and stage not in STAGES:
            raise ConfigError(f"projects.{name}.stage must be one of {', '.join(STAGES)}")
        s.projects[name.lower()] = ProjectNote(stage, str(p.get("note", "")), bool(p.get("hidden", False)))
    return s
