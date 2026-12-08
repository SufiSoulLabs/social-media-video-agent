#!/usr/bin/env python3
"""Shared constants, security guards, and I/O primitives for Exhibit B Apex Studio v15.0.

Single source of truth across make_video.py, web_renderer.py, audio_engine.py,
qa_engine.py, gauntlet_critic.py, capture_proof.py, editorial_art_synth.py, and growth_ops.py.
"""

from __future__ import annotations

import fcntl
import ipaddress
import json
import os
import shutil
import socket
import tempfile
from pathlib import Path
from urllib.parse import urlparse

STUDIO_VERSION = "v15.0"

PRESET_CHOICES: tuple[str, ...] = ("exhibit_b", "cartography", "terminal_noir")

REQUIRED_FONTS_9: tuple[str, ...] = (
    "InstrumentSerif-Regular.ttf",
    "InstrumentSerif-Italic.ttf",
    "IBMPlexMono-Regular.ttf",
    "IBMPlexMono-Medium.ttf",
    "IBMPlexMono-SemiBold.ttf",
    "IBMPlexMono-Bold.ttf",
    "Inter-Variable.ttf",
    "Newsreader-Variable.ttf",
    "Newsreader-Italic-Variable.ttf",
)

# Canonical 18 scene archetypes (aliases map into these in web_stage/stage_scenes.js)
CANONICAL_ARCHETYPES: tuple[str, ...] = (
    "title",
    "stat",
    "chart",
    "compare",
    "quote",
    "newspaper",
    "waterfall",
    "document_zoom",
    "match_cut",
    "statement_shock",
    "chat_thread",
    "search_bar",
    "kinetic_type",
    "spatial_board",
    "map_3d",
    "receipt_tear",
    "xray_reveal",
    "steps",
)

# Unified 3-platform safe-zone geometry on 1080x1920 stage (Single Source of Truth)
SAFE_ZONES: dict[str, dict[str, int]] = {
    "ig": {
        "stage_left": 64,
        "stage_right": 888,
        "stage_width": 824,
        "caption_left": 64,
        "caption_width": 824,
        "right_rail_x": 920,
        "hud_top": 270,
        "caption_bottom": 1375,
    },
    "yt": {
        "stage_left": 64,
        "stage_right": 888,
        "stage_width": 824,
        "caption_left": 64,
        "caption_width": 824,
        "right_rail_x": 920,
        "hud_top": 270,
        "caption_bottom": 1375,
    },
    "tiktok": {
        "stage_left": 64,
        "stage_right": 760,
        "stage_width": 696,
        "caption_left": 64,
        "caption_width": 696,
        "right_rail_x": 780,
        "hud_top": 270,
        "caption_bottom": 1345,
    },
    "universal": {
        "stage_left": 64,
        "stage_right": 760,
        "stage_width": 696,
        "caption_left": 64,
        "caption_width": 696,
        "right_rail_x": 780,
        "hud_top": 270,
        "caption_bottom": 1345,
    },
}

BANNED_OPENERS: tuple[str, ...] = (
    "hey guys",
    "welcome back",
    "in this video",
    "today we're going to",
    "today we are going to",
    "have you ever wondered",
    "did you know that",
    "let's dive in",
    "let's talk about",
    "so basically",
    "hello everyone",
    "what's up guys",
    "before we start",
    "here's the thing",
    "believe it or not",
    "what if i told you",
)

WEAK_CONJUNCTION_OPENERS: tuple[str, ...] = ("so", "and", "but", "or", "well", "now")

AI_SLOP_TERMS: tuple[str, ...] = (
    "delve",
    "tapestry",
    "testament",
    "game-changer",
    "game changer",
    "revolutionary",
    "mind-blowing",
    "mind blowing",
    "unlock the secret",
    "in today's fast-paced",
    "in today's world",
    "buckle up",
    "let's unpack",
    "it's important to note",
    "furthermore",
    "moreover",
    "needless to say",
    "paradigm shift",
    "synergy",
    "dive deep",
    "navigate the landscape",
    "in conclusion",
    "to summarize",
    "at the end of the day",
    "make sure to like and subscribe",
    "smash that like",
)


