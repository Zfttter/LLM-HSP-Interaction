import random
import uuid
import re
from fastapi import HTTPException
from app import config as cfg
from app.store import now
from app.instruments import DOES, BFI_ITEMS, RATINGS

def require(test, message="This page has changed. Please reload before continuing.", code=409):
    if not test:
        raise HTTPException(code, message)

def number(data,key,limit):
    val = str(data.get(key,""))
    require(val.isascii() and val.isdigit() and len(val)<=3 and 1<=int(val)<=limit,
            "Please complete each question using the options shown.",422)
    return int(val)

def score_does(values):
    raw = {str(i):number(values, str(i),4) for i in range(1,21)}
    means = {dim:sum(raw[str(i)] for i,(_,d) in enumerate(DOES,1) if d==dim)/5 for dim in "DOES"}
    return {"items":raw,"means":means,"total":sum(raw.values())}

def screen(form):
    bg = {k:str(form.get(k,"")).strip() for k in (
        "gender","native_english","ai_usage","country","race","financial_worry","education","mental_health_screening")}
    require(all(re.fullmatch(r"[a-zA-Z0-9 ._()'-]{1,80}",v) for v in bg.values()),"Check your background answers.",422)
    for k in ("native_english","mental_health_screening"):
        require(bg[k] in ("yes","no"),"Check your eligibility answers.",422)
    bg["age"]=number(form,"age",120)
    reasons = [label for label,trigger in [
        ("age",bg["age"]<18), ("language",bg["native_english"]!="yes"),
        ("safety",bg["mental_health_screening"]=="yes")] if trigger]
    values=score_does({str(i):form.get(f"does_{i}") for i in range(1,21)})
    raw={str(i):number(form,f"bfi_{i}",5) for i in range(1,45)}
    bfi={}
    for trait,label in zip("EACNO",("extraversion","agreeableness","conscientiousness","neuroticism","openness")):
        items=[raw[str(i)] if code[1]=="+" else 6-raw[str(i)]
               for i,(_,code) in enumerate(BFI_ITEMS,1) if code[0]==trait]
        bfi[label]=round(sum(items)/len(items),4)
    checks={k:number(form,k,4) for k in ("check4","check_reverse_1","check_reverse_13")}
    checks["selected4"]=checks["check4"]==4
    for i in ("1","13"):
        checks["difference_"+i]=abs(5-checks["check_reverse_"+i]-values["items"][i])
    return dict(background=bg,exclusions=reasons,does=values,bfi_items=raw,bfi=bfi,checks=checks,
                screen_time=now(),instrument="DOES-en-Study2+BFI44-v1")

def assignment(model, order):
    return dict(model=model, model_id=cfg.MODELS[model], order=order, topics=cfg.ORDERS[order],
                version=cfg.STUDY["version"], assigned_at=now())

def eligible(p):
    return not p["exclusions"] or (p["exclusions"]==["language"] and p.get("language_reviewed") is True)

def ready(p):
    return bool(p and p.get("screen_time") and eligible(p) and p.get("invited")
                and now()>=p["screen_time"]+cfg.WAIT_HOURS*3600)

def topic_cue(topic, position, location=None):
    # Only protocol text is interpolated. No message or arbitrary client string reaches TTS.
    return cfg.UI["warmup_reply" if position==1 else "next_greeting"].format(
        name=cfg.UI["names"][position-1],
        topic=cfg.CARDS[topic].split("\n",1)[0],
        location=cfg.UI["card_locations"].get(location,"") if isinstance(location,str) else "")

def make_topic(p,location=None):
    idx=len(p["sessions"])
    if idx == len(cfg.ORDERS):
        p["stage"]="exit"
        return
    p["stage"]="chat"
    name=cfg.UI["names"][idx]
    topic=p["assignment"]["topics"][idx]
    greeting=cfg.UI["first_greeting"].format(name=name) if idx==0 else topic_cue(topic,idx+1,location)
    p["sessions"].append(dict(id=uuid.uuid4().hex,position=idx+1,topic=topic,
                              name=name,greeting=greeting,voice=cfg.UI["voices"][0],
                              started_at=now(),turns=[],attempts=[],events=[],status="active"))

def current(p, data, stage="chat"):
    require(p and p.get("stage")==stage)
    session=p["sessions"][-1]
    require(session["id"]==data.get("session_id"))
    return session

def history(session):
    return [dict(role=role,content=t[role]) for t in session["turns"] for role in ("user","assistant")]

def finish(p,s):
    require(len(s["turns"])==cfg.MAX_TURNS)
    s.update(status="complete",ended_at=now())
    p["stage"]="rate"

def ratings(form):
    return {key:number(form,key,7) for key in RATINGS}

TARGETS=(52,56,52)

def freeze(pool,seed,targets=TARGETS):
    """Freeze a single screening cohort. Never reveal strata to dialogue models."""
    rng=random.Random(seed)
    require(not any(p.get("cohort") for p in pool),"The cohort is already frozen.")
    screened=[p for p in pool if p.get("screen_time") and not p["exclusions"] and not p.get("sessions")]
    rng.shuffle(screened)
    screened.sort(key=lambda p:p["does"]["total"])
    n=len(screened)
    count=(27*n+50)//100
    require(count>0 and n>2*count,"Not enough eligible people to create all three strata.")
    groups=[screened[:count],screened[count:n-count],screened[n-count:]]
    models=list(cfg.MODELS)
    rng.shuffle(models)
    patterns=[(models[i],(i+j)%4) for j in range(4) for i in range(4)]
    offset=0
    for tier,group,quota in zip(("low","middle","high"),groups,targets):
        rng.shuffle(group)
        for j,p in enumerate(group):
            p.update(tier=tier,rank=j+1,cohort=str(seed),invited=j<quota)
            if p["invited"]:
                p["assignment"]=assignment(*patterns[(offset+j)%16])
        offset+=min(len(group),quota)
    return {tier:dict(pool=len(group),selected=sum(p["invited"] for p in group),
                      span=[min(p["does"]["total"] for p in group),max(p["does"]["total"] for p in group)])
            for tier,group in zip(("low","middle","high"),groups)}

