# Scheduled updates: procedures

Two scheduled tasks keep this site current until UPSC Prelims on **Sunday 23 May 2027**. Each run starts fresh, so it must follow this file exactly.

Flashcards and the study plan are generated from `data/notes`, so keep each English note and its Hindi twin in step line by line (same bullets, table rows and mind-map lines); the build stops with an error if they do not match.

The detailed chapters in `data/detail/` are a second place where the same facts appear. When a fact changes, search `data/` for it and correct the notes, the detailed chapter, the NCERT notes and the questions together, in both languages. Do not change the chapter headings or the `.pyq` files.

## 0. Setup for every run

1. Work in the folder that holds the checkout of `abhishek-p-git/upsc` (in cloud sessions normally `/home/user/upsc`). If there is no such checkout, attach the repository with push access (owner `abhishek-p-git`, repo `upsc`), clone it as the tool instructs, and `cd` into it.
2. `git pull --rebase` before changing anything.
3. Today's date means today in India (Asia/Kolkata). If today is **after 23 May 2027**, change nothing and report that the scheduled task can now be deleted.
4. Everything is bilingual: every question, option, answer note, explanation and digest exists in English and Hindi. Hindi files mirror the English ones block by block, in the same order, with the same answer letters.
5. Write everything in your own words. Never copy sentences from news articles. Verify facts against primary or official sources (PIB, ministry and regulator websites, RBI, ECI, ISRO, UN agencies, official reports) or at least two reputable outlets (The Hindu, Indian Express, AIR/DD News).
6. Finish every run with:
   ```
   python3 tools/build.py            # must print no errors; duplicate-question warnings must be fixed
   python3 tools/smoke.py <new or changed pages> index.html ca-live/index.html updates.html
   git add -A && git commit -m "<message>" && git pull --rebase && git -c push.negotiate=true push
   ```
   If `git pull --rebase` stops on a conflict in `data/pages/updates.md` (another run added an entry), keep both entries, newest first, then `git add` the file and `git rebase --continue`. For any other conflict, rebuild with `python3 tools/build.py` after resolving the source files under `data/`, never by hand-editing generated HTML.
   The build also writes `sw.js`, `manifest.webmanifest` and `assets/offline.json` (the list of pages readers can save for use without internet, with a short hash of each). Commit them with the rest; they need no other step.
   End commit messages with the attribution lines the session provides, if any. If the smoke test cannot run (no browser), say so in the report; the build must still pass.

## 1. Current affairs live set (every 3 days)

**Goal:** one dated set of about 25 UPSC Prelims-style questions on the news since the previous set, plus a short news digest.