def md_cell(val: object) -> str:
    """Escape a value cleanly for a Markdown table cell."""
    return str(val or "").replace("\r", " ").replace("\n", " ").replace("|", "\\|").strip()


def default_history_path() -> Path:
    """Default persistent anti-repeat render history ledger."""
    env_p = os.environ.get("EXHIBITB_HISTORY_PATH", "").strip()
    if env_p:
        return Path(env_p).expanduser()
    return Path.home() / ".cache" / "social-media-video-agent" / "render_history.jsonl"


def atomic_write_text(path: Path, text: str, encoding: str = "utf-8") -> Path:
    """Atomically write text via mkstemp + fsync + os.replace in target directory."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding=encoding) as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise
    return path


def locked_append_jsonl(path: Path, record: dict) -> Path:
    """Concurrency-safe flock-protected JSONL append."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False) + "\n"
    with path.open("a+", encoding="utf-8") as fh:
        fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            fh.write(line)
            fh.flush()
            os.fsync(fh.fileno())
        finally:
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    return path


def find_chromium_executable(pw_obj=None) -> str | None:
    """Locate Chrome/Chromium binary once across all studio scripts."""
    env_p = os.environ.get("CHROME_PATH", "").strip()
    if env_p and Path(env_p).exists():
        return env_p
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser"):
        hit = shutil.which(name)
        if hit and Path(hit).exists():
            return hit
    if pw_obj is not None:
        try:
            exe = pw_obj.chromium.executable_path
            if exe and Path(exe).exists():
                return exe
        except Exception:
            pass
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            exe = p.chromium.executable_path
            if exe and Path(exe).exists():
                return exe
    except Exception:
        pass
    return None


def resolve_confined_asset_path(
    raw: str,
    allowed_roots: list[Path] | tuple[Path, ...],
) -> Path | None:
    """Canonicalize and strictly confine BOTH relative and absolute asset paths to allowed roots."""
    if not raw or not isinstance(raw, str):
        return None
    s = raw.strip()
    if not s or "\x00" in s:
        return None
    roots = [Path(r).resolve() for r in allowed_roots if r is not None]
    if not roots:
        return None

    cand = Path(s)
    candidates: list[Path] = []
    if cand.is_absolute():
        candidates.append(cand.resolve())
    else:
        for r in roots:
            candidates.append((r / cand).resolve())

    for resolved in candidates:
        if not resolved.exists() or not resolved.is_file():
            continue
        for r in roots:
            try:
                resolved.relative_to(r)
                return resolved
            except ValueError:
                continue
    return None


def validate_public_https_url(url: str) -> tuple[str, list[str]]:
    """Validate that a URL is strict https:// pointing only to globally routable public IPs (SSRF guard)."""
    parsed = urlparse(str(url or "").strip())
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError(f"Only public https:// URLs are allowed (got {url!r})")
    host = parsed.hostname.strip().lower()
    if host in ("localhost", "localhost.localdomain") or host.endswith(".local") or host.endswith(".internal"):
        raise ValueError(f"Blocked internal/local hostname: {host!r}")

    # Direct IP literal check first
    try:
        ip_obj = ipaddress.ip_address(host)
        if not ip_obj.is_global:
            raise ValueError(f"Blocked non-public IP literal: {ip_obj}")
        return parsed.geturl(), [str(ip_obj)]
    except ValueError as exc:
        if "Blocked non-public" in str(exc):
            raise

    # Resolve DNS and verify EVERY returned address is globally routable
    try:
        infos = socket.getaddrinfo(host, parsed.port or 443, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValueError(f"DNS resolution failed for {host!r}: {exc}") from exc

    ips: list[str] = []
    for info in infos:
        addr = info[4][0]
        ip_obj = ipaddress.ip_address(addr)
        if not ip_obj.is_global:
            raise ValueError(f"Blocked SSRF target {host!r} -> non-public IP {ip_obj}")
        if addr not in ips:
            ips.append(addr)
    if not ips:
        raise ValueError(f"No routable IPs resolved for {host!r}")
    return parsed.geturl(), ips
