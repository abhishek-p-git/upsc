"""Mains section: data/mains -> mains/*.html and assets/mains.js

data/mains/topics.txt      the papers and UPSC's syllabus lines
  paper: gs1 | General Studies Paper I | सामान्य अध्ययन प्रश्नपत्र I | what it covers | हिन्दी
  = gs1-art | short name | छोटा नाम
  syl: UPSC's own words | UPSC के शब्द
  see: art-culture:2,4,6 history-ancient-medieval:8        chapters of the detailed notes, or a page: schemes.html
                                                          or sections of a Mains notes page: mains/ethics-1-ideas:3,4

data/mains/<paper>-<year>.txt + .hi.txt      a real UPSC paper, both files with the same questions in the same order
  # id: mains-2026-gs1     # year: 2026     # paper: gs1     # src: link to UPSC's PDF
  N: 1 | 10 | gs1-art      number | marks | topic (Hindi file: N: 1)
  Q: the question, as UPSC printed it; more lines may follow
  A: what the question wants        (from here on optional, but then in both files)
  I: opening
  * heading      - point      | table | row |
  C: ending
  V: what lifts the answer (map, figure, quotation)

data/mains/guide.md + .hi.md and other *.md: pages written like the notes
"""
import html, json, re, collections
import notes_md

E = html.escape
DEV = re.compile('[\u0900-\u097f]')
WORDS = {10: (150, 7), 15: (250, 11), 20: (250, 14), 125: (1100, 85), 5: (75, 4), 12.5: (200, 9), 25: (300, 18)}   # marks: (words, minutes)


def em(t):
    return re.sub(r'\*([^*\n]+)\*', r'<em>\1</em>', E(t))


def read_topics(path):
    papers, topics, cur = [], {}, None
    for ln, line in enumerate(path.read_text(encoding='utf-8').split('\n'), 1):
        line = line.rstrip()
        if not line or line.startswith('#'):
            continue
        if line.startswith('paper: '):
            v = [x.strip() for x in line[7:].split('|')]
            if len(v) != 5:
                raise SystemExit(f'topics.txt line {ln}: a paper needs 5 parts')
            papers.append(dict(zip(('id', 'en', 'hi', 'd', 'dh'), v), t=[]))
        elif line.startswith('= '):
            v = [x.strip() for x in line[2:].split('|')]
            if len(v) != 3 or v[0] in topics:
                raise SystemExit(f'topics.txt line {ln}: a topic needs id | English | Hindi, and a new id')
            cur = topics[v[0]] = {'id': v[0], 'en': v[1], 'hi': v[2], 'p': papers[-1]['id'], 'see': []}
            papers[-1]['t'].append(v[0])
        elif line.startswith('syl: '):
            cur['syl'], cur['sylh'] = [x.strip() for x in line[5:].split('|')]
        elif line.startswith('see: '):
            cur['see'] = line[5:].split()
        else:
            raise SystemExit(f'topics.txt line {ln}: not understood: {line[:60]}')
    return papers, topics


def read_paper(path, hindi=False):
    meta, out, q, last = {}, [], None, None
    for ln, line in enumerate(path.read_text(encoding='utf-8').split('\n'), 1):
        line = line.rstrip()
        stop = lambda why: SystemExit(f'{path.name} line {ln}: {why}: {line[:70]}')
        if line.startswith('# '):
            k, _, v = line[2:].partition(': ')
            meta[k] = v.strip()
            continue
        if not line:
            continue
        m = re.match(r'(N|Q|A|I|C|V): ?(.*)$', line)
        if m and m[1] == 'N':
            v = [x.strip() for x in m[2].split('|')]
            if len(v) != (1 if hindi else 3):
                raise stop('number line')
            q = {'n': v[0], 'b': []}
            if not hindi:
                q['m'], q['t'] = float(v[1]) if '.' in v[1] else int(v[1]), v[2].split(',')
            out.append(q)
            last = 'N'
        elif m:
            q[m[1].lower()] = m[2].strip()
            last = m[1]
        elif last == 'Q':                       # the question runs on
            q['q'] += '\n' + line.strip()
        elif re.match(r'[*\-] ', line):
            q['b'].append((line[0], line[2:].strip()))
            last = 'B'
        elif line.startswith('|') and line.endswith('|'):
            q['b'].append(('|', [x.strip() for x in line.strip('|').split('|')]))
            last = 'B'
        else:
            raise stop('not understood')
    return meta, out


