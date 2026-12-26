"""Both Prolific entries share a study ID. Never send Phase 1 data to chat."""
import re
import secrets
import uuid
from functools import lru_cache
import httpx
from app import audio_storage, behavior
from contextlib import asynccontextmanager
from urllib.parse import urlparse

from fastapi import FastAPI, Request, HTTPException, Depends
from fastapi.responses import RedirectResponse, Response, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from starlette.concurrency import run_in_threadpool

from app import config as cfg, store, providers, study
from app.study import require
from app.instruments import BFI_ITEMS, DOES

@asynccontextmanager
async def lifespan(application):
    store.init()
    yield

app=FastAPI(title="Conversation study",docs_url=None,redoc_url=None,openapi_url=None,lifespan=lifespan)
app.add_middleware(SessionMiddleware,secret_key=cfg.SECRET,https_only=not cfg.PREVIEW,
                   session_cookie="study_"+cfg.MODE,same_site="lax",max_age=7*86400)
app.mount("/static",StaticFiles(directory=cfg.ROOT/"static"),name="static")
templates=Jinja2Templates(directory=cfg.ROOT/"templates")

@app.middleware("http")
async def private(request, call_next):
    response=await call_next(request)
    response.headers.update({"Cache-Control":"private, no-store","Referrer-Policy":"same-origin",
        "X-Content-Type-Options":"nosniff","X-Frame-Options":"DENY",
        "Permissions-Policy":"microphone=(self), camera=()"})
    return response

def view(request,template,**kwargs):
    return templates.TemplateResponse(request,template+".html",dict(
       preview=cfg.PREVIEW,technical=bool(request.session.get("test_until")),sage=kwargs.get("phase")==2,csrf=request.session.setdefault("csrf",secrets.token_urlsafe(28)),
       support=cfg.SUPPORT,**kwargs))

@app.exception_handler(HTTPException)
async def errors(request,exc):
    if request.url.path.startswith("/api/"):
        return JSONResponse({"detail":exc.detail},status_code=exc.status_code)
    response=view(request,"notice",message=exc.detail,phase=request.session.get("phase",1))
    response.status_code=exc.status_code
    return response

def redirect(phase):
    return RedirectResponse("/phase"+str(phase),status_code=303)

def identify(request,phase):
    pid=request.query_params.get("PROLIFIC_PID") or request.query_params.get("prolific_id")
    if not pid and cfg.PREVIEW and phase==1 and (request.query_params.get("new") or not request.session.get("pid")):
        pid="demo-"+secrets.token_hex(5)
    if pid:
        require(re.fullmatch(r"[a-zA-Z0-9_-]{3,80}",pid) and
                (cfg.PREVIEW or re.fullmatch(r"[a-fA-F0-9]{24}",pid)),
                "Please use your own study link from Prolific.",400)
        if pid!=request.session.get("pid"):
            request.session.clear()
            request.session.update(pid=pid,owner=secrets.token_urlsafe(28))
        request.session[f"submission{phase}"]=request.query_params.get("SESSION_ID","")[:80]
    else:
        require(request.session.get("pid"),"Open the link in your Prolific study.",403)
    request.session["phase"]=phase
    return request.session["pid"]

def owner(request,p,phase):
    require(p and p.get(f"owner{phase}")==request.session.get("owner"),
            "This session has already started. Return to the original browser or contact the study team.",403)

async def checked(request:Request):
    require(request.session.get("pid") and request.session.get("csrf"),"Reopen your study link.",403)
    origin=request.headers.get("origin")
    require(not origin or urlparse(origin).netloc==request.headers.get("host"),"Open this form directly in your study tab.",403)
    if request.headers.get("content-type","").startswith("application/json"):
        data=await request.json()
    else:
        data=await request.form(max_files=1,max_fields=120,max_part_size=14*1024*1024)
    try:
        require(isinstance(data,dict) or hasattr(data,"multi_items"),"Invalid submission.",422)
        token=request.headers.get("X-CSRF-Token") or data.get("csrf")
        require(token==request.session["csrf"],"This page has expired. Reload before continuing.",403)
        yield data
    finally:
        # Release temporary uploads even if an API call fails or validation rejects a turn.
        await request.close()

