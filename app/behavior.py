"""Allowlisted client measurements. Missing or invalid values never become zero."""
VERSION = "behavior-v1"
CLOCKS = ("turn_shown_at", "first_action_at", "ai_audio_ended_at", "ai_audio_stopped_at",
          "first_record_click_at", "first_record_started_at", "record_started_at",
          "record_ended_at", "preview_shown_at", "first_edit_at", "last_edit_at",
          "client_submitted_at", "draft_started_at", "draft_last_edit_at")
COUNTS = ("total_attempts", "stt_failures", "mic_failures", "edit_count", "edit_char_distance",
          "transcript_chars", "draft_char_count", "draft_revision_count", "draft_edit_count",
          "sample_rate_hz", "channels", "audio_bps", "submit_attempts", "hidden_count")
FLAGS = ("echo_cancellation", "noise_suppression", "auto_gain_control", "resumed")
FORMATS = ("audio/webm", "audio/mp4", "audio/ogg", "audio/webm;codecs=opus",
           "audio/ogg;codecs=opus", "audio/mp4;codecs=mp4a.40.2")

def number(data, name, maximum=86400000):
    value = str(data.get(name, ""))
    if value.isascii() and value.isdigit() and len(value) <= 14 and int(value) <= maximum:
        return int(value)
    return None

def capture(data, voice):
    result = {k:number(data,k) for k in ("first_action_ms","record_ms","edit_ms","elapsed_ms")}
    if data.get("capture_version") != VERSION:
        return result
    result["capture_version"] = VERSION
    for k in CLOCKS:
        result[k] = number(data,k,9999999999999)
    for k in COUNTS:
        result[k] = number(data,k,10000000)
    for k in FLAGS:
        result[k] = {"true":True,"false":False}.get(data.get(k)) if isinstance(data.get(k),str) else None
    fmt = data.get("recording_format")
    result["recording_format"] = fmt if fmt in FORMATS else None
    prev = data.get("previous_audio")
    result["previous_audio"] = prev if prev in ("ended","stopped","failed","cancelled","unobserved","first") else None
    def delta(start,end):
        a,b = result[start],result[end]
        if a is not None and b is not None and 0 <= b-a <= 86400000:
            return b-a
        return None
    result["elapsed_ms"] = delta("turn_shown_at","client_submitted_at")
    result["first_action_ms"] = delta("turn_shown_at","first_action_at")
    result["draft_span_ms"] = delta("draft_started_at","draft_last_edit_at")
    takes = result["total_attempts"]
    result["rerecord_count"] = max(0,takes-1) if takes is not None else None
    if not voice:
        result.update(record_ms=None,edit_ms=None,edit_char_distance=None,transcript_chars=None)
        return result
    # Natural TTS end and early stops are separate exposures. Exclude permission delays.
    anchor = {"ended":"ai_audio_ended_at", "stopped":"ai_audio_stopped_at"}.get(result["previous_audio"])
    result["hesitation_ms"] = delta("ai_audio_ended_at","first_record_started_at") if prev=="ended" else None
    result["after_audio_click_ms"] = delta(anchor,"first_record_click_at") if anchor else None
    result["mic_wait_ms"] = delta("first_record_click_at","first_record_started_at")
    result["record_ms"] = delta("record_started_at","record_ended_at")
    result["stt_wait_ms"] = delta("record_ended_at","preview_shown_at")
    result["edit_ms"] = delta("preview_shown_at","client_submitted_at")
    result["first_edit_ms"] = delta("preview_shown_at","first_edit_at")
    result["edit_span_ms"] = delta("first_edit_at","last_edit_at")
    return result
