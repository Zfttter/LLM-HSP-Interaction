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
os.environ["HSP_MODE"]="preview"
os.environ["HSP_PREVIEW_DIR"]=tmp.name
from app import config as cfg, study, store, providers
from app.instruments import RATINGS
from main import app
import manage
import score

def answers():
    return dict(**{f"does_{i}":4-(i-1)%4 for i in range(1,21)},
                **{f"bfi_{i}":3 for i in range(1,45)},check4=1,check_reverse_1=1,
                check_reverse_13=1,age=28,native_english="yes",country="Canada",
                gender="man",race="other",financial_worry="rarely",education="masters",
                ai_usage="often",mental_health_screening="no")

def value(r,name):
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
        self.assertIn("Conversations with AI",self.c.get("/phase2").text)
        self.assertIn("You'll speak first",self.post("/consent/2",consent="yes").text.replace("&#39;","'"))
        return self.post("/start")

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

    def test_skip_early_retry_audio(self):
        r=self.begin()
        sid=value(r,"session_id")
        data=dict(session_id=sid,turn=1)
        result=self.c.post("/api/transcribe",data=dict(self.data,**data),
                           files={"audio":("clip.webm",b"synthetic","audio/webm")})
        self.assertEqual(result.status_code,200)
        with patch.object(providers,"generate",side_effect=TimeoutError()):
            self.assertEqual(self.post("/api/turn",message="not sent",**data).status_code,503)
        self.post("/api/turn",message="final edited text",voice="1",edited="1",**data)
        self.post("/api/event",kind="audio_stopped",ms=400,**data)
        r=self.post("/end",turn=2,session_id=sid,reason="early")
        self.assertIn("How did that feel",r.text)
        r=self.post("/rate",session_id=sid,**dict.fromkeys(RATINGS,3))
        for _ in range(3):
            self.assertNotIn("final edited text",r.text)
            r=self.post("/end",session_id=value(r,"session_id"),turn=1,reason="skipped")
        self.assertIn("Final reflections",r.text)
        self.post("/exit",sharing="no")
        p=store.get(self.pid)
        first=p["sessions"][0]
        self.assertEqual([a["status"] for a in first["attempts"]],["failed","ok"])
        self.assertEqual(first["events"][0]["ms"],400)
        self.assertEqual(first["turns"][0]["user"],"final edited text")
        self.assertTrue(first["turns"][0]["transcript_edited"])
        self.assertFalse(first["turns"][0]["audio_saved"])
        self.assertTrue(all("ratings" not in s for s in p["sessions"][1:]))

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

    def test_balance(self):
        cohort=[dict(sid=str(i),screen_time=42,does={"total":20+i%61},exclusions=[]) for i in range(550)]
        summary=study.freeze(cohort,7)
        self.assertEqual([summary[k]["selected"] for k in ("low","middle","high")],[80,40,80])
        chosen=[p for p in cohort if p["invited"]]
        cells=Counter((p["assignment"]["model"],p["assignment"]["order"]) for p in chosen)
        self.assertEqual(len(cells),16)
        self.assertEqual(set(cells.values()),{12,13})
        for m in cfg.MODELS:
            self.assertEqual(sum(p["assignment"]["model"]==m for p in chosen),50)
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
        class Reply:
            def raise_for_status(self):
                return self
            def json(self):
                return {"content":[{"type":"text","text":"ok"}],"model":"mock",
                        "choices":[{"message":{"content":"ok"}}]}
        msgs=[{"role":"user","content":"invented"}]
        with patch.object(cfg,"PREVIEW",False),patch.object(providers,"key",return_value="fictional"), \
             patch.object(providers.httpx,"post",return_value=Reply()) as request:
            for provider,model in cfg.MODELS.items():
                for topic in cfg.CARDS:
                    for n in range(1,6):
                        prompt=cfg.system_prompt(topic,n)
                        providers.generate(provider,model,msgs,prompt)
                        outbound=request.call_args.kwargs["json"]
                        if provider=="Claude":
                            self.assertEqual(outbound["system"],prompt)
                            self.assertEqual(outbound["messages"],msgs)
                        else:
                            self.assertEqual(outbound["messages"],[{"role":"system","content":prompt}]+msgs)
            self.assertEqual(request.call_count,80)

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