1. Find the previous set: the newest `data/ca-live/ca-live-YYYY-MM-DD.txt`. The new set covers the day after its date up to yesterday. If there is no previous set, cover 25 November 2026 to yesterday.
2. Research the period thoroughly with web search: polity and governance (bills, acts, judgments, constitutional bodies, elections), economy (RBI, budget items, schemes, data releases, trade), international relations (summits, agreements, organisations, visits), environment (species, protected areas, reports, conventions, climate), science and technology (space, defence, health, biotech, digital), reports and indices, places in the news, culture and heritage, important days and awards (light weight). Prefer items that connect to a static concept UPSC can test.
3. Avoid repeats: before using a news item, search the existing files (`grep -ril "<keyword>" data/`). Never reuse a question; a fresh angle on a recurring topic is fine.
4. Write `data/ca-live/ca-live-YYYY-MM-DD.txt` (today's date) in the format described at the top of `tools/build.py`:
   ```
   # id: ca-live-YYYY-MM-DD
   # title: CA Live: <period, e.g. 7–9 Dec 2026>
   # subject: Current Affairs
   # desc: <one line listing the main themes>
   # minutes: 30
   # date: YYYY-MM-DD
   # period: <period>
   ```
   - 25 questions (at least 15 if the period was unusually quiet). Use topic lines (`T:`) such as Polity, Economy, International Relations, Environment, Science and Technology, Schemes and Reports, Places and Culture.
   - Mix the UPSC formats: "How many of the above statements are correct?", "Which of the statements given above is/are correct?", pair matching ("How many of the above pairs are correctly matched?"), and direct single-answer questions. Every question has exactly one correct option.
   - In three-statement questions ("1 and 2 only" type), vary how many statements are right: about 35–40% with one, 40–50% with two, 15–25% with all three, as in the real papers. The wrong statement must not always be the last one. If every such question has exactly two right, readers can guess. When only one statement may be right, write "is/are correct?". Check with `python3 tools/check_mix.py data/ca-live/ca-live-YYYY-MM-DD.txt` before writing the Hindi file.
   - In questions with a numbered list, give each statement its own line in `EXP:`, starting "Statement 1 is correct:" or "Statement 2 is wrong:" (Hindi "कथन 1 सही है:", "कथन 2 गलत है:"; for pairs "Pair 1 is correct:", "युग्म 1 सही है:"). The page `truefalse.html` takes these lines as the reason for each statement. If `build.py` prints "answer and explanation disagree about a statement", one of the two is wrong: check and correct it.
   - `EXP:` explains the news and the static concept behind it. Each `a=`…`d=` note says why that option is right or wrong.
   - Dates and figures must be exact and verified. State "as of <date>" when a figure can change.
5. Run `python3 tools/rebalance.py data/ca-live/ca-live-YYYY-MM-DD.txt` to spread correct answers across a–d. Code-style options ("1 and 2 only", "Only two") are not moved, so vary their positions yourself. Then write the Hindi file `ca-live-YYYY-MM-DD.hi.txt` from the rebalanced English, keeping the same option order and answer letters. Hindi header lines: `# title:` and `# desc:` only. Use standard UPSC Hindi: "उपर्युक्त में से कितने कथन सही हैं?", "उपर्युक्त में से कौन-सा/से कथन सही है/हैं?", "नीचे दिए गए कूट का प्रयोग कर सही उत्तर चुनिए:", "केवल 1 और 2", "केवल एक / केवल दो / तीनों / कोई नहीं"; notes start with "सही:" or "गलत:".
6. Write the digest `data/ca-live/ca-live-YYYY-MM-DD.digest.md` and `ca-live-YYYY-MM-DD.digest.hi.md`:
   ```
   ---
   title: News digest: <period>
   title_hi: समाचार सार: <period in Hindi>
   desc: The news of <period> in short, with the Prelims angle for each item.
   desc_hi: <Hindi>
   ---
   ## Polity and governance
   - **<Item>**: what happened, in one or two lines. *Prelims angle:* the static fact or concept to remember.
   ## Economy
   ...
   ```
   Use the same `## ` sections, in the same order, in both files (the site pairs them). 10 to 20 items in all.
7. Add a log entry at the top of the entries in `data/pages/updates.md` (below the introduction), newest first:
   ```
   ### YYYY-MM-DD
   - Added CA live set for <period> (<n> questions) and its news digest. / <period> का CA लाइव सेट (<n> प्रश्न) और समाचार सार जोड़ा।
   ```
8. Build, smoke-test `ca-live/ca-live-YYYY-MM-DD.html`, the digest page, the month test and the home page, then commit with the message `CA live: <period>` and push.
9. Report: the period covered, number of questions, the main stories, and anything you could not verify.

## 2. Weekly fact check

**Goal:** dated facts in the bank and the notes stay correct up to exam day.

1. Collect candidate facts from `data/current-affairs/`, `data/ca-live/`, `data/other/`, `data/csat/`, `data/mock/` (the full GS mocks), `data/notes/`, `data/detail/` (the detailed chapters) `data/atlas/` (the facts on the map page) and `data/schemes/schemes.txt` (the government schemes page; a scheme that is new, renamed, extended or has a new amount goes there too, in the lines `gives` and `new`) and `data/mains/` (the answer outlines of the Mains papers): office-holders (President, Vice-President, Prime Minister, Chief Justice, Chief Election Commissioner, RBI Governor, CAG, chairs of commissions, heads of UN and international bodies), policy rates and current figures (repo rate, inflation, GDP estimates, forex reserves), counts that grow (Ramsar sites, tiger reserves, UNESCO World Heritage Sites, biosphere reserves, GI tags, states with something), rankings and index positions, "current/latest/recently/at present/as of" statements, and scheme targets with deadlines.
   Useful search: `grep -rniE "current|at present|latest|recently|as of|governor|chief justice|election commissioner|repo rate|ramsar|tiger reserve|world heritage|ranked|index" data/`
2. Every week, check all office-holders and policy rates, plus about a quarter of the other candidates (rotate so the whole set is covered every four weeks; note in the log which slice you checked).
3. Verify against official sources first. If a fact has changed:
   - Fix the English and Hindi files together: question, options, answer, explanation and notes. Keep the answer letter identical in both.
   - If a question can no longer be made correct cleanly, rewrite it around the stable concept.
   - Fix the same fact wherever it appears in the notes.
4. Add a log entry at the top of the entries in `data/pages/updates.md`:
   ```
   ### YYYY-MM-DD (weekly fact check)
   - Checked: <what you checked>. / जाँचे गए: <...>
   - Changed: <file, question id, old → new>, or "No changes needed". / बदला गया: <...>
   ```
5. Build, smoke-test the changed pages and `updates.html`, commit with the message `Weekly fact check: YYYY-MM-DD`, and push.
6. Report what you checked, what changed, and anything that needs the owner's judgement.

## 3. NCERT chapter-wise notes (one book at a time)

The book list and reading order live in `data/ncert/plan.json`. A book appears on the site as soon as `data/ncert/<book-id>.md` exists; until then the NCERT index shows it as "Coming soon".

1. Pick the next book: the first book in plan.json order with `"tier": "first"` and no `.md` file yet; only when every "Read first" book is done, the first `"tier": "more"` book without a file. Write one book per run.
2. Confirm the chapter list of the **current NCERT edition** (rationalised 2023-24 or later) with a web search before writing. For Classes 6–8 social science, use the older editions (*Our Pasts*, *The Earth: Our Habitat* and so on) that UPSC aspirants still use, and say so in `desc`.
3. Write `data/ncert/<book-id>.md` with front matter (`id`, `title` "Class N: Book title", `title_hi`, `desc`, `desc_hi`, `subject`) and **one `## Chapter N: <title>` section per chapter**, in book order.
   - 5–8 bullets per chapter in your own words: the chapter's argument, the key facts, dates, terms and examples UPSC can ask. Never copy the textbook's sentences.
   - Use a table, `flow` or `mindmap` block where it helps comparison or recall.
   - A drawing goes in a `fig` block: first line ```` ```fig <name> ````, then one caption line, then the closing fence. The drawing itself is `data/figures/notes/<name>.svg`, one file for both languages with labels written `[[English|Hindi]]`. Put the block at the same place in the English and the Hindi file. If a fact shown in a drawing changes, change its label too (`grep -l` the word in `data/figures/notes/`).
   - End each chapter with a ```` ```box Prelims angle ```` block (what UPSC asks, common traps) and, where facts have changed since the book was printed, a ```` ```box Updates since the book ```` block. Verify every update with a web search.
4. Write `data/ncert/<book-id>.hi.md` with the **same number of `## ` sections in the same order** ("## अध्याय N: …"), same tables and boxes, translated faithfully (the build fails if section counts differ).
5. `python3 tools/build.py`, smoke-test `ncert/index.html` and the new page, log the book in `data/pages/updates.md`, commit "NCERT notes: Class N <book title>" and push.

## 4. Mains papers and outlines

`data/mains/topics.txt` holds the papers and UPSC's syllabus lines; `data/mains/<paper>-<year>.txt` and `.hi.txt` hold one real paper each; `data/mains/*.md` with `.hi.md` are pages such as the writing guide. The line formats are described at the top of `tools/mains.py`.

1. The question text is UPSC's own, word for word, in both languages, from the PDF on upsc.gov.in. The PDFs are scans: read the page image wherever the recognised text looks wrong.
2. An outline (`A`, `I`, `*`, `-`, `C`, `V`) is our own work. Keep a 10-mark outline near 200 words and a 15-mark one near 280. Name places, laws and judgments; check every date and figure as in section 2.
3. The Hindi file has the same questions in the same order and the same number of headings, points and table rows; the build stops if it does not.
4. Topics in the `N:` line come from `topics.txt`; the first one is the main topic.
