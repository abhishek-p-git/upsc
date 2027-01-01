"""Markdown renderer for notes pages, with three custom blocks:

```mindmap            first line = centre topic; indent children by 2 spaces per level
Fundamental Rights
  Equality (Art 14-18)
    Art 17: untouchability abolished
```

```flow               steps separated by " > " (one chain per line)
Bill introduced > First reading > Committee > Second reading > Third reading
```

```box Remember       callout; the text after "box" is the title
Plain markdown inside.
```

```fig earth-layers    drawing data/figures/notes/earth-layers.svg; the lines below are the caption
The crust is thinnest under the oceans.
```

One SVG serves both languages: a label is written [[English|Hindi]]. Colours are classes from site.css (.nf), never
fixed values, so that the drawing also works in dark mode. <use href="#nf-india"/> draws the outline kept in
data/figures/notes/_india.svg; each outline is put into a page once.

Notes come in pairs: name.md (English) and name.hi.md (Hindi) with the same number of
"## " sections, so the two languages can be shown side by side section by section.
"""
import html, pathlib, re
import markdown

FIGS = pathlib.Path(__file__).resolve().parent.parent / 'data' / 'figures' / 'notes'
_FENCE = re.compile(r'^```(mindmap|flow|box|fig)([^\n]*)\n(.*?)^```\s*$', re.M | re.S)


def _md(text):
    return markdown.markdown(text, extensions=['tables', 'sane_lists'])


def _inline(text):
    # a node or step that begins with "+ ", "- ", "# " or "1. " is text, not a list or heading
    out = _md(re.sub(r'^(\d*)([-+*#.)])(?=\s)', r'\1\\\2', text)).strip()
    if out.startswith('<p>') and out.endswith('</p>') and out.count('<p>') == 1:
        out = out[3:-4]
    return out


def _mindmap(body):
    lines = [l.rstrip() for l in body.split('\n') if l.strip()]
    if not lines:
        return ''
    root, rest = lines[0].strip(), lines[1:]
    items = []
    for l in rest:
        ind = (len(l) - len(l.lstrip(' '))) // 2
        items.append((max(1, ind), l.strip()))
    out, depth = [], 0
    for lvl, txt in items:
        while depth < lvl:
            out.append('<ul>')
            depth += 1
        while depth > lvl:
            out.append('</li></ul>')
            depth -= 1
        if out and out[-1] != '<ul>':
            out.append('</li>')
        out.append(f'<li><span class="node d{lvl}">{_inline(txt)}</span>')
    while depth > 0:
        out.append('</li></ul>')
        depth -= 1
    return f'<div class="mm" role="tree"><span class="node root">{_inline(root)}</span>{"".join(out)}</div>'


def _flow(body):
    rows = []
    for l in body.split('\n'):
        if not l.strip():
            continue
        steps = [s.strip() for s in l.split(' > ') if s.strip()]
        rows.append('<div class="flow">' + '<span class="ar" aria-hidden="true">›</span>'.join(
            f'<span class="st">{_inline(s)}</span>' for s in steps) + '</div>')
    return ''.join(rows)


def _box(title, body):
    t = f'<div class="ct">{_inline(title.strip())}</div>' if title.strip() else ''
    return f'<div class="callout">{t}{_md(body)}</div>'


def _fig(name, body, lang):
    p = FIGS / f'{name}.svg'
    if not p.exists():
        raise SystemExit(f'notes: no drawing {p}')
    svg = re.sub(r'\[\[(.*?)\|(.*?)\]\]', lambda m: m.group(1 if lang == 'en' else 2), p.read_text(encoding='utf-8').strip())
    wide = ' wide' if 'data-wide' in svg[:200] else ''
    return f'<figure class="nf{wide}"><div class="nf-s">{svg}</div><figcaption>{_inline(body.strip())}</figcaption></figure>'


def outlines(body):
    """the shared map outlines that the drawings on this page use, once"""
    ids = sorted(set(re.findall(r'href="#nf-([a-z]+)"', body)))
    return ''.join((FIGS / f'_{i}.svg').read_text(encoding='utf-8').strip() for i in ids)


def render(text, lang='en'):
    store = []

    def keep(m):
        kind, arg, body = m.group(1), m.group(2), m.group(3)
        htm = _mindmap(body) if kind == 'mindmap' else _flow(body) if kind == 'flow' else _fig(arg.strip(), body, lang) if kind == 'fig' else _box(arg, body)
        store.append(htm)
        return f'\n\nXXBLOCK{len(store) - 1}XX\n\n'

    text = _FENCE.sub(keep, text)
    out = _md(text)
    for i, h in enumerate(store):
        out = out.replace(f'<p>XXBLOCK{i}XX</p>', h).replace(f'XXBLOCK{i}XX', h)
    out = out.replace('<table>', '<div class="tw"><table>').replace('</table>', '</table></div>')
    return out


def split_front(text):
    meta = {}
    if text.startswith('---\n'):
        end = text.index('\n---', 4)
        for line in text[4:end].split('\n'):
            if ':' in line:
                k, v = line.split(':', 1)
                meta[k.strip()] = v.strip()
        text = text[end + 4:].lstrip('\n')
    return meta, text


def sections(text):
    """Split at '## ' headings -> [(title or '', body_markdown_including_heading)]"""
    parts = re.split(r'(?m)^(?=## )', text)
    out = []
    for p in parts:
        if not p.strip():
            continue
        m = re.match(r'## (.+)', p)
        out.append((m.group(1).strip() if m else '', p))
    return out


def render_pair(en_text, hi_text, after=None):
    """Returns (toc_html, body_html). Sections are paired by position."""
    en = sections(en_text)
    hi = sections(hi_text) if hi_text else []
    if hi and len(hi) != len(en):
        raise SystemExit(f'notes: English has {len(en)} sections but Hindi has {len(hi)}')
    toc, body = [], []
    for i, (t, md) in enumerate(en):
        sid = f's{i}'
        h_t, h_md = (hi[i] if hi else ('', ''))
        if t:
            toc.append(f'<li><a href="#{sid}"><span class="l-en">{html.escape(t)}</span><span class="l-hi">{html.escape(h_t)}</span></a></li>'
                       if h_t else f'<li><a href="#{sid}">{html.escape(t)}</a></li>')
        if h_md:
            body.append(f'<section class="pair" id="{sid}"><div class="l-en">{render(md)}</div>'
                        f'<div class="l-hi" lang="hi">{render(h_md, 'hi')}</div></section>')
        else:
            body.append(f'<section class="pair one" id="{sid}"><div>{render(md)}</div></section>')
        if after and i < len(after) and after[i]:
            body.append(after[i])
    body = ''.join(body)
    return '<ol class="toc-l">' + ''.join(toc) + '</ol>', outlines(body) + body