def person(request,phase):
    require(request.session.get("phase")==phase,"Reopen the current study.",403)
    if phase==2 and "test_until" in request.session:
        require(request.session["test_until"]>store.now(),"This technical test has expired.",403)
    return request.session["pid"]

@app.get("/health")
def health():
    return {"status":"ok","mode":cfg.MODE,"capture":behavior.VERSION,"protocol":cfg.STUDY["version"]}

@app.get("/")
def home(request:Request):
    if not cfg.PREVIEW:
        return RedirectResponse("/phase1"+("?" + request.url.query if request.url.query else ""),303)
    return view(request,"home")

@app.get("/phase{phase}")
def entry(phase:int,request:Request):
    require(phase in (1,2),"Invalid phase.",404)
    pid=identify(request,phase)
    if request.url.query:
        return redirect(phase)
    p=store.get(pid)
    if phase==2 and p and p.get("technical_test"):
        require(p.get("test_until",0)>store.now(),"This technical test has expired.",403)
        request.session["test_until"]=p["test_until"]
    if phase==2 and not study.ready(p):
        return view(request,"notice",phase=2,message="This follow-up is available by invitation after the screening interval. Please check your study link and start time.")
    if not (p and p.get(f"consent{phase}")):
        if phase==2 and not cfg.PREVIEW:
            missing=[k for k in ("GPT",p["assignment"]["model"]) if not providers.key_configured(k)]
            require(not missing,"The study is temporarily unavailable. Please contact the research team.",503)
        return view(request,"consent",phase=phase,notice=cfg.TERMS[phase],retain=cfg.RETAIN_AUDIO,
                    voice_required=cfg.REQUIRE_VOICE,allow_notes=cfg.ALLOW_NOTE_TEXT)
    owner(request,p,phase)
    if phase==1 and not p.get("screen_time"):
        return view(request,"screen",phase=1,items=DOES,bfi=BFI_ITEMS)
    if phase==1 or p["stage"]=="done":
        return view(request,"done",phase=phase,code="TECHNICAL-TEST" if p.get("technical_test") else cfg.CODES[phase],
                    reasons=p["exclusions"] if phase==1 else [],
                    report=p["does"]["means"] if phase==2 else {},bfi=p["bfi"] if phase==2 else {})
    if p["stage"]=="intro":
        return view(request,"intro",phase=2,intro=cfg.UI["introduction_once"],
                    ordered_topics=[cfg.CARDS[k].split("\n\n",1) for k in p["assignment"]["topics"]])
    if p["stage"]=="exit":
        return view(request,"exit",phase=phase,retain=p["consent2"]["audio"])
    s=p["sessions"][-1]
    common=dict(phase=phase,s=s,topic_index=s["position"],num_topics=len(cfg.CARDS))
    if p["stage"]=="rate":
        return view(request,"rate",ai_name=s.get("name","the AI"),**common)
    title,body=cfg.CARDS[s["topic"]].split("\n\n",1)
    return view(request,"chat",ui=cfg.UI,topic_name=title,topic_prompt=body,ai_name=s.get("name","Sage"),
                warmup=needs_warmup(s),per_topic_turns=cfg.MAX_TURNS,
                limit=cfg.MAX_TURNS,retain=cfg.RETAIN_AUDIO,voice_required=cfg.REQUIRE_VOICE,
                save_notes=cfg.ALLOW_NOTE_TEXT and p["consent2"].get("notes",False),**common)

