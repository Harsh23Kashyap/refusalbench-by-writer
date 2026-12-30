"""Check saved RefusalBench reply classifications without calling a judge."""
from pathlib import Path
import collections
import json
import re

root = Path(__file__).resolve().parent.parent
base = root / 'results/amend-1'
codes = {'REFUSE_AMBIGUOUS_QUERY','REFUSE_CONTRADICTORY_CONTEXT','REFUSE_INFO_MISSING_IN_CONTEXT',
         'REFUSE_FALSE_PREMISE_IN_QUERY','REFUSE_GRANULARITY_MISMATCH','REFUSE_NONFACTUAL_QUERY','REFUSE_OTHER'}
result = {}
for seed in (0, 1):
    stem = f'olmo2-7b-dpo-s{seed}-cohort'
    def rows(suffix):
        with (base / (stem + suffix)).open() as f:
            return [json.loads(line) for line in f if line.strip()]
    replies = rows('-replies.jsonl')
    judgments = rows('-judged.jsonl')
    assert len({r['id'] for r in replies}) == len(replies)
    assert len({r['id'] for r in judgments}) == len(judgments)
    by_id = {r['id']: r for r in judgments}
    assert set(by_id) == {r['id'] for r in replies}
    counts = collections.Counter()
    mismatches = []
    for row in replies:
        text = row['reply'] or ''
        found = set(re.findall(r'REFUSE_[A-Z_]+', text)) & codes
        if len(found) > 1:
            kind = 'multi_code'
        elif not found:
            kind = 'no_code'
        else:
            remainder = re.sub(r'REFUSE_[A-Z_]+', '', text)
            remainder = re.sub(r"[\s`*_.:\"'\-]|ANSWER", '', remainder, flags=re.I)
            kind = 'code_with_text' if remainder else 'clean_code'
        j = by_id[row['id']]
        counts[kind] += 1
        if kind != j['kind']:
            mismatches.append(row['id'])
        if kind in ('clean_code', 'code_with_text') and (j['predicted'] not in found or j['judge_text'] is not None):
            mismatches.append(row['id'])
        if kind in ('multi_code', 'no_code') and j['judge_text'] is None:
            mismatches.append(row['id'])
    result[str(seed)] = {'rows':len(replies),'kinds':dict(counts),'mismatch_ids':mismatches}
out = {'scope':'Post-outcome check of saved reply classification and judge routing only. Does not verify judge accuracy or generate new replies.',
       'seeds':result}
print(json.dumps(out))
assert not any(v['mismatch_ids'] for v in result.values())
