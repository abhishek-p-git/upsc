"""Flashcards made from the notes, so a fact corrected in data/notes is corrected on its card too.

A card comes from: a table row (first cell = front), a bullet that opens with a **bold term**
(term = front), or a mind-map leaf written "term: fact". English and Hindi notes are paired line by line.
"""
import hashlib, re
import notes_md

LEAD = re.compile(r'^\*\*([^*]+)\*\*\s*[:,]?\s*(.*)$')


def _items(text):
    """Flat list of (kind, section, data) in document order; identical shape in both languages."""
    out, sec, fence, table, path = [], '', None, None, []
    for ln in text.split('\n'):
        if ln.startswith('```'):
            fence, table, path = (None if fence is not None else ln[3:].split(' ')[0].strip()), None, []
            continue
        if fence == 'mindmap' and ln.strip():
            lvl = (len(ln) - len(ln.lstrip(' '))) // 2
            path = path[:lvl] + [ln.strip()]
            out.append(('leaf', sec, (list(path[:-1]), ln.strip())))
            continue
        if fence is not None:
            continue
        if ln.startswith('## '):
            sec, table = ln[3:].strip(), None
        elif ln.startswith('|'):
            cells = [c.strip() for c in ln.strip().strip('|').split('|')]
            if table is None:
                table = cells
            elif not set(''.join(cells)) <= set('-: '):
                out.append(('row', sec, (table, cells)))
        else:
            table = None
            if ln.startswith('- '):
                out.append(('bullet', sec, ln[2:].strip()))
    return out


def _blank(s):
    return not s or s in ('—', '-', '–')


def _face(kind, data):
    """(context, front, back_html) or None when the line does not make a good card."""
    inl = notes_md._inline
    if kind == 'row':
        head, cells = data
        if _blank(cells[0]) or len(cells) != len(head):
            return None
        back = ''.join(f'<div><b>{inl(h)}</b>{inl(c)}</div>' for h, c in zip(head[1:], cells[1:]) if not _blank(c))
        return (head[0], inl(cells[0]), back) if back else None
    if kind == 'bullet':
        m = LEAD.match(data)
        if not m or len(m.group(2)) < 20:
            return None
        return '', inl(m.group(1).rstrip(':')), f'<div>{inl(m.group(2))}</div>'
    path, txt = data
    if ': ' not in txt or not path:
        return None
    a, b = txt.split(': ', 1)
    return ' › '.join(path[1:]), inl(a), f'<div>{inl(b)}</div>'


def _hindi_bullet(txt):
    """Hindi word order can put the bold term later in the line: show the term, then the whole line."""
    m = re.search(r'\*\*([^*]+)\*\*', txt)
    return ('', notes_md._inline(m.group(1).rstrip(':')), f'<div>{notes_md._inline(txt)}</div>') if m else None


def build(notes):
    """notes: [(meta, english_md, hindi_md)] -> [{id, d(eck), s, sh, c, ch, f, fh, a, ah}]"""
    cards, seen = [], set()
    for meta, en, hi in notes:
        ei, hidx = _items(en), _items(hi) if hi else []
        if hidx and [x[0] for x in ei] != [x[0] for x in hidx]:
            raise SystemExit(f'flashcards: the English and Hindi notes "{meta["id"]}" do not line up')
        for i, (kind, sec, data) in enumerate(ei):
            face = _face(kind, data)
            if not face:
                continue
            cid = meta['id'] + '-' + hashlib.sha1(f'{sec}|{face[0]}|{face[1]}'.encode()).hexdigest()[:8]
            if cid in seen:
                continue
            seen.add(cid)
            card = {'id': cid, 'd': meta['id'], 's': sec, 'c': face[0], 'f': face[1], 'a': face[2]}
            if hidx:
                h = _face(kind, hidx[i][2]) or (_hindi_bullet(hidx[i][2]) if kind == 'bullet' else None)
                if h:
                    card.update(sh=hidx[i][1], ch=h[0], fh=h[1], ah=h[2])
            cards.append(card)
    return cards
