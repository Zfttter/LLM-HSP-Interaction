"""Private, local management. No web endpoint for research data or re-contact lists."""
import argparse
import csv
from collections import Counter
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time
from fastapi import HTTPException
from app import config as cfg, store, study
from app.overview import summary_page

def write_csv(path,rows):
    if not rows:
        return
    keys=list(dict.fromkeys(key for row in rows for key in row))
    def safe(value):
        if isinstance(value,(list,dict)):
            value=json.dumps(value,ensure_ascii=False)
        if isinstance(value,str) and value.lstrip().startswith(("=","+","-","@")):
            return "'"+value
        return value
    with path.open("x",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=keys)
        writer.writeheader()
        for row in rows:
            writer.writerow({k:safe(v) for k,v in row.items()})

def export(pool,path):
    screening,topics,turns,events,invites,warmups=[],[],[],[],[],[]
    # A first batch of one invitation per model/order pair, without using outcomes.
    first_batch={}
    for candidate in pool:
        if candidate.get('cohort') and candidate.get('invited'):
            a=candidate['assignment']
            cell=(a['model'],a['order'])
            if cell not in first_batch or candidate['sid']<first_batch[cell]:
                first_batch[cell]=candidate['sid']
    pilot=[]
    path.mkdir(mode=0o700,parents=True,exist_ok=False)
    # Never export browser owner nonces, or join a recruitment ID onto a transcript.
    for p in pool:
        if not p.get("screen_time") or p.get("technical_test"):
            continue
        a=p.get("assignment",{})
        base=dict(sid=p["sid"],environment=cfg.MODE,tier=p.get("tier"),model=a.get("model"),
                  model_id=a.get("model_id"),order=a.get("order"),version=a.get("version"))
        if p.get("invited"):
            ready_at=p["screen_time"]+cfg.WAIT_HOURS*3600
            invites.append(dict(prolific_id=p["pid"],eligible_after_utc=datetime.fromtimestamp(ready_at,timezone.utc).isoformat(),
                                interval_met=study.ready(p),started=bool(p.get("consent2"))))
            if p["sid"] in first_batch.values():
                pilot.append(invites[-1])
        screening.append(dict(base,completed=p.get("completed_at"),screen_time=p["screen_time"],
            consent1=p["consent1"]["version"],consent2=p.get("consent2",{}).get("version"),
            capture=p.get("consent2",{}).get("capture"),audio_consent=p.get("consent2",{}).get("audio"),
            notes_opt_in=p.get("consent2",{}).get("notes"),notes_offered=p.get("consent2",{}).get("notes_offered"),
            voice_required=p.get("consent2",{}).get("voice_required"),consent1_at=p["consent1"].get("at"),consent2_at=p.get("consent2",{}).get("at"),
            exclusions=p["exclusions"],language_reviewed=p.get("language_reviewed",False),rank=p.get("rank"),invited=p.get("invited",False),
            total=p["does"]["total"],cohort=p.get("cohort"),sharing=p.get("sharing"),feedback=p.get("feedback"),
            consent_text_version=p.get("consent2",{}).get("information_version"),voice=p.get("voice"),
            audio_publication=p.get("audio_publication"),audio_answered=p.get("audio_answered"),
            sharing_at=p.get("sharing_at"),sharing_version=p.get("sharing_version"),
            **p["does"]["means"],**p["bfi"],**p["checks"],**p["background"],
            **{"does_"+i:v for i,v in p["does"]["items"].items()},
            **{"bfi_"+i:v for i,v in p["bfi_items"].items()}))
        for s in p.get("sessions",[]):
            common=dict(base,session_id=s["id"],topic=s["topic"],position=s["position"])
            if s.get("warmup"):
                w=s["warmup"]
                warmups.append(dict(common,greeting=s.get("greeting"),**{k:v for k,v in w.items() if k not in ("model","timing")},**w["timing"]))
            topics.append(dict(common,greeting=s.get("greeting"),name=s.get("name"),voice=s.get("voice"),status=s["status"],started=s["started_at"],ended=s.get("ended_at"),
                              rated=s.get("rated_at"),rating_ms=s.get("rating_ms"),n_turns=len(s["turns"]),
                              n_ordinary=sum(not t["closing"] for t in s["turns"]),**s.get("ratings",{})))
            for t in s["turns"]:
                turns.append(dict(common,**{k:v for k,v in t.items() if k not in ("model","timing")},
                             returned_model=t["model"],**t["timing"]))
            for row in s["events"]+s["attempts"]:
                events.append(dict(common,**row))
    for name,rows in [("screening",screening),("topics",topics),("turns",turns),
                      ("events",events),("warmups",warmups),("PRIVATE_invitations",invites),("PRIVATE_first16",pilot)]:
        write_csv(path/(name+".csv"),rows)
    (path/"overview.html").write_text(summary_page(pool),encoding="utf-8")
    (path/"dialogue.json").write_text(json.dumps(cfg.STUDY,ensure_ascii=False,indent=2))

