"""Run the same queries through four gates without changing production defaults."""
import argparse
import csv
import json
from pathlib import Path

from run import ROOT, baseline
from bili_agent.models import EvidenceSegment
from bili_agent.retrieval import _tokens, search_evidence


def compare():
    with (ROOT / "cases.tsv").open(encoding="utf-8-sig") as stream:
        cases = list(csv.DictReader(stream, delimiter="\t"))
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


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, help="Write per-rule failures to a new file.")
    args = parser.parse_args()
    summary = compare()
    print("gate      top1    false_returns")
    for name, row in summary.items():
        print(f"{name:8}  {row['top1']}/{row['answerable']}   "
              f"{row['false_returns']}/{row['unknown']}")
    if args.json:
        with args.json.open("x", encoding="utf-8") as out:
            json.dump(summary, out, ensure_ascii=False, indent=2)
