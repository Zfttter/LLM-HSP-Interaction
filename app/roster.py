"""Check a pre-drawn research-ID roster without repeating the sample draw."""
from collections import Counter
from app import config as cfg, study
from app.study import require

def prepare(pool, rows, verified):
    # Only the database review, never the CSV alone, can clear a language error.
    index={p['sid']:p for p in pool}
    keys=[r['sid'] for r in rows]
    require(len(keys)==len(set(keys)) and set(keys)<=index.keys(), "Unknown or duplicate study ID.")
    require(not any(p.get('cohort') for p in pool), "A cohort already exists.")
    counts=Counter()
    cells=Counter()
    ranks=set()
    updates=[]
    quotas=dict(zip(('low','middle','high'),study.TARGETS))
    for row in rows:
        p=index[row['sid']]
        require(p.get('screen_time') and not p.get('invited') and not p.get('consent2') and not p.get('sessions')
                and not any(k in p for k in ('withdrawn_at','withdrawn','withdrawal','do_not_contact','opt_out','deleted_at')),
                "Review existing participation or contact restrictions.")
        source=verified.get(p['sid'])
        require(source in ('survey','followup') and source==row['source'], "Review source or eligibility changed.")
        cleared=source=='followup' and p['exclusions']==['language']
        require((not p['exclusions'] or cleared) and p['background']['age']>=18 and
                p['background']['mental_health_screening']=='no',"Unresolved exclusion.")
        tier=row['tier']
        require(tier in quotas and row['score']==str(p['does']['total']), "Stratum or score mismatch.")
        require(row['rank'].isdigit() and int(row['rank'])>0, "Invalid rank.")
        rank=int(row['rank'])
        require((tier,rank) not in ranks,"Duplicate reserve rank.")
        ranks.add((tier,rank))
        initial=rank<=quotas[tier]
        require(row['status']==('initial' if initial else 'reserve'), "Rank disagrees with invitation status.")
        fields=dict(cohort='reviewed-160',tier=tier,rank=rank,invited=initial,language_reviewed=cleared)
        if initial:
            model=row['model']
            require(model in cfg.MODELS and row['order'] in ('1','2','3','4'),"Invalid model or order.")
            order=int(row['order'])-1
            fields['assignment']=study.assignment(model,order)
            counts[tier,model]+=1
            cells[model,order]+=1
        updates.append((p,fields))
    require(all(counts[t,m]==q//4 for t,q in quotas.items() for m in cfg.MODELS)
            and all(cells[m,i]==10 for m in cfg.MODELS for i in range(4)), "Unbalanced model, tier or order counts.")
    for p,fields in updates:
        p.update(fields)
    return dict(selected=sum(counts.values()),reserves=len(rows)-sum(counts.values()),
                selected_reviewed=sum(f["invited"] and f["language_reviewed"] for _,f in updates),
                selected_with_flags=sum(bool(r.get("review_flags")) and r["status"]=="initial" for r in rows))
