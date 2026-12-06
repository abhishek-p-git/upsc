#!/usr/bin/env python3
"""Print a compact map of a question file (question start + option starts + answer) to align translations."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from build import parse
meta, qs = parse(pathlib.Path(sys.argv[1]))
lo, hi = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (1, len(qs))
for i, q in enumerate(qs, 1):
    if lo <= i <= hi:
        print(f"{i:3d} [{'abcd'[q['a']]}] {q['q'][:60].replace(chr(10),' ')} || " + ' | '.join(o[:22] for o in q['o']))
