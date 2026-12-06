#!/usr/bin/env python3
"""Build the bilingual (English + Hindi) UPSC question-bank site from plain-text question files.

English source: data/current-affairs/<name>.txt and data/other/<name>.txt
Hindi overlay  : the same path with .hi.txt (e.g. data/other/polity-01.hi.txt) -- same block
                 structure and same number/order of questions; ANS must match the English file.

File header (lines starting with '#', before the first question):
    # id: ca-01            (English file only)
    # title: ...           (Hindi file: Hindi title)
    # subject: Current Affairs   (English file; used by the random mock builder)
    # desc: one-line description
    # minutes: 120         (optional)

Question block:
    T: Topic name                     (optional; carries over to following questions)
    Q: Question text (may continue on following lines)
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
import json, re, sys, html, collections, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS = ROOT / 'tools'
FOLDERS = [
    ('current-affairs', 'current-affairs-questions', 'Current Affairs Questions', 'करेंट अफेयर्स प्रश्न',
     'Current affairs from December 2024 to December 2026, framed the way UPSC asks them: the news event plus the static concept behind it.',
     'दिसंबर 2024 से दिसंबर 2026 तक के करेंट अफेयर्स, UPSC की शैली में: समाचार की घटना और उसके पीछे की स्थैतिक अवधारणा।'),
    ('other', 'other-questions', 'Subject-wise Questions (Static GS)', 'विषयवार प्रश्न (स्थैतिक सामान्य अध्ययन)',
     'Every Prelims GS Paper I subject: Polity, History, Art & Culture, Geography, Economy, Environment, Science & Technology.',
     'प्रारंभिक परीक्षा सामान्य अध्ययन प्रश्नपत्र-I के सभी विषय: राजव्यवस्था, इतिहास, कला एवं संस्कृति, भूगोल, अर्थव्यवस्था, पर्यावरण, विज्ञान एवं प्रौद्योगिकी।'),
]
OPT = re.compile(r'^([a-d])\)\s+(.*)$')
NOTE = re.compile(r'^([a-d])=\s*(.*)$')


def parse(path):
    meta, qs, topic, cur, mode = {}, [], 'General', None, None
    for ln, raw in enumerate(path.read_text(encoding='utf-8').splitlines(), 1):
        s = raw.strip()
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


def attach_hindi(en_path, qs):
    hp = en_path.with_name(en_path.stem + '.hi.txt')
    if not hp.exists():
        return {}, 0
    meta, hq = parse(hp)
    n = min(len(hq), len(qs))
    for i in range(n):
        if hq[i]['a'] != qs[i]['a']:
            raise SystemExit(f'{hp.name} Q{i+1}: ANS {"abcd"[hq[i]["a"]]} does not match English {"abcd"[qs[i]["a"]]}')
        qs[i]['h'] = {'t': hq[i]['t'], 'q': hq[i]['q'], 'o': hq[i]['o'], 'ex': hq[i]['ex'], 'w': hq[i]['w']}
    if len(hq) > len(qs):
        raise SystemExit(f'{hp.name}: has {len(hq)} questions but English has {len(qs)}')
    return meta, n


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
    hi_stats = collections.Counter()
    for src, out, label, label_hi, blurb, blurb_hi in FOLDERS:
        sdir, odir = ROOT / 'data' / src, ROOT / out
        odir.mkdir(exist_ok=True)
        tests = []
        for f in sorted(p for p in sdir.glob('*.txt') if not p.name.endswith('.hi.txt')):
            meta, qs = parse(f)
            hmeta, nhi = attach_hindi(f, qs)
            tid = meta.get('id', f.stem)
            for q in qs:
                key = re.sub(r'\W+', '', q['q'].lower())[:160]
                if key in seen:
                    print(f'WARNING duplicate question: {q["id"]} == {seen[key]}', file=sys.stderr)
                seen[key] = q['id']
            dist = collections.Counter('abcd'[q['a']] for q in qs)
            test = {'id': tid, 'title': meta.get('title', tid), 'title_hi': hmeta.get('title', ''),
                    'desc': meta.get('desc', ''), 'desc_hi': hmeta.get('desc', ''),
                    'subject': meta.get('subject', label), 'back': 'index.html',
                    'minutes': int(meta['minutes']) if meta.get('minutes') else None, 'questions': qs}
            body = ('<div id="app"></div><script>window.TEST=' + js_data(test) + ';</script>'
                    '<script>' + engine + '</script><script>UPSC.start(window.TEST);</script>')
            (odir / f'{tid}.html').write_text(page(test['title'], body), encoding='utf-8')
            topics = collections.Counter(q['t'] for q in qs)
            tests.append({'id': tid, 'title': test['title'], 'title_hi': test['title_hi'], 'desc': test['desc'],
                          'desc_hi': test['desc_hi'], 'n': len(qs), 'n_hi': nhi,
                          'subject': test['subject'], 'topics': topics.most_common(), 'file': f'{out}/{tid}.html'})
            for q in qs:
                bank.append(dict(q, s=test['subject']))
            stats[out] += len(qs)
            hi_stats[out] += nhi
            print(f'{out}/{tid}.html  {len(qs):4d} Qs (Hindi {nhi:3d})  answers {dict(sorted(dist.items()))}')
        catalog.append({'folder': out, 'label': label, 'label_hi': label_hi, 'blurb': blurb, 'blurb_hi': blurb_hi, 'tests': tests})
        (odir / 'index.html').write_text(index_page(label, label_hi, blurb, blurb_hi, tests), encoding='utf-8')
    (ROOT / 'assets').mkdir(exist_ok=True)
    (ROOT / 'assets' / 'bank.js').write_text('window.BANK=' + js_data(bank) + ';\n', encoding='utf-8')
    (ROOT / 'index.html').write_text(root_page(catalog, stats), encoding='utf-8')
    (ROOT / 'mock.html').write_text(mock_page(engine), encoding='utf-8')
    (ROOT / 'catalog.json').write_text(json.dumps({'total': sum(stats.values()), 'hindi': sum(hi_stats.values()), 'folders': catalog}, ensure_ascii=False, indent=1), encoding='utf-8')
    print('TOTAL', sum(stats.values()), dict(stats), '| Hindi', sum(hi_stats.values()), dict(hi_stats))


HIST_JS = """<script>document.querySelectorAll('[data-best]').forEach(function(el){try{var h=JSON.parse(localStorage.getItem('upsc-hist:'+el.getAttribute('data-best'))||'[]');if(h.length){var b=h.reduce(function(m,x){return x.s>m.s?x:m},h[0]);el.textContent='Best / सर्वश्रेष्ठ: '+b.s+'/'+b.m+' · attempts / प्रयास: '+h.length;}}catch(e){}});</script>"""


def card(t, prefix):
    tops = ', '.join(f'{html.escape(k)}' for k, _ in t['topics'][:8])
    hi_title = f'<div class="hi-in" style="margin-top:2px">{html.escape(t["title_hi"])}</div>' if t.get('title_hi') else ''
    hi_badge = '<span class="tag" style="margin-left:6px">EN + हिन्दी</span>' if t.get('n_hi') == t['n'] else (
        f'<span class="tag" style="margin-left:6px">हिन्दी {t["n_hi"]}/{t["n"]}</span>' if t.get('n_hi') else '<span class="tag" style="margin-left:6px">EN</span>')
    return (f'<a class="card" style="display:block;text-decoration:none;color:inherit;margin:10px 0" href="{prefix}{t["id"]}.html">'
            f'<div class="row" style="justify-content:space-between"><div><b style="font-size:1.05rem">{html.escape(t["title"])}</b>{hi_title}</div>'
            f'<span><span class="tag">{t["n"]} Qs</span>{hi_badge}</span></div><div class="small muted" style="margin-top:4px">{html.escape(t["desc"])}</div>'
            f'<div class="small" style="margin-top:6px"><b>Covers:</b> {tops}</div>'
            f'<div class="small muted" data-best="{t["id"]}" style="margin-top:4px">Not attempted yet / अभी प्रयास नहीं किया</div></a>')


def index_page(label, label_hi, blurb, blurb_hi, tests):
    total = sum(t['n'] for t in tests)
    body = (f'<div class="wrap"><div class="crumb"><a href="../index.html">← Home / मुख पृष्ठ</a></div><h1>{html.escape(label)}<div class="hi-in" style="font-size:.8em">{html.escape(label_hi)}</div></h1>'
            f'<p class="muted">{html.escape(blurb)}<br><span class="hi-in">{html.escape(blurb_hi)}</span><br>{len(tests)} tests · {total} questions</p>'
            + ''.join(card(t, '') for t in tests) + '</div>' + HIST_JS)
    return page(label, body)


def root_page(catalog, stats):
    total = sum(stats.values())
    secs = ''
    for c in catalog:
        n = sum(t['n'] for t in c['tests'])
        secs += (f'<div class="card" style="margin:14px 0"><div class="row" style="justify-content:space-between"><h2 style="margin:0">'
                 f'<a href="{c["folder"]}/index.html">{html.escape(c["label"])}</a> <span class="hi-in">/ {html.escape(c["label_hi"])}</span></h2><span class="tag">{len(c["tests"])} tests · {n} Qs</span></div>'
                 f'<p class="muted small">{html.escape(c["blurb"])}<br><span class="hi-in">{html.escape(c["blurb_hi"])}</span></p>'
                 + ''.join(card(t, c['folder'] + '/') for t in c['tests']) + '</div>')
    body = ('<div class="wrap"><h1>UPSC Prelims 2027: Question Bank<div class="hi-in" style="font-size:.8em">UPSC प्रारंभिक परीक्षा 2027: प्रश्न बैंक</div></h1>'
            f'<p class="muted">{total} UPSC-style questions in English and Hindi. Every test has 100 questions, a timer, UPSC marking (+2 / −0.66), '
            'scoring after submission and an explanation for every option: why the right answer is right and why each wrong one is wrong. '
            'Use the EN / हिन्दी / EN + हिं switch on any test.<br><span class="hi-in">अंग्रेज़ी और हिन्दी में UPSC शैली के प्रश्न। हर टेस्ट में 100 प्रश्न, टाइमर, UPSC अंकन (+2 / −0.66), '
            'जमा करने के बाद स्कोर और हर विकल्प की व्याख्या: सही उत्तर क्यों सही है और गलत विकल्प क्यों गलत हैं।</span></p>'
            '<div class="card" style="margin:14px 0"><div class="row" style="justify-content:space-between"><div><h2 style="margin:0">Full-length random mock <span class="hi-in">/ पूर्ण-लंबाई यादृच्छिक मॉक</span></h2>'
            '<div class="small muted">100 fresh questions drawn from the whole bank in roughly UPSC proportions. Different every time.<br><span class="hi-in">पूरे बैंक से UPSC अनुपात में 100 नए प्रश्न, हर बार अलग।</span></div></div>'
            '<a class="btn pri" href="mock.html" style="text-decoration:none">Start a random mock / मॉक शुरू करें</a></div></div>'
            + secs + '<p class="small muted">Progress and scores are saved in your browser only. / प्रगति और अंक केवल आपके ब्राउज़र में सहेजे जाते हैं।</p></div>' + HIST_JS)
    return page('UPSC Prelims 2027 Question Bank', body)


def mock_page(engine):
    quotas = {'Current Affairs': 20, 'Polity': 14, 'History': 10, 'Art & Culture': 5, 'Geography': 14,
              'Economy': 13, 'Environment': 12, 'Science & Technology': 12}
    js = ("(function(){var Q=" + json.dumps(quotas) + ",B=window.BANK.slice(),pick=[],used={};"
          "function sh(a){for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;}"
          "sh(B);Object.keys(Q).forEach(function(s){var n=Q[s];B.forEach(function(q){if(n>0&&q.s===s&&!used[q.id]){pick.push(q);used[q.id]=1;n--;}});});"
          "B.forEach(function(q){if(pick.length<100&&!used[q.id]){pick.push(q);used[q.id]=1;}});"
          "var T={id:'mock',title:'Random full-length mock (100 Qs)',title_hi:'यादृच्छिक पूर्ण-लंबाई मॉक (100 प्रश्न)',"
          "desc:'Drawn at random from the whole bank in UPSC-like proportions. Reload the page for a new set.',"
          "desc_hi:'पूरे बैंक से UPSC जैसे अनुपात में यादृच्छिक रूप से चुने गए। नए सेट के लिए पेज रीलोड करें।',back:'index.html',minutes:120,questions:pick};"
          "UPSC.start(T);})();")
    body = ('<div id="app"></div><script src="assets/bank.js"></script><script>' + engine + '</script><script>' + js + '</script>')
    return page('Random UPSC mock', body)


if __name__ == '__main__':
    build()
