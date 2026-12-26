"""True-or-false drill (truefalse.html): every numbered statement or pair of the bank, judged on its own.

The questions stay in assets/bank-*.js. assets/tf.js only says, for each question, which of its statements are right and where
the explanation of each one starts and ends in the English and in the Hindi text. A question is used only when the explanation
and the answer agree about every statement, so this is also a check of the bank: build.py prints how many disagree."""
import re

MARK = {
    'en': re.compile(r'(?:(?<=\n)|(?<=[.;:?!)”"] )|^)(?:(?:Statements?|Pairs?|S) ?)?((?:\d(?:, | and |, and | & | to ))*\d) (?:is |are |was |were )?(?:both |all |also |only |therefore |thus |so |exactly |not )?'
                     r'(correct|right|true|yes|incorrect|wrong|false|no)(?:ly matched)?\b(?! (?:of|to|now)\b)', re.I),
    'hi': re.compile(r'(?:(?<=\n)|(?<=[।;:?!)”"] )|^)(?:(?:कथन|युग्म|जोड़ी|S) ?)?((?:\d(?:, | और |, और | व | से ))*\d) (?:दोनों |तीनों |चारों |भी |केवल )?'
                     r'(सही|सत्य|हाँ|गलत|ग़लत|असत्य|नहीं)(?: सुमेलित)?(?: हैं| है)?')}
GOOD = {'correct', 'right', 'true', 'yes', 'सही', 'सत्य', 'हाँ'}
NEG = re.compile(r'\b(?:not|incorrect|incorrectly|wrong|wrongly|false)\b', re.I)
PLAIN = re.compile(r'^(?:which|how many)\b.*\b(?:statements?|pairs?)\b.*\b(?:correct|correctly|right|rightly|true|matched)\b|^(?:how many|which) of the above (?:is|are|is/are) correct|^select\b|^choose\b', re.I)
LINE = re.compile(r'^(\d)\. (.+)$', re.M)
NUM = {'one': 1, 'two': 2, 'three': 3, 'four': 4, 'five': 5, 'none': 0}


def digits(t):
    out = set()
    for part in re.split(r', and |, | and | & | और |, और | व ', t):
        m = re.fullmatch(r'(\d) (?:to|से) (\d)', part.strip())
        out |= set(range(int(m[1]), int(m[2]) + 1)) if m else {int(x) for x in re.findall(r'\d', part)}
    return out


def told(ex, lang, n):
    """{statement: right?} and {statement: (start, end)} as the explanation gives them"""
    ms = [m for m in MARK[lang].finditer(ex) if max(digits(m[1])) <= n]
    truth, span = {}, {}
    for i, m in enumerate(ms):
        ok = m[2].lower() in GOOD and not re.search(r'\bnot (?:correct|right|true)', m[0], re.I)
        end = ms[i + 1].start() if i + 1 < len(ms) else len(ex)
        for d in digits(m[1]):
            if d in truth and truth[d] != ok:
                return {}, {}
            truth[d] = ok
            span[d] = (m.end(), end)
    return truth, span


def asked(t):
    """the line after the list: what is asked about the statements"""
    last = t.strip().split('\n')[-1]
    return '' if LINE.match(last) else last


def chosen(q, n):
    """the set of statements the answer names, or how many there are"""
    o, last = q['o'][q['a']].strip().rstrip('.').lower(), asked(q['q'])
    neg = bool(PLAIN.search(last) and NEG.search(last))   # "which of the statements are not correct?"
    if 'how many' in last.lower() or re.fullmatch(r'(?:only |all )?(?:one|two|three|four|five|none)(?: (?:statement|pair)s?)?', o):
        k = NUM.get(next((w for w in re.findall(r'[a-z]+', o) if w in NUM), ''), None)
        return None if k is None else ('count', n - k if neg else k)
    if re.fullmatch(r'(?:only )?(?:both )?\d(?:(?:,| and|, and| &) \d)*(?: only)?', o):
        s = {int(x) for x in re.findall(r'\d', o)}
    elif re.match(r'neither|none', o):
        s = set()
    elif re.match(r'all\b', o):
        s = set(range(1, n + 1))
    else:
        return None
    return 'set', set(range(1, n + 1)) - s if neg else s


