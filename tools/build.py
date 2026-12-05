#!/usr/bin/env python3
"""Build the UPSC question-bank site from plain-text question files.

Source files live in data/current-affairs/*.txt and data/other/*.txt.

File header (lines starting with '#', before the first question):
    # id: ca-01
    # title: Current Affairs Test 01 - ...
    # subject: Current Affairs        (used by the random mock builder)
    # desc: one-line description
    # minutes: 120                    (optional)

Question block:
    T: Topic name                     (optional; carries over to following questions)
    Q: Question text (may continue on following lines,
       e.g. numbered statements)
    a) option A
    b) option B
    c) option C
    d) option D
    ANS: c
    EXP: Why the answer is right (may continue on following lines)
    a= why option a is right/wrong
    b= ...
    c= ...
    d= ...

Lines starting with '//' are comments. Run:  python3 tools/build.py
"""
import json, re, sys, html, collections, pathlib, random

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS = ROOT / 'tools'
FOLDERS = [
    ('current-affairs', 'current-affairs-questions', 'Current Affairs Questions',
     'Current affairs from December 2024 to December 2026, framed the way UPSC asks them: the news event plus the static concept behind it.'),
    ('other', 'other-questions', 'Subject-wise Questions (Static GS)',
     'Every Prelims GS Paper I subject: Polity, History, Art & Culture, Geography, Economy, Environment, Science & Technology.'),
]
OPT = re.compile(r'^([a-d])\)\s+(.*)$')
NOTE = re.compile(r'^([a-d])=\s*(.*)$')


def parse(path):
    meta, qs, topic, cur, mode = {}, [], 'General', None, None
    for ln, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        line = raw.rstrip()
        s = line.strip()
        if not s or s.startswith('//'):
            continue
        if s.startswith('#') and not qs and cur is None:
            m = re.match(r'#\s*(\w+)\s*:\s*(.*)', s)
            if m:
                meta[m.group(1).lower()] = m.group(2).strip()
            continue
        if s.startswith('T:'):
            topic = s[2:].strip()
            continue
        if s.startswith('Q:'):
            cur = {'t': topic, 'q': s[2:].strip(), 'o': [None] * 4, 'a': None, 'ex': '', 'w': [''] * 4, 'ln': ln}
            qs.append(cur)
            mode = 'q'
            continue
        if cur is None:
            raise SystemExit(f'{path}:{ln}: text outside a question: {s[:60]}')
        m = OPT.match(s)
        if m and mode in ('q', 'o'):
            cur['o']['abcd'.index(m.group(1))] = m.group(2).strip()
            mode = 'o'
            continue
        if s.upper().startswith('ANS:'):
            cur['a'] = 'abcd'.index(s[4:].strip().lower()[0])
            mode = 'ans'
            continue
        if s.upper().startswith('EXP:'):
            cur['ex'] = s[4:].strip()
            mode = 'ex'
            continue
        m = NOTE.match(s)
        if m and mode in ('ex', 'w'):
            cur['w']['abcd'.index(m.group(1))] = m.group(2).strip()
            mode = 'w'
            continue
        if mode == 'q':
            cur['q'] += '\n' + s
        elif mode == 'ex':
            cur['ex'] += '\n' + s
        elif mode == 'w':
            # continuation of last note
            last = max(i for i in range(4) if cur['w'][i])
            cur['w'][last] += ' ' + s
        elif mode == 'o':
            last = max(i for i in range(4) if cur['o'][i])
            cur['o'][last] += ' ' + s
        else:
            raise SystemExit(f'{path}:{ln}: unexpected line: {s[:60]}')
    errs = []
    for i, q in enumerate(qs, 1):
        where = f'{path.name} Q{i} (line {q["ln"]})'
        if any(o is None for o in q['o']):
            errs.append(f'{where}: missing option')
        if q['a'] is None:
            errs.append(f'{where}: missing ANS')
        if not q['ex']:
            errs.append(f'{where}: missing EXP')
        if sum(1 for w in q['w'] if w) < 4:
            errs.append(f'{where}: needs 4 option notes')
        q['id'] = f"{meta.get('id', path.stem)}-{i:03d}"
        del q['ln']
    if errs:
        raise SystemExit('\n'.join(errs))
    return meta, qs


