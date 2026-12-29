"""Run the same queries through four gates without changing production defaults."""
import argparse
import csv
import json
from html import escape
from pathlib import Path

from run import ROOT, baseline
from bili_agent.models import EvidenceSegment
from bili_agent.retrieval import _tokens, search_evidence


def compare():
    with (ROOT / "cases.tsv").open(encoding="utf-8-sig") as stream:
        cases = list(csv.DictReader(stream, delimiter="\t"))
    if len({c["query"] for c in cases}) != len(cases):
        raise ValueError("Duplicate query in cases.tsv; paired comparison needs unique queries.")
    known = [c for c in cases if c["gold"] != "未知"]
    segments = [
        EvidenceSegment(page_index=0, page_title="合成样本", start=12*i,
                        end=12*i+7, modality=c["mode"], content=c["content"],
                        source_label=c["mode"])
        for i, c in enumerate(known)
    ]
    tokens = [_tokens(s.content) for s in segments]
    report = {}
    for rule, threshold in [("legacy", None), ("current", 0), ("min2", 2), ("min3", 3)]:
        hits = false_returns = 0
        errors = []
        for case in cases:
            query = case["query"]
            terms = _tokens(query)
            if threshold is None:
                results = baseline(segments, query, 3)
            else:
                eligible = [s for s, t in zip(segments, tokens)
                            if len(terms & t) >= threshold]
                results = search_evidence(eligible, query, 3)
            actual = results[0].text if results else None
            expected = None if case["gold"] == "未知" else case["content"]
            hits += expected is not None and actual == expected
            false_returns += expected is None and actual is not None
            if actual != expected:
                errors.append(dict(query=query, expected=expected, actual=actual))
        report[rule] = dict(top1=hits, answerable=len(known),
                            false_returns=false_returns, unknown=len(cases)-len(known),
                            errors=errors)
    return report


def case_changes(summary, gate):
    """Compare outcomes per question, on the same fixture, against current."""
    base = {e["query"]: e for e in summary["current"]["errors"]}
    trial = {e["query"]: e for e in summary[gate]["errors"]}
    changes = []
    for query in dict.fromkeys([*trial, *base]):
        err = trial.get(query) or base[query]
        expected = err["expected"]
        state = ("fixed" if query not in trial else
                 "new" if query not in base else "both")
        label = ("误召回" if expected is None else
                 "漏召回" if err["actual"] is None else "首位错误")
        changes.append(dict(query=query, state=state, label=label, expected=expected,
                            before=base[query]["actual"] if query in base else expected,
                            after=trial[query]["actual"] if query in trial else expected))
    return changes


