"""Run with python -m unittest discover -s tests. Isolated, no production connections."""
import os
import re
import itertools
import tempfile
import json
import csv
from pathlib import Path
from collections import Counter
import unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from fastapi import HTTPException
tmp=tempfile.TemporaryDirectory()
unittest.addModuleCleanup(tmp.cleanup)
os.environ["HSP_MODE"]="preview"
os.environ["HSP_PREVIEW_DIR"]=tmp.name
from app import config as cfg, study, store, providers
from app.instruments import RATINGS
from main import app
import manage
import score
import check_models

def answers():
    return dict(**{f"does_{i}":4-(i-1)%4 for i in range(1,21)},
                **{f"bfi_{i}":3 for i in range(1,45)},check4=1,check_reverse_1=1,
                check_reverse_13=1,age=28,native_english="yes",country="Canada",
                gender="man",race="other",financial_worry="rarely",education="masters",
                ai_usage="often",mental_health_screening="no")

def value(r,name):
    if name=="session_id":
        return re.search(r'id="chat" data-id="([^"]+)"',r.text)[1]
    return re.search(f'name="{name}" value="([^"]+)"',r.text)[1]

class StudyTests(unittest.TestCase):
    def setUp(self):
        self.c=TestClient(app).__enter__()
        self.addCleanup(self.c.__exit__,None,None,None)
        self.pid="fixture-"+self._testMethodName
        r=self.c.get("/phase1?PROLIFIC_PID="+self.pid)
        self.token=value(r,"csrf")
        self.data={"csrf":self.token}

    def post(self,url,**kw):
        return self.c.post(url,data=dict(self.data,**kw),headers={"Origin":"http://testserver"})

    def begin(self):
        self.assertIn("About you",self.post("/consent/1",consent="yes").text)
        self.assertIn("DEMO-1",self.post("/screen",**answers()).text)
        notice=self.c.get("/phase2").text
        for phrase in ("Conversations with AI","Five voice messages","US $8","return your submission"):
            self.assertIn(phrase,notice)
        for phrase in ("press esc", "move past a topic", "skip this topic", "decline a topic"):
            self.assertNotIn(phrase,notice.lower())
        self.assertIn("warm-up",self.post("/consent/2",consent="yes").text.replace("&#39;","'"))
        r=self.post("/start",voice="onyx")
        sid=value(r,"session_id")
        self.assertNotIn("I prefer not to discuss",r.text)
        self.assertIn("Click to speak",r.text)
        self.assertEqual(self.post("/api/turn",session_id=sid,turn=1,message="too soon").status_code,409)
        self.warmup(sid)
        return self.c.get("/phase2")

    def warmup(self,sid):
        from app import audio_storage
        with patch.object(audio_storage,"upload"):
            r=self.c.post("/api/turn",data=dict(self.data,turn=0,message="fictional warm-up",session_id=sid,voice="1",
                capture_version="behavior-v1",total_attempts="1",first_record_started_at=120,record_started_at=120,
                first_action_at=110,turn_shown_at=100,record_ended_at=180,preview_shown_at=190,client_submitted_at=200,
                transcript_chars=18,draft_char_count=0,draft_revision_count=0,edit_char_distance=0,previous_audio="first"),
                files={"audio":("demo","test","audio/webm")})
        self.assertEqual(r.status_code,200)
        self.assertEqual(r.json()["turn"],0)
        self.assertEqual(self.post("/api/turn",session_id=sid,turn=0,message="repeat").status_code,409)
        self.assertEqual(store.get(self.pid)["sessions"][0]["turns"],[])

    def test_study_voice_and_topic_invitations(self):
        self.post("/consent/1",consent="yes")
        self.post("/screen",**answers())
        self.c.get("/phase2")
        intro=self.post("/consent/2",consent="yes").text
        self.assertNotIn('name="voice"',intro)
        self.assertNotIn('voice-preview',intro)
        self.assertEqual(self.post('/api/speech',kind='sample',voice='nova').status_code,422)
        invitation="If you’d like, describe a detail that stood out to you at the time, or say if nothing in particular stood out."
        self.assertEqual(cfg.UI["voices"],["nova"])
        for topic,card in cfg.CARDS.items():
            self.assertTrue(card.endswith(invitation))
            self.assertEqual(cfg.system_prompt(topic,1).count(invitation),1)
        r=self.post("/start",voice="alloy")
        page=r.text
        sid=value(r,"session_id")
        self.assertIn('one thing you enjoy doing?',page)
        self.assertIn('Click to start recording',page)
        for phrase in ("No names needed","Type a test message","Skip this task","the more detail","A short answer is fine","Participant options"):
            self.assertNotIn(phrase,page)
        self.assertEqual(store.get(self.pid)["voice"],"nova")
        self.assertEqual(self.post("/decline-topic",turn=0,session_id=sid).status_code,404)
        self.assertEqual(len(store.get(self.pid)["sessions"]),1)
        self.assertNotIn("topicNavigation",page)

    def test_cues_follow_topic_and_layout_in_text_and_speech(self):
        from main import fixed_speech
        fixed_speech.cache_clear()
        self.addCleanup(fixed_speech.cache_clear)
        with patch.object(providers,"speak",side_effect=lambda msg,voice: msg.encode()):
            for layout, phrase in (("left"," on the left"),("above"," above the chat"),("invalid","")):
                for order in cfg.ORDERS:
                    p={"sessions":[],"assignment":{"topics":order}}
                    for index,topic in enumerate(order):
                        study.make_topic(p,layout)
                        s=p["sessions"][-1]
                        if index==0:
                            self.assertIn("one thing you enjoy",s["greeting"])
                            cue=study.topic_cue(topic,1,layout)
                        else:
                            cue=s["greeting"]
                            self.assertIn(cfg.UI["names"][index],cue)
                        title=cfg.CARDS[topic].split("\n")[0]
                        self.assertIn(f"Please read the “{title}” card{phrase}.",cue)
                        self.assertNotIn("invalid",cue)
                        self.assertEqual(fixed_speech("nova",cue).decode(),cue)

    def test_full(self):
        r=self.begin()
        assigned=store.get(self.pid)["assignment"]
        self.assertEqual(len(cfg.CARDS),4)
        seen=set()
        original=providers.generate
        with patch.object(providers,"generate",wraps=original) as spy:
            for i,topic in enumerate(assigned["topics"],1):
                sid=value(r,"session_id")
                self.assertNotIn(sid,seen)
                seen.add(sid)
                self.assertNotIn("mbti",r.text.lower())
                self.assertNotIn("fictitious-",r.text)
                for key,card in cfg.CARDS.items():
                    self.assertEqual(card.split("\n")[0] in r.text,key==topic)
                for turn in range(1,6):
                    sent=dict(session_id=sid,turn=turn,message=f"fictitious-{i}-{turn}")
                    reply=self.post("/api/turn",**sent)
                    self.assertEqual(reply.status_code,200,reply.text)
                    self.assertEqual(reply.json()["last"],turn==5)
                    provider,model,history,prompt=spy.call_args.args
                    self.assertEqual(provider,assigned["model"])
                    self.assertEqual(len(history),2*turn-1)
                    self.assertEqual(history[0]["content"],f"fictitious-{i}-1")
                    self.assertEqual(prompt.count(cfg.CARDS[topic]),1)
                    self.assertEqual(cfg.STUDY["last_reply_suffix"] in prompt,turn==5)
                    self.assertNotIn(self.pid,json.dumps(history)+prompt)
                    self.assertEqual(self.post("/api/turn",**sent).status_code,409)
                    refreshed=self.c.get("/phase2").text
                    if turn<5:
                        self.assertEqual(self.post("/rate",session_id=sid,**dict.fromkeys(RATINGS,5)).status_code,409)
                        self.assertIn(sent["message"],refreshed)
                self.assertIn("How did that feel",refreshed)
                self.assertNotIn("mbti",refreshed.lower())
                r=self.post("/rate",session_id=sid,**dict.fromkeys(RATINGS,5))
                self.assertEqual(r.status_code,200)
                self.assertEqual(self.post("/rate",session_id=sid).status_code,409)
            self.assertIn("Final reflections",r.text)
            self.assertIn("DEMO-2",self.post("/exit").text)
            self.assertEqual(spy.call_count,20)
        p=store.get(self.pid)
        self.assertEqual(p["sharing"],"no")
        self.assertEqual(p["audio_publication"],"no")
        self.assertFalse(p["audio_answered"])
        self.assertEqual(p["voice"],"nova")
        self.assertTrue(all(s["voice"]=="nova" for s in p["sessions"]))
        self.assertEqual(p["sessions"][0]["warmup"]["user"],"fictional warm-up")
        self.assertNotIn("fictional warm-up",str(list(score.jobs(p))))
        self.assertEqual([len(s["ratings"]) for s in p["sessions"]],[14]*4)
        tasks=list(score.jobs(p))
        self.assertEqual(len(tasks),8)
        self.assertEqual(len(set(t[2] for t in tasks[:4])),1)
        self.assertEqual(set(t[1] for t in tasks[:4]),set(cfg.MODELS))
        for task in tasks[4:]:
            self.assertEqual(task[1],assigned["model"])
            self.assertEqual(len(json.loads(task[2])),1)
        self.assertNotIn('"assistant"',next(score.jobs(p,True))[2])
        folder=Path(tmp.name)/"example"
        manage.export([p],folder)
        for name,size in (("turns",20),("screening",1),("topics",4)):
            f=folder/(name+".csv")
            self.assertNotIn(self.pid,f.read_text())
            with f.open(encoding="utf-8-sig") as stream:
                self.assertEqual(len(list(csv.DictReader(stream))),size)
        self.assertIn(self.pid,(folder/"PRIVATE_invitations.csv").read_text())

    def test_no_topic_bypass(self):
        root=Path(__file__).resolve().parents[1]
        for name in ("static/js/chat.js","static/js/forms.js","templates/chat.html","templates/consent.html","PROLIFIC_PHASE2.md"):
            with self.subTest(name=name):
                self.assertNotRegex((root/name).read_text(),r"(?i)decline-topic|topicNavigation|press esc|escape|move past a topic|skip (this |a )?topic|leave this topic")

    def test_guards(self):
        self.assertEqual(self.c.post("/screen",data=answers()).status_code,403)
        self.assertEqual(self.post("/screen",**answers()).status_code,403)
        self.assertIn("by invitation",self.c.get("/phase2").text)
        self.assertEqual(self.post("/consent/2",consent="yes").status_code,409)
        self.c.get("/phase1")
        self.post("/consent/1",consent="yes")
        self.assertEqual(self.post("/screen",**dict(answers(),does_5=5)).status_code,422)
        self.assertEqual(self.post("/screen",**dict(answers(),mental_health_screening="yes")).status_code,200)
        self.assertIn("by invitation",self.c.get("/phase2").text)
        self.c.get("/phase1")
        self.assertEqual(self.post("/screen",**answers()).status_code,409)

    def test_fixed_topic_retry_audio(self):
        r=self.begin()
        sid=value(r,"session_id")
        self.assertNotIn('id="endBtn"',r.text)
        self.assertIn('id="stop"',r.text)
        self.assertEqual(self.post("/end",session_id=sid,turn=1,reason="skipped").status_code,404)
        data=dict(session_id=sid,turn=1)
        result=self.c.post("/api/transcribe",data=dict(self.data,**data),
                           files={"audio":("clip.webm",b"synthetic","audio/webm")})
        self.assertEqual(result.status_code,200)
        with patch.object(providers,"generate",side_effect=TimeoutError()):
            self.assertEqual(self.post("/api/turn",message="not sent",**data).status_code,503)
        self.post("/api/turn",message="final edited text",voice="1",edited="1",**data)
        self.post("/api/event",kind="audio_stopped",ms=400,**data)
        self.assertEqual(self.post("/end",turn=2,session_id=sid,reason="early").status_code,404)
        self.assertEqual(self.post("/rate",session_id=sid,**dict.fromkeys(RATINGS,3)).status_code,409)
        self.assertEqual(self.post("/exit").status_code,409)
        self.assertEqual(self.post("/decline-topic",turn=2,session_id=sid).status_code,404)
        self.assertEqual(self.post("/exit",sharing="no").status_code,409)
        self.assertEqual(value(self.c.get("/phase2"),"session_id"),sid)
        p=store.get(self.pid)
        self.assertEqual(list(score.jobs(p)),[])
        self.assertEqual(len(p["sessions"]),1)
        self.assertEqual(p["sessions"][0]["status"],"active")
        first=p["sessions"][0]
        self.assertEqual([a["status"] for a in first["attempts"]],["ok","failed","ok"])
        self.assertEqual(first["events"][0]["ms"],400)
        self.assertEqual(first["turns"][0]["user"],"final edited text")
        self.assertTrue(first["turns"][0]["transcript_edited"])
        self.assertFalse(first["turns"][0]["audio_saved"])
        self.assertNotIn("ratings",first)

    def test_scoring(self):
        results=study.screen(answers())
        self.assertEqual(results["does"]["means"],dict(D=1,O=2,E=3,S=4))
        self.assertEqual(results["does"]["total"],50)
        self.assertEqual(results["exclusions"],[])
        self.assertFalse(results["checks"]["selected4"])
        self.assertEqual(set(results["bfi"].values()),{3})
        for num,total in [(1,20),(4,80)]:
            self.assertEqual(study.score_does({str(k):num for k in range(1,21)})["total"],total)
        for raw in ('{"D":5,"O":4,"E":3,"S":2}', '{"S":2}', '{"D":true,"O":4,"E":3,"S":2}'):
            self.assertRaises(ValueError,score.parse,raw)
        with patch.object(cfg,"WAIT_HOURS",72):
            self.assertFalse(study.ready(dict(results,invited=True)))
            self.assertTrue(study.ready(dict(results,invited=True,screen_time=store.now()-73*3600)))

    def test_voice_measurements_and_audit(self):
        from app import audio_storage, audit, behavior
        with patch.object(cfg,"RETAIN_AUDIO",True), patch.object(cfg,"REQUIRE_VOICE",True):
            sid=value(self.begin(),"session_id")
            form=dict(session_id=sid,turn=1,message="what I said",csrf=self.token)
            self.assertEqual(self.c.post("/api/turn",data=form).status_code,422)
            form.update(voice="1",edited="1",capture_version=behavior.VERSION,
                first_action_at=1010,turn_shown_at=1000,previous_audio="first",
                first_record_click_at=1020,first_record_started_at=1040,record_started_at=5000,
                record_ended_at=6800,preview_shown_at=7100,client_submitted_at=9100,
                first_edit_at=7300,last_edit_at=8100,edit_count=4,edit_char_distance=3,
                transcript_chars=13,total_attempts=2,draft_char_count=5,draft_revision_count=1,
                draft_final_text="NEVER SAVE",untrusted="NEVER SAVE",recording_format="NEVER SAVE")
            with patch.object(audio_storage,"upload",side_effect=ValueError):
                res=self.c.post("/api/turn",data=form,files={"audio":("a","test","audio/webm")})
                self.assertEqual(res.status_code,503)
                self.assertFalse(store.get(self.pid)["sessions"][0]["turns"])
            with patch.object(audio_storage,"upload") as upload:
                res=self.c.post("/api/turn",data=form,files={"audio":("a","test","audio/webm")})
                self.assertEqual(res.status_code,200)
                upload.assert_called_once()
            p=store.get(self.pid)
            mt=p["sessions"][0]["turns"][0]["timing"]
            self.assertNotIn("NEVER SAVE",json.dumps(p))
            self.assertEqual([mt[k] for k in ("rerecord_count","record_ms","stt_wait_ms","first_edit_ms",
                "edit_ms","edit_span_ms","edit_char_distance","hesitation_ms")],[1,1800,300,200,2000,800,3,None])
            with patch.object(audio_storage,"download",return_value=b"test"):
                self.assertEqual(audit.audit([p],True)["issues"],{})
            with patch.object(audio_storage,"download",return_value=b"oops"):
                self.assertEqual(audit.audit([p],True)["issues"],{"file_mismatch":2})
            out=Path(tmp.name)/"voice-proof"
            manage.export([p],out)
            with (out/"turns.csv").open(encoding="utf-8-sig") as f:
                row=next(csv.DictReader(f))
                self.assertEqual(row["rerecord_count"],"1")
                self.assertNotIn("draft_final_text",row)

    def test_notes_separate_opt_in(self):
        self.post("/consent/1",consent="yes")
        self.post("/screen",**answers())
        with patch.object(cfg,"ALLOW_NOTE_TEXT",True):
            self.c.get("/phase2")
            self.post("/consent/2",consent="yes",notes="yes")
            sid=value(self.post("/start"),"session_id")
            self.warmup(sid)
            with patch.object(providers,"generate",wraps=providers.generate) as spy:
                self.post("/api/turn",session_id=sid,turn=1,message="sent",draft_final_text="private note")
                self.assertNotIn("private note",str(spy.call_args))
            p=store.get(self.pid)
            self.assertEqual(p["sessions"][0]["turns"][0]["timing"]["draft_final_text"],"private note")
            self.assertNotIn("private note",str(study.history(p["sessions"][0])))

    def test_public_audio_separate_and_optional(self):
        with patch.object(cfg,"RETAIN_AUDIO",True):
            page=self.begin()
            for i in range(4):
                sid=value(page,"session_id")
                for turn in range(1,6):
                    self.assertEqual(self.post("/api/turn",session_id=sid,turn=turn,message="fictional answer").status_code,200)
                page=self.post("/rate",session_id=sid,**dict.fromkeys(RATINGS,3))
            self.assertIn('name="audio_publication"',page.text)
            self.assertEqual(self.post("/exit",sharing="no",audio_publication="maybe").status_code,422)
            self.assertIn("DEMO-2",self.post("/exit",sharing="no",audio_publication="yes").text)
            p=store.get(self.pid)
            self.assertEqual((p["sharing"],p["audio_publication"],p["audio_answered"]),("no","yes",True))
            out=Path(tmp.name)/"audio-opt-in"
            manage.export([p],out)
            with (out/"screening.csv").open(encoding="utf-8-sig") as f:
                row=next(csv.DictReader(f))
                self.assertEqual((row["sharing"],row["audio_publication"]),("no","yes"))

    def test_timing_exposures(self):
        from app import behavior
        data=dict(capture_version=behavior.VERSION,ai_audio_ended_at=200,ai_audio_stopped_at=300,
                  first_record_click_at=500,first_record_started_at=550,record_started_at=750,
                  record_ended_at=600,total_attempts=-8,previous_audio="ended")
        m=behavior.capture(data,True)
        self.assertEqual((m["hesitation_ms"],m["after_audio_click_ms"],m["record_ms"],m["rerecord_count"]),
                         (350,300,None,None))
        data.update(previous_audio="stopped")
        m=behavior.capture(data,True)
        self.assertEqual((m["hesitation_ms"],m["after_audio_click_ms"]),(None,200))

    def test_balance(self):
        cohort=[dict(sid=str(i),screen_time=42,does={"total":20+i%61},exclusions=[]) for i in range(550)]
        summary=study.freeze(cohort,7)
        self.assertEqual([summary[k]["selected"] for k in ("low","middle","high")],[52,56,52])
        chosen=[p for p in cohort if p["invited"]]
        cells=Counter((p["assignment"]["model"],p["assignment"]["order"]) for p in chosen)
        self.assertEqual(len(cells),16)
        self.assertEqual(set(cells.values()),{10})
        for m in cfg.MODELS:
            self.assertEqual(sum(p["assignment"]["model"]==m for p in chosen),40)
            self.assertEqual(Counter(p["tier"] for p in chosen if p["assignment"]["model"]==m),
                             {"low":13,"middle":14,"high":13})
        self.assertRaises(HTTPException,study.freeze,cohort,9)
        old,new=manage.replace(cohort,chosen[0]["sid"])
        self.assertEqual(new["tier"],old["tier"])
        self.assertEqual(new["assignment"]["topics"],old["assignment"]["topics"])
        self.assertFalse(old["invited"])
        self.assertTrue(new["invited"])
        transitions=Counter((a,b) for order in cfg.ORDERS for a,b in zip(order,order[1:]))
        self.assertEqual(transitions,Counter(itertools.permutations(cfg.CARDS,2)))
        for col in zip(*cfg.ORDERS):
            self.assertEqual(set(col),set(cfg.CARDS))


    def test_reviewed_roster(self):
        from app.roster import prepare
        pool=[]
        rows=[]
        verified={}
        for tier,size in zip(("low","middle","high"),study.TARGETS):
            for i in range(size):
                sid=str(len(pool))
                check=i<2
                source="followup" if check else "survey"
                verified[sid]=source
                pool.append(dict(sid=sid,screen_time=1,exclusions=["language"] if check else [],
                    does={"total":40},background=dict(age=25,mental_health_screening="no")))
                rows.append(dict(sid=sid,tier=tier,source=source,status="initial",score="40",rank=str(i+1),
                    model=list(cfg.MODELS)[int(sid)%4],order=str(1+int(sid)//4%4)))
        self.assertRaises(HTTPException,prepare,pool,rows,{})
        self.assertRaises(HTTPException,prepare,pool,rows+rows[:1],verified)
        pool[0]["exclusions"].append("safety")
        self.assertRaises(HTTPException,prepare,pool,rows,verified)
        pool[0]["exclusions"].pop()
        self.assertEqual(prepare(pool,rows,verified)["selected_reviewed"],6)
        self.assertEqual(pool[0]["exclusions"],["language"])
        self.assertEqual(pool[0]["assignment"]["order"],0)
        self.assertTrue(study.ready(pool[0]))
        self.assertRaises(HTTPException,prepare,pool,rows,verified)

    def test_invitation_export(self):
        base=study.screen(answers())
        pool=[dict(base,**dict(sid=f"s{i:04}",pid=f"p{i}",consent1={"version":"demo"})) for i in range(550)]
        study.freeze(pool,42)
        out=Path(tmp.name)/"all"
        manage.export(pool,out)
        first=list(csv.DictReader((out/"PRIVATE_first16.csv").read_text(encoding="utf-8-sig").splitlines()))
        mapping={p["pid"]:p["assignment"] for p in pool if p["invited"]}
        self.assertEqual(len(first),16)
        self.assertEqual(len({(mapping[x["prolific_id"]]["model"],mapping[x["prolific_id"]]["order"]) for x in first}),16)
        self.assertNotIn("p0001",(out/"overview.html").read_text())
        self.assertTrue((out/"screening.csv").exists())

    def test_provider_adapters(self):
        self.assertEqual(cfg.MODELS, {
            "GPT":"gpt-6-luna","Claude":"claude-haiku-5-5",
            "Gemini":"gemini-3.5-flash-lite","DeepSeek":"deepseek-flash",
        })
        class Reply:
            def raise_for_status(self):
                return self
            def json(self):
                return {"content":[{"type":"text","text":"ok"}],"model":"mock",
                        "stop_reason":"end_turn", "usage":{"prompt_tokens":45,"completion_tokens":9},
                        "choices":[{"message":{"content":"ok"},"finish_reason":"stop"}]}
        msgs=[{"role":"user","content":"invented"}]
        with patch.object(cfg,"PREVIEW",False),patch.object(providers,"key",return_value="fictional"), \
             patch.object(providers.httpx,"post",return_value=Reply()) as request:
            for provider,model in cfg.MODELS.items():
                for topic in cfg.CARDS:
                    for n in range(1,6):
                        prompt=cfg.system_prompt(topic,n)
                        reply,returned,meta=providers.generate(provider,model,msgs,prompt)
                        self.assertEqual((reply,returned,meta["requested_model"]),("ok","mock",model))
                        self.assertEqual((meta["input_tokens"],meta["output_tokens"]),(45,9))
                        self.assertIsNone(meta["temperature"])
                        outbound=request.call_args.kwargs["json"]
                        self.assertEqual(outbound["model"],model)
                        self.assertFalse({"temperature","top_p","top_k"} & outbound.keys())
                        if provider=="GPT":
                            self.assertNotIn("max_tokens",outbound)
                            self.assertEqual(outbound["max_completion_tokens"],1200)
                            self.assertEqual(outbound["reasoning_effort"],"none")
                            self.assertIs(outbound["store"],False)
                        else:
                            self.assertEqual(outbound["max_tokens"],1200)
                        if provider in ("Claude","DeepSeek"):
                            self.assertEqual(outbound["thinking"],{"type":"disabled"})
                        else:
                            self.assertNotIn("thinking",outbound)
                        if provider=="Claude":
                            self.assertEqual(outbound["system"],prompt)
                            self.assertEqual(outbound["messages"],msgs)
                        else:
                            self.assertEqual(outbound["messages"],[{"role":"system","content":prompt}]+msgs)
            self.assertEqual(request.call_count,80)

    def test_reject_truncated_replies_and_stale_assignments(self):
        with patch.object(cfg,"PREVIEW",False),patch.object(providers,"key",return_value="fictional"), \
             patch.object(providers.httpx,"post") as post:
            post.return_value.raise_for_status.return_value.json.return_value={
                "content":[{"type":"text","text":"partial"}],"stop_reason":"max_tokens",
                "choices":[{"message":{"content":"partial"},"finish_reason":"length"}]}
            for provider,model in cfg.MODELS.items():
                with self.assertRaises(ValueError):
                    providers.generate(provider,"old-id",[],"test")
                with self.assertRaises(ValueError):
                    providers.generate(provider,model,[],"test")
            self.assertEqual(post.call_count,4)

    def test_provider_metadata_saved_without_message_leak(self):
        sid=value(self.begin(),"session_id")
        data={"model":"test-version","choices":[{"message":{"content":"Fiction."},"finish_reason":"stop"}],
              "stop_reason":"end_turn","content":[{"type":"text","text":"Fiction."}],
              "usage":{"input_tokens":42,"output_tokens":12},"private":"not-for-storage"}
        with patch.object(providers,"key",return_value="mock"),patch.object(providers.httpx,"post") as post:
            post.return_value.raise_for_status.return_value.json.return_value=data
            p=store.get(self.pid)
            with patch.object(cfg,"PREVIEW",False):
                reply,model,meta=providers.generate(p["assignment"]["model"],p["assignment"]["model_id"],
                                                   [{"role":"user","content":"example"}],"test")
        with patch.object(providers,"generate",return_value=(reply,model,meta)):
            self.assertEqual(self.post("/api/turn",session_id=sid,turn=1,message="example").status_code,200)
        t=store.get(self.pid)["sessions"][0]["turns"][0]
        self.assertEqual(t["model"],"test-version")
        self.assertEqual(t["requested_model"],p["assignment"]["model_id"])
        self.assertEqual((t["input_tokens"],t["output_tokens"]),(42,12))
        self.assertNotIn("not-for-storage",json.dumps(t))

    def test_preflight_uses_configured_models_with_fictional_data(self):
        def fake(provider, model, history, system, *, scoring=False):
            self.assertEqual(model,cfg.MODELS[provider])
            self.assertNotIn(self.pid,json.dumps(history))
            if scoring:
                self.assertEqual(len(json.loads(history[0]["content"])[0]),5)
                return '{"D":2,"O":2,"E":2,"S":2}',model,{"provider_ms":50}
            return "That sounds interesting.",model,{"provider_ms":50}
        with patch.object(providers,"generate",side_effect=fake) as request, \
             patch("builtins.print"),patch("sys.argv",["check_models.py"]):
            self.assertEqual(check_models.main(),0)
            request.assert_not_called()
            with patch.object(cfg,"PREVIEW",False),patch.object(providers,"key_configured",return_value=True), \
                 patch("sys.argv",["check_models.py","--run"]):
                self.assertEqual(check_models.main(),0)
            self.assertEqual(request.call_count,24)

    def test_screen_numbers_and_invitation(self):
        page = self.post("/consent/1", consent="yes").text
        section = page.split("Part 2 of 3", 1)[0]
        fields = re.findall(r'<legend>(\d+)\. [^<]+</legend>.*?name="([^"]+)"', section, re.S)
        ids = [f"does_{i}" for i in range(1,21)]
        ids.insert(9,"check4")
        ids.extend(["check_reverse_1","check_reverse_13"])
        self.assertEqual(fields, [(str(i),key) for i,key in enumerate(ids,1)])
        self.assertIn('name="ai_usage" value="prefer_not_to_say"',page)
        self.assertNotIn('e.g., venting',page)
        for usage in ("never","rarely","sometimes","often","very_often","prefer_not_to_say"):
            response = study.screen(dict(answers(),ai_usage=usage))
            self.assertEqual(response["background"]["ai_usage"],usage)
            self.assertEqual(response["exclusions"],[])
            self.assertEqual(response["does"]["means"],dict(D=1,O=2,E=3,S=4))
            self.assertEqual(response["does"]["total"],50)
        done = self.post("/screen",**dict(answers(),ai_usage="prefer_not_to_say"))
        self.assertIn("Thank you for completing the questionnaire",done.text)
        self.assertIn("We may invite some participants",done.text)
        self.assertIn("check your email",done.text)
        self.assertIn("Studies</strong> page on Prolific",done.text)
        self.assertIn("optional",done.text)
        self.assertIn("DEMO-1",done.text)
        self.assertTrue(study.ready(store.get(self.pid)))

    def test_invitation_message_only_for_potential_followup(self):
        self.post("/consent/1",consent="yes")
        done = self.post("/screen",**dict(answers(),native_english="no"))
        self.assertEqual(done.status_code,200)
        self.assertIn("DEMO-1",done.text)
        self.assertNotIn("check your email",done.text)
        self.assertNotIn("We may invite",done.text)
        self.assertFalse(study.ready(store.get(self.pid)))