@app.post("/consent/{phase}")
def consent(phase:int,request:Request,data=Depends(checked)):
    require(phase in (1,2) and data.get("consent")=="yes","Please review the consent information.",422)
    pid=person(request,phase)
    with store.edit(pid,create=phase==1) as (p,db):
        require(p is not None and not p.get(f"consent{phase}"))
        if phase==2:
            require(not p.get("technical_test") or p.get("test_until",0)>store.now(),"Test expired.",403)
            require(study.ready(p),"You do not have an active invitation.",403)
            a=p["assignment"]
            require(a["version"]==cfg.STUDY["version"] and cfg.MODELS.get(a["model"])==a["model_id"],
                    "This invitation needs to be updated. Please contact the researcher.",409)
            require(cfg.PREVIEW or all(providers.key_configured(k) for k in ("GPT",p["assignment"]["model"])),"The study is temporarily unavailable.",503)
            p.update(sessions=[],stage="intro")
        p[f"owner{phase}"]=request.session["owner"]
        p[f"consent{phase}"]=dict(at=store.now(),version=cfg.CONSENT_VERSION,notice=cfg.TERMS[phase],
              submission=request.session.get(f"submission{phase}",""),audio=phase==2 and cfg.RETAIN_AUDIO)
        if phase==2:
            p["consent2"].update(information_version="sage-consent-v2",protocol=cfg.STUDY["version"],capture=behavior.VERSION,
                voice_required=cfg.REQUIRE_VOICE,notes_offered=cfg.ALLOW_NOTE_TEXT,
                notes=cfg.ALLOW_NOTE_TEXT and data.get("notes")=="yes")
    return redirect(phase)

@app.post("/screen")
def screen(request:Request,data=Depends(checked)):
    pid=person(request,1)
    with store.edit(pid) as (p,db):
        owner(request,p,1)
        require(not p.get("screen_time"))
        p.update(study.screen(data))
        if cfg.PREVIEW and not p["exclusions"]:
            model=secrets.choice(list(cfg.MODELS))
            p.update(invited=True,assignment=study.assignment(model,secrets.randbelow(4)))
    return redirect(1)

@app.post("/start")
def start(request:Request,data=Depends(checked)):
    with store.edit(person(request,2)) as (p,db):
        owner(request,p,2)
        require(p.get("stage")=="intro")
        p["voice"]=providers.TTS_VOICE
        study.make_topic(p, data.get("card_location"))
    return redirect(2)

def needs_warmup(s):
    return s["position"]==1 and not s.get("warmup") and not s["turns"] and bool(s.get("greeting"))

def turn_index(data):
    return 0 if str(data.get("turn"))=="0" else study.number(data,"turn",cfg.MAX_TURNS)

def existing_turn(p,data):
    s=study.current(p,data)
    n=turn_index(data)
    require(n==(0 if needs_warmup(s) else len(s["turns"])+1))
    require(not s.get("pending") or store.now()-s["pending"]["at"]>100,
            "A reply is still in progress. Please wait and reload.")
    return s,n

async def read_audio(file):
    require(hasattr(file,"read"),"Record a message first.",422)
    mime=file.content_type.split(";")[0]
    audio=await file.read(12*1024*1024+1)
    require(0<len(audio)<=12*1024*1024 and mime in ("audio/webm","audio/mp4","audio/ogg","audio/wav"),
            "Try again with a shorter recording in a supported browser.",422)
    return audio,mime

@app.post("/api/transcribe")
async def transcribe(request:Request,data=Depends(checked)):
    pid=person(request,2)
    p=await run_in_threadpool(store.get,pid)
    owner(request,p,2)
    existing_turn(p,data)
    audio,mime=await read_audio(data.get("audio"))
    try:
        text=await run_in_threadpool(providers.transcribe,audio,mime)
        require(text.strip(),"Please try recording again.",422)
        return {"text":text}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503,"Transcription failed. Please try again.")