def render_html(summary):
    """Static file, text escaped at generation time, no external assets."""
    body = []
    names = {"current": "当前默认", "legacy": "旧排序",
             "min2": "至少两个重合词项", "min3": "至少三个重合词项"}
    labels = {"new": "新增错误", "fixed": "已纠正", "both": "两组都错"}
    for name, row in summary.items():
        changes = case_changes(summary, name)
        cards = []
        for item in changes:
            state, label = item["state"], item["label"]
            status = "" if name == "current" else labels[state] + " · "
            answers = "".join(
                f'<p><span>{title}</span>{escape(item[key] or "不返回片段")}</p>'
                for key, title in [("expected", "预期"), ("before", "默认"), ("after", "所选")]
                if key != "before" or name != "current"
            )
            cards.append(
                f'<details data-state="{state}" data-kind="{label}">'
                f'<summary><b>{status}{label}</b>{escape(item["query"])}</summary>'
                f'{answers}</details>'
            )
        counts = {k: sum(c["state"] == k for c in changes) for k in labels}
        filters = ""
        if name != "current":
            states = {"errors": "所选错题", **labels}
            counts["errors"] = len(row["errors"])
            filters = '<div class="chips" role="group" aria-label="对照结果">' + "".join(
                f'<button data-view="{k}" aria-pressed="{str(k == "errors").lower()}">'
                f'{v}　{counts[k]}</button>' for k, v in states.items()
            ) + '</div>'
        body.append(
            f'<section><h2>{names[name]}　·　{len(row["errors"])} 道错题</h2>'
            f'<div class="metrics"><div>首位命中<strong>{row["top1"]} / {row["answerable"]}</strong></div>'
            f'<div>无答案仍返回<strong>{row["false_returns"]} / {row["unknown"]}</strong></div></div>'
            + filters + '<p class="count" role="status"></p>' + "".join(cards) + '</section>'
        )
    return """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BiliAgent · 证据检索对照</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#eef3f4;color:#102b38;font:16px/1.65 system-ui}
main{max-width:980px;margin:auto;padding:4%}header{padding:5%;background:#112b3b;color:white;border-radius:18px}
small{color:#8ff0ce;letter-spacing:2px}h1{text-wrap:balance;line-height:1.25;font-size:clamp(26px,4vw,42px)}
nav{display:flex;flex-wrap:wrap;gap:10px;margin:20px 0}
select,input{font:inherit;border-radius:9px;border:1px solid #9fb8be;padding:10px;max-width:100%}
input{flex:1;min-width:160px}section{background:white;padding:4%;border-radius:14px;margin-bottom:20px}
.metrics{display:grid;grid-template-columns:1fr 1fr;gap:8px}
.metrics div{background:#e8f6f0;padding:14px;border-radius:10px}
strong{display:block;font-size:clamp(22px,4vw,34px);color:#006d58}
h2{margin-top:0}details{border-bottom:1px solid #dce6ea;padding:14px 0;overflow-wrap:anywhere}
summary{cursor:pointer}b{color:#ae4225;margin-right:18px}p{margin:.6em 0}
button{font:inherit;padding:8px 12px;border-radius:9px;cursor:pointer;color:#19394c;background:#edf3f6;border:1px solid transparent}
button[aria-pressed=true]{color:white;background:#163f57}
.chips{display:flex;flex-wrap:wrap;gap:8px;margin-top:20px}
details[data-state=fixed] b{color:#00694b}span{display:inline-block;min-width:65px;color:#526c7a}
.count{color:#556c75;font-size:14px}summary{padding:4px}summary:hover{background:#f2f7f5}
@media(max-width:520px){h1{font-size:clamp(20px,6vw,25px)}.chips{display:grid;grid-template-columns:1fr 1fr}button{font-size:14px;padding:9px 4px}b{display:block}h2{font-size:19px}}
</style><main><header><small>BILIAGENT　/　RETRIEVAL LAB</small>
<h1>纠正了哪些题，又错了哪些？</h1>
<p>选择一种规则，与当前默认结果逐题对照。点击“已纠正”查看原先答错、现在答对的问题。</p></header>
<nav><select id="gate" aria-label="检索规则"><option>旧排序</option>
<option>当前默认</option><option selected>至少两个重合词项</option><option>至少三个重合词项</option></select>
<select id="kind" aria-label="错误类型"><option value="">全部错误</option><option>误召回</option>
<option>漏召回</option><option>首位错误</option></select>
<input id="query" type="search" placeholder="搜索问题或字幕" aria-label="搜索问题或字幕"></nav>

""" + "".join(body) + """
<footer>合成题集 · 按全部题目计算指标，筛选仅影响列表。已纠正项按默认组的错误类型分类。评测范围限于片段检索。</footer>
</main><script>
const el=id=>document.getElementById(id)
function draw(){
 document.querySelectorAll('section').forEach((s,i)=>{
  s.hidden=i!==el('gate').selectedIndex
  if(s.hidden)return
  let hits=0
  const view=s.querySelector('[aria-pressed=true]')?.dataset.view||'errors'
  const type=el('kind').value, q=el('query').value.trim().toLowerCase()
  for(const d of s.querySelectorAll('details')){
   const match=view==='errors'?d.dataset.state!=='fixed':d.dataset.state===view
   d.hidden=!match||(type!==''&&d.dataset.kind!==type)||!d.textContent.toLowerCase().includes(q)
   if(!d.hidden)hits++
  }
  s.querySelector('.count').textContent=hits?'匹配 '+hits+' 条 · 点击展开原句':'没有匹配的题目，请调整筛选。'
 })
}
for(const b of document.querySelectorAll('.chips button')){
 b.onclick=()=>{
  for(const x of b.parentElement.children)x.setAttribute('aria-pressed',String(x===b))
  draw()
 }
}
document.querySelector('nav').addEventListener('input',draw)
draw()
</script></html>"""


def passes(row, min_hits, max_false):
    return row["top1"] >= min_hits and row["false_returns"] <= max_false


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples from the repository root
  python tools/retrieval_eval/compare_gates.py --json gate-errors.json
  python tools/retrieval_eval/compare_gates.py --min-hits 21 --max-false 5

Open tools/retrieval_eval/review.html locally and drop the JSON to compare cases.
Use a new filename each time. Exit 0 passes, 1 fails a threshold, 2 is a usage error.""",
    )
    parser.add_argument("--json", type=Path, help="Write per-rule failures to a new file.")
    parser.add_argument("--html", type=Path, help="Create a standalone, filterable report.")
    parser.add_argument("--min-hits", type=int, default=0, help="Minimum current top-1 hits.")
    parser.add_argument("--max-false", type=int, help="Maximum current false returns.")
    args = parser.parse_args()
    paths = [p.resolve() for p in (args.json, args.html) if p]
    if len(set(paths)) != len(paths) or any(p.exists() for p in paths):
        parser.error("Outputs must be distinct, new files.")
    summary = compare()
    current = summary["current"]
    limit = current["unknown"] if args.max_false is None else args.max_false
    if not 0 <= args.min_hits <= current["answerable"] or not 0 <= limit <= current["unknown"]:
        parser.error("Threshold outside fixture size.")
    print("gate      top1    false_returns")
    for name, row in summary.items():
        print(f"{name:8}  {row['top1']}/{row['answerable']}   "
              f"{row['false_returns']}/{row['unknown']}")
    try:
        if args.json:
            with args.json.open("x", encoding="utf-8") as out:
                json.dump(summary, out, ensure_ascii=False, indent=2)
        if args.html:
            with args.html.open("x", encoding="utf-8") as out:
                out.write(render_html(summary))
    except OSError as exc:
        parser.error(str(exc))
    if not passes(current, args.min_hits, limit):
        raise SystemExit("Current retrieval failed the requested thresholds.")
