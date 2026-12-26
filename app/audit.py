"""Read-only follow-up checks. Emits counts only, never research IDs or speech."""
from collections import Counter
from app import config as cfg, audio_storage, behavior
from app.instruments import RATINGS

def audit(pool,verify_files=False):
    counts, issues, models = Counter(), Counter(), Counter()
    for p in pool:
        if not p.get('consent2'):
            continue
        counts['started']+=1
        models[p['assignment']['model']]+=1
        finished=p.get('stage')=='done'
        counts['finished']+=int(finished)
        sessions=p.get('sessions',[])
        if finished and [s['topic'] for s in sessions]!=p['assignment']['topics']:
            issues['topic_order_or_count']+=1
        for s in sessions:
            turns=s['turns']
            counts[s['status']+'_topics']+=1
            if s['status']=='complete':
                if len(turns)!=cfg.MAX_TURNS:
                    issues['turn_count']+=1
                if finished or s.get('rated_at'):
                    if set(s.get('ratings',{}))!=set(RATINGS):
                        issues['ratings']+=1
                    if s.get('rating_ms') is None:
                        issues['rating_ms']+=1
            if s['status']=='active' and finished:
                issues['unfinished_topic']+=1
            counts['failed_requests']+=sum(a['status']=='failed' for a in s['attempts'])
            counts['playback_failures']+=sum(e['kind']=='audio_failed' for e in s['events'])
            items=list(enumerate(turns,1))
            if s.get("warmup"):
                items.append((0,s["warmup"]))
            for n,t in items:
                counts['sent' if n else 'warmups']+=1
                m=t.get('timing',{})
                if t['turn']!=n or not t.get('user') or not t.get('assistant'):
                    issues['turn_or_text']+=1
                if m.get('capture_version')!=behavior.VERSION:
                    issues['missing_or_legacy_capture']+=1
                if m.get('draft_final_text') is not None and not p['consent2'].get('notes'):
                    issues['notes_without_opt_in']+=1
                if t.get('input_mode')!='voice':
                    counts['typed']+=1
                    if p['consent2'].get('voice_required'):
                        issues['voice_required']+=1
                    continue
                counts['voice']+=1
                for field in ('record_ms','edit_ms','first_action_ms','total_attempts','rerecord_count',
                              'edit_char_distance','transcript_chars','draft_char_count','draft_revision_count',
                              'elapsed_ms','stt_wait_ms','previous_audio'):
                    if m.get(field) is None:
                        issues['missing_'+field]+=1
                if m.get('previous_audio')=='ended' and m.get('hesitation_ms') is None:
                    issues['missing_hesitation_after_playback']+=1
                if m.get('resumed'):
                    counts['resumed']+=1
                if not p['consent2'].get('audio'):
                    if t.get('audio_path'):
                        issues['audio_without_consent']+=1
                    continue
                if not all(t.get(k) for k in ('audio_saved','audio_path','audio_bytes','audio_mime')):
                    issues['missing_recording_reference']+=1
                    continue
                counts['referenced_files']+=1
                counts['audio_bytes']+=t['audio_bytes']
                if not verify_files:
                    continue
                try:
                    blob=audio_storage.download(t['audio_path'])
                    expected=audio_storage.object_path(p['sid'],s['id'],n,t['audio_mime'],blob)
                    if expected!=t['audio_path'] or len(blob)!=t['audio_bytes']:
                        issues['file_mismatch']+=1
                    else:
                        counts['verified_files']+=1
                except Exception:
                    issues['file_read_error']+=1
    return dict(counts=dict(counts),models=dict(models),issues=dict(issues),verified_content=verify_files)
