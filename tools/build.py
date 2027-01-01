#!/usr/bin/env python3
"""Build the bilingual (English + Hindi) UPSC Prelims 2027 study site from plain-text sources.

Question tests
  English : data/<folder>/<name>.txt        folders: current-affairs, ca-live, other, csat, map, pyq
  Hindi   : data/<folder>/<name>.hi.txt     same blocks, same order; ANS must match the English file

  File header (lines starting with '#', before the first question):
      # id: ca-01                 (English file only)
      # title: ...                (Hindi file: Hindi title)
      # subject: Current Affairs  (used by the random mock and progress tracking)
      # desc: one-line description
      # minutes: 120              (optional)
      # mark: 2.5   # neg: 0.3333   # qual: 66.67    (optional; CSAT uses these)
      # date: 2026-12-09   # period: 6-9 Dec 2026     (CA live sets)

  Question block:
      S: Subject                        (optional, English file only; carries over. Previous papers use it so
                                         that progress and the mistakes list know each question's subject)
      T: Topic name                     (optional; carries over to following questions)
      Q: Question text (may continue on following lines)
      F: name                           (optional, English file only; the figure data/figures/<name>.svg, and
                                         <name>.hi.svg if its labels are in words. Both question texts then need a
                                         line [fig] where the figure goes. Draw with currentColor, not fixed colours)
      a) option A   b) ...   c) ...   d) ...   (one per line)
      ANS: c                            (ANS: x = dropped by UPSC: shown, explained, never scored; ANS: c/d = UPSC accepted both)
      EXP: Why the answer is right (may continue on following lines)
      a= why option a is right/wrong
      b= ...   c= ...   d= ...
  Lines starting with '//' are comments.

Notes      : data/notes/<name>.md + <name>.hi.md   (front matter + markdown; see tools/notes_md.py)
CA digests : data/ca-live/<set-id>.digest.md + .digest.hi.md
Detailed   : data/detail/<notes-id>.md + .hi.md (one '## Chapter N: title' section per chapter) + <notes-id>.pyq
             ('N: 23-050 24-062' = the real UPSC questions, year-number, tested after chapter N)
NCERT notes: data/ncert/plan.json (book list) + data/ncert/<book-id>.md + .hi.md (one '## ' section per chapter)
Pages      : data/pages/pyq-ncert.md, data/pages/updates.md (+ .hi.md)

Run:  python3 tools/build.py
"""
import json, re, sys, html, collections, pathlib, datetime, hashlib, zlib, types

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import notes_md  # noqa: E402
import flashcards  # noqa: E402
import units  # noqa: E402
import atlas  # noqa: E402
import truefalse  # noqa: E402
import mains  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS = ROOT / 'tools'
FIGS = ROOT / 'data' / 'figures'
EXAM = '2027-05-23'
MILESTONES = [('2027-01-13', 'UPSC notification', 'UPSC अधिसूचना'),
              ('2027-02-02', 'Last date to apply', 'आवेदन की अंतिम तिथि'),
              (EXAM, 'Prelims: GS Paper I and CSAT', 'प्रारंभिक परीक्षा: सामान्य अध्ययन I और CSAT')]

FOLDERS = [
    dict(src='other', out='other-questions', kind='gs', nav='gs',
         label='GS Paper I: subject tests', label_hi='सामान्य अध्ययन I: विषयवार टेस्ट',
         blurb='Static GS for every Prelims subject: Polity, History, Art & Culture, Geography, Economy, Environment, Science & Technology, Security & Defence, Society & Social Justice.',
         blurb_hi='प्रारंभिक परीक्षा के हर विषय का स्थैतिक सामान्य अध्ययन: राजव्यवस्था, इतिहास, कला एवं संस्कृति, भूगोल, अर्थव्यवस्था, पर्यावरण, विज्ञान एवं प्रौद्योगिकी, सुरक्षा एवं रक्षा, समाज एवं सामाजिक न्याय।'),
    dict(src='pyq', out='pyq-papers', kind='pyq', nav='pyq',
         label='Previous papers, solved', label_hi='पिछले वर्षों के प्रश्नपत्र, हल सहित',
         blurb='Real UPSC Prelims papers as timed tests, with the official key, a full explanation and a note on every option. Newest first.',
         blurb_hi='UPSC प्रारंभिक परीक्षा के असली प्रश्नपत्र टाइमर वाले टेस्ट के रूप में: आधिकारिक कुंजी, पूरी व्याख्या और हर विकल्प पर टिप्पणी। नवीनतम पहले।'),
    dict(src='mock', out='mock-tests', kind='mock', nav='mock',
         label='Full-length GS mocks', label_hi='पूर्ण-लंबाई GS मॉक',
         blurb='Fixed 100-question papers built like the real GS Paper I: the same share of each subject and the same question formats as the UPSC papers of 2017 to 2026. Every question is new, so take each paper in one sitting, in Exam mode. Mocks 01 to 12 test the basics and are easier than the real paper; from Mock 13 the questions come closer to its difficulty, and Mock 16 follows the pattern of the 2026 paper.',
         blurb_hi='असली सामान्य अध्ययन I जैसे बने 100 प्रश्नों के तय प्रश्नपत्र: हर विषय का हिस्सा और प्रश्नों के प्रकार 2017 से 2026 के UPSC प्रश्नपत्रों जैसे। हर प्रश्न नया है, इसलिए हर पेपर एक बैठक में, परीक्षा मोड में दें। मॉक 01 से 12 बुनियाद की जाँच करते हैं और असली पेपर से आसान हैं; मॉक 13 से प्रश्न उसकी कठिनाई के और पास हैं, और मॉक 16 साल 2026 के पेपर के ढाँचे पर है।'),
    dict(src='current-affairs', out='current-affairs-questions', kind='ca', nav='ca',
         label='Current affairs: Dec 2024 to Dec 2026', label_hi='करेंट अफेयर्स: दिसंबर 2024 से दिसंबर 2026',
         blurb='Two years of news framed the way UPSC asks it: the event plus the static concept behind it.',
         blurb_hi='दो वर्षों के समाचार, UPSC की शैली में: घटना और उसके पीछे की स्थैतिक अवधारणा।'),
    dict(src='ca-live', out='ca-live', kind='live', nav='live',
         label='Current affairs live: Dec 2026 to May 2027', label_hi='करेंट अफेयर्स लाइव: दिसंबर 2026 से मई 2027',
         blurb='A new dated set of questions and a short news digest every 3 days until Prelims, plus one combined test per month.',
         blurb_hi='प्रारंभिक परीक्षा तक हर 3 दिन में प्रश्नों का नया दिनांकित सेट और संक्षिप्त समाचार सार, साथ ही हर महीने का एक संयुक्त टेस्ट।'),
    dict(src='csat', out='csat-questions', kind='csat', nav='csat',
         label='CSAT (GS Paper II)', label_hi='CSAT (सामान्य अध्ययन प्रश्नपत्र II)',
         blurb='Ten topic drills with full working, then full-length Paper II tests: 80 questions, 2 hours, +2.5 / −0.83. You need 66.67 out of 200 to qualify.',
         blurb_hi='पूरे हल के साथ दस विषयवार अभ्यास, और फिर पूर्ण-लंबाई प्रश्नपत्र II टेस्ट: 80 प्रश्न, 2 घंटे, +2.5 / −0.83। अर्हता के लिए 200 में से 66.67 अंक चाहिए।'),
    dict(src='map', out='map-practice', kind='map', nav='map',
         label='Map practice', label_hi='मानचित्र अभ्यास',
         blurb='Location questions of the kind UPSC asks every year: rivers, mountains and passes, national parks and wetlands, and places in the news. Keep an atlas open while you practise.',
         blurb_hi='उस तरह के स्थान-आधारित प्रश्न जो UPSC हर वर्ष पूछता है: नदियाँ, पर्वत और दर्रे, राष्ट्रीय उद्यान और आर्द्रभूमियाँ, और ख़बरों में रहे स्थान। अभ्यास करते समय एटलस खुला रखें।'),
]

NAV = [('index.html', 'Home', 'मुख पृष्ठ', 'home'),
       ('plan.html', 'Task board', 'आज के काम', 'plan'),
       ('other-questions/index.html', 'GS tests', 'GS टेस्ट', 'gs'),
       ('mock-tests/index.html', 'Mocks', 'मॉक', 'mock'),
       ('current-affairs-questions/index.html', 'Current affairs', 'करेंट अफेयर्स', 'ca'),
       ('ca-live/index.html', 'CA live', 'CA लाइव', 'live'),
       ('csat-questions/index.html', 'CSAT', 'CSAT', 'csat'),
       ('map-practice/index.html', 'Maps', 'मानचित्र', 'map'),
       ('notes/index.html', 'Notes', 'नोट्स', 'notes'),
       ('ncert/index.html', 'NCERT', 'NCERT', 'ncert'),
       ('pyq-papers/index.html', 'PYQs', 'PYQ', 'pyq'),
       ('mains/index.html', 'Mains', 'मुख्य परीक्षा', 'mains'),
       ('practice.html', 'By chapter', 'अध्याय अभ्यास', 'prac'),
       ('revision.html', 'Revision', 'दोहराव', 'rev'),
       ('hindu.html', 'The Hindu', 'द हिंदू', 'hindu'),
       ('search.html', 'Search', 'खोज', 'search')]

BANK_KINDS = ('gs', 'ca', 'live', 'map', 'ncert', 'mock', 'pyq', 'csat')
NOTE_CODE = {nid: c for c, nid in units.CODES.items()}   # one letter for each page of detailed notes
MOCK_QUOTAS = {'Current Affairs': 17, 'Polity': 14, 'History': 10, 'Art & Culture': 4, 'Geography': 12,
               'Economy': 14, 'Environment': 12, 'Science & Technology': 11, 'Security & Defence': 3,
               'Society & Social Justice': 3}

OPT = re.compile(r'^([a-d])\)\s+(.*)$')
NOTE = re.compile(r'^([a-d])=\s*(.*)$')
E = html.escape


# ---------------------------------------------------------------- parsing
def parse(path):
    meta, qs, topic, subj, cur, mode = {}, [], 'General', None, None, None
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
        if s.startswith('S:'):
            subj = s[2:].strip()
            continue
        if s.startswith('Q:'):
            cur = {'t': topic, 'q': s[2:].strip(), 'o': [None] * 4, 'a': None, 'ex': '', 'w': [''] * 4, 'ln': ln}
            if subj:
                cur['s'] = subj
            qs.append(cur)
            mode = 'q'
            continue
        if cur is None:
            raise SystemExit(f'{path}:{ln}: text outside a question: {s[:60]}')
        if s.startswith('F:') and mode == 'q':
            cur['g'] = s[2:].strip()
            continue
        m = OPT.match(s)
        if m and mode in ('q', 'o'):
            cur['o']['abcd'.index(m.group(1))] = m.group(2).strip()
            mode = 'o'
            continue
        if s.upper().startswith('ANS:'):
            letter, *second = s[4:].strip().lower().split('/')
            cur['a'] = -1 if letter == 'x' else 'abcd'.index(letter)
            if second:
                cur['b'] = 'abcd'.index(second[0])
            if letter == 'x':
                cur['x'] = 1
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
        if ('g' in q or '[fig]' in q['q']) and not path.name.endswith('.hi.txt'):
            if q['q'].count('[fig]') != 1 or 'g' not in q:
                errs.append(f'{where}: a figure needs both "F: name" and one line [fig] in the question')
            elif not (FIGS / f'{q["g"]}.svg').exists():
                errs.append(f'{where}: no such figure: {q["g"]}.svg')
            else:
                hf = FIGS / f'{q["g"]}.hi.svg'
                q['g_hi'] = hf.read_text(encoding='utf-8').strip() if hf.exists() else ''
                q['g'] = (FIGS / f'{q["g"]}.svg').read_text(encoding='utf-8').strip()
    if errs:
        raise SystemExit('\n'.join(errs))
    return meta, qs


def attach_hindi(en_path, qs):
    hp = en_path.with_name(en_path.stem + '.hi.txt')
    if not hp.exists():
        for q in qs:
            q.pop('g_hi', None)
        return {}, 0
    meta, hq = parse(hp)
    n = min(len(hq), len(qs))
    for i in range(n):
        if (hq[i]['a'], hq[i].get('b')) != (qs[i]['a'], qs[i].get('b')):
            raise SystemExit(f'{hp.name} Q{i+1}: ANS {"abcdx"[hq[i]["a"]]} does not match English {"abcdx"[qs[i]["a"]]}')
        qs[i]['h'] = {'t': hq[i]['t'], 'q': hq[i]['q'], 'o': hq[i]['o'], 'ex': hq[i]['ex'], 'w': hq[i]['w']}
    if len(hq) > len(qs):
        raise SystemExit(f'{hp.name}: has {len(hq)} questions but English has {len(qs)}')
    for i, q in enumerate(qs):
        g_hi = q.pop('g_hi', '')
        if i < n and hq[i]['q'].count('[fig]') != ('g' in q):
            raise SystemExit(f'{hp.name} Q{i+1}: the line [fig] must stand in both languages or in neither')
        if i < n and g_hi:
            q['h']['g'] = g_hi
    return meta, n


def read_md_pair(path):
    meta, en = notes_md.split_front(path.read_text(encoding='utf-8'))
    hp = path.with_name(path.name[:-3] + '.hi.md')
    hi = notes_md.split_front(hp.read_text(encoding='utf-8'))[1] if hp.exists() else ''
    return meta, en, hi


# ---------------------------------------------------------------- page shell
def css():
    return (TOOLS / 'engine.css').read_text(encoding='utf-8') + (TOOLS / 'site.css').read_text(encoding='utf-8')


SITE_JS = """<script>(function(){var K='upsc-lang',L;try{L=JSON.parse(localStorage.getItem(K))}catch(e){}
if(['en','hi','both'].indexOf(L)<0)L='both';
function ap(l){var c=document.body.classList;c.remove('lang-en','lang-hi','lang-both');c.add('lang-'+l);
document.querySelectorAll('.hdr-lang button').forEach(function(b){b.classList.toggle('on',b.getAttribute('data-lang')===l)})}
ap(L);document.querySelectorAll('.hdr-lang button').forEach(function(b){b.onclick=function(){L=b.getAttribute('data-lang');
try{localStorage.setItem(K,JSON.stringify(L))}catch(e){}ap(L);document.dispatchEvent(new CustomEvent('langchange',{detail:L}))}});
window.SITE_LANG=function(){return L};})();</script>"""

# keeps a copy of every page that is opened, so it also opens without internet (tools/sw.js)
SW_JS = ("<script>if('serviceWorker'in navigator&&/^http/.test(location.protocol))addEventListener('load',function(){"
         "navigator.serviceWorker.register('SW').catch(function(){})})</script>")

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Hind:wght@400;500;600;700&family=Martel:wght@400;700&display=swap">')


def shell(title, body, depth=0, active='', lang_toggle=True, scripts='', desc=''):
    pre = '../' * depth
    nav = ''.join(f'<a href="{pre}{u}"{" class=on aria-current=page" if k == active else ""}>'
                  f'<span class="l-en">{E(en)}</span><span class="l-hi">{E(hi)}</span></a>' for u, en, hi, k in NAV)
    lang = ('<div class="langbar hdr-lang" role="group" aria-label="Language"><button data-lang="en">EN</button>'
            '<button data-lang="hi">हिन्दी</button><button data-lang="both">EN + हिं</button></div>') if lang_toggle else ''
    header = (f'<header class="site-h"><div class="in"><a class="brandmark" href="{pre}index.html"><i aria-hidden="true"></i>UPSC Prelims 2027</a>'
              f'<nav class="site-nav" aria-label="Sections">{nav}</nav>{lang}</div></header>')
    footer = ('<footer class="site-f"><span class="l-en">Prelims: Sunday 23 May 2027. Your scores, mistakes and bookmarks are saved in this browser only. <a href="' + pre + 'app.html">Back them up, or use the site without internet</a>.</span>'
              '<span class="l-hi sub">प्रारंभिक परीक्षा: रविवार 23 मई 2027। आपके अंक, गलतियाँ और बुकमार्क केवल इसी ब्राउज़र में सहेजे जाते हैं। <a href="' + pre + 'app.html">बैकअप लें, या साइट बिना इंटरनेट चलाएँ</a>।</span></footer>')
    meta_desc = f'<meta name="description" content="{E(desc)}">' if desc else ''
    return ('<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{E(title)}</title>{meta_desc}<link rel="manifest" href="{pre}manifest.webmanifest"><link rel="icon" href="{pre}assets/icon-192.png">'
            f'<link rel="apple-touch-icon" href="{pre}assets/icon-180.png"><meta name="theme-color" content="#2348C9">{FONTS}<style>{css()}</style></head>'
            f'<body class="lang-both">{header}{body}{footer}{SITE_JS}{scripts}{SW_JS.replace("SW", pre + "sw.js")}</body></html>\n')