def replace(pool,sid):
    old=next((p for p in pool if p["sid"]==sid),None)
    study.require(old and old.get("invited") and old.get("cohort") and not old.get("consent2"),
                  "Only an unused invitation from a frozen cohort can be replaced.")
    reserve=sorted((p for p in pool if p.get("tier")==old["tier"] and not p.get("invited")
                    and not p.get("replaced_at") and not p.get("consent2")),key=lambda p:p["rank"])
    study.require(reserve,"No reserves left in this stratum.")
    new=reserve[0]
    new.update(invited=True,assignment=dict(old["assignment"],assigned_at=store.now()))
    old.update(invited=False,replaced_at=store.now(),replacement=new["sid"])
    return [old,new]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["status","freeze","replace","export","audit"])
    parser.add_argument("--seed",type=int)
    parser.add_argument("--roster",type=Path,help="Private research ID CSV, verified against the database review.")
    parser.add_argument("--sid")
    parser.add_argument("--commit",action="store_true")
    parser.add_argument("--verify-files",action="store_true",help="Download audio privately for byte and digest checks, consuming bandwidth.")
    args=parser.parse_args()
    if args.roster and (args.action!="freeze" or args.seed is not None or cfg.PREVIEW):
        parser.error("Use --roster only with live freeze, without --seed.")
    if args.verify_files and (args.action!="audit" or cfg.PREVIEW):
        parser.error("File checks require live audit.")
    if args.action=="audit":
        from app.audit import audit
        with store.connection() as db:
            pool=store.rows(db)
        report=audit(pool,args.verify_files)
        print(json.dumps(report,indent=2))
        if report["issues"]:
            raise SystemExit(1)
        return
    os.umask(0o077)
    if not args.roster:
        store.init()
    print("Mode",cfg.MODE)
    with store.connection(write=args.commit) as db:
        pool=store.rows(db,lock=args.commit)
        if args.action=="status":
            print("Screened",sum(bool(p.get("screen_time")) for p in pool))
            print("Eligible",sum(bool(p.get("screen_time") and study.eligible(p)) for p in pool))
            print("Assigned",Counter((p.get("tier"),p["assignment"]["model"],p["assignment"]["order"]+1)
                  for p in pool if p.get("invited")))
            print("Follow-up",Counter(p.get("stage","waiting") for p in pool if p.get("invited")))
        elif args.action=="export":
            folder=cfg.ROOT/"exports"/(cfg.MODE+"-"+str(time.time_ns()))
            export(pool,folder)
            print("Private export",folder)
        else:
            if args.roster:
                from app.roster import prepare
                with args.roster.open(encoding="utf-8-sig",newline="") as handle:
                    rows=list(csv.DictReader(handle))
                verified={r["sid"]:r["source"] for r in db.execute(
                    "SELECT sid,source FROM hsp_v2.language_411 WHERE phase2_preeligible AND NOT age_review")}
                print(prepare(pool,rows,verified))
            elif args.action=="freeze":
                if args.seed is None:
                    parser.error("Specify --seed before comparing or freezing.")
                summary=study.freeze(pool,args.seed)
                print(json.dumps(summary,indent=2))
                if args.commit and sum(row["selected"] for row in summary.values())!=sum(study.TARGETS):
                    parser.error("Cohort too small for the agreed quotas. No changes saved.")
            else:
                pool=replace(pool,args.sid)
                print("Replacement research ID",pool[-1]["sid"])
            if args.commit:
                for p in pool:
                    if p.get("cohort"):
                        store.save(db,p)
                print("Saved. No invitations sent.")
            else:
                print("Dry run only. Add --commit to save.")
if __name__=="__main__":
    try:
        main()
    except HTTPException as exc:
        raise SystemExit(exc.detail)

