"""Optional local regression: run from repository root with Playwright Chromium installed.
Pass an optional Python path for the ASGI server if using a separate venv.
The browser uses a synthetic microphone. No provider, study or remote storage calls.
"""
import os,tempfile,subprocess,time,csv,sys,urllib.request,socket
from playwright.sync_api import sync_playwright
from pathlib import Path
from collections import Counter
import hashlib
server_python=sys.argv[1] if len(sys.argv)>1 else sys.executable
def csvrows(path):
    with path.open(encoding="utf-8-sig",newline="") as f: return list(csv.DictReader(f))
with tempfile.TemporaryDirectory() as folder:
    with socket.socket() as sk:
        sk.bind(('127.0.0.1',0))
        port=sk.getsockname()[1]
    url='http://127.0.0.1:%d'%port
    env=dict(os.environ,HSP_MODE="preview",HSP_PREVIEW_DIR=folder,ALLOW_NOTE_TEXT="no",PYTHONDONTWRITEBYTECODE="1")
    server=subprocess.Popen([server_python,'-c','''
import main,uvicorn,sys
from app import config as cfg, audio_storage
assert cfg.PREVIEW
cfg.RETAIN_AUDIO=cfg.REQUIRE_VOICE=True
def fake_upload(path,mime,audio):
    dest=cfg.LOCAL/path
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_bytes(audio)
audio_storage.upload=fake_upload
uvicorn.run(main.app,port=int(sys.argv[1]),log_level='error',access_log=False)
''',str(port)],env=env)
    try:
        for i in range(80):
            try:
                urllib.request.urlopen(url+'/health').close()
                break
            except: time.sleep(.1)
        with sync_playwright() as pw:
            browser=pw.chromium.launch(args=['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream'])
            c=browser.new_context()
            c.route("**/*",lambda route: route.continue_() if route.request.url.startswith(url+'/') else route.abort())
            p=c.new_page()
            p.set_default_timeout(6000)
            p.on('dialog',lambda d:d.accept())
            errors=[]
            p.on('pageerror',lambda e:errors.append(str(e)))
            p.on('response',lambda r: errors.append((r.url,r.status)) if r.status>=400 else None)
            c.route('**/api/speech', lambda route:route.fulfill(body=b'fake',content_type="audio/mpeg"))
            p.add_init_script("""window.Audio=class {
                constructor(url){this.src=url;}
                async play(){ this.onplaying(); this.t=setTimeout(()=>this.onended(),
                    document.querySelectorAll('#log .user-message').length===1 ? 2000:60); }
                pause(){clearTimeout(this.t);}
            };""")
            try:
                p.goto(url+'/phase1?new=1')
                p.check('input[name=consent]')
                p.click('form button.btn-primary')
                p.click('[data-fill]')
                p.click('form button.btn-primary')
                p.wait_for_selector('text=DEMO-1')
                p.goto(url+'/phase2')
                p.check('input[name=consent]')
                p.click('form button.btn-primary')
                assert not p.locator('input[name="voice"],.voice-preview-btn').count()
                p.click('form[action="/start"] button[type=submit]')
                for j in range(4):
                    assert p.locator('#typeExample,#options').count()==0
                    assert p.locator('#topicBody').inner_text().count('or say if nothing in particular stood out.')==1
                    if not j:
                        p.set_viewport_size({"width":390,"height":844})
                        assert p.locator("#topicBody").is_visible()
                        assert p.locator("#topicBody").evaluate("el => el.clientHeight > 100 && el.scrollHeight <= el.clientHeight + 2")
                        p.set_viewport_size({"width":1280,"height":720})
                    topic_id=p.locator('#chat').get_attribute('data-id')
                    p.keyboard.press('Escape')
                    assert p.locator('#chat').get_attribute('data-id')==topic_id
                    assert p.locator('#readyBtn').is_visible()
                    p.click('#readyBtn')
                    p.wait_for_selector('#record')
                    if not j:
                        p.click('#topicCollapseBtn')
                        p.click('#sidebarToggleBtn')
                        p.click('#record')
                        p.wait_for_selector('text=Click to stop')
                        p.wait_for_timeout(360)
                        p.click('#record')
                        p.click('#send:enabled')
                        p.wait_for_selector('text=Your turn 1 of 5')
                    p.keyboard.press('Escape')
                    assert p.locator('#chat').get_attribute('data-id')==topic_id
                    assert p.locator('#topicBody').is_visible()
                    card=p.locator('.sage-topic-header strong').inner_text()
                    cue=p.locator('#log .ai-message .msg-bubble').last.inner_text()
                    assert '“'+card+'” card on the left' in cue, cue
                    p.fill('#scratchpad','NEVER_TRANSMIT_12')
                    p.fill('#scratchpad','NEVER_TRANSMIT')
                    for n in range(1,6):
                        assert p.locator('#message').get_attribute("readonly") is not None
                        for take in range(2 if n==1 else 1):
                            p.click('#rerecord' if take else '#record')
                            p.wait_for_selector('text=Click to stop')
                            p.wait_for_timeout(360 if n!=5 else 1100)
                            p.click('#record')
                            p.wait_for_selector('#send:enabled')
                        before=p.input_value('#message')
                        p.fill('#message',before+'!')
                        p.click('#send')
                        p.wait_for_function("n => Number(document.querySelector('#currentRound').textContent)===n",arg=n)
                        if n==1 and j: p.click('#stop',timeout=1500)
                        else:p.wait_for_timeout(145)
                    p.click('#rate')
                    p.click('[data-fill]')
                    p.click('form button.btn-primary')
                    print('topic',j+1,'completed',flush=True)
                p.check('input[name=sharing][value=yes]')
                p.check('input[name=audio_publication][value=no]')
                p.click('form[action="/exit"] button')
                p.wait_for_selector('text=DEMO-2')
                print('client errors',errors[:5],flush=True)
                assert not errors
            except:
                print('client errors',errors[:5],p.locator('main').inner_text()[-280:],flush=True)
                raise
            finally:browser.close()
        subprocess.run([server_python,'-c',"""from app import config as cfg,store
import manage
assert cfg.PREVIEW
with store.connection() as db:
    manage.export(store.rows(db),cfg.LOCAL/'out')
"""],env=env,check=True)
        out=Path(folder)/'out'
        ts,ss,ev=[csvrows(out/(file+'.csv')) for file in ['turns','topics','events']]
        print(len(ts),len(ss),Counter(e.get('kind') or e.get('status') for e in ev))
        print('missing',{k:sum(t.get(k,'')=='' for t in ts) for k in ['record_ms','edit_ms','recording_format','first_edit_ms','stt_wait_ms','draft_char_count','hesitation_ms','sample_rate_hz']})
        print('audio',ts[-1]['recording_format'],ts[-1]['audio_bytes'],ts[-1]['record_ms'],ts[-1]['audio_bps'],Counter(t['previous_audio'] for t in ts))
        assert len(ts)==20 and len(ss)==4 and all(int(s['rating_ms'])>0 and s['trust'] for s in ss)
        assert all(t['edit_char_distance']=='1' and t['draft_char_count']=='14' and t['edit_ms'] for t in ts)
        assert sum(int(t['rerecord_count']) for t in ts)==4
        assert sum(int(t['draft_revision_count']) for t in ts)==4
        assert all('NEVER_TRANSMIT' not in f.read_text() for f in out.glob('*.csv'))
        assert all(bool(t['hesitation_ms']) == (t['previous_audio']=='ended') for t in ts)
        assert any(t['hesitation_ms'] for t in ts)
        warmups=csvrows(out/'warmups.csv')
        assert len(warmups)==1 and warmups[0]['turn']=='0'
        assert all(t['tts_voice_used']=='nova' for t in ts)
        screen=csvrows(out/'screening.csv')[0]
        assert screen['sharing']=='yes' and screen['audio_publication']=='no'
        for t in ts+warmups:
            blob=(Path(folder)/t['audio_path']).read_bytes()
            assert len(blob)==int(t['audio_bytes']) and hashlib.sha256(blob).hexdigest() in t['audio_path']
        print('verified all 20 synthetic audio files and exported records')
    finally:
        server.terminate()
        server.wait()
