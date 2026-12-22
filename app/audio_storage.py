"""Private original recordings, uploaded only by the backend."""
import hashlib

import httpx

from app import config as cfg

EXTENSIONS = {"audio/webm": "webm", "audio/mp4": "mp4",
              "audio/ogg": "ogg", "audio/wav": "wav"}


def object_path(sid, session_id, turn, mime, audio):
    digest = hashlib.sha256(audio).hexdigest()
    return f"{sid}/{session_id}/{turn:02d}-{digest}.{EXTENSIONS[mime]}"


def upload(path, mime, audio):
    key = cfg.SUPABASE_STORAGE_KEY
    headers = {"apikey": key, "Content-Type": mime, "x-upsert": "true"}
    if not key.startswith("sb_secret_"):
        headers["Authorization"] = f"Bearer {key}"
    response = httpx.post(
        f"{cfg.SUPABASE_URL}/storage/v1/object/{cfg.AUDIO_BUCKET}/{path}",
        content=audio, headers=headers, timeout=45,
    )
    response.raise_for_status()


def download(path):
    key = cfg.SUPABASE_STORAGE_KEY
    headers = {"apikey": key}
    if not key.startswith("sb_secret_"):
        headers["Authorization"] = f"Bearer {key}"
    response = httpx.get(
        f"{cfg.SUPABASE_URL}/storage/v1/object/authenticated/{cfg.AUDIO_BUCKET}/{path}",
        headers=headers, timeout=60,
    )
    response.raise_for_status()
    return response.content
