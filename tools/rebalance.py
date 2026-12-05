#!/usr/bin/env python3
"""Rebalance answer-letter distribution in a question file by swapping option
positions in questions where option order carries no meaning.

Skips questions whose options are codes ("1 and 2 only", "Only one", "Both"...),
numeric/date sequences, or whose explanation/notes refer to option letters.
Usage: python3 tools/rebalance.py data/current-affairs/ca-02.txt [more files]
"""
import re, sys, collections, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from build import parse

CODE = re.compile(r'\b(only|both|neither|none|all three|all four|all of|1|2|3|4|I|II)\b', re.I)
NUMERIC = re.compile(r'^[\s₹$€£\-–\d.,%:/()A-Za-z]{0,3}\d')
LETTER_REF = re.compile(r'\(([a-d])\)|option\s+\(?[a-d]\b|\b[a-d]\)', re.I)


def eligible(q):
    if any(CODE.search(o) for o in q['o']):
        return False
    if sum(1 for o in q['o'] if NUMERIC.match(o)) >= 3:
        return False
    text = q['ex'] + ' ' + ' '.join(q['w'])
    if LETTER_REF.search(text):
        return False
    if any(w.lower().startswith('partly') for w in q['w']):
        return False
    return True


def serialize(meta, qs):
    out = [f'# {k}: {v}' for k, v in meta.items()]
    topic = None
    for q in qs:
        out.append('')
        if q['t'] != topic:
            out.append(f"T: {q['t']}")
            topic = q['t']
        lines = q['q'].split('\n')
        out.append('Q: ' + lines[0])
        out.extend(lines[1:])
        for i, o in enumerate(q['o']):
            out.append(f"{'abcd'[i]}) {o}")
        out.append(f"ANS: {'abcd'[q['a']]}")
        ex = q['ex'].split('\n')
        out.append('EXP: ' + ex[0])
        out.extend(ex[1:])
        for i, w in enumerate(q['w']):
            out.append(f"{'abcd'[i]}= {w}")
    return '\n'.join(out) + '\n'


def rebalance(path):
    meta, qs = parse(path)
    n = len(qs)
    target = n / 4
    cnt = collections.Counter(q['a'] for q in qs)
    moved = 0
    for q in qs:
        over = cnt[q['a']] - target
        if over <= 1 or not eligible(q):
            continue
        dest = min(range(4), key=lambda k: cnt[k])
        if cnt[dest] >= target - 1:
            continue
        a = q['a']
        q['o'][a], q['o'][dest] = q['o'][dest], q['o'][a]
        q['w'][a], q['w'][dest] = q['w'][dest], q['w'][a]
        q['a'] = dest
        cnt[a] -= 1
        cnt[dest] += 1
        moved += 1
    for q in qs:
        q.pop('id', None)
    path.write_text(serialize(meta, qs), encoding='utf-8')
    print(f'{path.name}: moved {moved}; now', dict(sorted(('abcd'[k], v) for k, v in cnt.items())))


if __name__ == '__main__':
    for p in sys.argv[1:]:
        rebalance(pathlib.Path(p))
