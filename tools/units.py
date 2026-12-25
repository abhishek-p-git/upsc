"""Which chapter of the detailed notes does a question belong to?

Used by build.py for practice.html (practise one chapter from every test on the site) and for the weak-chapter report.
Real UPSC questions keep the chapter given in data/detail/<notes-id>.pyq. Every other question is compared, word by word,
with the English text of all chapters (TF-IDF, cosine); data/units.txt narrows the choice for the NCERT quizzes and
corrects single questions. On the UPSC questions, whose chapter is known, this finds the right chapter in 95 of 100 cases.
A question that fits no chapter well is left out of the chapter practice."""
import collections
import math
import re

SUBJECTS = {'Polity': ['polity'], 'Economy': ['economy'], 'Environment': ['environment'], 'Geography': ['geography-physical', 'geography-india'],
            'History': ['history-ancient-medieval', 'history-modern'], 'Art & Culture': ['art-culture'], 'Science & Technology': ['science-tech'],
            'Security & Defence': ['security-defence'], 'Society & Social Justice': ['society'], 'Current Affairs': ['ca-revision']}
CODES = dict(zip('PEVGNAMCSDOR', ('polity', 'economy', 'environment', 'geography-physical', 'geography-india', 'history-ancient-medieval',
                                  'history-modern', 'art-culture', 'science-tech', 'security-defence', 'society', 'ca-revision')))
STOP = set('''the of and to in a is are was were be been by for on with as at from it its this that these those which who whom what when
where how many given above below following consider statement statements correct wrong only not one two three all none select answer using
code pairs pair matched with reference both neither nor can may has have had he she they their his her or an also into than then so but no
if such other more most first india indian about under after before during between through any each some there will would should could does
did do out up over own same very january february march april may june july august september october november december
2024 2025 2026 2027'''.split())
OWN = 1.6        # a question filed under a subject most likely belongs to that subject's chapters
MIN = 0.12       # weaker matches are guesses
SOFT = 1.3       # current-affairs questions name their field only in the topic line
TOPICS = [(re.compile(r), n) for r, n in ((r'Econom|Budget|GST|RBI|Bank|Industry|Trade', ['economy']), (r'Polity|Parliament|Elections|Judiciary|Constitution', ['polity']),
          (r'Environment|Wildlife|Climate|Wetland|Forest', ['environment']), (r'Science|Space|Health|Quantum|Biotech', ['science-tech']),
          (r'Defence|Security', ['security-defence']), (r'Culture|Heritage', ['art-culture']), (r'Societ|Social|Scheme', ['society', 'economy']),
          (r'International|Neighbour|Awards|Sports|Reports|Places|Summits', ['ca-revision']))]
GROUP = {'ncert': .6, 'gs': .35, 'map': .2, 'ca': .2}   # how much the other questions of the same test and topic count


def b36(n):
    return '0123456789abcdefghijklmnopqrstuvwxyz'[n]


def stem(w):
    for a, b in (('ies', 'y'), ('ations', 'ation'), ('ings', 'ing'), ('sses', 'ss'), ('es', 'e'), ('s', '')):
        if w.endswith(a) and len(w) - len(a) >= 3 and not w.endswith('ss'):
            return w[:-len(a)] + b
    return w


def words(t):
    return [stem(w) for w in re.findall(r'[a-zāīūṇṭḍśṣñṅ]{3,}|\d{3,4}', t.lower()) if w not in STOP]


def bag(q):
    return collections.Counter(words(' '.join([q['t'], q['t'], q['q'], ' '.join(q['o']), q['ex']])))


def rules(path):
    by_ch, by_id = {}, {}
    if path.exists():
        for ln in path.read_text(encoding='utf-8').splitlines():
            if ln.strip() and not ln.startswith('#'):
                key, val = ln.split(':')
                us = [None if c == '0' else (CODES[c[0]], int(c[1:])) for c in val.split()]
                if ' ' in key:
                    by_ch[tuple(key.split())] = us
                else:
                    by_id[key] = us[0]
    return by_ch, by_id


def assign(chapters, known, bank, path):
    """chapters: {(notes-id, n): text}, known: {question id: [(notes-id, n), ...]} -> {question id: (notes-id, n)}"""
    full = {u: collections.Counter(words(t)) for u, t in chapters.items()}
    for q in bank:
        for u in known.get(q['id'], [])[:1]:
            for t, n in bag(q).items():
                full[u][t] += n * .5
    df = collections.Counter(t for c in full.values() for t in c)
    idf = {t: math.log(1 + len(full) / d) for t, d in df.items()}

    def vec(c):
        v = {t: (1 + math.log(n) if n >= 1 else n) * idf[t] for t, n in c.items() if t in idf}
        s = math.sqrt(sum(x * x for x in v.values())) or 1
        return {t: x / s for t, x in v.items()}
    inv = collections.defaultdict(list)
    for u, c in full.items():
        for t, x in vec(c).items():
            inv[t].append((u, x))
    by_ch, by_id = rules(path)
    for u in [u for us in by_ch.values() for u in us] + list(by_id.values()):
        if u and u not in chapters:
            raise SystemExit(f'{path}: no such chapter {u}')

    groups, res = collections.OrderedDict(), {}
    for q in bank:
        if q['s'] == 'CSAT':
            continue
        if q['id'] in known:
            res[q['id']] = known[q['id']][0]
        else:
            groups.setdefault((q['k'], q['id'].rsplit('-', 1)[0], q['t'] if q['k'] in GROUP else q['id']), []).append(q)
    for (kind, test, topic), qs in groups.items():
        scores, avg = [], collections.defaultdict(float)
        for q in qs:
            r = collections.defaultdict(float)
            for t, x in vec(bag(q)).items():
                for u, y in inv.get(t, ()):
                    r[u] += x * y
            if q['s'] != 'Current Affairs':
                own, by = SUBJECTS.get(q['s'], ()), OWN
            else:
                own, by = next((n for rx, n in TOPICS if rx.search(q['t'])), ()), SOFT
            for u in r:
                if u[0] in own:
                    r[u] *= by
            scores.append(r)
            for u, x in r.items():
                avg[u] += x / len(qs)
        m = re.match(r'Chapter (\d+)', topic)
        only = by_ch.get((test, m.group(1))) if m else None
        w = GROUP.get(kind, 0) if len(qs) > 1 else 0
        for q, r in zip(qs, scores):
            if q['id'] in by_id:
                best = by_id[q['id']]
            elif only:
                best = max(only, key=lambda u: r.get(u, 0) + w * avg.get(u, 0))
            else:
                best = max(r, key=lambda u: r[u] + w * avg[u]) if r else None
                if best and r[best] + w * avg[best] < MIN:
                    best = None
            if best:
                res[q['id']] = best
    return res
