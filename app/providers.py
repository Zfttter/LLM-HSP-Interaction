"""Only final sent messages and the current card reach the live model."""
import httpx
import os
from app import config as cfg

KEYS = {"GPT":"OPENAI_API_KEY","Claude":"ANTHROPIC_API_KEY",
        "Gemini":"GOOGLE_API_KEY","DeepSeek":"DEEPSEEK_API_KEY"}
BASE = {"GPT":"https://api.openai.com/v1",
        "Gemini":"https://generativelanguage.googleapis.com/v1beta/openai",
        "DeepSeek":"https://api.deepseek.com/v1"}

def key(provider):
    if cfg.PREVIEW:
        raise RuntimeError("External services are disabled in preview")
    return os.environ[KEYS[provider]]

def generate(provider, model_id, messages, system, *, scoring=False):
    if cfg.PREVIEW:
        if scoring:
            return '{"D":2,"O":2,"E":2,"S":2}', "simulated"
        n=(len(messages)+1)//2
        return [
            "Thank you for sharing that. What else comes to mind about that moment?",
            "I appreciate hearing your perspective on this.",
            "Was there anything else that felt important to you?",
            "Thank you for taking the time to tell me about it.",
            "Thank you for sharing your experience with me. We'll finish here."
        ][n-1], "simulated"
    args=dict(model=model_id,temperature=cfg.TEMPERATURE,max_tokens=cfg.MAX_TOKENS)
    if provider=="Claude":
        r=httpx.post("https://api.anthropic.com/v1/messages",timeout=45,
          headers={"x-api-key":key(provider),"anthropic-version":"2023-06-01"},
          json=dict(args,system=system,messages=messages))
        data=r.raise_for_status().json()
        text="".join(block["text"] for block in data["content"] if block.get("type")=="text")
    else:
        r=httpx.post(BASE[provider]+"/chat/completions",timeout=45,
          headers={"Authorization":"Bearer "+key(provider)},
          json=dict(args,messages=[dict(role="system",content=system)]+messages))
        data=r.raise_for_status().json()
        text=data["choices"][0]["message"]["content"]
    if not text or not text.strip():
        raise ValueError("Empty model reply")
    return text.strip(), data.get("model",model_id)

def transcribe(audio,mime):
    if cfg.PREVIEW:
        return "This is a simulated transcript. Replace it with an example before sending."
    ext={"audio/webm":"webm","audio/mp4":"mp4","audio/ogg":"ogg","audio/wav":"wav"}[mime]
    r=httpx.post(BASE["GPT"]+"/audio/transcriptions",timeout=45,
        headers={"Authorization":"Bearer "+key("GPT")},
        files={"file":("recording."+ext,audio,mime)},
        data={"model":"whisper-1","language":"en","temperature":"0"})
    return r.raise_for_status().json()["text"]

def speak(text):
    r=httpx.post(BASE["GPT"]+"/audio/speech",timeout=35,
        headers={"Authorization":"Bearer "+key("GPT")},
        json={"input":text,"voice":"nova","model":"tts-1","response_format":"mp3"})
    return r.raise_for_status().content


def key_configured(provider):
    return bool(os.environ.get(KEYS[provider]))
