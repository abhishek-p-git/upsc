#!/usr/bin/env python3
"""Move the correct answer of chosen questions to a chosen letter by swapping two options (and their notes).
Usage: python3 tools/setans.py data/csat/csat-01.txt 3=a 7=d ...   (question numbers are 1-based)
Only use this on questions where the order of options carries no meaning. Run BEFORE writing the Hindi file."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from build import parse
from rebalance import serialize
p = pathlib.Path(sys.argv[1])
meta, qs = parse(p)
for arg in sys.argv[2:]:
    n, letter = arg.split('=')
    q = qs[int(n) - 1]
    a, d = q['a'], 'abcd'.index(letter)
    q['o'][a], q['o'][d] = q['o'][d], q['o'][a]
    q['w'][a], q['w'][d] = q['w'][d], q['w'][a]
    q['a'] = d
for q in qs:
    q.pop('id', None)
p.write_text(serialize(meta, qs), encoding='utf-8')
import collections
print(dict(sorted(collections.Counter('abcd'[q['a']] for q in qs).items())))
