"""Offline retrieval regression. Run after installing the package in editable mode."""
from pathlib import Path
import csv, json, sqlite3
from bili_agent.models import EvidenceSegment
from bili_agent.retrieval import search_evidence, _tokens, _phrase

ROOT = Path(__file__).resolve().parent

def baseline(evidence, query, top_k):
    """Reproduce 7f8699e scoring on the disjoint time windows in cases.tsv."""
    from bili_agent.models import RetrievedSegment
    terms, phrase = _tokens(query), _phrase(query)
    if not terms:
        return []
    ranked = []
    for e in evidence:
        score = len(terms & _tokens(e.content))
        if phrase and phrase in _phrase(e.content):
            score += 2
        if e.modality in {"cc", "asr"}:
            score += .25
        if score:
            ranked.append(RetrievedSegment(
                page_index=e.page_index, page_title=e.page_title, start=e.start,
                end=e.end, text=e.content, score=score, modality=e.modality))
    return sorted(ranked, key=lambda h: (-h.score, h.page_index, h.start))[:top_k]


def evaluate(output):
    output.mkdir(parents=True, exist_ok=True)
    with (ROOT/'cases.tsv').open(encoding='utf8') as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    known = [r for r in rows if r['gold']!='未知']
    assert len({r['query'] for r in rows}) == len(rows)
    assert len({r['content'] for r in known}) == len(known)
    segments = [EvidenceSegment(page_index=0, page_title='合成样本',start=i*12,
        end=i*12+7,modality=r['mode'],content=r['content'],source_label=r['mode'])
        for i,r in enumerate(known)]
    index = {r['content']:i+1 for i,r in enumerate(known)}
    results=[]
    for method,search in [('原版',baseline),('证据门槛',search_evidence)]:
        for row in rows:
            target=index.get(row['content'])
            top=[int(h.start//12)+1 for h in search(segments,row['query'],3)]
            pred=known[top[0]-1]['gold'] if top else '未知'
            results.append((method,row['query'],target,row['gold'],pred,
                ','.join(map(str,top)),int(bool(top) and top[0]==target),
                int(target in top),int(bool(top))))
    db=sqlite3.connect(':memory:')
    db.execute('CREATE TABLE runs(method,query,target,gold,prediction,top3,hit1,hit3,answered)')
    db.executemany('INSERT INTO runs VALUES(?,?,?,?,?,?,?,?,?)',results)
    metrics={}
    for method,n,h1,h3,unknown,fp,labels in db.execute((ROOT/'metrics.sql').read_text(encoding='utf8')):
        metrics[method]=dict(answerable=n,hit1=h1,hit3=h3,unknown=unknown,false_answer=fp,category_correct=labels)
    for name,sql in [('predictions','SELECT * FROM runs'),('errors',
        'SELECT * FROM runs WHERE (target IS NULL AND answered=1) OR (target IS NOT NULL AND hit1=0)')]:
        cursor=db.execute(sql)
        with (output/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.writer(f);w.writerow([c[0] for c in cursor.description]);w.writerows(cursor)
    db.close()
    (output/'results.json').write_text(json.dumps(metrics,ensure_ascii=False,indent=2),encoding='utf8')
    return metrics

if __name__=='__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT/"results")
    print(json.dumps(evaluate(parser.parse_args().output), ensure_ascii=False, indent=2))
