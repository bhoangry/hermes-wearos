"""HA Cloud TTS engine — the household's own voice (RyanNeural), not a clone.

Owner ruling 2026-12-02: the watch speaks with the same voice as the Echo Dots
(`tts.home_assistant_cloud`, en-GB, RyanNeural) rather than NeuTTS Air. No weights,
no venv, no GPU: HA already holds the voice, this adapter asks it for audio.

Contract (voiceout.register_synth): fn(text, card|None, speed) -> (wav_bytes, rate).
`speed` is ignored on purpose — pacing happens at playback (owner ruling 2026-11-10).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import urllib.request

VOICE = os.environ.get("HA_TTS_VOICE", "RyanNeural")
LANGUAGE = os.environ.get("HA_TTS_LANGUAGE", "en-GB")
RATE = 24000          # what the watch's player expects from every engine
_TIMEOUT = 60


def _dotenv(name: str) -> str:
    root = os.environ.get("HERMES_HOME") or os.path.expanduser("~/.hermes")
    try:
        for line in open(os.path.join(root, ".env")):
            m = re.match(r"^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$", line)
            if m and m.group(1) == name:
                return m.group(2).strip('"').strip("'")
    except OSError:
        pass
    return ""


def _base() -> str:
    url = os.environ.get("HA_URL") or _dotenv("HA_URL")
    return url.rstrip("/") if url else ""


def _token() -> str:
    return os.environ.get("HA_TOKEN") or _dotenv("HA_TOKEN")


def probe() -> dict:
    base, token = _base(), _token()
    return {
        "installed": bool(base and token and shutil.which("ffmpeg")),
        "ready": bool(base and token and shutil.which("ffmpeg")),
        "missing": None if (base and token and shutil.which("ffmpeg"))
        else ("HA_URL" if not base else "HA_TOKEN" if not token else "ffmpeg"),
        "voice": VOICE,
        "language": LANGUAGE,
    }


def _tts_url(text: str) -> str:
    body = json.dumps({
        "platform": "cloud",
        "message": text[:1500],
        "language": LANGUAGE,
        "options": {"voice": VOICE},
    }).encode()
    req = urllib.request.Request(
        _base() + "/api/tts_get_url", data=body,
        headers={"Authorization": "Bearer " + _token(),
                 "Content-Type": "application/json"},
        method="POST")
    with urllib.request.urlopen(req, timeout=_TIMEOUT) as resp:
        payload = json.load(resp)
    url = payload.get("url") or ""
    if not url:
        raise RuntimeError("HA tts_get_url returned no url")
    return url


def synth(text: str, card: dict | None, speed: float) -> tuple:
    """(wav_bytes, RATE). Raises a named cause — never silence pretending to be speech."""
    text = (text or "").strip()
    if not text:
        raise ValueError("empty text")
    url = _tts_url(text)
    with urllib.request.urlopen(url, timeout=_TIMEOUT) as resp:
        audio = resp.read()
    if not audio:
        raise RuntimeError("HA TTS returned an empty clip")
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-loglevel", "error", "-i", "pipe:0",
         "-ar", str(RATE), "-ac", "1", "-f", "wav", "pipe:1"],
        input=audio, capture_output=True)
    if proc.returncode != 0 or not proc.stdout:
        raise RuntimeError("ffmpeg could not decode the HA clip: "
                           + proc.stderr.decode("utf-8", "replace")[-200:])
    return proc.stdout, RATE


def register_if_ready() -> bool:
    """Register as the voiceout engine `ha` (preferred over `air` when present)."""
    if not probe()["ready"]:
        return False
    try:
        from . import voiceout
    except ImportError:
        import voiceout            # type: ignore[no-redef]
    voiceout.register_synth("ha", synth)
    return True