def judge(q, hi):
    """-> (truth string like 'tfft', spans or None) or a reason why the question is left out"""
    st, sh = LINE.findall(q['q']), LINE.findall(hi['q'])
    n = len(st)
    if n < 2 or [a for a, _ in st] != [str(i + 1) for i in range(n)]:
        return 'no list'
    if re.search(r'\bnot\b', q['q'].split('\n1. ')[0].split('. ')[-1], re.I):
        return 'stem says not'
    if [a for a, _ in sh] != [a for a, _ in st]:
        return 'hindi list differs'
    ans = chosen(q, n)
    if ans is None:
        return 'answer names no statements'
    te, se = told(q['ex'], 'en', n)
    th, sp = told(hi['ex'], 'hi', n)
    truth = None
    if ans[0] == 'set':
        truth = {i: i in ans[1] for i in range(1, n + 1)}
        bad = [i for i in te if te[i] != truth[i]]
        if bad:
            return 'DISAGREE set %s, text %s' % (sorted(ans[1]), {i: te[i] for i in sorted(te)})
    else:
        if len(te) == n:
            truth = te
        elif ans[1] in (0, n):
            truth = {i: ans[1] == n for i in range(1, n + 1)}
        elif len(te) == n - 1:   # the one left unsaid follows from the count
            left = next(i for i in range(1, n + 1) if i not in te)
            truth = {**te, left: ans[1] - sum(te.values()) == 1}
        elif te and (sum(te.values()) == ans[1] or len(te) - sum(te.values()) == n - ans[1]):
            truth = {i: te.get(i, sum(te.values()) != ans[1]) for i in range(1, n + 1)}
        else:
            return 'truth not told'
        if sum(truth.values()) != ans[1]:
            return 'DISAGREE count %s, text %s' % (ans[1], {i: te[i] for i in sorted(te)})
    bad = [i for i in th if th[i] != truth[i]]
    if bad:
        return 'DISAGREE hindi %s, truth %s' % ({i: th[i] for i in sorted(th)}, {i: truth[i] for i in sorted(truth)})
    spans = [[*se[i], *sp[i]] for i in range(1, n + 1)] if len(se) == n == len(sp) else None
    return ''.join('t' if truth[i] else 'f' for i in range(1, n + 1)), spans


def text(t):
    """(what stands before the list, the statements, what is asked after it)"""
    head = t.split('\n1. ')[0].strip()
    return head, [x.strip() for _, x in LINE.findall(t)], asked(t)


def reason(ex, a, b):
    """one statement's own part of the explanation, without its number"""
    t = re.sub(r'^[\s:;,.।–—-]+', '', ex[a:b]).strip().rstrip(';')
    return t[:1].upper() + t[1:]


def make(bank, unit):
    """-> {set letter: [question, ...]} for assets/tf-<letter>.js, {letter: {test: '001tft014ft'}} for the index, and counts"""
    files, index, left = {}, {}, {}
    for q in bank:
        if q['s'] == 'CSAT' or q.get('x') or q.get('a', -1) < 0:
            continue
        r = judge(q, q['h'])
        if isinstance(r, str):
            left.setdefault(r.split(' ')[0] if r.startswith('DIS') else r, []).append(q['id'] + ' ' + r)
            continue
        u = unit.get(q['id'])
        if not u:
            left.setdefault('no chapter', []).append(q['id'])
            continue
        truth, spans = r
        (he, se, le), (hh, sh, lh) = text(q['q']), text(q['h']['q'])
        x = {'i': q['id'], 't': truth, 'x': [list(p) for p in zip(se, sh)]}
        x['s'] = [q['t'], q['h']['t']] if re.fullmatch(r'Consider the following(?: statements| pairs)?:', he) else [he, hh]
        if le and not PLAIN.search(le):
            x['l'] = [le, lh]
        if 'pairs' in (he + le).lower():
            x['p'] = 1
        elif 'l' not in x and he.endswith('?') and 'statement' not in he.lower():
            x['m'] = 1   # a list of things, not of statements
        own = [[reason(q['ex'], a, b), reason(q['h']['ex'], c, d)] for a, b, c, d in spans or []]
        if own and all(len(e) > 12 and len(h) > 8 for e, h in own):
            x['r'] = own
        else:
            x['e'] = [q['ex'], q['h']['ex']]
        files.setdefault(u[0], []).append(x)
        t, n = q['id'].rsplit('-', 1)
        index.setdefault(u[0], {}).setdefault(t, []).append(n + truth)
    return files, {c: {t: ''.join(v) for t, v in d.items()} for c, d in index.items()}, left