def pair(path):
    """one paper, English and Hindi checked against each other"""
    meta, en = read_paper(path)
    hp = path.with_name(path.stem + '.hi.txt')
    hmeta, hi = read_paper(hp, True)
    if [x['n'] for x in en] != [x['n'] for x in hi]:
        raise SystemExit(f'{path.name}: the Hindi file has other question numbers')
    for a, b in zip(en, hi):
        w = f'{path.stem} question {a["n"]}'
        ka, kb = ([k for k in 'qaicv' if x.get(k)] for x in (a, b))
        if ka != kb or [k for k, _ in a['b']] != [k for k, _ in b['b']]:
            raise SystemExit(f'{w}: English has {ka} {"".join(k for k, _ in a["b"])}, Hindi has {kb} {"".join(k for k, _ in b["b"])}')
        if a['b'] and len(ka) < 5:
            raise SystemExit(f'{w}: an outline needs A, I, C and V')
        for k, v in list(a.items()) + a['b']:
            if isinstance(v, str) and DEV.search(v):
                raise SystemExit(f'{w}: Hindi letters in the English file: {v[:60]}')
        for k in 'qaicv':
            if b.get(k) and not DEV.search(b[k]):
                raise SystemExit(f'{w}: no Hindi in {k}')
    return meta, en, hi


def outline(q, hindi=False):
    lab = (('क्या पूछा गया है', 'शुरुआत', 'अंत', 'अंक बढ़ाने के लिए') if hindi else ('What it asks', 'Opening', 'Ending', 'To score more'))
    out = [f'<p class="mo-a"><b>{lab[0]}:</b> {em(q["a"])}</p><p><b>{lab[1]}:</b> {em(q["i"])}</p>']
    mode = ''
    for k, v in q['b']:
        want = {'-': 'ul', '|': 'table', '*': ''}[k]
        if mode != want:
            if mode:
                out.append('</ul>' if mode == 'ul' else '</table></div>')
            if want:
                out.append('<ul>' if want == 'ul' else '<div class="tw"><table>')
            head = want == 'table'
            mode = want
        if k == '*':
            out.append(f'<h4>{em(v)}</h4>')
        elif k == '-':
            out.append(f'<li>{em(v)}</li>')
        else:
            tag = 'th' if head else 'td'
            out.append('<tr>' + ''.join(f'<{tag}>{em(c)}</{tag}>' for c in v) + '</tr>')
            head = False
    if mode:
        out.append('</ul>' if mode == 'ul' else '</table></div>')
    out.append(f'<p><b>{lab[2]}:</b> {em(q["c"])}</p><p class="mo-v"><b>{lab[3]}:</b> {em(q["v"])}</p>')
    return ''.join(out)


def paras(t):
    """one line stays as it is; a case study of several lines gets a gap between its paragraphs"""
    return '<br>'.join(em(x) for x in t.split('\n')) if '\n' not in t else ''.join(f'<span class="mp">{em(x)}</span>' for x in t.split('\n'))


def short(h, n=330):
    """the start of a question as plain text, cut between words"""
    t = ' '.join(html.unescape(re.sub(r'<[^>]+>', ' ', h)).split())
    return E(t if len(t) <= n else t[:n].rsplit(' ', 1)[0] + ' …')


