#!/usr/bin/env python3
"""Browser smoke test (needs Playwright + Chrome/Chromium).

  python3 tools/smoke.py                 # every page in the site
  python3 tools/smoke.py path/to/page.html [--shots DIR]

Test pages: start in EN+HI, answer 3 questions, submit, check the review renders.
revision.html, practice.html, flashcards.html: practise a due mistake and a weak chapter; answer two cards.
Other pages: load and check there are no JavaScript errors.
Exit code 1 if anything fails.
"""
import pathlib, sys, os
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent


def browser(p):
    for exe in ('/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser', None):
        try:
            if exe and not os.path.exists(exe):
                continue
            return p.chromium.launch(executable_path=exe, args=['--no-sandbox']) if exe else p.chromium.launch(args=['--no-sandbox'])
        except Exception:
            continue
    raise SystemExit('No Chromium found')


def check(b, path, shots=None):
    pg = b.new_page(viewport={'width': 1280, 'height': 900})
    errs = []
    pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' and 'fonts.g' not in m.text and 'ERR_' not in m.text else None)
    pg.route('**/fonts.googleapis.com/**', lambda r: r.abort())
    pg.route('**/fonts.gstatic.com/**', lambda r: r.abort())
    pg.goto('file://' + str(path))
    info = ''
    if pg.locator('#go').count() and pg.locator('#app').count() and 'revision' not in path.name:
        pg.click('.langbar button[data-lang=both]')
        pg.click('#go')
        for i in range(3):
            pg.click('.opt >> nth=%d' % (i % 4))
            pg.click('#nx')
        pg.click('#sub'); pg.click('#yes'); pg.wait_for_selector('#rvl')
        info = 'review cards %d' % pg.locator('#rvl .rv').count()
    elif path.name == 'revision.html':       # a mistake that is due must be practisable from here
        pg.evaluate("localStorage.setItem('upsc-wrong', JSON.stringify({'polity-01-001': {n: 1, d: 0, t: 'x'}, 'pyq-2024-gs1-001': {n: 1, d: 0, t: 'x'}}))")
        pg.reload(); pg.click('#rv-go'); pg.click('#go'); pg.click('.opt >> nth=0')
        pg.click('#sub'); pg.click('#yes'); pg.wait_for_selector('#rvl')
        info = 'due question practised'
    elif path.name == 'practice.html':       # a weak chapter must be listed and practisable
        pg.evaluate("localStorage.setItem('upsc-seen', JSON.stringify(Object.fromEntries([1,2,3,4,5,6].map(i => ['polity-01-00' + i, i > 4 ? 1 : 0]))))")
        pg.reload(); pg.click('#pr [data-go] >> nth=0'); pg.wait_for_selector('#go'); pg.click('#go'); pg.click('.opt >> nth=0')
        pg.click('#sub'); pg.click('#yes'); pg.wait_for_selector('#rvl')
        info = 'weak chapter practised'
    elif path.name == 'truefalse.html':      # judge a round of ten of each kind of source, right and wrong answers mixed
        pg.click('#tf [data-o=n] >> nth=0')
        for k in range(5):
            pg.click(f'#tf [data-o=src] >> nth={k}'); pg.click('#tf-go')
            for i in range(10):
                pg.click(f'#tf [data-a] >> nth={i % 2}'); pg.wait_for_selector('#tf-res'); pg.click('#tf-next')
            pg.wait_for_selector('#tf-end')
            if k == 0:
                info = pg.inner_text('#tf-end').split('/')[0].strip()
            pg.click('#tf-more')
        c = pg.evaluate("JSON.parse(localStorage.getItem('upsc-tf')).c")
        if c[1] + c[3] != 50:
            errs.append('truefalse: 50 answers were given, %s were kept' % (c[1] + c[3]))
        info += ', 50 statements judged'
    elif path.name == 'flashcards.html':
        pg.click('#show'); pg.click('#yes'); pg.click('#show'); pg.click('#no')
        info = pg.inner_text('#cstat').split('\n')[0]
    elif path.name == 'schemes.html':        # search, then answer a whole round: right and wrong answers in turn, in every kind of question
        pg.fill('#sc-q', 'pension'); n = pg.locator('#sc .sc').count()
        bad = pg.evaluate("""() => { const T = SCHEME_TEST, out = []; T.all.forEach(x => [0, 1, 2].forEach(k => { for (let r = 0; r < 4; r++) { const c = T.make(x, k), o = c.o.map(v => v[0]);
          if (o.length !== 4 || new Set(o).size !== 4 || c.c < 0) out.push(x.i + '/' + k); } })); return out; }""")
        if bad or not n:
            errs.append(f'quiz questions without four different answers: {bad[:5]}, found {n}')
        pg.click('#sc-t [data-m=quiz]')
        for i in range(10):
            r = pg.evaluate('SCHEME_TEST.right()'); pg.click(f'#sc [data-o="{r if i % 2 else (r + 1) % 4}"]'); pg.click('#sc-next')
        pg.wait_for_selector('#sc-end'); info = '%d found, round finished, %d to read again' % (n, pg.locator('#sc .sc').count())
        if pg.locator('#sc .sc').count() != 5:
            errs.append('wrong number of missed schemes')
    elif path.name == 'atlas.html':          # both maps: tap a place, then answer one of each kind of question
        pg.wait_for_selector('#at-layers button')
        for m in ('india', 'world'):
            pg.click(f'#at-maps [data-map={m}]'); pg.wait_for_function(f"document.querySelector('#at-maps .on').dataset.map === '{m}' && document.querySelectorAll('.m-ar').length > 30")
            for i in range(pg.locator('#at-layers button').count()):
                pg.click(f'#at-layers button >> nth={i}')
                pg.click('#at-modes [data-m=find]'); pg.evaluate("document.querySelector('#at-map').scrollIntoView({block: 'end'})")
                
                for t in range(5):           # places close together: the first taps only zoom in
                    x, y = pg.evaluate('ATLAS_TEST.point(ATLAS_TEST.now())'); pg.mouse.click(x, y)
                    if pg.locator('#at-next').count():
                        break
                pg.wait_for_selector('#at-next')
                if not pg.locator('.at-res.ok').count():
                    errs.append('atlas: tapping the right place was marked wrong: ' + pg.evaluate('ATLAS_TEST.now()'))
                pg.click('#at-modes [data-m=name]'); pg.click('#at-panel [data-opt] >> nth=0'); pg.click('#at-next')
                pg.click('#at-modes [data-m=learn]')
        info = '%d places listed' % pg.locator('#at-list li').count()
    elif path.name == 'plan.html':
        info = '%d tasks today, %d weeks ahead' % (pg.locator('.task').count(), pg.locator('.wk').count())
    if shots:
        pg.screenshot(path=str(pathlib.Path(shots) / (str(path.relative_to(ROOT)).replace('/', '_')[:-5] + '.png')), full_page=False)
    pg.close()
    return errs, info


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    shots = sys.argv[sys.argv.index('--shots') + 1] if '--shots' in sys.argv else None
    if shots and shots in args:
        args.remove(shots)
    pages = [pathlib.Path(a).resolve() for a in args] or sorted(
        p for p in ROOT.rglob('*.html') if '.git' not in p.parts and 'data' not in p.parts)
    bad = 0
    with sync_playwright() as p:
        b = browser(p)
        for path in pages:
            errs, info = check(b, path, shots)
            status = 'OK ' if not errs else 'ERR'
            bad += bool(errs)
            print(f'{status} {path.relative_to(ROOT)} {info} {errs[:3] if errs else ""}')
        b.close()
    print(f'{len(pages)} pages, {bad} with errors')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
