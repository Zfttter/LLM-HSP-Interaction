"""Settings and the one shared prompt source. Preview never calls a provider."""
import os
import json
import logging
import secrets
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", override=False)
MODE = os.getenv("HSP_MODE", "preview")
if MODE not in ("preview", "live"):
    raise RuntimeError("Set HSP_MODE to preview or live")
PREVIEW = MODE == "preview"
DB_URL = "" if PREVIEW else os.getenv("HSP_DATABASE_URL", "")
LOCAL = Path(os.getenv("HSP_PREVIEW_DIR", ROOT / "local")).resolve()
if PREVIEW:
    LOCAL.mkdir(parents=True, exist_ok=True, mode=0o700)
SECRET = os.getenv("SECRET_KEY", "")
if PREVIEW:
    keypath = LOCAL / "preview.key"
    if not keypath.exists():
        keypath.write_text(secrets.token_hex(32))
        keypath.chmod(0o600)
    SECRET = keypath.read_text()
RETAIN_AUDIO = not PREVIEW and os.getenv("RETAIN_AUDIO", "yes") == "yes"
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_STORAGE_KEY = os.getenv("SUPABASE_STORAGE_KEY", "")
AUDIO_BUCKET = "hsp-audio"
REQUIRE_VOICE = RETAIN_AUDIO and os.getenv("REQUIRE_VOICE","yes")=="yes"
ALLOW_NOTE_TEXT = os.getenv("ALLOW_NOTE_TEXT","no")=="yes"
WAIT_HOURS = 0 if PREVIEW else int(os.getenv("WAIT_HOURS", "72"))
STUDY = json.loads((ROOT / "app/HSP-live-en-v1.json").read_text())
UI = STUDY["ui"]
CARDS = UI["topic_cards"]
ORDERS = STUDY["topic_orders"]
MAX_TURNS = STUDY["max_participant_turns_per_topic"]
# One versioned source for assignments, chat, batch scoring and the exported protocol.
MODELS = {name: spec["id"] for name, spec in STUDY["providers"].items()}
for provider, model_id in MODELS.items():
    var = provider.upper() + "_MODEL"
    if os.getenv(var) and os.getenv(var) != model_id:
        logging.getLogger(__name__).warning(
            "Ignoring legacy %s. Study %s specifies %s.", var, STUDY["version"], model_id)
CODES = {i: "DEMO-" + str(i) if PREVIEW else os.getenv(f"PHASE{i}_CODE", "") for i in (1,2)}
TERMS = {i: os.getenv(f"PHASE{i}_NOTICE", "") for i in (1,2)}
CONSENT_VERSION = "preview" if PREVIEW else os.getenv("CONSENT_VERSION", "")
SUPPORT = os.getenv("SUPPORT_URL", "https://findahelpline.com/")
if not PREVIEW:
    if not DB_URL.startswith(("postgresql://","postgres://")) or len(SECRET) < 32:
        raise RuntimeError("Live requires HSP_DATABASE_URL (PostgreSQL) and a private SECRET_KEY.")
    if not all([*CODES.values(), *TERMS.values(), CONSENT_VERSION]) or CODES[1] == CODES[2] or WAIT_HOURS < 0:
        raise RuntimeError("Configure both notices, consent version, wait interval and distinct completion codes.")
    if RETAIN_AUDIO and (not SUPABASE_URL.startswith("https://") or not SUPABASE_STORAGE_KEY):
        raise RuntimeError("Audio retention requires SUPABASE_URL and SUPABASE_STORAGE_KEY.")
    if not SUPPORT.startswith("https://"):
        raise RuntimeError("Use an HTTPS support link")

def system_prompt(topic, turn):
    if not 1 <= turn <= MAX_TURNS:
        raise ValueError("Invalid turn")
    rule = STUDY["assembly"]
    prompt = STUDY["system_prompt_template"].replace(rule["card_placeholder"], CARDS[topic])
    if turn == rule["append_suffix_only_on_participant_turn"]:
        prompt += rule["suffix_separator"] + STUDY["last_reply_suffix"]
    return prompt