def build(B):
    """B: the namespace of build.py (ROOT, shell, bi, bih, note_page, js_data, tool_js ...)"""
    src, dst = B.ROOT / 'data' / 'mains', B.ROOT / 'mains'
    if not (src / 'topics.txt').exists():
        return None
    dst.mkdir(exist_ok=True)
    papers, topics = read_topics(src / 'topics.txt')
    css = '<style>' + (B.TOOLS / 'mains.css').read_text(encoding='utf-8') + '</style>'
    bi, bih = B.bi, B.bih
    pid = {p['id']: p for p in papers}
    home = ('index.html', 'Home', 'मुख पृष्ठ')
    hub = ('mains/index.html', 'Mains', 'मुख्य परीक्षा')

    def crumb(*xs):
        return '<div class="crumb">' + ' <span class="muted">/</span> '.join(
            f'<a href="../{u}"><span class="l-en">{E(a)}</span><span class="l-hi">{E(b)}</span></a>' for u, a, b in xs) + '</div>'

    # chapters of the detailed notes that a topic points to
    heads = {}

    def see(t):
        out = []
        for x in t['see']:
            if x.endswith('.html'):
                name = {'schemes.html': ('Government schemes', 'सरकारी योजनाएँ')}[x]
                out.append((f'../{x}', *name))
                continue
            sub, _, chs = x.partition(':')
            if sub.startswith('mains/'):                                  # a notes page of this section, by section number
                f = src / f'{sub[6:]}.md'
                if sub not in heads:
                    heads[sub] = list(zip(*[[h for h, _ in notes_md.sections(q.read_text(encoding='utf-8').split('\n---\n', 1)[-1])]
                                            for q in (f, f.with_suffix('.hi.md'))]))
                for c in chs.split(','):
                    if not 0 < int(c) <= len(heads[sub]):
                        raise SystemExit(f'topics.txt: no section {c} in {sub}')
                    out.append((f'{sub[6:]}.html#s{int(c) - 1}', *heads[sub][int(c) - 1]))
                continue
            if sub not in heads:
                d = B.ROOT / 'data' / 'detail'
                heads[sub] = list(zip([h for h, _ in notes_md.sections((d / f'{sub}.md').read_text(encoding='utf-8').split('\n---\n', 1)[-1])],
                                      [h for h, _ in notes_md.sections((d / f'{sub}.hi.md').read_text(encoding='utf-8').split('\n---\n', 1)[-1])]))
            for c in chs.split(','):
                hit = [(i, a, b) for i, (a, b) in enumerate(heads[sub]) if a.startswith(f'Chapter {c}:')]
                if not hit:
                    raise SystemExit(f'topics.txt: no chapter {c} in {sub}')
                i, a, b = hit[0]
                out.append((f'../detail/{sub}.html#s{i}', a.split(': ', 1)[1], b.split(': ', 1)[-1]))
        return out

    sets, qs = [], []
    for p in sorted(src.glob('*.txt')):
        if p.name == 'topics.txt' or p.name.endswith('.hi.txt'):
            continue
        meta, en, hi = pair(p)
        if meta['paper'] not in pid:
            raise SystemExit(f'{p.name}: unknown paper {meta["paper"]}')
        for a, b in zip(en, hi):
            bad = [t for t in a['t'] if t not in topics]
            if bad or a['m'] not in WORDS:
                raise SystemExit(f'{p.name} question {a["n"]}: unknown topic {bad} or marks {a["m"]}')
            qid = f'{meta["id"]}-{re.sub(r"[^0-9a-z]", "", a["n"])}'
            qs.append({'id': qid, 'p': meta['paper'], 'y': int(meta['year']), 'n': a['n'], 'm': a['m'], 't': a['t'], 'q': paras(a['q']), 'qh': paras(b['q']),
                       **({'o': outline(a), 'oh': outline(b, True)} if a['b'] else {})})
        sets.append({'id': meta['id'], 'paper': meta['paper'], 'year': int(meta['year']), 'src': meta.get('src', ''), 'n': len(en), 'done': sum(1 for a in en if a['b'])})
    order = [p['id'] for p in papers]
    sets.sort(key=lambda s: (-s['year'], order.index(s['paper'])))
    qs.sort(key=lambda q: (-q['y'], order.index(q['p'])))                       # stable: question order inside a paper is kept
    (B.ROOT / 'assets' / 'mains.js').write_text('window.MAINS=' + B.js_data({
        'p': {p['id']: [p['en'], p['hi']] for p in papers}, 't': {k: [t['en'], t['hi']] for k, t in topics.items()},
        'w': WORDS, 'q': qs}) + ';\n', encoding='utf-8')

    def head(q, link=True):
        w, _ = WORDS[q['m']]
        words = '1,000–1,200' if q['m'] == 125 else str(w)
        t = ' '.join(f'<a class="mq-t" href="topics.html#{x}">{bi(topics[x]["en"], topics[x]["hi"])}</a>' for x in q['t'])
        return (f'<div class="mq-h"><b>{E(q["n"])}</b><span class="tag">{bi(f"{q["m"]} marks", f"{q["m"]} अंक")}</span>'
                f'<span class="tag">{bi(words + " words", words + " शब्द")}</span>{t}</div>')

    # one page for each paper
    for s in sets:
        p, mine = pid[s['paper']], [q for q in qs if q['id'].startswith(s['id'] + '-')]
        title, titleh = f'Mains {s["year"]}: {p["en"]}', f'मुख्य परीक्षा {s["year"]}: {p["hi"]}'
        note = (bi('Questions as UPSC printed them. The outlines are this site’s own work, not UPSC’s: use them to check your plan after you have written, and add your own examples.',
                   'प्रश्न वैसे ही हैं जैसे UPSC ने छापे। रूपरेखाएँ इस साइट की अपनी हैं, UPSC की नहीं: पहले उत्तर लिखें, फिर इनसे अपनी योजना जाँचें और अपने उदाहरण जोड़ें।')
                if s['done'] else bi('Questions as UPSC printed them. Outlines are added year by year, newest first.', 'प्रश्न वैसे ही हैं जैसे UPSC ने छापे। रूपरेखाएँ वर्ष-दर-वर्ष जोड़ी जा रही हैं, नया वर्ष पहले।'))
        body = (f'<main class="page mains">{crumb(home, hub)}<h1>{bih(title, titleh)}</h1><p class="lede">{note}</p>'
                f'<div class="row noprint" style="margin-bottom:14px"><button class="btn" id="mo-all">{bi("Open all outlines", "सभी रूपरेखाएँ खोलें")}</button>'
                f'<button class="btn" onclick="window.print()">{bi("Print or save as PDF", "प्रिंट या PDF")}</button>'
                + (f'<a class="btn" href="{E(s["src"])}" rel="noopener">{bi("UPSC’s PDF", "UPSC का PDF")}</a>' if s['src'] else '') + '</div>'
                + ''.join(f'<article class="card mq" id="q{E(q["id"].rsplit("-", 1)[1])}">{head(q)}'
                          f'<div class="mq-q"><p class="l-en">{q["q"]}</p><p class="l-hi sub" lang="hi">{q["qh"]}</p></div>'
                          f'<div class="row noprint"><a class="btn pri" href="write.html#{q["id"]}">{bi("Write this answer", "यह उत्तर लिखें")}</a></div>'
                          + (f'<details><summary>{bi("Outline of a good answer", "अच्छे उत्तर की रूपरेखा")}</summary><div class="mo"><div class="l-en">{q["o"]}</div><div class="l-hi" lang="hi">{q["oh"]}</div></div></details>' if 'o' in q else '')
                          + '</article>' for q in mine) + '</main>' + css)
        js = ("<script>(function(){var b=document.getElementById('mo-all'),d=document.querySelectorAll('.mq details');if(!d.length){b.remove();return}"
              "b.onclick=function(){var o=!d[0].open;d.forEach(function(x){x.open=o})};"
              "addEventListener('beforeprint',function(){d.forEach(function(x){x.open=true})})})();</script>")
        (dst / f'{s["id"]}.html').write_text(B.shell(title, body, depth=1, active='mains', scripts=js, desc=f'UPSC {title} with the official questions in English and Hindi and answer outlines.'), encoding='utf-8')

    # the syllabus, line by line, with what was asked on each
    years = sorted({s['year'] for s in sets}, reverse=True)
    sec = ''
    for p in papers:
        pq = [q for q in qs if q['p'] == p['id']]
        rows = ''
        for tid in p['t']:
            t, mine = topics[tid], [q for q in pq if tid in q['t']]
            marks = sum(q['m'] for q in mine)
            by = collections.Counter(q['y'] for q in mine)
            dots = ''.join(f'<span class="yr{" on" if by[y] else ""}">{y % 100:02d}<i>{by[y] or ""}</i></span>' for y in reversed(years)) if len(years) > 1 else ''
            links = ''.join(f'<a href="{u}">{bi(a, b)}</a>' for u, a, b in see(t))
            rows += (f'<details class="card mt" id="{tid}"><summary><b>{bih(t["en"], t["hi"])}</b><span class="tag">{bi(f"{len(mine)} asked", f"{len(mine)} प्रश्न")}</span></summary>'
                     f'<p class="small muted">{bi("UPSC’s syllabus: " + t["syl"], "UPSC का पाठ्यक्रम: " + t["sylh"])}</p>'
                     + (f'<div class="yrs" aria-hidden="true">{dots}</div>' if dots else '')
                     + (f'<p class="see"><b>{bi("Read here:", "यहाँ पढ़ें:")}</b> {links}</p>' if links else '')
                     + '<ol class="mt-q">' + ''.join(f'<li><a class="yl" href="{q["id"].rsplit("-", 1)[0]}.html#q{q["id"].rsplit("-", 1)[1]}">{q["y"]}, {bi(str(q["m"]) + " marks", str(q["m"]) + " अंक")}</a> <span class="l-en">{short(q["q"])}</span><span class="l-hi sub" lang="hi">{short(q["qh"])}</span></li>' for q in mine) + '</ol></details>')
        sec += f'<section class="sec" id="{p["id"]}"><h2>{bih(p["en"], p["hi"])}</h2><p class="sub">{bi(p["d"], p["dh"])}</p>{rows}</section>'
    span = f'{years[-1]}–{years[0]}' if len(years) > 1 else str(years[0]) if years else ''
    body = (f'<main class="page mains">{crumb(home, hub)}<h1>{bih("Syllabus and questions by topic", "पाठ्यक्रम और विषयवार प्रश्न")}</h1><p class="lede">'
            + bi(f'UPSC’s syllabus for the Mains papers, line by line. Open a line to see what was asked on it ({span}) and which chapters of this site give the facts.',
                 f'मुख्य परीक्षा के प्रश्नपत्रों का UPSC पाठ्यक्रम, पंक्ति-दर-पंक्ति। किसी पंक्ति को खोलें: उस पर क्या पूछा गया ({span}) और तथ्य इस साइट के किन अध्यायों में हैं।')
            + '</p><div class="filters">' + ''.join(f'<a class="btn" href="#{p["id"]}">{bi(p["en"], p["hi"])}</a>' for p in papers) + f'</div>{sec}</main>{css}')
    js = "<script>(function(){function o(){var e=location.hash.length>1&&document.getElementById(location.hash.slice(1));if(e&&e.tagName==='DETAILS'){e.open=true;e.scrollIntoView()}}addEventListener('hashchange',o);o()})();</script>"
    (dst / 'topics.html').write_text(B.shell('Mains syllabus and questions by topic', body, depth=1, active='mains', scripts=js, desc='UPSC Mains syllabus line by line with the questions asked on each topic, in English and Hindi.'), encoding='utf-8')

    # pages written in markdown
    pages = []
    for p in sorted(src.glob('*.md')):
        if p.name.endswith('.hi.md'):
            continue
        meta, en, hi = B.read_md_pair(p)
        (dst / f'{p.stem}.html').write_text(B.note_page(meta, en, hi, 1, 'mains', [home, hub]), encoding='utf-8')
        pages.append((float(meta.get('order', 50)), p.stem, meta))
    pages.sort(key=lambda x: x[0])

    # answer writing
    body = (f'<main class="page mains">{crumb(home, hub)}<h1>{bih("Write an answer", "उत्तर लिखें")}</h1><p class="lede">'
            + bi('One real UPSC question a day. Write it here or on paper against the clock, check it yourself, and only then open the outline.',
                 'हर दिन UPSC का एक असली प्रश्न। घड़ी देखकर यहाँ या काग़ज़ पर लिखें, स्वयं जाँचें, और तभी रूपरेखा खोलें।')
            + f'</p><div id="mw"></div></main>{css}')
    (dst / 'write.html').write_text(B.shell('Mains answer writing', body, depth=1, active='mains', desc='Daily UPSC Mains answer writing with a timer, a self-check list and answer outlines.',
                                            scripts='<script src="../assets/mains.js"></script><script>' + B.tool_js('mains.js') + '</script>'), encoding='utf-8')

    # the hub
    tile = lambda u, a, b, c, d, go='': f'<a class="tile{go}" href="{u}"><span class="t">{bih(a, b)}</span><span class="d">{bi(c, d)}</span></a>'
    rows = ''
    for y in years:
        mine = [x for x in sets if x['year'] == y]
        rows += (f'<details class="my"{" open" if y == max(x["year"] for x in sets) else ""}><summary class="tl-g"><b>{y}</b> <span class="small muted">'
                 + bi(f'{sum(x["n"] for x in mine)} questions', f'{sum(x["n"] for x in mine)} प्रश्न') + '</span></summary>')
        for s in (x for x in sets if x['year'] == y):
            p = pid[s['paper']]
            d = (bi(f'{s["n"]} questions, {s["done"]} with outlines', f'{s["n"]} प्रश्न, {s["done"]} की रूपरेखा तैयार') if s['done'] else bi(f'{s["n"]} questions', f'{s["n"]} प्रश्न'))
            rows += (f'<div class="tr"><span class="bub" data-set="{s["id"]}" data-n="{s["n"]}"></span><div><a class="nm" href="{s["id"]}.html">{bih(p["en"], p["hi"])}</a><div class="ds">{d}</div></div>'
                     f'<div class="acts"><a class="btn" href="{s["id"]}.html">{bi("Open", "खोलें")}</a></div></div>')
        rows += '</details>'
    nl = ''.join(f'<a href="{stem}.html"><b>{bih(m.get("title", ""), m.get("title_hi", ""))}</b><span class="d l-en">{E(m.get("desc", ""))}</span><span class="d l-hi sub">{E(m.get("desc_hi", ""))}</span></a>' for _, stem, m in pages)
    body = (f'<main class="page mains">{crumb(home)}<h1>{bih("Mains: the written examination", "मुख्य परीक्षा")}</h1><p class="lede">'
            + bi('Mains starts on 20 August 2027, 89 days after Prelims. Until Prelims, one answer a day is enough; after it, this section is the daily work.',
                 'मुख्य परीक्षा 20 अगस्त 2027 को, प्रारंभिक परीक्षा के 89 दिन बाद शुरू होगी। प्रारंभिक परीक्षा तक दिन में एक उत्तर काफ़ी है; उसके बाद यही खंड रोज़ का काम है।')
            + '</p><div class="today">'
            + tile('write.html', 'Write today’s answer', 'आज का उत्तर लिखें', 'A real question, a timer, a checklist and the outline', 'असली प्रश्न, घड़ी, जाँच सूची और रूपरेखा', ' go')
            + tile('topics.html', 'Syllabus and topics', 'पाठ्यक्रम और विषय', 'What UPSC asked on each line of the syllabus', 'पाठ्यक्रम की हर पंक्ति पर UPSC ने क्या पूछा')
            + '</div><div id="mains-prog" class="small muted" style="margin-top:10px"></div>'
            + (f'<section class="sec"><h2>{bih("Learn", "सीखें")}</h2><div class="nl">{nl}</div></section>' if nl else '')
            + f'<section class="sec"><h2>{bih("Previous Mains papers", "पिछले वर्षों के मुख्य परीक्षा प्रश्नपत्र")}</h2><p class="sub">{bi("UPSC’s own questions in both languages, with outlines being added newest first.", "दोनों भाषाओं में UPSC के अपने प्रश्न; रूपरेखाएँ नए वर्ष से शुरू करके जोड़ी जा रही हैं।")}</p><div class="tl">{rows}</div></section>'
            + f'</main>{css}')
    js = ("<script>(function(){var d={};try{d=JSON.parse(localStorage.getItem('upsc-mains'))||{}}catch(e){}var k=Object.keys(d).filter(function(x){return d[x].d}),n=k.length,p=document.getElementById('mains-prog');"
          "if(n)p.innerHTML='<span class=\"l-en\">Answers written so far: '+n+'</span><span class=\"l-hi sub\">अब तक लिखे उत्तर: '+n+'</span>';"
          "document.querySelectorAll('[data-set]').forEach(function(b){var s=b.getAttribute('data-set')+'-',c=k.filter(function(x){return x.indexOf(s)===0}).length;if(c)b.className='bub '+(c>=+b.getAttribute('data-n')?'done':'half')})})();</script>")
    (dst / 'index.html').write_text(B.shell('UPSC Mains 2027', body, depth=1, active='mains', scripts=js, desc='UPSC Mains 2027: official papers with answer outlines, daily answer writing, syllabus by topic and notes, in English and Hindi.'), encoding='utf-8')
    print(f'mains: {len(sets)} papers, {len(qs)} questions, {sum(1 for q in qs if "o" in q)} outlines, {len(pages)} pages')
    return {'sets': sets, 'n': len(qs), 'pages': pages}