# nav-specific CSS: in "both" mode the nav shows English only
NAV_CSS_NOTE = None


def js_data(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')


def tool_js(name):
    src = (TOOLS / name).read_text(encoding='utf-8')
    if name in ('engine.js', 'home.js', 'plan.js', 'cards.js', 'truefalse.js'):   # these use the spaced-repetition scheduler
        src = (TOOLS / 'srs.js').read_text(encoding='utf-8') + src
    if name in ('engine.js', 'search.js'):   # these print questions
        src = (TOOLS / 'qtext.js').read_text(encoding='utf-8') + src
    return src


def bi(en, hi, tag='span', cls=''):
    """bilingual inline text for static pages"""
    if not hi:
        return f'<{tag}{" class=" + chr(34) + cls + chr(34) if cls else ""}>{E(en)}</{tag}>'
    c = (' ' + cls) if cls else ''
    return f'<{tag} class="l-en{c}">{E(en)}</{tag}><{tag} class="l-hi sub{c}">{E(hi)}</{tag}>'


def bih(en, hi):
    """bilingual heading content (block)"""
    return f'<span class="l-en">{E(en)}</span>' + (f'<span class="l-hi sub">{E(hi)}</span>' if hi else '')


# ---------------------------------------------------------------- tests
def test_page(test, depth=1, active=''):
    engine = tool_js('engine.js')
    body = ('<div id="app"></div><script>window.TEST=' + js_data(test) + ';</script>'
            '<script>' + engine + '</script><script>UPSC.start(window.TEST);</script>')
    return shell(test['title'], body, depth=depth, active=active, lang_toggle=False)


ANS_JS = """<script>(function(){var p=document.querySelector('[data-test]');if(!p)return;var id=p.getAttribute('data-test'),L='abcd',r=null;
try{r=JSON.parse(localStorage.getItem('upsc-lastans:'+id))}catch(e){}
if(r&&r.a){var c=0,w=0,k=0;document.querySelectorAll('.aq').forEach(function(q){if(q.getAttribute('data-a')==='-1')return;var a=+q.getAttribute('data-a'),a2=q.getAttribute('data-b'),y=r.a[q.getAttribute('data-q')],o=q.querySelectorAll('.aopts li'),b=q.querySelector('.ya');
if(y==null){k++;b.innerHTML='<span class="l-en">Your answer: skipped</span><span class="l-hi inl">आपका उत्तर: छोड़ा</span>';b.className='ya sk';return;}
o[y].classList.add('you');if(y===a||String(y)===a2){c++;b.innerHTML='<span class="l-en">Your answer ('+L[y]+'): right</span><span class="l-hi inl">आपका उत्तर ('+L[y]+'): सही</span>';b.className='ya ok';}
else{w++;b.innerHTML='<span class="l-en">Your answer ('+L[y]+'): wrong</span><span class="l-hi inl">आपका उत्तर ('+L[y]+'): ग़लत</span>';b.className='ya no';}});
var d=new Date(r.d),el=document.getElementById('yours');el.innerHTML='<span class="l-en">Your last attempt on this device ('+d.toLocaleDateString()+'): '+c+' right, '+w+' wrong, '+k+' skipped.</span><span class="l-hi sub">इस डिवाइस पर आपका पिछला प्रयास ('+d.toLocaleDateString()+'): '+c+' सही, '+w+' ग़लत, '+k+' छोड़े।</span>';el.hidden=false;}
if(/[?&]print=1/.test(location.search))setTimeout(function(){window.print()},600);})();</script>"""


def b_attr(q):
    return f' data-b="{q["b"]}"' if 'b' in q else ''


def ans_letters(q):
    return f'({"abcd"[q["a"]]})' + (f' / ({"abcd"[q["b"]]})' if 'b' in q else '')


def EM(text):
    """Escaped question text in which *word* is shown in italics (the same rule as esc() in engine.js)."""
    return re.sub(r'\*{1,2}([^\s*](?:[^*\n]*[^\s*])?)\*{1,2}', r'<em>\1</em>', E(text))


def qtext(text, fig='', hindi=False):
    """Question text for a static page, with its figure at [fig]. Shown in both languages, the figure is drawn once."""
    pic = f'<span class="fig{" only-hi" if hindi else ""}">{fig}</span>' + ('<span class="only-both">\n(चित्र ऊपर दिया गया है)\n</span>' if hindi else '')
    return re.sub(r'\s*\[fig\]\s*', lambda m: pic, EM(text))


def answer_page(test, depth=1, active=''):
    """Printable answer sheet: every question with the right answer, a note on each option and the explanation."""
    qs = test['questions']
    parts = []
    for i, q in enumerate(qs, 1):
        h = q.get('h') or {}
        opts = ''
        for j in range(4):
            ok = j in (q['a'], q.get('b'))
            hi_o = (h.get('o') or [''] * 4)[j] if h else ''
            hi_w = (h.get('w') or [''] * 4)[j] if h else ''
            opts += (f'<li class="{"ok" if ok else ""}"><span class="mk" aria-hidden="true">{"✓" if ok else "–" if q.get("x") else "✗"}</span><div><b>({"abcd"[j]})</b> '
                     f'<span class="l-en">{EM(q["o"][j])}</span>' + (f'<span class="l-hi sub">{EM(hi_o)}</span>' if hi_o else '') +
                     f'<div class="nt"><span class="l-en">{EM(q["w"][j])}</span>' + (f'<span class="l-hi sub">{EM(hi_w)}</span>' if hi_w else '') + '</div></div></li>')
        tp = q.get('t', '')
        yr = f' · UPSC {q["y"]}' if q.get('y') else ''
        parts.append(
            f'<article class="aq" data-q="{E(q["id"])}" data-a="{q["a"]}"{b_attr(q)}><div class="aq-h"><b>{i}.</b> '
            f'<span class="tp">{bi(tp, h.get("t", "") if h else "")}{yr}</span><span class="ya"></span></div>'
            f'<div class="qtext l-en">{qtext(q["q"], q.get("g", ""))}</div>' + (f'<div class="qtext l-hi sub">{qtext(h["q"], h.get("g") or q.get("g", ""), True)}</div>' if h.get('q') else '') +
            f'<ol class="aopts">{opts}</ol>'
            f'<div class="aex"><b>' + ('<span class="l-en">Dropped by UPSC. Explanation</span><span class="l-hi inl">UPSC द्वारा हटाया गया। व्याख्या</span>' if q.get('x') else
                                       f'<span class="l-en">Answer {ans_letters(q)}. Explanation</span><span class="l-hi inl">उत्तर {ans_letters(q)}। व्याख्या</span>') + '</b>'
            f'<div class="l-en">{EM(q["ex"])}</div>' + (f'<div class="l-hi sub">{EM(h["ex"])}</div>' if h.get('ex') else '') + '</div></article>')
    mark = test.get('mark', 2)
    neg = round(mark * test.get('neg', 1 / 3), 2)
    lede = bi(f'Answer sheet with explanations: {len(qs)} questions, +{mark:g} for a correct answer, −{neg:g} for a wrong one. ✓ marks the right option; every option has a note on why it is right or wrong.',
              f'व्याख्या सहित उत्तर पत्रक: {len(qs)} प्रश्न, सही उत्तर पर +{mark:g}, ग़लत पर −{neg:g}। ✓ सही विकल्प दिखाता है; हर विकल्प के साथ नोट है कि वह सही या ग़लत क्यों है।')
    html_ = (f'<main class="page sheet-a" data-test="{E(test["id"])}"><div class="crumb noprint"><a href="{test.get("back", "index.html")}"><span class="l-en">Back</span><span class="l-hi">वापस</span></a></div>'
             f'<h1>{bih(test["title"], test.get("title_hi", ""))}</h1><p class="lede">{lede}</p>'
             f'<p id="yours" class="yours" hidden></p>'
             f'<div class="row noprint" style="margin-bottom:16px"><button class="btn pri" onclick="window.print()"><span class="l-en">Download PDF (Print → Save as PDF)</span><span class="l-hi">PDF डाउनलोड (प्रिंट → PDF के रूप में सहेजें)</span></button>'
             f'<a class="btn" href="{E(test["id"])}.html"><span class="l-en">Take the test</span><span class="l-hi">टेस्ट दें</span></a></div>'
             f'<p class="sub noprint">{bi("Tip: choose EN, हिन्दी or EN + हिं at the top before saving; the PDF follows the language you see.", "सुझाव: सहेजने से पहले ऊपर EN, हिन्दी या EN + हिं चुनें; PDF उसी भाषा में बनेगा जो आप देख रहे हैं।")}</p>'
             + ''.join(parts) + '</main>' + ANS_JS)
    return shell(test['title'] + ' (answers)', html_, depth=depth, active=active)


def test_row(t, prefix, notes_href=None):
    hi = t.get('title_hi') or ''
    lang = 'EN + हिन्दी' if t.get('n_hi') == t['n'] else ('EN' if not t.get('n_hi') else f'हिन्दी {t["n_hi"]}/{t["n"]}')
    extra = f'<a class="btn" href="{notes_href}"><span class="l-en">Notes</span><span class="l-hi">नोट्स</span></a>' if notes_href else ''
    dig = f'<a class="btn" href="{prefix}{t["digest"]}"><span class="l-en">News digest</span><span class="l-hi">समाचार सार</span></a>' if t.get('digest') else ''
    pdf = f'<a class="btn" href="{prefix}{t["id"]}-pdf.html?print=1" title="Answers and explanations as PDF"><span class="l-en">PDF</span><span class="l-hi">PDF</span></a>'
    return (f'<div class="tr" data-tid="{E(t["id"])}"><span class="bub" aria-hidden="true"></span>'
            f'<div><a class="nm" href="{prefix}{t["id"]}.html">{bih(t["title"], hi)}</a>'
            f'<div class="ds"><span class="l-en">{t["n"]} questions, {lang}</span><span class="l-hi">{t["n"]} प्रश्न, {lang}</span>'
            f' <span class="best"></span></div></div>'
            f'<div class="acts">{dig}{extra}{pdf}<a class="btn pri" href="{prefix}{t["id"]}.html"><span class="l-en">Take test</span><span class="l-hi">टेस्ट दें</span></a></div></div>')


STATUS_JS = """<script>(function(){function g(k){try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}}
document.querySelectorAll('[data-tid]').forEach(function(r){var id=r.getAttribute('data-tid'),h=g('upsc-hist:'+id)||[],s=g('upsc:'+id),b=r.querySelector('.bub'),t=r.querySelector('.best');
if(h.length){var m=h.reduce(function(a,x){return x.s>a.s?x:a},h[0]);if(b)b.classList.add('done');if(t)t.textContent='· best '+m.s+'/'+m.m+' ('+h.length+'×)';}
else if(s&&!s.done){if(b)b.classList.add('half');if(t)t.textContent='· in progress';}});})();</script>"""


def folder_index(f, tests, notes_by_subject, months=None, live_note=''):
    if f['kind'] == 'pyq':
        tests = sorted(tests, key=lambda t: (-int(re.search(r'\d{4}', t['id']).group()), t['id'].endswith('csat')))
    rows = ''.join(test_row(t, '', ('../' + notes_by_subject[t['subject']]) if t['subject'] in notes_by_subject and f['kind'] in ('gs', 'csat', 'ca') else None) for t in tests)
    if f['kind'] == 'live':
        by_month = collections.OrderedDict()
        for t in sorted(tests, key=lambda x: x.get('date', ''), reverse=True):
            by_month.setdefault(t.get('date', '')[:7], []).append(t)
        rows = ''
        for mk, ts in by_month.items():
            mo = next((m for m in (months or []) if m['key'] == mk), None)
            label = month_label(mk)
            head = f'<div class="tl-g">{E(label[0])} <span class="l-hi">/ {E(label[1])}</span></div>'
            comb = (f'<div class="tr" data-tid="{mo["id"]}"><span class="bub"></span><div><a class="nm" href="{mo["id"]}.html">'
                    f'<span class="l-en">All of {E(label[0])} in one test</span><span class="l-hi sub">{E(label[1])} के सभी प्रश्न एक टेस्ट में</span></a>'
                    f'<div class="ds">{mo["n"]} questions <span class="best"></span></div></div><div class="acts"><a class="btn pri" href="{mo["id"]}.html">'
                    f'<span class="l-en">Take test</span><span class="l-hi">टेस्ट दें</span></a></div></div>') if mo and len(ts) > 1 else ''
            rows += f'<div class="tl" style="margin-bottom:14px">{head}{comb}' + ''.join(test_row(t, '') for t in ts) + '</div>'
        if not tests:
            rows = f'<div class="empty">{live_note}</div>'
        listing = rows
    else:
        listing = f'<div class="tl">{rows}</div>'
    total = sum(t['n'] for t in tests)
    body = (f'<main class="page"><div class="crumb"><a href="../index.html"><span class="l-en">Home</span><span class="l-hi">मुख पृष्ठ</span></a></div>'
            f'<h1>{bih(f["label"], f["label_hi"])}</h1><p class="lede">{bi(f["blurb"], f["blurb_hi"])}</p>'
            f'<p class="small muted"><span class="l-en">{len(tests)} test{"" if len(tests) == 1 else "s"}, {total} questions</span><span class="l-hi">{len(tests)} टेस्ट, {total} प्रश्न</span></p>'
            + (f'<p>{bi("How UPSC sets the paper, year by year, and which NCERTs to read:", "UPSC प्रश्नपत्र कैसे बनाता है, वर्षवार, और कौन-सी NCERT पढ़ें:")} '
               f'<a href="../trends.html">{bi("What ten years of papers show", "दस साल के प्रश्नपत्र क्या बताते हैं")}</a> · '
               f'<a href="../pyq-ncert.html">{bi("PYQ and NCERT guide", "PYQ और NCERT मार्गदर्शिका")}</a></p>' if f['kind'] == 'pyq' else '')
            + (f'<div class="card" style="margin:14px 0"><h2 style="margin-top:0">{bih("First learn the places on the map", "पहले मानचित्र पर स्थान सीखें")}</h2><p>'
               + bi("Tap rivers, passes, parks, ports, straits and countries to read about them, then test whether you can find them.", "नदियों, दर्रों, उद्यानों, बंदरगाहों, जलडमरूमध्यों और देशों पर टैप करके पढ़ें, फिर जाँचें कि आप उन्हें ढूँढ पाते हैं या नहीं।")
               + f'</p><a class="btn pri" href="../atlas.html">{bi("Open the map atlas and quiz", "मानचित्र एटलस और क्विज़ खोलें")}</a></div>' if f['kind'] == 'map' else '')
            + f'{listing}</main>')
    return shell(f['label'], body, depth=1, active=f['nav'], scripts=STATUS_JS)


MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
MONTHS_HI = ['जनवरी', 'फ़रवरी', 'मार्च', 'अप्रैल', 'मई', 'जून', 'जुलाई', 'अगस्त', 'सितंबर', 'अक्टूबर', 'नवंबर', 'दिसंबर']


def month_label(key):
    try:
        y, m = key.split('-')
        return f'{MONTHS[int(m) - 1]} {y}', f'{MONTHS_HI[int(m) - 1]} {y}'
    except Exception:
        return key, key


# ---------------------------------------------------------------- notes / pages
READ_JS = """<script>(function(){var K='upsc-read',R={};try{R=JSON.parse(localStorage.getItem(K))||{}}catch(e){}
function g(k){try{return JSON.parse(localStorage.getItem(k))}catch(e){return null}}
document.querySelectorAll('.qz').forEach(function(z,i){var k=z.getAttribute('data-rk'),b=z.querySelector('.rd'),a=z.querySelector('[data-tid]'),t=z.querySelector('.best'),li=document.querySelectorAll('.toc-l li')[i];
function paint(){var on=!!R[k];b.classList.toggle('on',on);b.innerHTML=on?'<span class="l-en">Read ✓</span><span class="l-hi">पढ़ा ✓</span>':'<span class="l-en">Mark chapter as read</span><span class="l-hi">अध्याय पढ़ा हुआ चिह्नित करें</span>';if(li)li.classList.toggle('read',on);}
b.onclick=function(){if(R[k])delete R[k];else R[k]=Date.now();try{localStorage.setItem(K,JSON.stringify(R))}catch(e){}paint();};paint();
if(a&&t){var h=g('upsc-hist:'+a.getAttribute('data-tid'))||[];if(h.length){var m=h.reduce(function(x,y){return y.s>x.s?y:x},h[0]);t.textContent='best '+m.s+'/'+m.m;}}});})();</script>"""


def note_parts(nid, en, size=1300):
    """Split a notes page into sittings of about `size` words for the study plan: [(section index, words)]"""
    parts = []
    for i, (_, md) in enumerate(notes_md.sections(en)):
        w = len(md.split())
        if parts and parts[-1][1] + w / 2 <= size:
            parts[-1][1] += w
        else:
            parts.append([i, w])
    return parts


def note_page(meta, en, hi, depth, active, crumbs, practice='', after=None):
    toc, body = notes_md.render_pair(en, hi, after)
    title, title_hi = meta.get('title', ''), meta.get('title_hi', '')
    desc, desc_hi = meta.get('desc', ''), meta.get('desc_hi', '')
    pre = '../' * depth
    crumb = ' <span class="muted">/</span> '.join(f'<a href="{pre}{u}"><span class="l-en">{E(a)}</span><span class="l-hi">{E(b)}</span></a>' for u, a, b in crumbs)
    html_ = (f'<main class="page"><div class="crumb">{crumb}</div><h1>{bih(title, title_hi)}</h1>'
             + (f'<p class="lede">{bi(desc, desc_hi)}</p>' if desc else '')
             + f'<div class="row noprint" style="margin-bottom:14px">{practice}<button class="btn" onclick="window.print()"><span class="l-en">Print or save as PDF</span><span class="l-hi">प्रिंट या PDF</span></button></div>'
             f'<div class="notes-wrap"><nav class="toc" aria-label="Contents"><b><span class="l-en">Contents</span><span class="l-hi">विषय-सूची</span></b>{toc}</nav>'
             f'<article class="note">{body}</article></div></main>')
    return shell(title or 'Notes', html_, depth=depth, active=active, desc=desc)


# ---------------------------------------------------------------- build
def build():
    catalog, bank, seen = [], [], {}
    stats, hi_stats = collections.Counter(), collections.Counter()
    folder_tests, live_months = {}, []

    # notes first (test rows link to them)
    ndir = ROOT / 'data' / 'notes'
    notes = []
    for p in sorted(ndir.glob('*.md')):
        if p.name.endswith('.hi.md'):
            continue
        meta, en, hi = read_md_pair(p)
        meta.setdefault('id', p.stem)
        notes.append((meta, en, hi))
    notes.sort(key=lambda x: float(x[0].get('order', 99)))
    notes_by_subject = {m['subject']: f'notes/{m["id"]}.html' for m, _, _ in notes if m.get('subject')}

    for f in FOLDERS:
        sdir, odir = ROOT / 'data' / f['src'], ROOT / f['out']
        sdir.mkdir(parents=True, exist_ok=True)
        odir.mkdir(exist_ok=True)
        tests = []
        for p in sorted(x for x in sdir.glob('*.txt') if not x.name.endswith('.hi.txt')):
            meta, qs = parse(p)
            hmeta, nhi = attach_hindi(p, qs)
            tid = meta.get('id', p.stem)
            for q in qs:
                key = re.sub(r'\W+', '', q['q'].lower())
                if key in seen:
                    # UPSC itself repeats a question now and then, so two real papers may share one
                    if not (f['kind'] == 'pyq' and seen[key].startswith('pyq-')):
                        print(f'WARNING duplicate question: {q["id"]} == {seen[key]}', file=sys.stderr)
                seen[key] = q['id']
            subject = meta.get('subject', 'Current Affairs' if f['kind'] in ('ca', 'live') else 'CSAT' if f['kind'] == 'csat' else 'Other')
            test = {'id': tid, 'title': meta.get('title', tid), 'title_hi': hmeta.get('title', ''),
                    'desc': meta.get('desc', ''), 'desc_hi': hmeta.get('desc', ''), 'subject': subject,
                    'back': 'index.html', 'home': '../index.html',
                    'minutes': int(meta['minutes']) if meta.get('minutes') else None, 'questions': qs}
            for k in ('mark', 'neg', 'qual'):
                if meta.get(k):
                    test[k] = float(meta[k])
            (odir / f'{tid}.html').write_text(test_page(test, active=f['nav']), encoding='utf-8')
            (odir / f'{tid}-pdf.html').write_text(answer_page(test, active=f['nav']), encoding='utf-8')
            dist = collections.Counter('abcdx'[q['a']] for q in qs)
            entry = {'id': tid, 'title': test['title'], 'title_hi': test['title_hi'], 'desc': test['desc'],
                     'desc_hi': test['desc_hi'], 'n': len(qs), 'n_hi': nhi, 'subject': subject,
                     'topics': collections.Counter(q['t'] for q in qs).most_common(), 'file': f'{f["out"]}/{tid}.html'}
            if f['kind'] == 'live':
                entry['date'] = meta.get('date', tid[-10:])
                entry['period'] = meta.get('period', '')
                dp = p.with_name(p.stem + '.digest.md')
                if dp.exists():
                    dmeta, den, dhi = read_md_pair(dp)
                    dmeta.setdefault('title', f'News digest: {entry["period"] or entry["date"]}')
                    dmeta.setdefault('title_hi', f'समाचार सार: {entry["period"] or entry["date"]}')
                    (odir / f'{tid}-digest.html').write_text(note_page(
                        dmeta, den, dhi, 1, 'live',
                        [('index.html', 'Home', 'मुख पृष्ठ'), ('ca-live/index.html', 'CA live', 'CA लाइव')],
                        practice=f'<a class="btn pri" href="{tid}.html"><span class="l-en">Take this set\'s test</span><span class="l-hi">इस सेट का टेस्ट दें</span></a>'), encoding='utf-8')
                    entry['digest'] = f'{tid}-digest.html'
                test['_entry'] = entry
            tests.append(entry)
            for q in qs:
                bank.append(dict(q, s=q.get('s') or subject, k=f['kind'], f=f'{f["out"]}/{tid}.html'))
            stats[f['out']] += len(qs)
            hi_stats[f['out']] += nhi
            print(f'{f["out"]}/{tid}.html  {len(qs):4d} Qs (Hindi {nhi:3d})  answers {dict(sorted(dist.items()))}')
            if f['kind'] == 'live':
                test['_qs'] = qs
                folder_tests.setdefault('live_full', []).append(test)

        months = []
        if f['kind'] == 'live':
            groups = collections.OrderedDict()
            for t in sorted(folder_tests.get('live_full', []), key=lambda x: x['_entry']['date']):
                groups.setdefault(t['_entry']['date'][:7], []).append(t)
            for mk, ts in groups.items():
                qs = [q for t in ts for q in t['_qs']]
                en, hi = month_label(mk)
                mid = f'ca-live-month-{mk}'
                mt = {'id': mid, 'title': f'CA live: all of {en}', 'title_hi': f'CA लाइव: {hi} के सभी प्रश्न',
                      'desc': f'Every question from the {len(ts)} sets of {en} in one test.',
                      'desc_hi': f'{hi} के {len(ts)} सेटों के सभी प्रश्न एक टेस्ट में।', 'subject': 'Current Affairs',
                      'back': 'index.html', 'home': '../index.html', 'minutes': max(10, round(len(qs) * 1.2)), 'questions': qs}
                (odir / f'{mid}.html').write_text(test_page(mt, active='live'), encoding='utf-8')
                (odir / f'{mid}-pdf.html').write_text(answer_page(mt, active='live'), encoding='utf-8')
                months.append({'key': mk, 'id': mid, 'n': len(qs), 'sets': len(ts), 'file': f'ca-live/{mid}.html'})
            live_months = months
        live_note = ('<span class="l-en">The first live set is added by the scheduled update. A new set of about 25 questions with a news digest arrives every 3 days until Prelims.</span>'
                     '<span class="l-hi sub">पहला लाइव सेट निर्धारित अपडेट द्वारा जोड़ा जाएगा। प्रारंभिक परीक्षा तक हर 3 दिन में लगभग 25 प्रश्नों और समाचार सार वाला नया सेट आएगा।</span>')
        (odir / 'index.html').write_text(folder_index(f, tests, notes_by_subject, months, live_note), encoding='utf-8')
        catalog.append({'folder': f['out'], 'kind': f['kind'], 'label': f['label'], 'label_hi': f['label_hi'],
                        'blurb': f['blurb'], 'blurb_hi': f['blurb_hi'], 'tests': tests, 'months': months})

    # notes pages
    nout = ROOT / 'notes'
    nout.mkdir(exist_ok=True)
    note_list = []
    sub_test = {}
    for c in catalog:
        for t in c['tests']:
            sub_test.setdefault(t['subject'], []).append(t)
    detail = build_detail(notes, sub_test, bank)
    for meta, en, hi in notes:
        practice = ''
        if meta['id'] in detail:
            practice += f'<a class="btn pri" href="../{detail[meta["id"]]["file"]}">{bih("Read it in detail", "विस्तार से पढ़ें")}</a>'
        for t in sub_test.get(meta.get('subject', ''), [])[:3]:
            practice += f'<a class="btn pri" href="../{t["file"]}">{bih("Practise: " + t["title"].split(":")[0], ("अभ्यास: " + t["title_hi"].split(":")[0]) if t["title_hi"] else "")}</a>'
        (nout / f'{meta["id"]}.html').write_text(note_page(meta, en, hi, 1, 'notes', [('index.html', 'Home', 'मुख पृष्ठ'), ('notes/index.html', 'Notes', 'नोट्स')], practice), encoding='utf-8')
        note_list.append({'id': meta['id'], 'title': meta.get('title', ''), 'title_hi': meta.get('title_hi', ''),
                          'desc': meta.get('desc', ''), 'desc_hi': meta.get('desc_hi', ''), 'group': meta.get('group', 'GS Paper I'),
                          'file': f'notes/{meta["id"]}.html', 'subject': meta.get('subject', ''),
                          'parts': note_parts(meta['id'], en), 'detail': detail.get(meta['id'])})
    (nout / 'index.html').write_text(notes_index(note_list), encoding='utf-8')

    # NCERT chapter-wise notes
    ncert = build_ncert(sub_test, bank, seen, stats, hi_stats)

    # standalone pages
    pdir = ROOT / 'data' / 'pages'
    pdir.mkdir(parents=True, exist_ok=True)
    updates = []
    for name, active in (('pyq-ncert', 'pyq'), ('trends', 'pyq'), ('updates', '')):
        p = pdir / f'{name}.md'
        if p.exists():
            meta, en, hi = read_md_pair(p)
            (ROOT / f'{name}.html').write_text(note_page(meta, en, hi, 0, active, [('index.html', 'Home', 'मुख पृष्ठ')]), encoding='utf-8')
            if name == 'updates':
                updates = parse_updates(en)

    (ROOT / 'assets').mkdir(exist_ok=True)
    # one file per kind of test, so a page loads only the questions it needs
    for k in BANK_KINDS:
        (ROOT / 'assets' / f'bank-{k}.js').write_text('window.BANK=(window.BANK||[]).concat(' + js_data([q for q in bank if q['k'] == k]) + ');\n', encoding='utf-8')
    test_kind = {q['id'].rsplit('-', 1)[0]: q['k'] for q in bank}
    (ROOT / 'mock.html').write_text(mock_page(), encoding='utf-8')
    (ROOT / 'search.html').write_text(search_page(catalog), encoding='utf-8')
    (ROOT / 'hindu.html').write_text(hindu_page(), encoding='utf-8')
    (ROOT / 'revision.html').write_text(revision_page(test_kind), encoding='utf-8')
    where = write_units(notes, bank)
    (ROOT / 'truefalse.html').write_text(truefalse_page(bank, where), encoding='utf-8')
    (ROOT / 'practice.html').write_text(practice_page(), encoding='utf-8')
    (ROOT / 'atlas.html').write_text(atlas_page(), encoding='utf-8')
    (ROOT / 'schemes.html').write_text(schemes_page(), encoding='utf-8')
    (ROOT / 'flashcards.html').write_text(flashcards_page(notes), encoding='utf-8')
    mains.build(types.SimpleNamespace(**globals()))
    (ROOT / 'plan.html').write_text(plan_page(catalog, note_list, ncert), encoding='utf-8')
    (ROOT / 'index.html').write_text(home_page(catalog, note_list, live_months, updates, stats, hi_stats, ncert), encoding='utf-8')
    (ROOT / 'app.html').write_text(app_page(), encoding='utf-8')
    write_offline()
    (ROOT / 'catalog.json').write_text(json.dumps({'total': sum(stats.values()), 'hindi': sum(hi_stats.values()),
                                                   'folders': catalog, 'notes': note_list}, ensure_ascii=False, indent=1), encoding='utf-8')
    print('TOTAL', sum(stats.values()), dict(stats), '| Hindi', sum(hi_stats.values()), dict(hi_stats), '| notes', len(note_list))


def parse_updates(md):
    out, cur = [], None
    for line in md.split('\n'):
        m = re.match(r'### (.+)', line)
        if m:
            cur = {'date': m.group(1).strip(), 'items': []}
            out.append(cur)
        elif cur is not None and line.startswith('- '):
            cur['items'].append(line[2:].strip())
    return out


def build_detail(notes, sub_test, bank):
    """Detailed chapters, data/detail/<notes-id>.md: one page per subject. After each chapter comes a test made of the
    real UPSC questions on it, listed in <notes-id>.pyq. The questions are the ones in data/pyq, so they are not added
    to the bank or to the totals a second time."""
    src, out = ROOT / 'data' / 'detail', ROOT / 'detail'
    real = {q['id']: q for q in bank if q['k'] == 'pyq'}
    res, used = {}, {}
    for meta0, _, _ in notes:
        nid, subject = meta0['id'], meta0.get('subject', '')
        p = src / f'{nid}.md'
        if not p.exists():
            continue
        out.mkdir(exist_ok=True)
        meta, en, hi = read_md_pair(p)
        heads, hheads = notes_md.sections(en), notes_md.sections(hi)
        paper = meta.get('paper', 'gs1')   # csat: a selection of questions, so that the newest papers stay unseen for full tests
        csat = paper == 'csat'
        drills = dict(x.split('=') for x in meta.get('drills', '').split())   # chapter=drill, for the notes that practice.html leaves out
        shared = meta.get('shared')  # a subject whose questions are filed under other subjects: they may appear in two places
        pick = {}
        for ln in (src / f'{nid}.pyq').read_text(encoding='utf-8').splitlines():
            if ln.strip() and not ln.startswith('#'):
                n, ids = ln.split(':')
                pick[int(n)] = [f'pyq-20{x[:2]}-{paper}-{x[3:]}' for x in ids.split()]
        chs, after, total = [], [], 0
        for i, (t, md) in enumerate(heads):
            m, mh = re.match(r'Chapter (\d+): (.+)', t), re.match(r'अध्याय (\d+): (.+)', hheads[i][0])
            if not (m and mh and int(m.group(1)) == int(mh.group(1)) == i + 1):
                raise SystemExit(f'{p}: section {i + 1} must be "## Chapter {i + 1}: ..." and "## अध्याय {i + 1}: ..."')
            n, qs = i + 1, []
            for qid in pick.pop(n, []):
                if qid not in real or (not shared and (qid in used or real[qid]['s'] != subject)):
                    raise SystemExit(f'data/detail/{nid}.pyq: {qid} is ' + (f'already under {used[qid]}' if qid in used else f'not a {subject} question'))
                if not shared:
                    used[qid] = f'{nid} chapter {n}'
                q = dict(real[qid], y=qid[4:8])
                for k in 'skf':
                    q.pop(k, None)
                qs.append(q)
            tid, btn = f'{nid}-ch{n:02d}', ''
            if qs:
                test = {'id': tid, 'title': f'UPSC questions on chapter {n}: {m.group(2)}', 'title_hi': f'अध्याय {n} पर UPSC के प्रश्न: {mh.group(2)}',
                        'desc': f'{len(qs)} real questions from the Prelims papers of 2017 to 2026. They are also in the year-wise papers.',
                        'desc_hi': f'2017 से 2026 के प्रारंभिक परीक्षा प्रश्नपत्रों के {len(qs)} असली प्रश्न। ये वर्षवार प्रश्नपत्रों में भी हैं।',
                        'subject': subject, 'back': f'{nid}.html#s{i}', 'chapter': 1, 'home': '../index.html', 'minutes': max(3, round(len(qs) * (1.5 if csat else 1.2))), 'questions': qs}
                if csat:
                    test.update(mark=2.5, desc=f'{len(qs)} real questions from the CSAT papers of 2017 to 2022. The papers of 2023 to 2026 are not used here, so you can take them whole.',
                                desc_hi=f'2017 से 2022 के CSAT प्रश्नपत्रों के {len(qs)} असली प्रश्न। 2023 से 2026 के प्रश्नपत्र यहाँ नहीं लिए गए, ताकि आप उन्हें पूरा दे सकें।')
                (out / f'{tid}.html').write_text(test_page(test, active='notes'), encoding='utf-8')
                (out / f'{tid}-pdf.html').write_text(answer_page(test, active='notes'), encoding='utf-8')
                total += len(qs)
                btn = (f'<a class="btn pri" href="{tid}.html" data-tid="{tid}">{bi(f"UPSC questions on this chapter ({len(qs)})", f"इस अध्याय पर UPSC के प्रश्न ({len(qs)})")}</a>'
                       f'<a class="btn" href="{tid}-pdf.html">{bi("Answers PDF", "उत्तर PDF")}</a>')
            if nid in NOTE_CODE:
                btn += f'<a class="btn" href="../practice.html#{NOTE_CODE[nid]}{units.b36(n)}">{bi("More practice on this chapter", "इस अध्याय पर और अभ्यास")}</a>'
            elif str(n) in drills:
                btn += f'<a class="btn" href="../csat-questions/csat-drill-{drills[str(n)]}.html">{bi("Practice drill on this topic", "इस विषय का अभ्यास")}</a>'
            after.append(f'<div class="qz noprint" data-rk="detail-{nid}#{n}">{btn}<button class="btn rd" type="button">{bi("Mark chapter as read", "अध्याय पढ़ा हुआ चिह्नित करें")}</button><span class="best"></span></div>')
            chs.append({'n': n, 'title': m.group(2), 'title_hi': mh.group(2), 'sec': i, 'quiz': f'detail/{tid}.html' if qs else '', 'qid': tid if qs else '',
                        'nq': len(qs), 'm': max(10, round(len(md.split()) / 55 / 5) * 5)})
        if pick:
            raise SystemExit(f'data/detail/{nid}.pyq: no such chapter {sorted(pick)}')
        practice = f'<a class="btn" href="../notes/{nid}.html">{bih("Short notes", "संक्षिप्त नोट्स")}</a>'
        for t in sub_test.get(subject, [])[:2]:
            practice += f'<a class="btn" href="../{t["file"]}">{bih("Practise: " + t["title"].split(":")[0], ("अभ्यास: " + t["title_hi"].split(":")[0]) if t["title_hi"] else "")}</a>'
        crumbs = [('index.html', 'Home', 'मुख पृष्ठ'), ('notes/index.html', 'Notes', 'नोट्स')]
        (out / f'{nid}.html').write_text(note_page(meta, en, hi, 1, 'notes', crumbs, practice, after=after) + READ_JS, encoding='utf-8')
        res[nid] = {'file': f'detail/{nid}.html', 'title': meta['title'], 'title_hi': meta['title_hi'], 'desc': meta['desc'], 'desc_hi': meta['desc_hi'], 'sample': csat,
                    'short': meta0.get('title', '').split(':')[0], 'short_hi': meta0.get('title_hi', '').split(':')[0], 'chapters': chs, 'n_q': total}
        print(f'detail/{nid}.html  {len(chs)} chapters, {total} UPSC questions')
    # a subject is checked for forgotten questions once all of its notes pages have detailed chapters
    for subject in {m.get('subject') for m, _, _ in notes}:
        if all(m['id'] in res and not res[m['id']]['sample'] for m, _, _ in notes if m.get('subject') == subject):
            left = [i for i, q in real.items() if q['s'] == subject and i not in used]
            if left:
                raise SystemExit(f'data/detail: {subject} questions not placed in any chapter: {left}')
    if res:
        (out / 'index.html').write_text('<!doctype html><meta http-equiv="refresh" content="0;url=../notes/index.html">', encoding='utf-8')
    return res


def detail_cards(note_list, pre=''):
    ds = [n['detail'] for n in note_list if n.get('detail')]
    if not ds:
        return ''
    return '<div class="nl">' + ''.join(
        f'<a href="{pre}{d["file"]}"><b>{bih(d["title"], d["title_hi"])}</b><span class="d l-en">{E(d["desc"])}</span>'
        f'<span class="d l-hi sub">{E(d["desc_hi"])}</span></a>' for d in ds) + '</div>'


def ncert_quizzes(book, subject, seen):
    """data/ncert-quiz/<book-id>.txt (+ .hi.txt): one 'T: Chapter N: title' topic per chapter -> one test per chapter."""
    p = ROOT / 'data' / 'ncert-quiz' / f"{book['id']}.txt"
    if not p.exists():
        return {}
    meta, qs = parse(p)
    attach_hindi(p, qs)
    by = collections.OrderedDict()
    for q in qs:
        key = re.sub(r'\W+', '', q['q'].lower())
        if key in seen:
            print(f'WARNING duplicate question: {q["id"]} == {seen[key]}', file=sys.stderr)
        seen[key] = q['id']
        by.setdefault(q['t'], []).append(q)
    out = {}
    for idx, (topic, cq) in enumerate(by.items(), 1):
        m = re.match(r'Chapter (\d+)\s*:?\s*(.*)', topic)
        n = int(m.group(1)) if m else idx
        name = m.group(2) if m else topic
        hname = ''
        ht = (cq[0].get('h') or {}).get('t', '')
        mh = re.match(r'अध्याय\s*(\d+)\s*:?\s*(.*)', ht)
        if mh:
            hname = mh.group(2)
        tid = f"{book['id']}-ch{n:02d}"
        out[n] = {'id': tid, 'title': f"Chapter {n} quiz: {name}", 'title_hi': f"अध्याय {n} प्रश्नोत्तरी: {hname}" if hname else '',
                  'desc': f"Class {book['class']}, {book['title']}: {len(cq)} questions on this chapter.",
                  'desc_hi': f"कक्षा {book['class']}, {book['title_hi']}: इस अध्याय पर {len(cq)} प्रश्न।",
                  'subject': subject, 'back': f"../ncert/{book['id']}.html", 'chapter': 1, 'home': '../index.html',
                  'minutes': max(5, round(len(cq) * 1.2)), 'questions': cq}
    return out


def build_ncert(sub_test, bank=None, seen=None, stats=None, hi_stats=None):
    """Chapter-wise NCERT notes: data/ncert/plan.json lists the books; a book is published once its .md exists."""
    src = ROOT / 'data' / 'ncert'
    plan_p = src / 'plan.json'
    if not plan_p.exists():
        return None
    plan = json.loads(plan_p.read_text(encoding='utf-8'))
    subjects = {x['key']: x for x in plan['subjects']}
    out = ROOT / 'ncert'
    out.mkdir(exist_ok=True)
    books = []
    for b in plan['books']:
        b = dict(b)
        md = src / f"{b['id']}.md"
        b['ready'] = md.exists()
        b['chapters'] = 0
        if b['ready']:
            meta, en, hi = read_md_pair(md)
            heads = [line[3:].strip() for line in en.split('\n') if line.startswith('## ')]
            hheads = [line[3:].strip() for line in hi.split('\n') if line.startswith('## ')] if hi else []
            b['chapters'] = len(heads)
            sub_name = subjects[b['subject']]['test_subject']
            quizzes = ncert_quizzes(b, sub_name, seen if seen is not None else {})
            qdir = ROOT / 'ncert-quiz'
            qdir.mkdir(exist_ok=True)
            b['quiz_q'] = 0
            for n, qt in quizzes.items():
                (qdir / f"{qt['id']}.html").write_text(test_page(qt, active='ncert'), encoding='utf-8')
                (qdir / f"{qt['id']}-pdf.html").write_text(answer_page(qt, active='ncert'), encoding='utf-8')
                b['quiz_q'] += len(qt['questions'])
                if bank is not None:
                    for q in qt['questions']:
                        bank.append(dict(q, s=sub_name, k='ncert', f=f"ncert-quiz/{qt['id']}.html"))
                    stats['ncert-quiz'] += len(qt['questions'])
                    hi_stats['ncert-quiz'] += sum(1 for q in qt['questions'] if q.get('h'))
            after, b['chapter_list'] = [], []
            numbered = {int(m.group(1)) for m in (re.match(r'Chapter (\d+)', hd) for hd in heads) if m}
            for i, hd in enumerate(heads):
                m = re.match(r'Chapter (\d+)', hd)
                n = int(m.group(1)) if m else i + 1
                if not m and n in numbered:      # an unnumbered section must not share a real chapter's quiz and read mark
                    n = max(numbered) + 1
                qt = quizzes.get(n)
                rk = f"{b['id']}#{n}"
                bar = (f'<div class="qz noprint" data-rk="{E(rk)}">'
                       + (f'<a class="btn pri" href="../ncert-quiz/{qt["id"]}.html" data-tid="{qt["id"]}">{bi("Take the chapter " + str(n) + " quiz (" + str(len(qt["questions"])) + " questions)", "अध्याय " + str(n) + " की प्रश्नोत्तरी दें (" + str(len(qt["questions"])) + " प्रश्न)")}</a>'
                          f'<a class="btn" href="../ncert-quiz/{qt["id"]}-pdf.html">{bi("Answers PDF", "उत्तर PDF")}</a>' if qt else '')
                       + f'<button class="btn rd" type="button">{bi("Mark chapter as read", "अध्याय पढ़ा हुआ चिह्नित करें")}</button><span class="best"></span></div>')
                after.append(bar)
                b['chapter_list'].append({'n': n, 'title': hd, 'title_hi': re.sub(r'^अध्याय\s*\d+\s*:\s*', '', hheads[i]) if i < len(hheads) else '', 'sec': i, 'quiz': f"ncert-quiz/{qt['id']}.html" if qt else '', 'qid': qt['id'] if qt else ''})
            if (ROOT / 'ncert-quiz').exists() and not (ROOT / 'ncert-quiz' / 'index.html').exists():
                (ROOT / 'ncert-quiz' / 'index.html').write_text('<!doctype html><meta http-equiv="refresh" content="0;url=../ncert/index.html">', encoding='utf-8')
            meta.setdefault('title', f"Class {b['class']}: {b['title']}")
            meta.setdefault('title_hi', f"कक्षा {b['class']}: {b['title_hi']}")
            sub = subjects[b['subject']]
            practice = ''
            for t in sub_test.get(sub['test_subject'], [])[:2]:
                practice += f'<a class="btn pri" href="../{t["file"]}">{bih("Practise: " + t["title"].split(":")[0], ("अभ्यास: " + t["title_hi"].split(":")[0]) if t["title_hi"] else "")}</a>'
            crumbs = [('index.html', 'Home', 'मुख पृष्ठ'), ('ncert/index.html', 'NCERT notes', 'NCERT नोट्स')]
            (out / f"{b['id']}.html").write_text(note_page(meta, en, hi, 1, 'ncert', crumbs, practice, after=after) + READ_JS, encoding='utf-8')
        books.append(b)
    (out / 'index.html').write_text(ncert_index(plan['subjects'], books), encoding='utf-8')
    return {'books': books, 'ready': sum(b['ready'] for b in books), 'total': len(books),
            'chapters': sum(b['chapters'] for b in books)}


def ncert_index(subjects, books):
    ready = sum(b['ready'] for b in books)
    chapters = sum(b['chapters'] for b in books)
    body = ''
    for sub in subjects:
        rows = ''
        for b in [x for x in books if x['subject'] == sub['key']]:
            tier = bi('Read first', 'पहले पढ़ें') if b['tier'] == 'first' else bi('If time allows', 'समय हो तो')
            if b['ready']:
                qq = b.get('quiz_q', 0)
                status = (f'<span class="ds">{bi(str(b["chapters"]) + " chapters" + (f", {qq} quiz questions" if qq else ""), str(b["chapters"]) + " अध्याय" + (f", {qq} प्रश्नोत्तरी प्रश्न" if qq else ""))}</span>')
                act = f'<a class="btn pri" href="{b["id"]}.html"><span class="l-en">Read</span><span class="l-hi">पढ़ें</span></a>'
                name = f'<a class="nm" href="{b["id"]}.html">{bih("Class " + str(b["class"]) + ": " + b["title"], "कक्षा " + str(b["class"]) + ": " + b["title_hi"])}</a>'
                bub = '<span class="bub done" aria-hidden="true"></span>'
            else:
                status = f'<span class="ds">{bi("Coming soon", "जल्द आ रहा है")}</span>'
                act = ''
                name = f'<span class="nm">{bih("Class " + str(b["class"]) + ": " + b["title"], "कक्षा " + str(b["class"]) + ": " + b["title_hi"])}</span>'
                bub = '<span class="bub" aria-hidden="true"></span>'
            rows += (f'<div class="tr">{bub}<div>{name}<div class="ds">{tier} · {status}</div></div>'
                     f'<div class="acts">{act}</div></div>')
        body += f'<section class="sec"><h2>{bih(sub["name"], sub["name_hi"])}</h2><div class="tl">{rows}</div></section>'
    lede = bi(f'Chapter-by-chapter short notes on the NCERT books that matter for Prelims. Start with the "Read first" books, then the rest. {ready} of {len(books)} books ready so far ({chapters} chapters); new books are added one subject at a time.',
              f'प्रारंभिक परीक्षा के लिए ज़रूरी NCERT पुस्तकों के अध्यायवार संक्षिप्त नोट्स। "पहले पढ़ें" वाली पुस्तकों से शुरू करें, फिर बाक़ी। अब तक {len(books)} में से {ready} पुस्तकें तैयार ({chapters} अध्याय); नई पुस्तकें एक-एक विषय करके जोड़ी जा रही हैं।')
    html_ = ('<main class="page"><div class="crumb"><a href="../index.html"><span class="l-en">Home</span><span class="l-hi">मुख पृष्ठ</span></a></div>'
             '<h1><span class="l-en">NCERT chapter-wise notes</span><span class="l-hi sub">NCERT अध्यायवार नोट्स</span></h1>'
             f'<p class="lede">{lede}</p>'
             '<p class="sub">' + bi('These notes are a revision aid written in our own words. Read the book itself first: free PDFs are on ncert.nic.in (links on the PYQ & NCERT page).',
                                    'ये नोट्स दोहराव के लिए अपने शब्दों में लिखे गए हैं। पहले पुस्तक स्वयं पढ़ें: मुफ़्त PDF ncert.nic.in पर हैं (लिंक PYQ और NCERT पृष्ठ पर)।') + '</p>'
             + body + '</main>')
    return shell('NCERT chapter-wise notes', html_, depth=1, active='ncert')


def detail_line(note_list):
    ds = [n['detail'] for n in note_list if n.get('detail')]
    return ''.join(f'<p class="sub" style="margin-top:12px"><a href="{d["file"]}"><b>{bi(d["title"], d["title_hi"])}</b></a> · '
                   + bi(f'with {d["n_q"]} real UPSC questions placed chapter by chapter', f'{d["n_q"]} असली UPSC प्रश्न अध्यायवार') + '</p>' for d in ds)


def ncert_line(ncert):
    if not ncert:
        return ''
    return (f'<p class="sub" style="margin-top:12px"><a href="ncert/index.html"><b>{bi("NCERT chapter-wise notes", "NCERT अध्यायवार नोट्स")}</b></a> · '
            + bi(f'{ncert["ready"]} of {ncert["total"]} books ready, {ncert["chapters"]} chapters', f'{ncert["total"]} में से {ncert["ready"]} पुस्तकें तैयार, {ncert["chapters"]} अध्याय') + '</p>')


GROUP_HI = {'GS Paper I': 'सामान्य अध्ययन प्रश्नपत्र I', 'Current affairs': 'करेंट अफेयर्स', 'CSAT': 'CSAT (प्रश्नपत्र II)'}


def notes_index(note_list):
    groups = collections.OrderedDict()
    for n in note_list:
        groups.setdefault(n['group'], []).append(n)
    body = ''
    for g, ns in groups.items():
        body += f'<section class="sec"><h2>{bih(g, GROUP_HI.get(g, ""))}</h2><div class="nl">' + ''.join(
            f'<a href="{n["id"]}.html"><b>{bih(n["title"], n["title_hi"])}</b><span class="d l-en">{E(n["desc"])}</span>'
            f'<span class="d l-hi sub">{E(n["desc_hi"])}</span></a>' for n in ns) + '</div></section>'
    cards = detail_cards(note_list, '../')
    if cards:
        body = (f'<section class="sec"><h2>{bih("Detailed chapters", "विस्तृत अध्याय")}</h2><p class="sub">'
                + bi('Learn the subject here first. After each chapter, answer the real UPSC questions on it.',
                     'विषय पहले यहाँ सीखें। हर अध्याय के बाद उस पर UPSC के असली प्रश्न हल करें।') + f'</p>{cards}</section>') + body
    html_ = ('<main class="page"><div class="crumb"><a href="../index.html"><span class="l-en">Home</span><span class="l-hi">मुख पृष्ठ</span></a></div>'
             '<h1><span class="l-en">Notes and mind maps</span><span class="l-hi sub">नोट्स और माइंड मैप</span></h1>'
             '<p class="lede"><span class="l-en">Detailed chapters to learn a subject, and one short page per subject to revise it: the facts UPSC keeps returning to, tables to compare, and mind maps to recall a topic at a glance. Each page links to its practice test.</span>'
             '<span class="l-hi sub">विषय सीखने के लिए विस्तृत अध्याय, और दोहराने के लिए हर विषय का एक संक्षिप्त पृष्ठ: वे तथ्य जिन पर UPSC बार-बार लौटता है, तुलना के लिए तालिकाएँ, और एक नज़र में विषय याद करने के लिए माइंड मैप। हर पृष्ठ अपने अभ्यास टेस्ट से जुड़ा है।</span></p>'
             + body + '</main>')
    return shell('Notes and mind maps', html_, depth=1, active='notes')


def mock_page():
    js = ("(function(){var Q=" + json.dumps(MOCK_QUOTAS) + ",B=window.BANK,pick=[],used={};"
          "function sh(a){for(var i=a.length-1;i>0;i--){var j=Math.floor(Math.random()*(i+1));var t=a[i];a[i]=a[j];a[j]=t;}return a;}"
          "var sv=null;try{sv=JSON.parse(localStorage.getItem('upsc:mock'))}catch(e){}"
          "if(sv&&!sv.done&&sv.qids){var M={};B.forEach(function(q){M[q.id]=q});pick=sv.qids.map(function(id){return M[id]}).filter(Boolean);if(pick.length!==sv.qids.length)pick=[];}"
          "if(!pick.length){sh(B);Object.keys(Q).forEach(function(s){var n=Q[s];B.forEach(function(q){if(n>0&&q.s===s&&!used[q.id]){pick.push(q);used[q.id]=1;n--;}});});"
          "B.forEach(function(q){if(pick.length<100&&!used[q.id]){pick.push(q);used[q.id]=1;}});}"
          "var T={id:'mock',title:'Random full-length mock (100 Qs)',title_hi:'यादृच्छिक पूर्ण-लंबाई मॉक (100 प्रश्न)',"
          "desc:'Drawn at random from the whole GS bank in UPSC-like proportions. Reload the page for a new set.',"
          "desc_hi:'पूरे सामान्य अध्ययन बैंक से UPSC जैसे अनुपात में यादृच्छिक रूप से चुने गए। नए सेट के लिए पेज रीलोड करें।',home:'index.html',minutes:120,questions:pick};"
          "UPSC.start(T);})();")
    # not from the real papers, the fixed mocks or CSAT: those are taken as whole papers
    body = ('<div id="app"></div>' + ''.join(f'<script src="assets/bank-{k}.js"></script>' for k in BANK_KINDS[:5]) + '<script>' + tool_js('engine.js') + '</script><script>' + js + '</script>')
    return shell('Random UPSC mock', body, depth=0, active='', lang_toggle=False)


# pages that can be saved for use without internet, in the groups shown on app.html
PACKS = [
    ('core', 'Main pages, revision, flashcards and the question bank', 'मुख्य पृष्ठ, दोहराव, फ़्लैशकार्ड और प्रश्न बैंक', ['', 'assets']),
    ('notes', 'Notes: short and detailed', 'नोट्स: संक्षिप्त और विस्तृत', ['notes', 'detail']),
    ('ncert', 'NCERT notes and chapter quizzes', 'NCERT नोट्स और अध्याय क्विज़', ['ncert', 'ncert-quiz']),
    ('gs', 'Subject tests and map tests', 'विषय टेस्ट और मानचित्र टेस्ट', ['other-questions', 'map-practice']),
    ('ca', 'Current affairs and CA live', 'करेंट अफेयर्स और CA लाइव', ['current-affairs-questions', 'ca-live']),
    ('pyq', 'Solved UPSC papers', 'हल किए UPSC प्रश्नपत्र', ['pyq-papers']),
    ('mock', 'GS mocks and CSAT', 'GS मॉक और CSAT', ['mock-tests', 'csat-questions']),
    ('mains', 'Mains: papers, outlines and answer writing', 'मुख्य परीक्षा: प्रश्नपत्र, रूपरेखाएँ और उत्तर लेखन', ['mains'])]


def write_offline():
    """manifest.webmanifest, sw.js and assets/offline.json: every page of each group with a short hash, so app.html
    fetches only what is new. Printable -pdf pages are left out."""
    packs = []
    for pid, en, hi, dirs in PACKS:
        files, size, disk = {}, 0, 0
        for d in dirs:
            for f in sorted((ROOT / d).glob('*')):
                if f.suffix not in ('.html', '.js', '.png') or f.stem.endswith('-pdf') or (d == '' and f.name == 'sw.js'):
                    continue
                raw = f.read_bytes()
                files[(d + '/' if d else '') + f.name] = hashlib.sha1(raw).hexdigest()[:8]
                size += len(zlib.compress(raw, 1)) * .88   # close to what the server sends
                disk += len(raw)
        packs.append({'id': pid, 'en': en, 'hi': hi, 'kb': round(size / 1000), 'disk': round(disk / 1000), 'f': files})
    (ROOT / 'assets' / 'offline.json').write_text(json.dumps({'packs': packs}, ensure_ascii=False, separators=(',', ':')) + '\n', encoding='utf-8')
    (ROOT / 'sw.js').write_text((TOOLS / 'sw.js').read_text(encoding='utf-8'), encoding='utf-8')
    icon = lambda n, size, purpose='any': {'src': f'assets/{n}.png', 'sizes': f'{size}x{size}', 'type': 'image/png', 'purpose': purpose}
    man = {'name': 'UPSC Prelims 2027', 'short_name': 'UPSC 2027', 'description': 'Bilingual UPSC Prelims 2027 practice, notes and revision.',
           'id': '/upsc/', 'start_url': './index.html', 'scope': './', 'display': 'standalone', 'background_color': '#F3F5FA', 'theme_color': '#2348C9',
           'icons': [icon('icon-192', 192), icon('icon-512', 512), icon('icon-mask-512', 512, 'maskable')],
           'shortcuts': [{'name': n, 'url': './' + u} for n, u in (("Today's tasks", 'plan.html'), ('Revision', 'revision.html'), ('CA live', 'ca-live/index.html'))]}
    (ROOT / 'manifest.webmanifest').write_text(json.dumps(man, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')


def app_page():
    h = lambda en, hi: f'<h2>{bih(en, hi)}</h2>'
    p = lambda en, hi, cls='sub': f'<p class="{cls}">{bi(en, hi)}</p>'
    li = lambda en, hi: f'<li>{bi(en, hi)}</li>'
    body = ('<main class="page ap"><div class="crumb"><a href="index.html"><span class="l-en">Home</span><span class="l-hi">मुख पृष्ठ</span></a></div>'
            f'<h1>{bih("Backup, and use without internet", "बैकअप, और बिना इंटरनेट इस्तेमाल")}</h1>'
            + p('Keep your scores safe, open the site where there is no signal, and put it on your phone like an app.',
                'अपने अंक सुरक्षित रखें, जहाँ सिग्नल न हो वहाँ भी साइट खोलें, और इसे फ़ोन पर ऐप की तरह रखें।', 'lede')
            + '<section class="sec">' + h('Back up your progress', 'अपनी प्रगति का बैकअप लें')
            + p('Your scores, mistakes, bookmarks and ticks are kept only in this browser. If you clear its data, change your phone or lose it, they are gone. Save a backup file every week or two. The same file moves your progress to another phone or computer.',
                'आपके अंक, गलतियाँ, बुकमार्क और टिक केवल इसी ब्राउज़र में रहते हैं। ब्राउज़र का डेटा मिटाने, फ़ोन बदलने या खोने पर ये चले जाएँगे। हर एक-दो सप्ताह में बैकअप फ़ाइल बनाएँ। यही फ़ाइल आपकी प्रगति दूसरे फ़ोन या कंप्यूटर पर ले जाती है।')
            + '<div id="have"></div><div class="row"><button class="btn pri" id="bk">' + bih('Save a backup file', 'बैकअप फ़ाइल बनाएँ') + '</button>'
            + '<button class="btn" id="sh" hidden>' + bih('Send it to yourself', 'ख़ुद को भेजें') + '</button>'
            + '<label class="btn" for="rf">' + bih('Restore from a file', 'फ़ाइल से वापस लाएँ') + '</label><input type="file" id="rf" class="vh" accept=".txt,.json,text/plain,application/json"></div>'
            + '<div id="bmsg"></div><div id="cmp"></div></section>'
            + '<section class="sec">' + h('Save pages for use without internet', 'बिना इंटरनेट के लिए पृष्ठ सहेजें')
            + p('Every page you open is kept on this device and opens again without internet. To have pages you have not opened yet, save them here on Wi-Fi. Come back once a week and tap Update for new current affairs sets.',
                'आप जो भी पृष्ठ खोलते हैं वह इस डिवाइस पर रहता है और बिना इंटरनेट फिर खुलता है। जो पृष्ठ अभी नहीं खोले, उन्हें Wi-Fi पर यहाँ सहेजें। नए करेंट अफेयर्स सेट के लिए सप्ताह में एक बार आकर अपडेट दबाएँ।')
            + '<div class="row"><button class="btn pri" id="all"></button></div><p class="sub" id="disk"></p><div id="pbar" class="pgbar" hidden><i></i></div><p class="sub" id="ptxt" role="status"></p><div id="msg"></div>'
            + '<div class="tl" id="packs"></div>'
            + p('Printable PDF pages, The Hindu and links to other websites still need internet.', 'छापने वाले PDF पृष्ठ, द हिंदू और दूसरी वेबसाइटों के लिंक के लिए इंटरनेट चाहिए।') + '</section>'
            + '<section class="sec">' + h('Put it on your phone like an app', 'फ़ोन पर ऐप की तरह रखें') + '<div id="inst"></div><div id="how"><ul class="howto">'
            + li('Android, Chrome: tap the three dots at the top, then “Add to Home screen” or “Install app”. Your scores come along.',
                 'Android, Chrome: ऊपर तीन बिंदु दबाएँ, फिर “Add to Home screen” या “Install app”। आपके अंक साथ रहते हैं।')
            + li('iPhone, Safari: tap the Share button, then “Add to Home Screen”. The app keeps its own scores and starts empty, so save a backup file in Safari first and restore it in the app.',
                 'iPhone, Safari: Share बटन दबाएँ, फिर “Add to Home Screen”। ऐप अपने अंक अलग रखता है और ख़ाली शुरू होता है, इसलिए पहले Safari में बैकअप फ़ाइल बनाएँ और उसे ऐप में वापस लाएँ।'.replace('ख़ाली', 'खाली'))
            + li('On an iPhone, Safari may delete a site’s saved scores when you do not open it for seven days. The installed app does not have this problem.',
                 'iPhone पर सात दिन तक साइट न खोलने पर Safari उसके सहेजे अंक मिटा सकता है। इंस्टॉल किए ऐप में यह समस्या नहीं है।')
            + '</ul></div></section></main><script>' + tool_js('app.js') + '</script>')
    return shell('Backup, and use without internet', body, depth=0, active='', desc='Back up your scores, save pages for use without internet and install the site as an app.')


def hindu_page():
    """The Hindu: links to The Hindu's own sign-in/e-paper pages and a date-wise daily analysis archive.
    Daily entries live in assets/hindu-days.js (var EDITORIALS=[...]), written in our own words only:
    never the paper's PDF or copied article text. tools/hindu.js renders them."""
    def p(en, hi):
        return f'<p>{bi(en, hi)}</p>'
    def li(en, hi):
        return f'<li>{bi(en, hi)}</li>'
    body = ('<main class="page hd"><div class="crumb"><a href="index.html"><span class="l-en">Home</span><span class="l-hi">मुख पृष्ठ</span></a></div>'
            f'<h1>{bih("The Hindu, read for Prelims", "द हिंदू, प्रारंभिक परीक्षा के लिए")}</h1>'
            f'<p class="lede">{bi("Sign in on The Hindu's own site to read the day's paper, then use the date-wise analysis below to revise what UPSC can ask.", "द हिंदू की अपनी साइट पर साइन इन करके दिन का अख़बार पढ़ें, फिर नीचे के तिथिवार विश्लेषण से वह दोहराएँ जो UPSC पूछ सकता है।")}</p>'
            '<div class="card" style="margin:16px 0">'
            f'<h2>{bih("Sign in and read today's paper", "साइन इन करें और आज का अख़बार पढ़ें")}</h2>'
            + p("This opens The Hindu's own e-paper reader. Sign in there with your subscription; this site never sees or stores your login.",
                "यह द हिंदू का अपना ई-पेपर रीडर खोलता है। वहाँ अपनी सदस्यता से साइन इन करें; यह साइट आपका लॉगिन न देखती है, न सहेजती है।") +
            '<div class="row" style="margin-top:12px;gap:10px;flex-wrap:wrap">'
            f'<a class="btn pri" href="https://epaper.thehindu.com/reader" target="_blank" rel="noopener">{bi("Sign in to the e-paper", "ई-पेपर में साइन इन करें")}</a>'
            f'<a class="btn" href="https://www.thehindu.com/opinion/editorial/" target="_blank" rel="noopener">{bi("Editorials", "संपादकीय")}</a>'
            f'<a class="btn" href="https://www.thehindu.com/" target="_blank" rel="noopener">{bi("Website", "वेबसाइट")}</a></div>'
            + '<p class="small muted" style="margin-top:12px">' + bi("The e-paper is The Hindu's paid, copyrighted content, so this site links to it and never hosts the PDF.",
                "ई-पेपर द हिंदू की सशुल्क, कॉपीराइट सामग्री है, इसलिए यह साइट केवल उसका लिंक देती है और पीडीएफ़ कभी होस्ट नहीं करती।") + '</p></div>'
            f'<h2>{bih("How to read it for Prelims in 30 minutes", "30 मिनट में प्रारंभिक परीक्षा के लिए कैसे पढ़ें")}</h2><ol>'
            + li("Skip political drama, crime, city news and opinion about parties.", "राजनीतिक नाटक, अपराध, शहर की खबरें और दलों पर राय छोड़ें।")
            + li("Read new laws, judgments, schemes, reports and indices, RBI decisions, places, species and defence exercises in the news.", "नए कानून, निर्णय, योजनाएँ, रिपोर्ट और सूचकांक, आरबीआई के फ़ैसले, चर्चित स्थान, प्रजातियाँ और रक्षा अभ्यास पढ़ें।")
            + li("For each item ask the Prelims question: which article, which ministry, which body, where on the map.", "हर खबर पर प्रारंभिक प्रश्न पूछें: कौन सा अनुच्छेद, कौन सा मंत्रालय, कौन सी संस्था, नक्शे पर कहाँ।")
            + li("Link it to a static concept, then write one line in a single notebook and revise it every Sunday.", "उसे किसी स्थिर अवधारणा से जोड़ें, फिर एक ही नोटबुक में एक पंक्ति लिखें और हर रविवार दोहराएँ।")
            + '</ol>'
            f'<h2 id="eds-h">{bih("Daily analysis, date-wise", "दैनिक विश्लेषण, तिथि अनुसार")}</h2>'
            + '<p class="muted">' + bi("One entry per day, newest first: Prelims news by GS subject, the editorials' key points, and 3 to 5 practice questions with answers. Written in our own words from the day's paper.",
                "हर दिन की एक प्रविष्टि, नवीनतम सबसे ऊपर: जीएस विषयवार प्रारंभिक परीक्षा की खबरें, संपादकीयों के मुख्य बिंदु, और उत्तर सहित 3 से 5 अभ्यास प्रश्न। दिन के अख़बार से हमारे अपने शब्दों में।") + '</p>'
            '<div id="eds"></div></main>'
            '<style>.hd #eds details{background:var(--card);border:1px solid var(--line);border-radius:var(--r);padding:0 18px;margin:10px 0}'
            '.hd #eds details[open]{padding-bottom:14px}.hd #eds summary{cursor:pointer;padding:14px 0;font-weight:600}'
            '.hd #eds .qcard-a details{border:0;padding:0;margin:6px 0}.hd #eds h3{margin:18px 0 6px}.hd #eds .tag{margin-right:6px}</style>')
    cfg = "<script>window.HINDU_CLS={en:'l-en',hi:'l-hi sub',card:'card',pill:'tag',lead:'lede',muted:'muted',small:'small',list:'',row:'row'};</script>"
    return shell('The Hindu: daily analysis', body, depth=0, active='hindu',
                 scripts=cfg + '<script src="assets/hindu-days.js"></script><script>' + tool_js('hindu.js') + '</script>')


def search_page(catalog):
    subjects = sorted({t['subject'] for c in catalog for t in c['tests']})
    opts = ''.join(f'<option value="{E(s)}">{E(s)}</option>' for s in subjects)
    body = ('<main class="page"><div class="crumb"><a href="index.html"><span class="l-en">Home</span><span class="l-hi">मुख पृष्ठ</span></a></div>'
            '<h1><span class="l-en">Search every question</span><span class="l-hi sub">हर प्रश्न में खोजें</span></h1>'
            '<p class="lede"><span class="l-en">Look up any topic across all tests, in English or Hindi. Open the answer only after you have thought about it.</span>'
            '<span class="l-hi sub">सभी टेस्ट में किसी भी विषय को अंग्रेज़ी या हिन्दी में खोजें। उत्तर तभी खोलें जब आप स्वयं सोच लें।</span></p>'
            '<div class="toolbar"><input type="search" id="q" placeholder="Try: Ramsar, Article 356, inflation, गुप्त" aria-label="Search">'
            f'<select id="sub" aria-label="Subject"><option value="">All subjects / सभी विषय</option>{opts}</select>'
            '<label class="small"><input type="checkbox" id="ans"> <span class="l-en">Show answers</span><span class="l-hi">उत्तर दिखाएँ</span></label></div>'
            '<p class="small muted" id="cnt"></p><div id="res"></div><div class="pager" id="pg"></div></main>')
    return shell('Search questions', body, depth=0, active='search',
                 scripts='<script>window.BANKS=' + json.dumps(['assets/bank-%s.js' % k for k in BANK_KINDS]) + '</script><script>' + tool_js('search.js') + '</script>')


def revision_page(test_kind):
    body = ('<main class="page" id="rv-top"><div class="crumb"><a href="index.html"><span class="l-en">Home</span><span class="l-hi">मुख पृष्ठ</span></a></div>'
            '<h1><span class="l-en">Revision: your mistakes and bookmarks</span><span class="l-hi sub">दोहराव: आपकी गलतियाँ और बुकमार्क</span></h1>'
            '<p class="lede">' + bi('Every question you answer wrongly in any test lands here and returns the next day. Each time you get it right on the day it is due, it returns after a longer gap: 3 days, then 7, then 21. One more right answer and it leaves the list.',
                                    'किसी भी टेस्ट में गलत हुआ हर प्रश्न यहाँ आता है और अगले दिन लौटता है। नियत दिन पर सही करने पर वह हर बार लंबे अंतर के बाद लौटता है: 3 दिन, फिर 7, फिर 21। उसके बाद एक बार और सही करने पर वह सूची से हट जाता है।') + '</p>'
            '<p><a class="btn" href="flashcards.html">' + bih('Flashcards from the notes', 'नोट्स से बने फ़्लैशकार्ड') + '</a> <a class="btn" href="practice.html">' + bih('Weakest chapters', 'सबसे कमज़ोर अध्याय') + '</a></p>'
            '<div class="filters" id="tabs"></div><div class="row" id="acts" style="margin:8px 0 4px"></div><div id="list"></div></main><div id="app"></div>')
    return shell('Revision', body, depth=0, active='rev',
                 scripts='<script>(function(){var K=' + js_data(test_kind) + ',need={};function g(k){try{return JSON.parse(localStorage.getItem(k))||{}}catch(e){return{}}}'
                         'function add(id){var k=K[id.replace(/-[0-9]+$/,"")];if(k)need[k]=1}'
                         'Object.keys(g("upsc-wrong")).concat(Object.keys(g("upsc-bm")),g("upsc:revision-due").qids||[],g("upsc:revision-wrong").qids||[],g("upsc:revision-bm").qids||[]).forEach(add);'
                         'Object.keys(need).forEach(function(k){document.write("<script src=\\"assets/bank-"+k+".js\\"><\\/script>")})})()</script><script>' + tool_js('engine.js') + '</script><script>' + tool_js('revision.js') + '</script>')


def write_units(notes, bank):
    """assets/units.js: the chapters of the detailed notes and, for every test, the chapter and the answer of each question
    (two characters and one character per question, so the file stays small). Read by tools/practice.js."""
    code = NOTE_CODE
    texts, known, also, sets = {}, {}, {}, []
    real = [q['id'] for q in bank if q['k'] == 'pyq']
    # notes whose questions are filed under other subjects come last, so a question keeps its own subject's chapter first
    pages = [(m['id'], *read_md_pair(ROOT / 'data' / 'detail' / f"{m['id']}.md")) for m, _, _ in notes if m['id'] in code and (ROOT / 'data' / 'detail' / f"{m['id']}.md").exists()]
    for nid, meta, en, hi in sorted(pages, key=lambda x: bool(x[1].get('shared'))):
        heads, hheads, asked = notes_md.sections(en), notes_md.sections(hi), collections.defaultdict(list)
        for ln in (ROOT / 'data' / 'detail' / f'{nid}.pyq').read_text(encoding='utf-8').splitlines():
            if ln.strip() and not ln.startswith('#'):
                n, ids = ln.split(':')
                asked[int(n)] = [f'pyq-20{x[:2]}-gs1-{x[3:]}' for x in ids.split()]
        chs = []
        for i, (t, md) in enumerate(heads):
            name = t.split(': ', 1)[1]
            texts[nid, i + 1] = f'{name} {name} {name} {md}'
            for qid in asked[i + 1]:
                if qid in known:
                    also.setdefault(code[nid] + units.b36(i + 1), []).append(qid)
                known.setdefault(qid, []).append((nid, i + 1))
            chs.append([name, hheads[i][0].split(': ', 1)[1], len(asked[i + 1]), len({q[4:8] for q in asked[i + 1]})])
        short = next(m for m, _, _ in notes if m['id'] == nid)
        if nid == 'ca-revision':   # its detailed chapters cover world affairs; the short notes have another name
            short = {'title': meta['title'].split(' in detail')[0], 'title_hi': meta['title_hi'].split(' विस्तार से')[0]}
        sets.append({'c': code[nid], 't': short['title'].split(':')[0], 'th': short['title_hi'].split(':')[0], 'f': f'detail/{nid}.html', 'ch': chs})
    order = [m['id'] for m, _, _ in notes]
    sets.sort(key=lambda x: order.index(units.CODES[x['c']]))
    where = units.assign(texts, known, bank, ROOT / 'data' / 'units.txt')
    tests, two = {}, {}
    for q in bank:
        if q['s'] == 'CSAT':
            continue
        t, n = q['id'].rsplit('-', 1)
        x = tests.setdefault(t, [q['k'], [], []])
        if int(n) != len(x[1]) + 1:
            raise SystemExit(f'units: {q["id"]} is out of order')
        u = where.get(q['id'])
        x[1].append(code[u[0]] + units.b36(u[1]) if u else '--')
        x[2].append('x' if q.get('x') else 'abcd'[q['a']])
        if 'b' in q:
            two[q['id']] = q['b']
    data = {'sets': sets, 'tests': {t: [k, ''.join(u), ''.join(a)] for t, (k, u, a) in tests.items()}, 'also': also, 'two': two}
    (ROOT / 'assets' / 'units.js').write_text('window.UNITS=' + js_data(data) + ';\n', encoding='utf-8')
    total = sum(len(x[1]) for x in tests.values())
    print(f'practice by chapter: {len(where)} of {total} questions in {len(texts)} chapters')
    return where


def truefalse_page(bank, where):
    """truefalse.html, assets/tf.js and one assets/tf-<letter>.js per subject (see tools/truefalse.py)"""
    files, index, left = truefalse.make(bank, {k: NOTE_CODE[u[0]] + units.b36(u[1]) for k, u in where.items() if u})
    for x in left.pop('DISAGREE', []):
        print('WARNING: answer and explanation disagree about a statement:', x)
    for c, qs in files.items():
        (ROOT / 'assets' / f'tf-{c}.js').write_text(f'(window.TFD=window.TFD||{{}}).{c}=' + js_data(qs) + ';\n', encoding='utf-8')
    (ROOT / 'assets' / 'tf.js').write_text('window.TF=' + js_data(index) + ';\n', encoding='utf-8')
    n = sum(len(q['t']) for qs in files.values() for q in qs)
    print('true-or-false statements', n, 'left out', {k: len(v) for k, v in left.items() if k != 'no list'})
    n = n // 100 * 100
    body = ('<main class="page"><div class="crumb"><a href="index.html"><span class="l-en">Home</span><span class="l-hi">मुख पृष्ठ</span></a> <span class="muted">/</span> '
            '<a href="practice.html"><span class="l-en">By chapter</span><span class="l-hi">अध्याय अभ्यास</span></a></div>'
            f'<h1>{bih("Right or wrong?", "सही या गलत?")}</h1>'
            '<p class="lede">' + bi(f'Most UPSC questions are lists of statements, so one doubtful statement can cost the whole question. Here you judge {n:,} statements from this site one at a time. Those you get wrong come back after 1, 3, 7 and 21 days.',
                                    f'UPSC के अधिकतर प्रश्न कथनों की सूची होते हैं, इसलिए एक संदिग्ध कथन पूरे प्रश्न के अंक ले सकता है। यहाँ आप इस साइट के {n:,} कथनों को एक-एक करके जाँचते हैं। जो गलत हों वे 1, 3, 7 और 21 दिन बाद फिर आते हैं।') + '</p>'
            '<div id="tf" aria-live="polite"></div>'
            '<p class="kbd noprint">' + bi('Keys: 1 = right, 2 = wrong, Enter = next.', 'कुंजियाँ: 1 = सही, 2 = गलत, Enter = अगला।') + '</p></main>'
            '<style>.tf-on .lede{display:none}#tf .filters{margin:8px 0}#tf .pgbar{height:8px;background:var(--line);border-radius:99px;overflow:hidden}#tf .pgbar i{display:block;height:100%;background:var(--brand)}'
            '.tf-c{padding:18px 20px;max-width:820px}.tf-s{color:var(--muted);margin:6px 0;max-width:72ch}.tf-x{font-size:1.18rem;font-weight:600;line-height:1.5;margin:8px 0 12px}.tf-q{margin:12px 0 8px}'
            '.tf-b{display:flex;flex-wrap:wrap;gap:10px;margin-top:12px}.tf-b [data-a]{min-width:130px;min-height:48px;font-size:1.05rem}'
            '.tf-r{border-radius:var(--rs);padding:12px 14px;background:var(--badbg)}.tf-r.ok{background:var(--okbg)}.tf-r p{margin:6px 0 0}'
            '#tf details ul,.tf-l{padding-left:18px}#tf details li,.tf-l li{margin:10px 0}</style>')
    return shell('Right or wrong?', body, depth=0, active='prac',
                 scripts='<script src="assets/units.js"></script><script src="assets/tf.js"></script><script>' + tool_js('truefalse.js') + '</script>')


def practice_page():
    body = ('<main class="page" id="pr-top"><div class="crumb"><a href="index.html"><span class="l-en">Home</span><span class="l-hi">मुख पृष्ठ</span></a></div>'
            f'<h1>{bih("Practise by chapter", "अध्याय से अभ्यास")}</h1>'
            '<p class="lede">' + bi('Every question on this site, sorted by the chapters of the detailed notes. See which chapters cost you marks, read them, then practise only those.',
                                    'इस साइट का हर प्रश्न, विस्तृत नोट्स के अध्यायों के अनुसार। देखें कि किन अध्यायों में आपके अंक कट रहे हैं, उन्हें पढ़ें, फिर केवल उन्हीं का अभ्यास करें।') + '</p>'
            '<p><a class="btn" href="truefalse.html">' + bih('Right or wrong? One statement at a time', 'सही या गलत? एक-एक कथन') + '</a></p>'
            '<div id="pr"></div></main><p class="page" id="pr-wait" hidden role="status">' + bi('Loading the questions…', 'प्रश्न लोड हो रहे हैं…') + '</p><div id="app"></div>'
            '<style>.pr-set{border:1px solid var(--line);border-radius:12px;background:var(--card);margin:10px 0;padding:0 16px}.pr-set[open]{padding-bottom:16px}'
            '.pr-set>summary{cursor:pointer;padding:14px 0;display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline}.pr-set>summary::before{content:"+";font-weight:700;color:var(--brand);width:14px}'
            '.pr-set[open]>summary::before{content:"\\2212"}.pr-set>summary::-webkit-details-marker{display:none}#pr .filters{margin:8px 0}</style>')
    return shell('Practise by chapter', body, depth=0, active='prac',
                 scripts='<script src="assets/units.js"></script><script>' + tool_js('engine.js') + '</script><script>' + tool_js('practice.js') + '</script>')


def atlas_page():
    maps = atlas.make()
    for m in maps:
        (ROOT / 'assets' / f'atlas-{m["id"]}.js').write_text(f'(window.ATLAS=window.ATLAS||{{}}).{m["id"]}=' + js_data(m) + ';\n', encoding='utf-8')
    n = [sum(len(L['items']) for L in m['layers']) for m in maps]
    print('atlas', n)
    body = ('<main class="page at"><div class="crumb"><a href="index.html"><span class="l-en">Home</span><span class="l-hi">मुख पृष्ठ</span></a> <span class="muted">/</span> '
            '<a href="map-practice/index.html"><span class="l-en">Maps</span><span class="l-hi">मानचित्र</span></a></div>'
            f'<h1>{bih("Map atlas and quiz", "मानचित्र एटलस और क्विज़")}</h1>'
            '<p class="lede">' + bi(f'{n[0]} places in India and {n[1]} in the world, each with the facts worth remembering. Learn a layer, then find the places yourself.',
                                    f'भारत के {n[0]} और विश्व के {n[1]} स्थान, हर एक के साथ याद रखने योग्य तथ्य। पहले एक परत सीखें, फिर स्थान स्वयं ढूँढें।') + '</p>'
            '<div class="at-top"><div class="filters" id="at-maps" role="group" aria-label="Map"></div><div class="filters" id="at-modes" role="group" aria-label="Mode"></div><div class="filters" id="at-ns" role="group" aria-label="Number of places" hidden></div></div>'
            '<div class="filters at-lay" id="at-layers" role="group" aria-label="Layer"></div>'
            '<div class="at-grid"><div class="at-box"><div class="at-bar"><div id="at-ask"></div><div class="at-z noprint"><button id="z-in" aria-label="Zoom in">+</button><button id="z-out" aria-label="Zoom out">−</button><button id="z-all" aria-label="Whole map">⤢</button></div></div>'
            '<svg id="at-map" role="img" aria-label="Map" preserveAspectRatio="xMidYMid meet"></svg>'
            '<p id="at-hint" hidden role="status"></p><p id="at-note" hidden role="status">' + bi('Loading the map…', 'मानचित्र लोड हो रहा है…') + '</p></div>'
            '<div class="card at-panel" id="at-panel" aria-live="polite"></div></div>'
            '<p class="kbd noprint">' + bi('Zoom with + and −, two fingers, or Ctrl and the wheel. Once the map is larger, drag to move it. The numbers on the buttons show how many places you got right the last time.',
                                           '+ और −, दो उँगलियों, या Ctrl और माउस-पहिए से बड़ा-छोटा करें। बड़ा करने के बाद खींचकर खिसकाएँ। बटनों पर लिखी संख्या बताती है कि पिछली बार आपके कितने स्थान सही थे।') + '</p>'
            '<div id="at-list"></div>'
            '<p class="small muted">' + bi('Positions are good enough to learn from, not for measuring. India is drawn with the boundary shown on official Indian maps. Outlines:', 'स्थान सीखने के लिए पर्याप्त सही हैं, नापने के लिए नहीं। भारत की सीमा भारत के आधिकारिक मानचित्रों जैसी है। रेखाएँ:')
            + ' <a href="https://github.com/datameet/maps">DataMeet India</a> (CC BY 4.0), <a href="https://www.naturalearthdata.com/">Natural Earth</a>; '
            + bi('six Indian rivers and the Paraguay River', 'छह भारतीय नदियाँ और पराग्वे नदी') + ': Overture Maps, © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap contributors</a> (ODbL).</p></main>'
            '<style>' + (TOOLS / 'atlas.css').read_text(encoding='utf-8') + '</style>')
    return shell('Map atlas and quiz', body, depth=0, active='map', scripts='<script>' + tool_js('atlas.js') + '</script>',
                 desc='Tap-the-map atlas and quiz for UPSC Prelims: rivers, passes, parks, ports, straits, seas, countries and places in the news.')


def read_schemes():
    """data/schemes/schemes.txt -> {g: groups, m: ministries, s: schemes}; stops on any gap, so both languages stay complete"""
    path = ROOT / 'data' / 'schemes' / 'schemes.txt'
    groups, mins, out, ids, cur = [], {}, [], set(), None
    both = lambda v, n: [x.strip() for x in v.split('|')] if v.count('|') == n - 1 else None
    for ln, line in enumerate(path.read_text(encoding='utf-8').split('\n'), 1):
        line = line.rstrip()
        if not line or line.startswith('#'):
            continue
        stop = lambda why: SystemExit(f'schemes.txt line {ln}: {why}: {line[:80]}')
        k, _, v = line.partition('= ' if line.startswith('= ') else ': ')
        if k == 'group' or k == 'ministry' or line.startswith('= '):
            v = both(v, 3)
            if not v or not all(v):
                raise stop('needs key | English | Hindi')
            if k == 'group':
                groups.append(v)
            elif k == 'ministry':
                mins[v[0]] = v[1:]
            else:
                if v[0] in ids:
                    raise stop('the id is used twice')
                ids.add(v[0])
                cur = {'i': v[0], 'n': v[1], 'nh': v[2]}
                out.append(cur)
        elif k == 'in' and v in [x[0] for x in groups]:
            cur['g'] = v
        elif k == 'by' and v in mins:
            cur['m'] = v
        elif k == 'on' and re.fullmatch(r'(19|20)\d\d', v):
            cur['y'] = v
        elif k == 'pay' and v in ('all', 'shared'):
            cur['p'] = v
        elif k == 'also' and all(x == '*' or x in mins for x in v.split()):
            cur['a'] = v.split()
        elif k in ('gives', 'for', 'trap', 'new'):
            v = both(v, 2)
            if not v or not all(v) or re.search('[\u0900-\u097f]', v[0]) or not re.search('[\u0900-\u097f]', v[1]):
                raise stop('needs English | Hindi')
            cur[{'gives': 'v', 'for': 'w', 'trap': 'x', 'new': 'z'}[k]] = v
        else:
            raise stop('not understood')
    for x in out:
        if not all(k in x for k in 'gmyvw'):
            raise SystemExit(f'schemes.txt: {x["i"]} needs in, by, on, gives and for')
    return {'g': groups, 'm': mins, 's': out}


def schemes_page():
    d = read_schemes()
    n = len(d['s'])
    print('schemes', n)
    (ROOT / 'assets' / 'schemes.js').write_text('window.SCHEMES=' + js_data(d) + ';\n', encoding='utf-8')
    body = ('<main class="page"><div class="crumb"><a href="index.html"><span class="l-en">Home</span><span class="l-hi">मुख पृष्ठ</span></a> <span class="muted">/</span> '
            '<a href="notes/index.html"><span class="l-en">Notes</span><span class="l-hi">नोट्स</span></a></div>'
            f'<h1>{bih("Government schemes", "सरकारी योजनाएँ")}</h1>'
            '<p class="lede">' + bi(f'{n} schemes in one place: which ministry runs each, when it began, what it gives, who gets it, and the point UPSC could use to mislead you. Read a topic, then take its quiz.',
                                    f'{n} योजनाएँ एक जगह: कौन-सा मंत्रालय चलाता है, कब शुरू हुई, क्या मिलता है, किसे मिलता है, और किस बात से UPSC भ्रमित कर सकता है। एक विषय पढ़ें, फिर उसका क्विज़ दें।') + '</p>'
            '<div class="filters" id="sc-t" role="group" aria-label="Mode"><button data-m="list">' + bi('Read', 'पढ़ें') + '</button><button data-m="quiz">' + bi('Quiz', 'क्विज़') + '</button></div>'
            '<div class="filters" id="sc-g" role="group" aria-label="Topic"></div>'
            '<div class="toolbar" id="sc-find"><input type="search" id="sc-q" placeholder="Try: farmer, pension, solar, आवास" aria-label="Search the schemes"></div>'
            '<div id="sc" aria-live="polite"></div>'
            '<p class="small muted">' + bi('The changes of 2026 were checked against Press Information Bureau releases in December 2026. Older points and amounts come mostly from general study knowledge. “Centre pays all” means a central sector scheme; “Centre and States share” means a centrally sponsored one, often 60:40, and 90:10 in hill and north-eastern States. Where we were not sure, nothing is shown.',
                                           '2026 के बदलाव दिसंबर 2026 में पत्र सूचना कार्यालय (PIB) की विज्ञप्तियों से जाँचे गए। पुरानी बातें और राशियाँ ज़्यादातर सामान्य अध्ययन के ज्ञान से हैं। "पूरा खर्च केंद्र का" यानी केंद्रीय क्षेत्र की योजना; "केंद्र और राज्य मिलकर" यानी केंद्र प्रायोजित योजना, अक्सर 60:40, और पहाड़ी व पूर्वोत्तर राज्यों में 90:10। जहाँ पक्का नहीं था, वहाँ कुछ नहीं लिखा है।') + '</p></main>'
            '<style>' + (TOOLS / 'schemes.css').read_text(encoding='utf-8') + '</style>')
    return shell('Government schemes', body, depth=0, active='notes', scripts='<script src="assets/schemes.js"></script><script>' + tool_js('schemes.js') + '</script>',
                 desc='Government schemes for UPSC Prelims: ministry, year, benefit, who gets it and the usual trap, with a quiz. English and Hindi.')


def flashcards_page(notes):
    metas = [(m, en, hi) for m, en, hi in notes]
    cards = flashcards.build(metas)
    decks = [{'id': m['id'], 't': m['title'].split(':')[0], 'th': m['title_hi'].split(':')[0]} for m, _, _ in metas if any(c['d'] == m['id'] for c in cards)]
    print('flashcards', len(cards), dict(collections.Counter(c['d'] for c in cards)))
    body = ('<main class="page"><div class="crumb"><a href="index.html"><span class="l-en">Home</span><span class="l-hi">मुख पृष्ठ</span></a> <span class="muted">/</span> '
            '<a href="revision.html"><span class="l-en">Revision</span><span class="l-hi">दोहराव</span></a></div>'
            '<h1><span class="l-en">Flashcards</span><span class="l-hi sub">फ़्लैशकार्ड</span></h1>'
            '<p class="lede">' + bi(f'{len(cards)} facts from the notes. Say the answer to yourself, then check. Cards you know return after 3, 7, 21 and 45 days; cards you miss return tomorrow.',
                                    f'नोट्स से {len(cards)} तथ्य। पहले मन में उत्तर बोलें, फिर जाँचें। जो कार्ड याद हों वे 3, 7, 21 और 45 दिन बाद लौटेंगे; जो छूटें वे कल।') + '</p>'
            '<div class="filters" id="decks"></div>'
            '<div class="tb-top"><div class="tb-prog"><div class="pgbar"><i id="cbar"></i></div></div><label class="tb-pace"><span class="l-en">New cards a day</span><span class="l-hi">प्रतिदिन नए कार्ड</span> '
            '<select id="newn"><option>10</option><option>20</option><option>30</option><option>50</option></select></label></div>'
            '<p class="sub" id="cstat"></p><div id="card" aria-live="polite"></div>'
            '<p class="kbd noprint">' + bi('Keys: Space shows the answer, 1 = missed it, 2 = knew it.', 'कुंजियाँ: Space से उत्तर, 1 = याद नहीं था, 2 = याद था।') + '</p></main>')
    return shell('Flashcards', body, depth=0, active='rev', scripts='<script>window.CARDS=' + js_data({'cards': cards, 'decks': decks}) + ';</script><script>' + tool_js('cards.js') + '</script>')


def home_page(catalog, note_list, months, updates, stats, hi_stats, ncert=None):
    total = sum(stats.values())
    by = {c['kind']: c for c in catalog}
    notes_by_subject = {n['subject']: n['file'] for n in note_list if n['subject']}
    gs = by.get('gs', {'tests': []})['tests']
    order = ['Polity', 'History', 'Art & Culture', 'Geography', 'Economy', 'Environment', 'Science & Technology', 'Security & Defence', 'Society & Social Justice']
    gs_rows = ''
    for sub in order + sorted({t['subject'] for t in gs} - set(order)):
        ts = [t for t in gs if t['subject'] == sub]
        if not ts:
            continue
        gs_rows += f'<div class="tl-g">{E(sub)}</div>' + ''.join(
            test_row(t, 'other-questions/', notes_by_subject.get(sub)) for t in ts)
    ca_rows = ''.join(test_row(t, 'current-affairs-questions/', notes_by_subject.get('Current Affairs')) for t in by.get('ca', {'tests': []})['tests'])
    live = sorted(by.get('live', {'tests': []})['tests'], key=lambda t: t.get('date', ''), reverse=True)
    live_rows = ''.join(test_row(t, 'ca-live/') for t in live[:4])
    if not live_rows:
        live_rows = ('<div class="tr"><span class="bub"></span><div><span class="l-en">The first live set arrives with the next scheduled update. After that, a new dated set every 3 days.</span>'
                     '<span class="l-hi sub">पहला लाइव सेट अगले निर्धारित अपडेट के साथ आएगा। उसके बाद हर 3 दिन में नया दिनांकित सेट।</span></div><div></div></div>')
    pyq = sorted(by.get('pyq', {'tests': []})['tests'], key=lambda t: (-int(re.search(r'\d{4}', t['id']).group()), t['id'].endswith('csat')))
    pyq_rows = ''.join(test_row(t, 'pyq-papers/') for t in pyq)
    mock_rows = ''.join(test_row(t, 'mock-tests/') for t in by.get('mock', {'tests': []})['tests'])
    csat = by.get('csat', {'tests': []})['tests']
    csat_rows = ''.join(test_row(t, 'csat-questions/', notes_by_subject.get('CSAT')) for t in csat) or \
        '<div class="tr"><span class="bub"></span><div class="muted">CSAT tests are being added.</div><div></div></div>'
    map_rows = ''.join(test_row(t, 'map-practice/') for t in by.get('map', {'tests': []})['tests']) or '<div class="tr"><span class="bub"></span><div class="muted">Map practice sets are being added.</div><div></div></div>'
    nl = ''.join(f'<a href="{n["file"]}"><b>{bih(n["title"], n["title_hi"])}</b><span class="d l-en">{E(n["desc"])}</span><span class="d l-hi sub">{E(n["desc_hi"])}</span></a>' for n in note_list)
    upd = ''.join(f'<li><b>{E(u["date"])}</b> ' + ' '.join(E(i) for i in u['items'][:2]) + '</li>' for u in updates[:4])
    cat = {'exam': EXAM, 'ms': MILESTONES, 'months': months}
    plan = [
        ('December 2026', 'दिसंबर 2026', 'Build the base', 'नींव मज़बूत करें',
         'Read the NCERTs and this site\'s notes subject by subject. Take one subject test every two or three days in Practice mode and read every explanation.',
         'NCERT और इस साइट के नोट्स विषयवार पढ़ें। हर दो-तीन दिन में एक विषय टेस्ट अभ्यास मोड में दें और हर व्याख्या पढ़ें।'),
        ('January 2027', 'जनवरी 2027', 'Second reading and PYQs', 'दूसरी पढ़ाई और PYQ',
         'Revise with the mind maps and solve UPSC papers from 2013 onwards subject by subject. The notification comes on 13 January: apply before 2 February.',
         'माइंड मैप से दोहराएँ और 2013 से UPSC प्रश्नपत्र विषयवार हल करें। अधिसूचना 13 जनवरी को आएगी: 2 फ़रवरी से पहले आवेदन करें।'),
        ('February to March 2027', 'फ़रवरी से मार्च 2027', 'Full mocks', 'पूर्ण मॉक',
         'One of the fixed GS mocks every week in Exam mode, one CSAT paper every week, and every CA live set as it arrives.',
         'हर सप्ताह परीक्षा मोड में तय GS मॉक में से एक, हर सप्ताह एक CSAT प्रश्नपत्र, और हर CA लाइव सेट आते ही।'),
        ('April 2027', 'अप्रैल 2027', 'Close the gaps', 'कमियाँ दूर करें',
         'Two full papers a week: fixed mocks and real papers in turn. Clear the Revision list, take the monthly CA live tests, and re-read notes for your weakest subjects.',
         'सप्ताह में दो पूरे प्रश्नपत्र: बारी-बारी से तय मॉक और असली पेपर। दोहराव सूची खाली करें, मासिक CA लाइव टेस्ट दें, और सबसे कमज़ोर विषयों के नोट्स फिर पढ़ें।'),
        ('1 to 22 May 2027', '1 से 22 मई 2027', 'Final revision', 'अंतिम दोहराव',
         'No new sources. Mind maps, bookmarks and CA digests only. Sleep and wake on exam-day timing: GS Paper I starts at 9:30 am.',
         'कोई नया स्रोत नहीं। केवल माइंड मैप, बुकमार्क और CA सार। सोने-जागने का समय परीक्षा के अनुसार रखें: सामान्य अध्ययन I सुबह 9:30 बजे शुरू होता है।'),
    ]
    plan_html = ''.join(f'<li><b>{bih(h, hh)}</b><div class="w">{bih(w, wh)}</div><div>{bi(d, dh)}</div></li>' for w, wh, h, hh, d, dh in plan)
    today = datetime.date.today()
    days = (datetime.date.fromisoformat(EXAM) - today).days

    body = f'''<main class="page">
<section class="sheet" aria-label="Countdown to Prelims">
  <div>
    <div class="cd-num" id="cd">{days}</div>
    <div class="cd-lab"><span class="l-en">days to UPSC Prelims 2027</span><span class="l-hi sub">दिन शेष, UPSC प्रारंभिक परीक्षा 2027</span></div>
    <div class="cd-meta">
      <div><span class="l-en">Sunday 23 May 2027</span><span class="l-hi inl">रविवार 23 मई 2027</span></div>
      <div><span class="l-en">GS Paper I 9:30 to 11:30 am, CSAT 2:30 to 4:30 pm</span><span class="l-hi sub">सामान्य अध्ययन I सुबह 9:30 से 11:30, CSAT दोपहर 2:30 से 4:30</span></div>
      <div><span class="l-en">{total} questions here, all in English and Hindi</span><span class="l-hi sub">यहाँ {total} प्रश्न, सभी अंग्रेज़ी और हिन्दी में</span></div>
    </div>
  </div>
  <div>
    <div class="omr" id="omr" aria-label="Days until the exam, one bubble per day"></div>
    <div class="omr-key"><span><i style="background:var(--brand);border-color:var(--brand)"></i><span class="l-en">Gone</span><span class="l-hi inl">बीते दिन</span></span>
      <span><i style="border:2.5px solid var(--ink)"></i><span class="l-en">Today</span><span class="l-hi inl">आज</span></span>
      <span><i style="background:var(--hl);border-color:var(--hl)"></i><span class="l-en">Notification and last date to apply</span><span class="l-hi inl">अधिसूचना और आवेदन की अंतिम तिथि</span></span>
      <span><i style="background:var(--ink);border-color:var(--ink)"></i><span class="l-en">Exam day</span><span class="l-hi inl">परीक्षा का दिन</span></span></div>
  </div>
</section>

<a class="tbcta" href="plan.html"><b>{bi("Today's task board", "आज के काम")}</b><span>{bi("Your reading, tests and revision for today, planned up to Prelims day", "आज का पढ़ना, टेस्ट और दोहराव, प्रारंभिक परीक्षा तक की योजना के अनुसार")}</span></a>
<div class="today" id="today"></div>

<section class="sec" id="gs">
  <h2>{bih('GS Paper I tests', 'सामान्य अध्ययन I टेस्ट')}</h2>
  <p class="sub">{bi('100 questions each, timed, with UPSC marking. Exam mode shows answers after you submit; Practice mode explains each answer as you go.', 'हर टेस्ट में 100 प्रश्न, टाइमर और UPSC अंकन। परीक्षा मोड में उत्तर जमा करने के बाद दिखते हैं; अभ्यास मोड में हर उत्तर के साथ व्याख्या।')}</p>
  <div class="tl">{gs_rows}</div>
</section>

<section class="sec" id="pyq">
  <h2>{bih('Previous papers, solved', 'पिछले वर्षों के प्रश्नपत्र, हल सहित')}</h2>
  <p class="sub">{bi('Real UPSC papers with the official key and every option explained. Take them in Exam mode first, then read all the explanations.', 'UPSC के असली प्रश्नपत्र, आधिकारिक कुंजी और हर विकल्प की व्याख्या सहित। पहले परीक्षा मोड में दें, फिर सभी व्याख्याएँ पढ़ें।')}</p>
  <div class="tl">{pyq_rows}</div>
</section>

<section class="sec" id="mocks">
  <h2>{bih('Full-length GS mocks', 'पूर्ण-लंबाई GS मॉक')}</h2>
  <p class="sub">{bi('Fixed 100-question papers with the same share of subjects and formats as the real one. Take each in one sitting, 9:30 to 11:30 if you can.', '100 प्रश्नों के तय प्रश्नपत्र, जिनमें विषयों और प्रकारों का हिस्सा असली पेपर जैसा है। हर एक को एक बैठक में दें, हो सके तो 9:30 से 11:30।')}</p>
  <div class="tl">{mock_rows}</div>
</section>

<section class="sec" id="ca">
  <h2>{bih('Current affairs', 'करेंट अफेयर्स')}</h2>
  <p class="sub">{bi('Five tests covering December 2024 to December 2026, then live sets every 3 days until the exam.', 'दिसंबर 2024 से दिसंबर 2026 तक के पाँच टेस्ट, फिर परीक्षा तक हर 3 दिन में लाइव सेट।')}</p>
  <div class="cols2">
    <div class="tl"><div class="tl-g">{bih('Dec 2024 to Dec 2026', 'दिसंबर 2024 से दिसंबर 2026')}</div>{ca_rows}</div>
    <div class="tl"><div class="tl-g"><a href="ca-live/index.html">{bih('Live sets: latest first', 'लाइव सेट: नवीनतम पहले')}</a></div>{live_rows}</div>
  </div>
</section>

<section class="sec" id="mains">
  <h2>{bih('Mains: one answer a day', 'मुख्य परीक्षा: दिन में एक उत्तर')}</h2>
  <p class="sub">{bi('Half an hour a day now saves weeks after Prelims. Real UPSC questions, a timer, and an outline to check your plan.', 'अभी दिन का आधा घंटा प्रारंभिक परीक्षा के बाद के कई सप्ताह बचाता है। UPSC के असली प्रश्न, घड़ी, और योजना जाँचने के लिए रूपरेखा।')}</p>
  <p><a class="btn pri" href="mains/write.html">{bih("Write today's answer", 'आज का उत्तर लिखें')}</a> <a class="btn" href="mains/index.html">{bih('All of Mains', 'मुख्य परीक्षा का पूरा खंड')}</a></p>
</section>

<section class="sec" id="csat">
  <h2>{bih('CSAT (Paper II)', 'CSAT (प्रश्नपत्र II)')}</h2>
  <p class="sub">{bi('Qualifying paper: you need 66.67 out of 200. 80 questions in 2 hours, +2.5 for a correct answer, −0.83 for a wrong one.', 'अर्हक प्रश्नपत्र: 200 में से 66.67 अंक चाहिए। 2 घंटे में 80 प्रश्न, सही पर +2.5, गलत पर −0.83।')}</p>
  <div class="tl">{csat_rows}</div>
</section>

<section class="sec" id="maps">
  <h2>{bih('Map practice', 'मानचित्र अभ्यास')}</h2>
  <p class="sub">{bi('Learn the places on the map first, then take the question sets.', 'पहले मानचित्र पर स्थान सीखें, फिर प्रश्न सेट हल करें।')}</p>
  <div class="tl"><div class="tr"><span class="bub" aria-hidden="true"></span><div><a class="nm" href="atlas.html">{bih('Map atlas and quiz', 'मानचित्र एटलस और क्विज़')}</a>
    <div class="ds">{bi('Tap rivers, passes, parks, ports, straits and countries; then find them yourself', 'नदियों, दर्रों, उद्यानों, बंदरगाहों, जलडमरूमध्यों और देशों पर टैप करें; फिर उन्हें स्वयं ढूँढें')}</div></div>
    <div class="acts"><a class="btn pri" href="atlas.html"><span class="l-en">Open</span><span class="l-hi">खोलें</span></a></div></div>{map_rows}</div>
</section>

<section class="sec" id="notes">
  <h2>{bih('Short notes and mind maps', 'संक्षिप्त नोट्स और माइंड मैप')}</h2>
  <p class="sub">{bi('Read a subject, then test it. Every page has tables, mind maps and the facts UPSC keeps asking about.', 'विषय पढ़ें, फिर उसका टेस्ट दें। हर पृष्ठ में तालिकाएँ, माइंड मैप और वे तथ्य हैं जो UPSC बार-बार पूछता है।')}</p>
  <div class="nl">{nl}</div>
  {detail_line(note_list)}
  <p style="margin-top:12px"><a class="btn" href="schemes.html">{bih('Government schemes: list and quiz', 'सरकारी योजनाएँ: सूची और क्विज़')}</a></p>
  {ncert_line(ncert)}
</section>

<section class="sec cols2">
  <div>
    <h2>{bih('Your progress', 'आपकी प्रगति')}</h2>
    <p class="sub">{bi('Accuracy by subject across every test you have submitted in this browser.', 'इस ब्राउज़र में जमा किए गए सभी टेस्ट में विषयवार सटीकता।')}</p>
    <div id="prog"></div>
    <p style="margin-top:12px"><a class="btn" href="practice.html">{bih('Find and practise your weakest chapters', 'अपने सबसे कमज़ोर अध्याय देखें और अभ्यास करें')}</a> <a class="btn" href="truefalse.html">{bih('Right or wrong? One statement at a time', 'सही या गलत? एक-एक कथन')}</a> <a class="btn" href="app.html">{bih('Back up your progress', 'अपनी प्रगति का बैकअप लें')}</a></p>
  </div>
  <div>
    <h2>{bih('PYQs, NCERTs and updates', 'PYQ, NCERT और अपडेट')}</h2>
    <p class="sub">{bi('Official UPSC papers, what UPSC asked year by year, and the NCERT reading list for each subject.', 'UPSC के आधिकारिक प्रश्नपत्र, वर्षवार UPSC ने क्या पूछा, और हर विषय की NCERT सूची।')}</p>
    <div class="tl">
      <div class="tr"><span class="bub" aria-hidden="true"></span><div><a class="nm" href="pyq-ncert.html">{bih('PYQ and NCERT guide', 'PYQ और NCERT मार्गदर्शिका')}</a><div class="ds">{bi('Year-wise papers, subject weightage, recurring themes, NCERT list', 'वर्षवार प्रश्नपत्र, विषयवार भार, बार-बार आने वाले विषय, NCERT सूची')}</div></div><div class="acts"><a class="btn" href="pyq-ncert.html"><span class="l-en">Open</span><span class="l-hi">खोलें</span></a></div></div>
      <div class="tr"><span class="bub" aria-hidden="true"></span><div><a class="nm" href="trends.html">{bih('What ten years of UPSC papers show', 'UPSC के दस साल के प्रश्नपत्र क्या बताते हैं')}</a><div class="ds">{bi('Most-asked chapters, question types, trap words, official cut-offs, how many to attempt', 'सबसे अधिक पूछे गए अध्याय, प्रश्नों के प्रकार, जाल वाले शब्द, आधिकारिक कट-ऑफ़, कितने प्रश्न हल करें')}</div></div></div>
      <div class="tr"><span class="bub" aria-hidden="true"></span><div><a class="nm" href="updates.html">{bih('Updates and fact-check log', 'अपडेट और तथ्य-जाँच लॉग')}</a><div class="ds">{bi('What changed, and which dated facts were re-checked each week', 'क्या बदला, और हर सप्ताह कौन-से दिनांकित तथ्य दोबारा जाँचे गए')}</div></div><div class="acts"><a class="btn" href="updates.html"><span class="l-en">Open</span><span class="l-hi">खोलें</span></a></div></div>
    </div>
    <ul class="small muted" style="margin-top:10px">{upd}</ul>
  </div>
</section>

<section class="sec" id="plan">
  <h2>{bih('Plan to 23 May 2027', '23 मई 2027 तक की योजना')}</h2>
  <p class="sub">{bi('A working schedule for the months left. Adjust it to your office hours; keep the order.', 'बचे हुए महीनों की कार्य-योजना। अपने कार्यालय समय के अनुसार बदलें, पर क्रम वही रखें।')}</p>
  <ol class="plan">{plan_html}</ol>
</section>
</main>'''
    return shell('UPSC Prelims 2027: practice, notes and revision', body, depth=0, active='home',
                 desc='Bilingual UPSC Prelims 2027 practice: GS and CSAT tests, current affairs, notes, mind maps, PYQ and NCERT guide.',
                 scripts='<script>window.CAT=' + js_data(cat) + ';</script>' + STATUS_JS + '<script>' + tool_js('home.js') + '</script>')


# ---------------------------------------------------------------- task board
# Order of study: (notes page, NCERT books, subject tests taken once the reading is finished)
STUDY_BLOCKS = [
    ('polity', ['pol-11-constitution-at-work', 'pol-12-politics-since-independence'], ['polity-01']),
    ('csat', [], []),
    ('history-modern', ['his-8-our-pasts-3', 'his-12-themes-indian-history-3'], ['history-modern-01']),
    ('geography-physical', ['geo-11-physical-geography', 'geo-12-human-geography'], ['geography-physical-world-01']),
    ('geography-india', ['geo-11-india-physical-environment', 'geo-12-india-people-economy'], ['geography-india-01']),
    ('economy', ['eco-12-macroeconomics', 'eco-11-indian-economic-development'], ['economy-01']),
    ('environment', ['sci-12-biology-selected'], ['environment-01']),
    ('history-ancient-medieval', ['his-6-our-pasts-1', 'his-7-our-pasts-2', 'his-12-themes-indian-history-1',
                                  'his-12-themes-indian-history-2'], ['history-ancient-medieval-01']),
    ('art-culture', ['art-11-introduction-indian-art'], ['art-culture-01', 'art-culture-02']),
    ('science-tech', ['sci-8-science', 'sci-9-science', 'sci-10-science'], ['science-tech-01']),
    ('security-defence', [], ['security-defence-01', 'security-defence-02']),
    ('society', [], ['society-01', 'society-02']),
    ('ca-revision', [], []),
]


def plan_page(catalog, note_list, ncert):
    tests = []
    for c in catalog:
        for t in c['tests']:
            tests.append({'id': t['id'], 'u': t['file'], 't': t['title'], 'th': t.get('title_hi', ''), 'k': c['kind'],
                          's': t['subject'], 'n': t['n'], 'd': t.get('date', ''), 'g': t.get('digest', '')})
    chapters, by_book = {}, {}
    for b in (ncert['books'] if ncert else []):
        if not b['ready']:
            continue
        by_book[b['id']] = []
        for ch in b.get('chapter_list', []):
            key = f"{b['id']}#{ch['n']}"
            by_book[b['id']].append(key)
            chapters[key] = {'b': f"Class {b['class']}: {b['title']}", 'bh': f"कक्षा {b['class']}: {b['title_hi']}",
                             'n': ch['n'], 't': re.sub(r'^Chapter \d+\s*:\s*', '', ch['title']), 'th': ch.get('title_hi', ''),
                             'u': f"ncert/{b['id']}.html#s{ch['sec']}", 'q': ch['quiz'], 'qid': ch['qid']}
    detail = {}
    for n in note_list:
        d = n.get('detail')
        for ch in d['chapters'] if d else []:
            key = f"detail-{n['id']}#{ch['n']}"
            detail.setdefault(n['id'], []).append(key)
            chapters[key] = {'b': d['short'], 'bh': d['short_hi'], 'n': ch['n'], 't': ch['title'], 'th': ch['title_hi'], 'u': f"{d['file']}#s{ch['sec']}",
                             'q': ch['quiz'], 'qid': ch['qid'], 'y': ch['nq'], 'm': ch['m']}
    notes, known = {n['id']: n for n in note_list}, {t['id'] for t in tests}
    missing = [x for n, books, ts in STUDY_BLOCKS for x in [n] * (n not in notes) + [i for i in books if i not in by_book] + [t for t in ts if t not in known]]
    unplanned = [n for n in notes if n not in {b[0] for b in STUDY_BLOCKS}]
    if missing or unplanned:
        raise SystemExit(f'STUDY_BLOCKS in tools/build.py: not found {missing}, notes missing from the plan {unplanned}')
    blocks, used = [], set()
    for nid, books, ts in STUDY_BLOCKS:
        n, ps = notes[nid], notes[nid]['parts']
        parts = [{'k': f'{nid}:{i}', 't': n['title'].split(':')[0], 'th': n['title_hi'].split(':')[0], 'i': i, 'of': len(ps),
                  'u': n['file'] + (f'#s{sec}' if i > 1 else ''), 'm': max(10, round(words / 90 / 5) * 5)} for i, (sec, words) in enumerate(ps, 1)]
        blocks.append({'parts': parts, 'ch': detail.get(nid, []) + [k for b in books for k in by_book[b]], 'tests': ts})
        used.update(books)
    data = {'v': 1, 'exam': EXAM, 'ms': MILESTONES, 'sch': read_schemes()['g'], 'tests': tests, 'ch': chapters, 'blocks': blocks,
            'parts': [p for b in blocks for p in b['parts']], 'more': [k for b, ks in by_book.items() if b not in used for k in ks]}
    body = ('<main class="page"><div class="crumb"><a href="index.html"><span class="l-en">Home</span><span class="l-hi">मुख पृष्ठ</span></a></div>'
            '<h1><span class="l-en">Today\'s task board</span><span class="l-hi sub">आज के काम</span></h1>'
            '<p class="lede"><span id="dt"></span> · <b id="left"></b><br><span id="ph"></span></p>'
            '<div class="tb-top"><div class="tb-prog"><div class="pgbar"><i id="bar"></i></div><span id="cnt"></span></div>'
            '<label class="tb-pace"><span class="l-en">Chapters or note sections a day</span><span class="l-hi">प्रतिदिन अध्याय या नोट्स के भाग</span> '
            '<select id="pace"><option value="auto">Auto: finish by February / फ़रवरी तक पूरा</option>' + ''.join(f'<option value="{i}">{i}</option>' for i in range(1, 9)) + '</select></label></div>'
            '<div id="tasks" class="tasks"></div><p class="sub" id="bkn" hidden></p>'
            '<section class="sec"><h2><span class="l-en">This week</span><span class="l-hi sub">यह सप्ताह</span></h2><div id="week" class="week"></div><p class="sub" id="streak"></p><p class="sub" id="ncp"></p></section>'
            '<section class="sec"><h2><span class="l-en">Every day to 23 May</span><span class="l-hi sub">23 मई तक हर दिन</span></h2>'
            '<p class="sub"><span id="fin"></span> ' + bi('The plan is worked out again from your real progress each time you open this page, so a missed day only moves the rest.',
                                                          'यह पेज खोलते ही योजना आपकी असली प्रगति से दोबारा बनती है, इसलिए छूटा हुआ दिन बाकी काम को बस आगे खिसकाता है।') + '</p>'
            '<div id="ahead"></div></section>'
            '<section class="sec"><h2><span class="l-en">How the plan works</span><span class="l-hi sub">योजना कैसे काम करती है</span></h2><ul class="howto">'
            '<li>' + bi('Until 28 February: one subject at a time. Read its detailed chapters (where they are ready), answering the real UPSC questions after each, then its short notes and first-priority NCERT chapters, then take its test. Current-affairs test on Tuesday, maps on Thursday, a CSAT topic drill on Friday, a full CSAT paper on Saturday, a full GS paper on Sunday.',
                         '28 फ़रवरी तक: एक समय में एक विषय। पहले उसके विस्तृत अध्याय पढ़ें (जहाँ तैयार हों) और हर अध्याय के बाद UPSC के असली प्रश्न हल करें, फिर संक्षिप्त नोट्स और पहली प्राथमिकता वाले NCERT अध्याय, फिर उसका टेस्ट। मंगलवार को करेंट अफेयर्स टेस्ट, गुरुवार को मानचित्र, शुक्रवार को CSAT का विषयवार अभ्यास, शनिवार को पूरा CSAT प्रश्नपत्र, रविवार को पूरा GS प्रश्नपत्र।') + '</li>'
            '<li>' + bi('March and April: second and third reading of all notes, the remaining NCERT books, a full GS paper on Wednesday and Sunday, CSAT on Saturday, and your weakest subject and current-affairs tests on the other days.',
                         'मार्च और अप्रैल: सभी नोट्स का दूसरा और तीसरा पाठ, बाकी NCERT पुस्तकें, बुधवार और रविवार को पूरा GS प्रश्नपत्र, शनिवार को CSAT, और बाकी दिन आपके सबसे कमज़ोर विषय और करेंट अफेयर्स के टेस्ट।') + '</li>'
            '<li>' + bi('May: a full GS paper every other day, CSAT every fourth day, and one more reading of the notes. No full test on the last two days.',
                         'मई: हर दूसरे दिन पूरा GS प्रश्नपत्र, हर चौथे दिन CSAT, और नोट्स का एक और पाठ। अंतिम दो दिन कोई पूरा टेस्ट नहीं।') + '</li>'
            '<li>' + bi('Every day: flashcards and the mistakes that are due. Do these even on a day you cannot do anything else.',
                         'हर दिन: फ़्लैशकार्ड और उस दिन की ग़लतियाँ। जिस दिन और कुछ न हो सके, उस दिन भी इन्हें करें।') + '</li>'
            '<li>' + bi('Chapter pages here are condensed. For Polity, History, Geography and Economy, read the NCERT chapter itself as well; the times shown count only the reading on this site.',
                         'यहाँ के अध्याय पृष्ठ संक्षिप्त हैं। राजव्यवस्था, इतिहास, भूगोल और अर्थव्यवस्था के लिए मूल NCERT अध्याय भी पढ़ें; दिखाया गया समय केवल इस साइट के पाठ का है।') + '</li>'
            '<li>' + bi('Tests, flashcards and mistakes tick themselves off when you finish them; tick reading yourself. Today’s list stays fixed through the day. Progress is saved in this browser.',
                         'टेस्ट, फ़्लैशकार्ड और ग़लतियाँ पूरी होते ही अपने-आप चिह्नित हो जाती हैं; पढ़ाई स्वयं चिह्नित करें। आज की सूची दिन भर वही रहती है। प्रगति इसी ब्राउज़र में सहेजी जाती है।') + '</li>'
            '</ul></section></main>'
            '<script>window.TB=' + js_data(data) + ';</script><script>' + tool_js('plan.js') + '</script>')
    return shell("Today's task board", body, depth=0, active='plan')


if __name__ == '__main__':
    build()