def send(request,data,audio,mime):
    pid=person(request,2)
    text=data.get("message","")
    require(isinstance(text,str) and text.strip() and len(text)<=12000,"Check your message.",422)
    text=text.strip()
    with store.edit(pid) as (p,db):
        owner(request,p,2)
        s,n=existing_turn(p,data)
        require(not audio or p["consent2"].get("audio"),"Audio storage was not enabled at consent.",403)
        voice=data.get("voice")=="1"
        require(not cfg.REQUIRE_VOICE or (voice and audio and p["consent2"].get("audio")),
                "Please record a voice message and review the transcript before sending.",422)
        metrics=behavior.capture(data,voice)
        note=data.get("draft_final_text")
        if cfg.ALLOW_NOTE_TEXT and p["consent2"].get("notes") and isinstance(note,str):
            metrics["draft_final_text"]=note[:4000]
        assignment=p["assignment"]
        # An already-started internal rehearsal may finish across the wording-only update.
        rehearsal=bool(p.get("technical_test") and p["consent2"].get("protocol")==assignment["version"]
                       and assignment["version"]=="HSP-live-en-v1.5-nova-20261226")
        require((assignment["version"]==cfg.STUDY["version"] or rehearsal) and
                assignment["model_id"]==cfg.MODELS.get(assignment["model"]),
                "Please contact the researcher.",409)
        if s.get("pending"):
            s["attempts"][-1]["status"]="expired"
        attempt=dict(id=uuid.uuid4().hex,at=store.now(),turn=n,status="sending")
        audio_path = audio_storage.object_path(p["sid"], s["id"], n, mime, audio) if audio else None
        if audio_path:
            attempt["audio_path"] = audio_path
        s["pending"]=attempt
        s["attempts"].append(attempt)
        system=cfg.system_prompt(s["topic"],n) if n else None
        messages=study.history(s)+[dict(role="user",content=text)]
    # Do not hold a database lock during the provider request.
    try:
        if n:
            response,actual_model,metadata=providers.generate(assignment["model"],assignment["model_id"],messages,system)
        else:
            response=study.topic_cue(s["topic"],s["position"],data.get("card_location"))
            actual_model,metadata="scripted",{}
        require(bool(response.strip()))
        if audio_path:
            audio_storage.upload(audio_path, mime, audio)
    except Exception as err:
        with store.edit(pid) as (p,db):
            s=study.current(p,data)
            if s.get("pending",{}).get("id")==attempt["id"]:
                s.pop("pending")
                s["attempts"][-1].update(status="failed",finished_at=store.now(),
                    error_type=type(err).__name__,http_status=err.response.status_code if isinstance(err,httpx.HTTPStatusError) else None)
        raise HTTPException(503,"No reply was saved. Your message is still here. Please try again.")
    with store.edit(pid) as (p,db):
        s=study.current(p,data)
        require(s.get("pending",{}).get("id")==attempt["id"])
        s.pop("pending")
        s["attempts"][-1].update(status="ok",finished_at=store.now())
        saved=dict(turn=n,user=text,assistant=response,model=actual_model,system=system,
             **metadata,mode=cfg.MODE,
             closing=n==cfg.MAX_TURNS,submitted_at=attempt["at"],received_at=store.now(),
             audio_saved=bool(audio_path),audio_path=audio_path,audio_mime=mime,audio_bytes=len(audio) if audio else 0,input_mode="voice" if data.get("voice")=="1" else "typed",
             transcript_edited=data.get("edited")=="1",
             timing=metrics, user_chars=len(text), user_words=len(text.split()),
             assistant_chars=len(response), assistant_words=len(response.split()),
             asr_model=("simulated" if cfg.PREVIEW else providers.STT_MODEL) if voice else None,
             tts_model="local" if cfg.PREVIEW else providers.TTS_MODEL,
             tts_voice_used=s.get("voice","nova"))
        if n:
            s["turns"].append(saved)
        else:
            s["warmup"]=saved
        if n==cfg.MAX_TURNS:
            study.finish(p,s)
    return {"reply":response,"turn":n,"last":n==cfg.MAX_TURNS}

@app.post("/api/turn")
async def turn(request:Request,data=Depends(checked)):
    audio,mime=None,None
    if cfg.RETAIN_AUDIO and data.get("voice")=="1":
        audio,mime=await read_audio(data.get("audio"))
    return await run_in_threadpool(send,request,data,audio,mime)

@lru_cache(maxsize=52)
def fixed_speech(voice,script):
    # Key by the exact displayed script. Topic order and card layout can both vary.
    return providers.speak(script,voice)

