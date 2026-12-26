"""Aggregate dashboard generated privately from an export, no third-party scripts."""
from collections import Counter
from statistics import median
from app import config as cfg, study

def summary_page(pool):
    screens=[p for p in pool if p.get("screen_time")]
    eligible=[p for p in screens if study.eligible(p)]
    invites=[p for p in eligible if p.get("invited")]
    done=[p for p in invites if p.get("stage")=="done"]
    sessions=[s for p in invites for s in p.get("sessions",[])]
    def table(headers,rows):
        return ("<table><thead><tr>"+"".join(f"<th>{v}</th>" for v in headers)+"</tr></thead><tbody>"
                +"".join("<tr>"+"".join(f"<td>{v}</td>" for v in row)+"</tr>" for row in rows)
                +"</tbody></table>")
    def med(values):
        return round(median(values),1) if values else "—"
    counts=Counter((p["assignment"]["model"],p["assignment"]["order"]) for p in invites)
    mix=table(["对话模型","ABDC","BCAD","CDBA","DACB","合计"],
        [[m]+[counts[m,i] for i in range(4)]+[sum(counts[m,i] for i in range(4))] for m in cfg.MODELS])
    quality=[]
    for i in range(1,5):
        ss=[s for s in sessions if s["position"]==i]
        quality.append([i,len(ss),sum(s["status"]=="skipped" for s in ss),
            sum(s["status"]=="early" for s in ss),sum(bool(s.get("ratings")) for s in ss),
            med([len(s["turns"][0]["user"].split()) for s in ss if s["turns"]]),
            med([len(t["user"].split()) for s in ss for t in s["turns"] if t["closing"]]),
            med([s["ended_at"]-s["started_at"] for s in ss if s.get("ended_at")])])
    stats=table(["位置","进入","跳过","提前结束","已评价","首轮词数","第 5 轮词数","时长（秒）"],quality)
    distribution=table(["维度","最小值","中位数","最大值"],[
        [dim,min(values,default="—"),med(values),max(values,default="—")]
        for dim in "DOES" for values in [[p["does"]["means"][dim] for p in eligible]]])
    return f"""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>两轮数据概览</title><style>
    body{{background:#f5f6ef;color:#274633;max-width:920px;margin:5% auto;padding:20px;font:16px/1.7 system-ui}}
    table{{border-collapse:collapse;width:100%;background:white}}td,th{{padding:11px;border-bottom:1px solid #dce6da;text-align:center}}
    th{{color:#315839;background:#e4eddf}}h2{{font-size:18px;margin-top:26px}}small{{color:#4d6148}}
    </style><h1>两轮数据概览</h1><p>环境 {cfg.MODE}　筛选完成 {len(screens)}　合格 {len(eligible)}　获回邀资格 {len(invites)}　第二轮完成 {len(done)}</p>
    <h2>第一轮合格样本的四维均分</h2>{distribution}
    <h2>第二轮分配</h2>{mix}
    <small>A 繁忙环境　B 社交评价　C 事后回想　D 预期担心</small>
    <h2>按实际位置检查回答变化</h2>{stats}
    <small>词数与时长均为中位数。没有观测时显示横线。时长含页面等待。短答并不直接代表低质量。</small></html>"""