def page(title, body, extra_head=''):
    css = (TOOLS / 'engine.css').read_text(encoding='utf-8')
    return ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{html.escape(title)}</title><style>{css}</style>{extra_head}</head>'
            f'<body>{body}</body></html>\n')


def js_data(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')


def build():
    engine = (TOOLS / 'engine.js').read_text(encoding='utf-8')
    catalog, bank, seen = [], [], {}
    stats = collections.Counter()
    for src, out, label, blurb in FOLDERS:
        sdir, odir = ROOT / 'data' / src, ROOT / out
        odir.mkdir(exist_ok=True)
        tests = []
        for f in sorted(sdir.glob('*.txt')):
            meta, qs = parse(f)
            tid = meta.get('id', f.stem)
            for q in qs:
                key = re.sub(r'\W+', '', q['q'].lower())[:160]
                if key in seen:
                    print(f'WARNING duplicate question: {q["id"]} == {seen[key]}', file=sys.stderr)
                seen[key] = q['id']
            dist = collections.Counter('abcd'[q['a']] for q in qs)
            test = {'id': tid, 'title': meta.get('title', tid), 'desc': meta.get('desc', ''),
                    'subject': meta.get('subject', label), 'back': 'index.html',
                    'minutes': int(meta['minutes']) if meta.get('minutes') else None, 'questions': qs}
            body = ('<div id="app"></div><script>window.TEST=' + js_data(test) + ';</script>'
                    '<script>' + engine + '</script><script>UPSC.start(window.TEST);</script>')
            (odir / f'{tid}.html').write_text(page(test['title'], body), encoding='utf-8')
            topics = collections.Counter(q['t'] for q in qs)
            tests.append({'id': tid, 'title': test['title'], 'desc': test['desc'], 'n': len(qs),
                          'subject': test['subject'], 'topics': topics.most_common(), 'file': f'{out}/{tid}.html'})
            for q in qs:
                bank.append(dict(q, s=test['subject']))
            stats[out] += len(qs)
            print(f'{out}/{tid}.html  {len(qs):4d} Qs  answers {dict(sorted(dist.items()))}')
        catalog.append({'folder': out, 'label': label, 'blurb': blurb, 'tests': tests})
        (odir / 'index.html').write_text(index_page(label, blurb, tests, back='../index.html', prefix=''), encoding='utf-8')
    # root assets
    (ROOT / 'assets').mkdir(exist_ok=True)
    (ROOT / 'assets' / 'bank.js').write_text('window.BANK=' + js_data(bank) + ';\n', encoding='utf-8')
    (ROOT / 'index.html').write_text(root_page(catalog, stats), encoding='utf-8')
    (ROOT / 'mock.html').write_text(mock_page(engine), encoding='utf-8')
    (ROOT / 'catalog.json').write_text(json.dumps({'total': sum(stats.values()), 'folders': catalog}, ensure_ascii=False, indent=1), encoding='utf-8')
    print('TOTAL', sum(stats.values()), dict(stats))


HIST_JS = """<script>document.querySelectorAll('[data-best]').forEach(function(el){try{var h=JSON.parse(localStorage.getItem('upsc-hist:'+el.getAttribute('data-best'))||'[]');if(h.length){var b=h.reduce(function(m,x){return x.s>m.s?x:m},h[0]);el.textContent='Best: '+b.s+'/'+b.m+' · attempts: '+h.length;}}catch(e){}});</script>"""


def card(t, prefix):
    tops = ', '.join(f'{html.escape(k)}' for k, _ in t['topics'][:8])
    return (f'<a class="card" style="display:block;text-decoration:none;color:inherit;margin:10px 0" href="{prefix}{t["id"]}.html">'
            f'<div class="row" style="justify-content:space-between"><b style="font-size:1.05rem">{html.escape(t["title"])}</b>'
            f'<span class="tag">{t["n"]} Qs</span></div><div class="small muted" style="margin-top:4px">{html.escape(t["desc"])}</div>'
            f'<div class="small" style="margin-top:6px"><b>Covers:</b> {tops}</div>'
            f'<div class="small muted" data-best="{t["id"]}" style="margin-top:4px">Not attempted yet</div></a>')


def index_page(label, blurb, tests, back, prefix):
    total = sum(t['n'] for t in tests)
    body = (f'<div class="wrap"><div class="crumb"><a href="{back}">← Home</a></div><h1>{html.escape(label)}</h1>'
            f'<p class="muted">{html.escape(blurb)} {len(tests)} tests · {total} questions.</p>'
            + ''.join(card(t, prefix) for t in tests) + '</div>' + HIST_JS)
    return page(label, body)


def root_page(catalog, stats):
    total = sum(stats.values())
    secs = ''
    for c in catalog:
        n = sum(t['n'] for t in c['tests'])
        secs += (f'<div class="card" style="margin:14px 0"><div class="row" style="justify-content:space-between"><h2 style="margin:0">'
                 f'<a href="{c["folder"]}/index.html">{html.escape(c["label"])}</a></h2><span class="tag">{len(c["tests"])} tests · {n} Qs</span></div>'
                 f'<p class="muted small">{html.escape(c["blurb"])}</p>'
                 + ''.join(card(t, c['folder'] + '/') for t in c['tests']) + '</div>')
    body = ('<div class="wrap"><h1>UPSC Prelims 2027: Question Bank</h1>'
            f'<p class="muted">{total} UPSC-style questions. Every test has 100 questions, a timer, UPSC marking (+2 / −0.66), '
            'scoring after submission and an explanation for every option: why the right answer is right and why each wrong one is wrong.</p>'
            '<div class="card" style="margin:14px 0"><div class="row" style="justify-content:space-between"><div><h2 style="margin:0">Full-length random mock</h2>'
            '<div class="small muted">100 fresh questions drawn from the whole bank in roughly UPSC proportions. Different every time.</div></div>'
            '<a class="btn pri" href="mock.html" style="text-decoration:none">Start a random mock</a></div></div>'
            + secs + '<p class="small muted">Progress and scores are saved in your browser only.</p></div>' + HIST_JS)
    return page('UPSC Prelims 2027 Question Bank', body)


def mock_page(engine):
    quotas = {'Current Affairs': 20, 'Polity': 14, 'History': 10, 'Art & Culture': 5, 'Geography': 14,
              'Economy': 13, 'Environment': 12, 'Science & Technology': 12}
    js = ("(function(){var Q=" + json.dumps(quotas) + ",B=window.BANK.slice(),pick=[],used={};"
          "function sh(a){for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;}"
          "sh(B);Object.keys(Q).forEach(function(s){var n=Q[s];B.forEach(function(q){if(n>0&&q.s===s&&!used[q.id]){pick.push(q);used[q.id]=1;n--;}});});"
          "B.forEach(function(q){if(pick.length<100&&!used[q.id]){pick.push(q);used[q.id]=1;}});"
          "var T={id:'mock',title:'Random full-length mock (100 Qs)',desc:'Drawn at random from the whole bank in UPSC-like proportions. Reload the page for a new set.',back:'index.html',minutes:120,questions:pick};"
          "UPSC.start(T);})();")
    body = ('<div id="app"></div><script src="assets/bank.js"></script><script>' + engine + '</script><script>' + js + '</script>')
    return page('Random UPSC mock', body)


if __name__ == '__main__':
    build()
