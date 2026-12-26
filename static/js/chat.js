(() => {
  const $ = id => document.getElementById(id);
  const data = $('chat').dataset, demo = data.demo === '1', limit = Number(data.limit);
  const token = document.querySelector('meta[name=csrf-token]').content;
  const box = $('message'), rec = $('record'), send = $('send'), stop = $('stop'), decline = $('decline');
  let count = Number(data.count), pending = false, recorder, recorded, original;
  const notes=$('scratchpad'), required=data.voiceRequired==='1';
  const now=()=>Math.round(performance.timeOrigin+performance.now());
  const chars=s=>Array.from(s).length;
  let draftLength=0;
  function reset(resumed=false) {
    return {turn_shown_at:now(), capture_version:'behavior-v1', resumed,
      previous_audio:count?'unobserved':'first',
      total_attempts:0, mic_failures:0, stt_failures:0, submit_attempts:0, edit_count:0,
      draft_revision_count:0, draft_edit_count:0, hidden_count:0};
  }
  let metrics=reset(count>0 || performance.getEntriesByType('navigation')[0]?.type==='reload');
  document.addEventListener('visibilitychange',()=>{if(document.hidden) metrics.hidden_count++;});
  let epoch = 0, playing, utterance, audioAt;
  const status = message => { $('status').textContent = message; };
  const touch = () => { metrics.first_action_at ??= now(); };
  function sync() {
    $('turnLabel').textContent = 'Your turn ' + Math.min(count+1,limit) + ' of ' + limit;
    $('hint').hidden = count === 0;
    $('composer').hidden = count >= limit;
    $('rate').hidden = count < limit;
    decline.elements.turn.value = count + 1;
    $('declineBtn').disabled = pending || count >= limit;
    send.disabled = pending || !!recorder || !box.value.trim() || (required && !recorded);
    box.readOnly=required && !recorded;
    notes.disabled=pending;
    box.disabled = pending || !!recorder;
    rec.disabled = pending;
  }
  const busy = flag => { pending = flag; sync(); };
  function body(turn, extra={}) {
    const fd = new FormData();
    for (const [key,val] of Object.entries({session_id:data.id,turn,...extra})) fd.append(key,val);
    return fd;
  }
  async function api(path,form) {
    const res = await fetch('/api/'+path,{method:'POST',headers:{'X-CSRF-Token':token},body:form});
    if (!res.ok) throw Error((await res.json().catch(()=>({}))).detail || 'Connection problem. Please reload.');
    return path === 'speech' ? res.blob() : res.json();
  }
  function event(kind,turn,ms=0) {
    const fd = body(turn,{kind,ms,csrf:token,client_at:now(),take:metrics.total_attempts});
    if (navigator.sendBeacon) navigator.sendBeacon('/api/event',fd);
    else api('event',fd).catch(()=>{});
  }
  function finishAudio(kind='audio_stopped') {
    epoch++;
    if (stop.hidden) return;
    stop.hidden = true;
    if (playing) { playing.pause(); URL.revokeObjectURL(playing.src); playing=null; }
    if (utterance) { window.speechSynthesis.cancel(); utterance=null; }
    if (kind==='audio_stopped' && !audioAt) kind='audio_cancelled';
    metrics.previous_audio=kind.slice(6);
    if (kind==='audio_ended') metrics.ai_audio_ended_at=now();
    if (kind==='audio_stopped') metrics.ai_audio_stopped_at=now();
    event(kind,count,audioAt ? now()-audioAt : 0);
    status(kind==='audio_failed' ? 'Audio unavailable. You can read the reply above.' : '');
  }
  async function play(text) {
    const id = ++epoch, turn=count;
    stop.hidden=false; audioAt=null; status('Preparing audio…');
    const done = kind => { if(id===epoch) finishAudio(kind); };
    const started = () => {
      if(id!==epoch) return;
      if(audioAt) return;
      audioAt=now(); status('Playing reply…'); event('audio_started',turn);
    };
    try {
      if (demo) {
        const voice = speechSynthesis.getVoices().find(v=>v.localService && v.lang.startsWith('en'));
        if (!voice) return done('audio_failed');
        utterance = new SpeechSynthesisUtterance(text);
        utterance.voice=voice; utterance.onstart=started;
        utterance.onend=()=>done('audio_ended'); utterance.onerror=()=>done('audio_failed');
        speechSynthesis.speak(utterance);
      } else {
        const audio = await api('speech',body(turn));
        if (id!==epoch) return;
        playing = new Audio(URL.createObjectURL(audio));
        playing.onplaying=started;
        playing.onended=()=>done('audio_ended'); playing.onerror=()=>done('audio_failed');
        await playing.play();
      }
    } catch {done('audio_failed');}
  }
  function append(role,text) {
    const p=document.createElement('p'), b=document.createElement('b');
    p.className=role; b.textContent=role==='user'?'You':'AI';
    p.append(b,document.createTextNode(text)); $('log').append(p);
    $('log').scrollTop=$('log').scrollHeight;
  }
  stop.onclick=()=>finishAudio();
  box.oninput=()=>{
    touch();
    if(recorded) {
      metrics.first_edit_at ??= now(); metrics.last_edit_at=now(); metrics.edit_count++;
    }
    sync();
  };
  notes.oninput=()=>{
    touch();
    const length=chars(notes.value);
    metrics.draft_started_at ??= now(); metrics.draft_last_edit_at=now(); metrics.draft_edit_count++;
    if(length<draftLength) metrics.draft_revision_count++;
    draftLength=length;
  };
  rec.onclick=async () => {
    if (recorder) {recorder.stop(); busy(true); return;}
    if (box.value && !confirm('Replace your current draft with a recording?')) return;
    finishAudio(); touch(); metrics.first_record_click_at ??= now(); busy(true); status('Connecting microphone…');
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({audio:true});
      const type=['audio/webm','audio/mp4','audio/ogg'].find(t=>MediaRecorder.isTypeSupported(t));
      if (!type) throw Error();
      const chunks=[];
      const settings=stream.getAudioTracks()[0].getSettings?.() || {};
      let started, broken=false;
      const r=new MediaRecorder(stream,{mimeType:type});
      r.onerror=()=>{broken=true;};
      r.ondataavailable=e=>{ if (e.data.size) chunks.push(e.data); };
      r.onstop=async () => {
        stream.getTracks().forEach(t=>t.stop());
        recorder=null; rec.textContent='Record voice';
        const ended=now();
        event('record_ended',count+1,ended-started);
        busy(true);status('Transcribing…');
        try {
          const blob=new Blob(chunks,{type});
          if(broken || !blob.size) throw Error('Recording failed. Please try again.');
          const res=await api('transcribe',body(count+1,{audio:blob}));
          recorded=blob; original=box.value=res.text;
          Object.assign(metrics,{record_started_at:started,record_ended_at:ended,preview_shown_at:now(),
            edit_count:0,first_edit_at:undefined,last_edit_at:undefined,recording_format:r.mimeType || type,
            sample_rate_hz:settings.sampleRate,channels:settings.channelCount,audio_bps:r.audioBitsPerSecond,
            echo_cancellation:settings.echoCancellation,noise_suppression:settings.noiseSuppression,
            auto_gain_control:settings.autoGainControl});
          event('transcript_shown',count+1,now()-ended);
          status(demo?'Simulated transcript. Edit the example below.':'Review your text before sending.');
        } catch(e) {metrics.stt_failures++;event('stt_failed',count+1);status(e.message);}
        finally {busy(false);box.focus();}
      };
      r.start(); recorder=r; started=now();
      // Once a replacement take starts, never pair the old audio with the next transcript.
      recorded=original=null;box.value='';
      metrics.total_attempts++; metrics.first_record_started_at ??= started;
      for(const k of ['record_started_at','record_ended_at','preview_shown_at','first_edit_at','last_edit_at',
          'recording_format','sample_rate_hz','channels','audio_bps','echo_cancellation','noise_suppression','auto_gain_control']) delete metrics[k];
      metrics.edit_count=0;
      event('record_started',count+1);rec.textContent='Stop recording';status('Recording…');
    } catch {
      stream?.getTracks().forEach(t=>t.stop());recorder=null;
      metrics.mic_failures++; event('mic_failed',count+1);
      status('Microphone unavailable. Check your browser settings and try again.');
    } finally {busy(false);}
  };
  send.onclick=async () => {
    if (send.disabled) return;
    finishAudio(); busy(true);status('Waiting for a reply…');
    const text=box.value.trim();
    metrics.client_submitted_at=now(); metrics.submit_attempts++;
    metrics.draft_char_count=chars(notes.value);
    if(recorded) {
      metrics.transcript_chars=chars(original.trim());
      metrics.edit_char_distance=editDistance(original.trim(),text);
    }
    const fd=body(count+1,{message:text,voice:recorded?'1':'0',edited:recorded && text!==original.trim()?'1':'0'});
    for(const [key,val] of Object.entries(metrics)) if(val!=null) fd.append(key,val);
    if(data.saveNotes==='1') fd.append('draft_final_text',notes.value);
    if (recorded && data.retain==='1') fd.append('audio',recorded);
    try {
      const res=await api('turn',fd);
      append('user',text); append('assistant',res.reply);
      count=res.turn;box.value='';recorded=original=null;metrics=reset();
      status('');sync();play(res.reply);
    } catch(e) {status(e.message);}
    finally {busy(false);}
  };
  decline.onsubmit=e=>{
    if (!confirm('Decline this topic and continue without rating it? Your payment will not change. Previously sent responses will remain saved.')) {
      e.preventDefault();
      return;
    }
    finishAudio();
    if (recorder) {
      recorder.onstop = null;
      recorder.stream.getTracks().forEach(t=>t.stop());
    }
  };
  window.addEventListener('pagehide',()=>{finishAudio();recorder?.stream.getTracks().forEach(t=>t.stop());});
  if (demo && 'speechSynthesis' in window) speechSynthesis.getVoices();
  if(count<limit) event('chat_opened',count+1);
  sync();$('log').scrollTop=$('log').scrollHeight;
})();
