#!/usr/bin/env python3
"""Show how many statements are right in the three-statement questions of a test.

Usage: python3 tools/check_mix.py data/ca-live/ca-live-2026-12-26.txt [more files]

If nearly every such question has exactly two right statements, a reader can guess
the answer without knowing the subject. In the real papers of 2017-2019 and 2026 the
split was about 30-50% one, 35-60% two and 10-25% three. Aim for about 35-40% one,
40-50% two and 15-25% three, and let the wrong statement stand first, second or third.
"""
import collections
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import build  # noqa: E402

for name in sys.argv[1:]:
    questions = build.parse(pathlib.Path(name))[1]
    right, wrong_place = collections.Counter(), collections.Counter()
    for q in questions:
        if q['a'] < 0 or len(re.findall(r'(?m)^\d\. ', q['q'])) != 3:
            continue
        answer = q['o'][q['a']]
        if not re.match(r'^(Both )?[\d, and]+( only)?$', answer):
            continue  # pairs, "how many" and inference questions
        ok = set(re.findall(r'\d', answer))
        right[len(ok)] += 1
        if len(ok) == 2:
            wrong_place[({'1', '2', '3'} - ok).pop()] += 1
    total = sum(right.values())
    if not total:
        print(f'{name}: no three-statement questions')
        continue
    share = ', '.join(f'{n} right: {right[n]} ({100 * right[n] // total}%)' for n in (1, 2, 3))
    place = ', '.join(f'{k}: {wrong_place[k]}' for k in '123')
    warn = '  <-- too many with exactly two right' if total >= 6 and right[2] > 0.65 * total else ''
    print(f'{name}: {share}; wrong statement when two are right: {place}{warn}')
