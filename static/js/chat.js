(() => {
  const $ = id => document.getElementById(id);
  const data = $('chat').dataset, demo = data.demo === '1', limit = Number(data.limit);
  const token = document.querySelector('meta[name=csrf-token]').content;
  const box = $('message'), rec = $('record'), send = $('send'), stop = $('stop'), decline = $('decline');
  let count = Number(data.count), pending = false, recorder, recorded, original;
  let began = Date.now(), first = null, recordingAt, duration = 0, reviewed;
  let epoch = 0, playing, utterance, audioAt;
  const status = message => { $('status').textContent = message; };
  const touch = () => { first ??= Date.now(); };
  function sync() {
    $('turnLabel').textContent = 'Your turn ' + Math.min(count+1,limit) + ' of ' + limit;
    $('hint').hidden = count === 0;
    $('composer').hidden = count >= limit;
    $('rate').hidden = count < limit;
    decline.elements.turn.value = count + 1;
    $('declineBtn').disabled = pending || count >= limit;
    send.disabled = pending || !!recorder || !box.value.trim();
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
    const fd = body(turn,{kind,ms,csrf:token});
    if (navigator.sendBeacon) navigator.sendBeacon('/api/event',fd);
    else api('event',fd).catch(()=>{});
  }
  function finishAudio(kind='audio_stopped') {
    epoch++;
    if (stop.hidden) return;
    stop.hidden = true;
    if (playing) { playing.pause(); URL.revokeObjectURL(playing.src); playing=null; }
    if (utterance) { window.speechSynthesis.cancel(); utterance=null; }
    event(kind,count,audioAt ? Date.now()-audioAt : 0);
    status(kind==='audio_failed' ? 'Audio unavailable. You can read the reply above.' : '');
  }
  async function play(text) {
    const id = ++epoch, turn=count;
    stop.hidden=false; audioAt=null; status('Preparing audio…');
    const done = kind => { if(id===epoch) finishAudio(kind); };
    const started = () => {
      if(id!==epoch) return;
      audioAt=Date.now(); status('Playing reply…'); event('audio_started',turn);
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
  box.oninput=()=>{ touch(); sync(); };
  rec.onclick=async () => {
    if (recorder) {recorder.stop(); busy(true); return;}
    if (box.value && !confirm('Replace your current draft with a recording?')) return;
    finishAudio(); touch(); busy(true); status('Connecting microphone…');
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({audio:true});
      const type=['audio/webm','audio/mp4','audio/ogg'].find(t=>MediaRecorder.isTypeSupported(t));
      if (!type) throw Error();
      const chunks=[];
      const r=new MediaRecorder(stream,{mimeType:type});
      r.ondataavailable=e=>{ if (e.data.size) chunks.push(e.data); };
      r.onstop=async () => {
        stream.getTracks().forEach(t=>t.stop());
        recorder=null; rec.textContent='Record voice';
        const elapsed=Date.now()-recordingAt;
        busy(true);status('Transcribing…');
        try {
          const blob=new Blob(chunks,{type});
          const res=await api('transcribe',body(count+1,{audio:blob}));
          recorded=blob; duration=elapsed; original=box.value=res.text; reviewed=Date.now();
          status(demo?'Simulated transcript. Edit the example below.':'Review your text before sending.');
        } catch(e) {event('stt_failed',count+1);status(e.message);}
        finally {busy(false);box.focus();}
      };
      r.start(); recorder=r; recordingAt=Date.now();rec.textContent='Stop recording';status('Recording…');
    } catch {
      stream?.getTracks().forEach(t=>t.stop());recorder=null;
      status('Microphone unavailable. Check your browser settings or type your reply.');
    } finally {busy(false);}
  };
  send.onclick=async () => {
    if (send.disabled) return;
    finishAudio(); busy(true);status('Waiting for a reply…');
    const text=box.value.trim();
    const fd=body(count+1,{message:text,voice:recorded?'1':'0',edited:recorded && text!==original.trim()?'1':'0',
      first_action_ms:(first||Date.now())-began, record_ms:duration,edit_ms:reviewed?Date.now()-reviewed:0,
      elapsed_ms:Date.now()-began});
    if (recorded && data.retain==='1') fd.append('audio',recorded);
    try {
      const res=await api('turn',fd);
      append('user',text); append('assistant',res.reply);
      count=res.turn;box.value='';recorded=original=reviewed=first=null;duration=0;began=Date.now();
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
  sync();$('log').scrollTop=$('log').scrollHeight;
})();