@app.post("/api/speech")
def speech(request:Request,data=Depends(checked)):
    p=store.get(person(request,2))
    owner(request,p,2)
    kind=data.get("kind","reply")
    require(kind in ("greeting","reply"),"Unknown audio request.",422)
    require(p["stage"] in ("chat","rate"))
    s=study.current(p,data,p["stage"])
    voice=providers.TTS_VOICE
    require(turn_index(data)==len(s["turns"]))
    if kind=="greeting":
        require(not s["turns"] and not s.get("warmup"))
        script=s["greeting"]
    elif not s["turns"]:
        require(s.get("warmup"))
        script=s["warmup"]["assistant"]
    else:
        script=None
    try:
        if cfg.PREVIEW:
            # Only pre-rendered, fixed study text. Never call paid services in a preview.
            key="reply-"+str(len(s["turns"]))
            if script:
                from hashlib import sha256
                key="0" if kind=="greeting" and s["position"]==1 else sha256(script.encode()).hexdigest()
            clip=(cfg.LOCAL/"voice-samples"/f"{voice}-{key}.mp3").read_bytes()
        else:
            clip=fixed_speech(voice,script) if script is not None else providers.speak(s["turns"][-1]["assistant"],voice)
        return Response(clip,media_type="audio/mpeg")
    except Exception:
        raise HTTPException(503,"Audio is unavailable. The text is still visible.")

@app.post("/api/event")
def event(request:Request,data=Depends(checked)):
    with store.edit(person(request,2)) as (p,db):
        owner(request,p,2)
        require(data.get("kind") in ("audio_stopped","audio_ended","audio_started","audio_failed","audio_cancelled","stt_failed","mic_failed","record_started","record_ended","transcript_shown","chat_opened"))
        s=next((s for s in p["sessions"] if s["id"]==data.get("session_id")),None)
        require(s and len(s["events"])<150)
        s["events"].append(dict(kind=data["kind"],turn=turn_index(data),
                                source=data.get("source") if data.get("source") in ("greeting","warmup","topic") else "topic",
                                at=store.now(),ms=behavior.number(data,"ms"),
                                client_at=behavior.number(data,"client_at",9999999999999),
                                take=behavior.number(data,"take",10000)))
    return {"ok":True}

@app.post("/decline-topic")
def decline_topic(request:Request,data=Depends(checked)):
    with store.edit(person(request,2)) as (p,db):
        owner(request,p,2)
        s,_=existing_turn(p,data)
        s.pop("pending",None)
        s.update(status="skipped",ended_at=store.now())
        study.make_topic(p, data.get("card_location"))
    return redirect(2)

@app.post("/rate")
def rate(request:Request,data=Depends(checked)):
    with store.edit(person(request,2)) as (p,db):
        owner(request,p,2)
        s=study.current(p,data,"rate")
        require(s["status"]=="complete" and len(s["turns"])==cfg.MAX_TURNS)
        s.update(ratings=study.ratings(data),rated_at=store.now(),rating_ms=behavior.number(data,"rating_ms"))
        study.make_topic(p, data.get("card_location"))
    return redirect(2)

@app.post("/exit")
def exit_survey(request:Request,data=Depends(checked)):
    with store.edit(person(request,2)) as (p,db):
        owner(request,p,2)
        require(p["stage"]=="exit" and data.get("sharing","no") in ("yes","no"))
        choice=data.get("audio_publication")
        require(choice in (None,"yes","no") and (p["consent2"]["audio"] or choice is None),
                "Please check your sharing choices.",422)
        p.update(audio_publication=choice or "no",audio_answered=choice is not None,
                 sharing_version="separate-public-audio-v1",sharing_at=store.now())
        p.update(sharing=data.get("sharing","no"),feedback=str(data.get("feedback",""))[:5000],
                 completed_at=store.now(),stage="done")
    return redirect(2)


if cfg.PREVIEW:
    @app.get("/preview")
    def preview_followup(request:Request):
        pid="demo-"+secrets.token_hex(6)
        request.session.clear()
        request.session.update(pid=pid,owner=secrets.token_urlsafe(28))
        data={f"does_{i}":4-(i-1)%4 for i in range(1,21)}
        data.update({f"bfi_{i}":3 for i in range(1,45)})
        data.update(age=30,gender="prefer_not_to_say",native_english="yes",
                    ai_usage="sometimes",country="Other",race="other",financial_worry="sometimes",
                    education="other",mental_health_screening="no",check4=4,
                    check_reverse_1=1,check_reverse_13=1)
        with store.edit(pid,create=True) as (p,db):
            p.update(study.screen(data),invited=True,assignment=study.assignment("GPT",0),
                     consent1={"version":"fictional"},owner1=request.session["owner"])
        return redirect(2)
