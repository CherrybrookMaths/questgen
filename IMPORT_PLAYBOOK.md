# Import playbook: from a paper PDF to approved questions in the bank

> 14 Nov: start from CLAUDE.md. State files named below by their old paths (`work/import/`, `work/triage.json`, `tikz/tex/`,
> `tikz/all_results.json`, `out/`, `site/data/bank_v1.json`, ...) now live under `state/` at the same relative path; the database
> is `$QG_DB` (tools/paths.py).

Owner: Steve Yeung (CMC Education). Written 12 Nov 2026, after the full Year 12 Advanced import and review. Steve asked: "have you learnt lots about importing and tagging questions now? Is that logged somewhere?" and then said "yeah".

This file covers **how** to run an import. **What** the owner wants is in the specs, which have the final say:

- PARSE_SPEC: transcription and old syllabus.
- TAG_SPEC: tags and home topic.
- SOLUTION_SPEC: solutions and criteria.
- DIAGRAM_SPEC and DIAGRAM_FEEDBACK_LOG: redraws.
- VERIFY_SPEC: the independent checker.

Page/UI decisions: UI_SPEC.md. **Page code: edit `page_src/`, then run `python3 tools/build_page.py`; never edit `site/review.html` directly** (it is generated). A new Claude session has no memory of earlier ones. Read this file, RESUME.md and the specs before touching a batch.

## The pipeline, in order

Run one batch at a time, about 9 papers per batch.

| # | Step | Tool | Done when |
|---|------|------|-----------|
| 1 | Stage PDFs, copy check | `work/import/papers.json`, `src/<id>.pdf`, then `copy_check.py check <batch> <ids> --apply` (24 Nov, "Copy check before any API spend" below; `run_batch.py` runs it first) | Every paper and its solutions PDF are on disk; copies of bank papers are recorded and out of the batch |
| 2 | Parse | workflow `parse-batch` (PARSE_SPEC), one agent per paper | Each paper has a parse output |
| 3 | Load | `load.py <ids>`, then `house_style.py`, `tables.py`, `dedup.py <ids>`, `relabel_split.py` (split questions lose the outer letter) | Questions are in the DB, with duplicate copies hidden |
| 4 | Tag | TAG_SPEC agents, then `load_tags_batch.py` | Every answerable part is tagged and lead-in parts have no tags |
| 5 | Solutions | solution formatting (SOLUTION_SPEC), missing solutions, inferred criteria | Every part has a solution and criteria |
| 6 | Redraw diagrams | DIAGRAM_SPEC agents → `tikz/result_<batch>_*.json` → **`apply_diagrams.py` on every result file** → `tikz_render.sh` | `batch_check` shows no unmerged redraws |
| 7 | Verify | `prep_verify.py`, workflow `batch-verify` (VERIFY_SPEC), `render_audit.js` | `verify_out_*.json` for every question |
| 8 | Triage | `triage.py` (keeps every existing entry; only the batch's new questions get tiers, 9 Dec; never `--all` in an import) | No `pending` questions, and every question of the batch has an entry |
| 9 | Build | `build_bank.py` | `bank.json` and every `svg/<doc>.json` are rebuilt |
| 10 | Check | **`bash tools/prepublish.sh`**: build, export sources, page test, `batch_check.py` (see "Pre-publish page test" below) | It exits 0: every page check passed and 0 blockers. Publish exactly what `python3 tools/publish_set.py` lists (`--json` for the `files` map; its null entries delete files the artifact no longer needs, keep them), then `batch_check.py --mark-published` |
| 11 | Publish | Artifact publish of review.html plus **every** changed data file in one call (and any changed `site/vendor/` file: the map is `files` in tools/vendor_manifest.json), then `batch_check.py --mark-published` | The manifest is recorded |
| 12 | Homes and sync | the page's own home topic per new question into the DB: `python3 tools/homes.py <doc ids>` (23 Nov: serves site/ on a free port, runs tools/homes.js, the page's own qHome headless, and writes questions.home_topic, keeping owner homes; before, homes.js only printed them), then `python3 tools/home_rules.py <reviews export> --write` (owner filing rules, e.g. compound interest -> Financial mathematics, 17 Nov) and apply its ArtifactData batch; Drive sync (rename old copies "superseded", never trash) | Drive is current |

Whenever a background job starts or ends, update the jobs pill (db doc `progress/jobs`). Keep the owner's queued requests in db doc `progress/queue` too (`{items:[{id,title,detail,status:'queued'|'running'|'done',order,asked}],updated}`): it feeds the "N queued" pill and the Processes page (14 Nov).

## Models per step (16 Nov; owner: "I want improt to run tonight with teh optimal model layout", then "go")
Agents are started with the Agent tool's `model`; no API needed (owner: "I can't get the API working by tmrw. Does that mean we
are stuck using opus?"). Evidence: the owner's external trial (3 papers, 94 questions, blind-marked 16 Nov: Opus 129 / Sonnet 130 /
Haiku 123 of 131 written parts correct; Haiku left out or leaked diagrams in ~12 places) and the tagging test (paper 296, 42 parts:
main dot point exact Opus 34, Sonnet 27, Haiku 27).
| Step | Model |
|---|---|
| Parse (PARSE_SPEC) | sonnet |
| Solutions: formatting, missing solutions, criteria (SOLUTION_SPEC) | sonnet |
| Tag (TAG_SPEC) | opus |
| Diagrams (DIAGRAM_SPEC), verify (VERIFY_SPEC) | opus |
Haiku is not used. Files over 10 MB cannot come through the Drive connector: use a smaller copy of the same paper (a combined
"w Solutions" file) when there is one; otherwise import the questions and generate solutions (marked in the solution note).

## Import through the API (17 Nov, Batch 8)
Owner 17 Nov: "I want to do batch 8 via the api so we can get a cost estimate"; "we'll need API for usage limits too right? Lets just
set it up?"; on the key: "yes yes use qg anthropic key" (environment variable `QG_ANTHROPIC_API_KEY`; never printed or stored).
`tools/api_import.py <step> <batch>` runs the model steps (parse, split, tag, solfmt, gen, diagrams, verify) through the Messages API with
the same specs and the models above (Sonnet: parse, split, solutions; Opus: tagging, diagrams, verify), one run per paper (or chunk), so
each paper's cost is exact. The local steps between them are unchanged (load.py, post_load.py, split_batch.py, relabel_split.py,
prep_batch.py, apply_text.py, apply_diagrams.py, prep_verify.py, triage.py, add_to_bank.py, build_bank.py). Every call is logged with its
tokens and US$ (state/work/api_import/<batch>/calls.jsonl); `api_import.py cost <batch>` prints the table and writes cost.json.
Order used for Batch 8: parse → load.py → post_load.py → split_batch.py prep → split → split_batch.py apply → relabel_split.py →
prep_batch.py → tag + solfmt + gen (parallel) → apply_text.py → difficulty → difficulty-apply → apply_difficulty_reviews.py <difficulty export> → diagrams → apply_diagrams.py → prep_verify.py → verify → fix the
verifier's findings (source_corrections.py) → triage.py → add_to_bank.py → build_bank.py → render audit, recrop --check, prepublish.
Since 24 Nov the order starts with the **copy check** (below), and one driver runs it all up to `cost`:
`TZ=Australia/Sydney python3 tools/run_batch.py <batch> <doc ids>` (copy check → import_hold → parse → ... → apply_diagrams → dupes → verify → cost). It makes
work/<batch>/ first, logs each step to work/<batch>/logs/<step>.log (start/end in times.txt) and STOPS at the first step that exits
non-zero, printing the end of its log and the resume command (`--from <step>`; `--to <step>` stops early; `--steps` lists them;
`--difficulty-export <dir>` for apply_difficulty_reviews, else the page_difficulty mirror). Why: the 23 Nov night driver
(work/imp_1123n/run_batch.sh, untracked) went on after its split step crashed (FileNotFoundError: work/b16 did not exist), and every later
step of Batch 16 ran without the split. The session still keeps progress/queue and progress/jobs current (CLAUDE.md)
and runs the steps after verify by hand.

### Publish each batch as it finishes (30 Nov)
Owner 30 Nov: "Once a batch is done, lets get it up while the others continue to work, so that the checekr can continue his role".
In a multi-batch run, each batch is published (prepublish, publish, mark-published, push) as soon as its steps after verify are done, so
the checker can review it. The next batch waits until that publish is pushed: both write the same bank files, and mark-published commits
the whole checkout, so a batch still running would land half-done on main (the night run publishes from main). Cost: about 20 minutes per
publish added to the run.

### The batch's publish goes through the lanes (30 Nov)
Owner 30 Nov: "I don't want flags to block this session's publishes and vice versa. There has to be a way for them to run concurrently:
import, flags and page updates"; to the plan (database backup inside every publish + a "publishing now" marker): "Yeah lets implement
those." The import session's database is its own copy; flag runs and the night run publish from theirs. So a batch never publishes this
session's database as it stands:
1. At the start of the batch the database is copied to archive/ (CLAUDE.md rule); after a lane publish, `publish_lane.py end` leaves that
   copy for you (work/delta_base.txt). This is the batch's BASE.
2. When the batch has passed its checks: `import_hold.py release <batch>`, then
   `python3 tools/db_delta.py export <batch> <doc ids> --base <the base>` -> state/work/import/delta/<batch>.json.gz: every row of the
   batch's papers with its id, plus every other row the batch changed (copy-check marks on other documents, fingerprints, dupes on older
   questions) as guarded before/after ops. Commit it.
3. Publish: CLAUDE.md "Publish procedure" (lanes) with `--lane import --delta state/work/import/delta/<batch>.json.gz`: lock (wait while a
   flag run publishes), begin (newest backup + every flag script + this delta; a conflict stops with the row named, nothing written),
   publish, end (backup to Drive, push), release.
4. The next batch continues on the database begin built (it now holds the flag fixes too); its base is the copy `end` made.
New ids: load.py, post_load.py, split_batch.py, load_tags_batch.py, apply_text.py, apply_diagrams.py, source_corrections.py (and
merge_tags_v2.py, reconcile.py) take every new id from `db_delta.new_id_sql(<table>)`: the next id below 50,000,000. Flag fixes use the
range above it; SQLite's own max(id)+1 would follow one flag row up there and collide. A new tool that inserts rows does the same
(db_delta export refuses a batch with an id in the reserved range). Audited 1 Dec for the Message Batches run (every step run_batch.py runs):
no other insert into an id-keyed table; question_keys, part_difficulty, related_questions and data_tables take their key from their owner
row or paper. batch_check BLOCKS a row at id >= 50,000,000 that no flag script inserted (flag_edits.py `unrecorded_reserved`).

### Copy check before any API spend (24 Nov; owner 23 Nov: "yes I do want c as well.")
Schools sit commercial trials under their own name, and the API import paid for papers already in the bank: 2022 NEAP AT4 (doc 277,
Batch 12, US$6.44) is 2022 Knox AT4 (doc 1612, Batch 11); 2021 King's AT4 (doc 1051, Batch 17, US$3.07) is the 2021 PEM trial (doc 1315,
Batch 16). `python3 tools/copy_check.py check <batch> <doc ids> [--apply]` (about 2 s a batch, no API) compares each new paper's PDF
text (`pdftotext -raw` of every file of the paper in src/) with every bank paper's questions in the database, word 3-shingles as in
dedup.py: a bank question is found when half its shingles are in the paper's text; `found` = share of the bank paper's questions found,
`share` = share of all its question shingles found. COPY when found >= 0.6 and share >= 0.5 (papers earlier in the same batch: PDF to
PDF, shingles shared / the smaller paper's >= 0.6). `--apply` records each copy as the repo already does (every file of the paper:
documents.status duplicate_file, "copy of document <original>: ..."; questions.db backed up to archive/ first), drops it from the
batch in state/work/import/batches.json, and run_batch.py then runs inventory.py, which takes it out of its lane batch ("recorded as copies
of another file (never imported)") and lists it under Processes > Papers > Copies. Report: state/work/import/copy_check/<batch>.json;
`api_import.py parse` refuses a paper with no check in that report, or one recorded as a copy.
Thresholds, from the evidence (`python3 tools/copy_check.py evidence b11 b12 b13 b15 b16 b17 b18 b19 b20`: each paper against the bank as
it was before its batch): flagged 277 (found 0.97 / share 0.85 vs 1612), 1051 (0.67 / 0.58 vs 1315) and **1550, 2021 Western Mathematics
AT4 (0.76 / 0.79 vs 1316, 2021 Ryde AT4)**: a third copy, already imported in Batch 17 (dedup.py links 30 of its 34 questions to Ryde's at
>= 0.65). Every other paper: found <= 0.41, share <= 0.33; against the whole bank the closest non-copies are 2020 Grafton / Hurlstone /
Moorebank (found <= 0.53, share <= 0.42; 14-15 shared questions each, real overlap that dedup handles). Not checkable: scans with no text
layer (no OCR here; "unchecked", imported as normal): 2022 King's AT4 (doc 1052, scan, Batch 13) is the same exam as 2022 Independent
AT4 (doc 1330, Batch 11; dedup links 32 of 33 questions) and went through unflagged. A copy found after import (1051, 1550, 1052) is
not recorded by the tool: whether to retire it is the owner's call.
**Partial copies ("look") and the first one dropped (1 Dec, run s20).** 2021 Newington College AT4 (doc 5984) checked "look" (found 0.56,
share 0.47 against 2021 Norwest Christian College AT4, doc 235: under the copy line, so it was imported). About 18 of its questions are
word for word in 235: both are built from the same bought-in paper. Owner 1 Dec, verbatim: "lets  xdrop newington". It was taken out
mid-import (after tag and solutions, before the held build): every row of the paper deleted from the run's database (questions, parts,
solutions, figures, MCQ options, data tables, related_questions, its runs row; 41 questions, ids 10200-10240; backup in archive/ first),
documents.status 'duplicate_file' with failure_reason "partial copy of document 235: ... owner 1 Dec "lets  xdrop newington"" (so the
inventory lists it under Copies, takes it out of its lane batch and parse refuses it), dropped from the hold (hold.json s20 `dropped`)
and from the step inputs (tag/in, solfmt_in, gen_in, tikz groups; originals and its outputs in work/s20/dropped_5984/, untracked).
Spent on it before the drop: US$1.06 (parse 0.70, tag 0.19, gen 0.09, solfmt 0.08). Lesson: a "look" verdict is a paper to read
against its best match before the parse, not after.

### Duplicates by numbers (25 Nov; owner: "I found two trapezoidal rule questions which are duplicates. I thought we were checking for dupes upon import? Or at least after import?" / "I like it was NEAP and either caringbah or carlingford" / to the plan: "Yes do that.")
Why: dedup.py called a pair 'duplicate' only at word-shingle Jaccard >= 0.85; 2022 Caringbah AT4 Q24 (6620) and 2022 NEAP AT4 Q29 (6972)
differ only by "four applications of" (0.82), so they were 'numbers_changed' and both showed in the Bank. Now (tools/dedup.py
`same_numbers`, `relation`): Jaccard >= 0.75 AND every number the same (stem, parts, MCQ options, option tables, data tables, and the
diagram's labels read from its TikZ source: node text, \foreach lists a node prints, pgfplots ticks; coordinates are not compared),
every formula the same (sin x against cos x differs), no conflicting number words, the same course, MCQ-or-not and number of parts ->
'duplicate'. A figure with no TikZ source (a crop) makes the pair "unknown": it stays 'numbers_changed'. At load (post_load ->
`dedup.py <ids>`) the new diagrams are not redrawn yet, so `run_batch.py` step `dupes` (after apply_diagrams) runs
`dedup.py --numbers <ids>` to upgrade the batch's pairs. `dedup.py --self-check` (read only) reproduces 6620 ~ 6972 -> duplicate and
two real numbers-changed pairs (1313 ~ 3419, x < 6 against x < -6; 2272 ~ 2545, x/(x^2+1) against x/(x^2-1)).
Which copy the Bank keeps is build_bank's existing rule: approved first (since 25 Nov also approved on the page, page_reviews mirror),
then no graph-option gap, not in the review queue, has solutions, then the lowest id (the earlier import); a pair of papers whose copies
mostly run one way is hidden the same way round. Sweep of the bank (work/dupes_1125/sweep.py, sweep.txt / sweep.json): 118 pairs at
>= 0.75 not already hidden; 52 recorded as 'duplicate' (50 questions newly hidden), 66 kept. Cross-course pairs (a question set in both
the Standard and the Advanced HSC) were left as they are: the Bank is split per course, so a hidden Standard copy of an Advanced
question disappears from the Standard bank (55 such copies were already hidden before 25 Nov; the owner's call). **Superseded 1 Dec**
(owner: "Questions can go across courses."): copies are hidden only within one course (below).

### Duplicate checker, three bands (1 Dec)
Owner 2 Dec, after the numbers (one-time queue ~540 pairs at 0.5, ~480 questions held out of exams until the checker answers): "Can we put the duplicate checker live?" = option 1 as built, floor 0.5.
Owner 1 Dec, verbatim: "We need a more robust duplicate checker or else it will keep happenning.", "Questions can go across courses.",
"yes retire the paper if its the same obviously." and "Should questions get thrown into a duplicate checker queue if falling below a
certain confidence percetage? This should never allow duplicates through. be conservative". The 25 Nov rule stands: "same numbers
everywhere -> duplicate; any number differs -> keep as numbers_changed".
Why: the 1 Dec audit (read only) found about 120 same-course pairs of one question both visible in a Bank: the same-numbers check ran only at
Jaccard >= 0.75, figure and table keys counted as words, questions under 6 words were skipped, formatting made copies "differ" (\overline
against \bar, `$6\%$` against 6%, `$\$2467$` against \$2467, 5cm against 5 cm, \text{Male} against Male, 370 000 against 370000), names
(Charles / Charlie) and formulas were compared one by one; and 75 Standard copies of Advanced questions were hidden from the Standard bank.
**What tools/dedup.py does now** (score = Jaccard of word 3-shingles of the NORMALISED text: layout and figure/table keys out, \text{}
unwrapped, \overline = \bar, \% and \$ forms, thousands separators and 5cm split, capitalised names masked; a text under 6 words matches
only when its normalised text is the same; the maths compared as one stream of functions and operators; numbers compared as a set):
1. **'duplicate', hidden (certain only):** score >= HIGH (0.75), every number the same (text, options, option table, data tables, diagram
   labels), the same maths, names, option wording and shape (MCQ or not, number of parts), and every diagram pinned by numbers in its
   labels: a crop, a diagram that prints only letters or axis ticks, or diagrams as MCQ options are never hidden automatically.
2. **'check', queued for the checker:** every other same-course pair at score >= FLOOR (0.5) that is not a clear variant: names only,
   diagram or options only, a crop, the same numbers under HIGH, one number or one formula changed, numbers on one side only, a different
   shape. The pair waits in Review › Possible copies, side by side, never in its paper's walk (owner 2 Dec: "It has to show duplicates side by
   side, not just alone, has to be a separate place, not OPEN those exams again."; UI_SPEC "Possible copies"); the newer copy stays out of exams until the checker answers 'Same
   question (hide one)' or 'Different questions' (stored by key on its review doc, `dupd`; build_bank reads it from page_reviews).
3. **'numbers_changed' / 'variant', passed:** a clear variant (two or more numbers changed with each side having its own, or a number and a
   formula), or any pair across courses; both stay visible, linked "similar to".
build_bank hides a copy only within one course; a pair across courses is never hidden or queued. Run `dedup.py --self-check` (read only):
6620 ~ 6972, 7460 ~ 9915 ($6\%$ / 6%), 5365 ~ 5647 (4 words) -> duplicate; 6719 ~ 7776 (Charles / Charlie), 2694 ~ 4233 (same stem,
different curves), 7896 ~ 6645 (diagram options), 874 ~ 3419, 1313 ~ 3419 (one number), 2272 ~ 2545 (one formula), 3129 ~ 5287 (extra
ticks on one side) -> check; 1596 ~ 5051 (four numbers) -> numbers_changed.
**Measured on the 1 Dec database (copy; 9,988 questions):**
| | before | after |
|---|---|---|
| pairs recorded | 1,420 (600 duplicate, 354 numbers_changed, 466 variant) | 1,496 (496 duplicate, 645 check, 218 numbers_changed, 137 variant) |
| questions hidden as copies | 439 (73 of them across courses) | 326 (0 across courses) |
| Standard copies back in the Standard bank | - | 67 |
| audit tier-A pairs (122) both visible in one course's Bank | 122 | 0 visible in both and free for exams (39 hidden, 79 held for the checker, 3 on the retired paper; 1 false tier A passes) |
| sent to the checker (held out of exams) | 0 | 476 questions, 539 pairs |
Queue by floor (whole bank, one time; live same-course pairs): 0.4: 789 pairs (663 questions held), 0.5: 597 (514), 0.6: 453 (385). Per
9-paper batch (the last four groups of 9 papers by import order): 0.4: 33-59 pairs, 0.5: 19-51, 0.6: 12-41 (bank average 22 / 16 / 12).
Spot checks (pairs read by hand): newly hidden 20 of 20 the same question; queue at 0.6 and above about 11 of 14 copies, 0.5-0.6 about 7
of 12, 0.4-0.5 about 4 of 12. FLOOR stays 0.5: every floor queues more than 300 pairs once, the band 0.5-0.6 is still mostly copies, and
the size comes from the strict hide rule, not the floor. `--floor F` changes it for one run.
**Replay (lanes):** dedup.py is deterministic: the same database gives the same rows, so a full run under the publish lock is safe
(`QG_DB=<db> python3 tools/dedup.py`, about 5 s). The 1 Dec recompute is also recorded as flag script
state/work/flag_edits/20261201-1833_dedup_1201.json (1,313 related_questions rows + one documents fingerprint), replayed by
publish_lane begin like any flag fix. Papers imported after it (Batches 20-21) were paired by the old code: run `python3 tools/dedup.py`
(full) inside the lock after the replay, or `python3 tools/dedup.py --numbers --all` (re-classifies every recorded pair).
**Retired 1 Dec:** 2022 NEAP AT4 (doc 277), a copy of 2022 Knox AT4 (doc 1612; copy check 0.97 / 0.85, 31 of 32 questions shared), in
state/work/retired_papers.json like 1051, 1550 and 1052 (owner: "yes retire the paper if its the same obviously.").
Batch 8 result: 8 papers, 150 questions, US$22.65 (parse 3.54, split 0.04, tag 3.80, solutions 1.20, diagrams 9.48, verify 4.61),
about 35 minutes of model time with papers in parallel. Diagrams (Opus, with renders and overlays fed back) are 42% of the cost.
Lessons (each fixed in the tool):
- A writer closure picked up the last paper's part ids, so 7 of 8 tag files were written empty (recovered from the transcripts).
- The API refuses images over 2,000 px a side in requests with many images: images are scaled to 1,900 px.
- The split step proposed splitting "Find the first derivative of the following" lists; the bank keeps all 22 such lists together,
  so the 2 splits were not applied and the rule is in the split prompt.
- The formatter put "the source is consistent" notes in content_flags (12 Decide items for 8 papers, the 16 Nov Batch 6 lesson
  again) and invented a sketch key "2023kings_q15_s1": the solfmt prompt now says both, and its check rejects unknown figure keys;
  a sketch it asks for is queued for the diagrams step.

Difficulty (18 Nov). Owner: "Yeah can u do that to the API tool please? Also we need to assign difficulty to the questions in the bank
which aren't assigned." (to adding a difficulty step, on Opus). No import step rated difficulty after the 13 Nov pass: batches 6-8
and 288 later-added parts (1,337 leaf parts) had none. `api_import.py difficulty <batch>` rates every unrated leaf part the Bank
shows (DIFFICULTY_SPEC) against the HSC reference parts at their ORIGINAL ratings; `difficulty-apply` writes them to part_difficulty
(prompt_version diff-v1-api, source model), then `tools/apply_difficulty_reviews.py <export of difficulty>` carries the owner's
reference corrections onto them. New parts are never references. Run it after tagging (the area comes from the primary dot point).

Owner after Batch 8 (17 Nov): "not yet. no importing until i escelate this new prediction." and "the monthly limit is $300 right now.
I can change it later. remind me when we resume imports." The key's limit is US$300 a month: about 6-12 batches of 9 at the measured
US$25-45 a batch. Remind him of it before the first import after the hold.
Resumed 18 Nov: owner "Run batch 9, keep track of cost", then "use the api yeah" (reminded of the US$300 limit first; about US$32 spent
this month by then). Batch 9 left out 1053 (King's AT4, 12.5 MB PDF, over the Drive connector's 10 MB) and 177 + its solutions 176 (labelled
"2022 Arden AT4" in the inventory but the same paper as 175, Arden 2022 Task 2: identical text page for page).
Batch 10 (18 Nov), verify lesson: the verifier was shown the school's crop of each solution sketch, not the bank's redraw, so it reported
4 sketches as wrong that the diagram step had already redrawn correctly (and missed checking the redraw itself). api_import.py now sends
tikz/png/<id>.png when a redraw exists; re-run on those 5 questions, all passed. The one real sketch error (2022 Baulkham Hills AT4 Q3,
triangle sides swapped in our redraw) was fixed.
Caching fix (18 Nov). Owner: "Lets try one more batch with NO batching but with the caching fixed and lets compare costs". Batches 9 and 10
paid more for cache writes than for output (B9 US$15.63 writes / US$1.39 reads / US$12.47 output; B10 US$20.18 / US$1.95 / US$18.89):
every run of a step started at once, so each wrote the same shared instructions and none read them, and single-turn steps marked the
whole one-off request for caching. api_import.py now runs one paper first until its first reply is back (the rest then read the
instructions at 0.1x) and marks the whole request only in multi-turn steps (parse, diagrams, verify). `cost` prints the split by kind.
Batch 11 is the comparison run (no Message Batches); Message Batches mode: see below ("Message Batches mode", 1 Dec).
Retired questions (18 Nov). The checker flagged 2022 Baulkham Hills AT4 Q22 (QID 2803, tan^2 x integrated across its asymptote) "delete this
question"; owner "run flags please". A question is never deleted from the database: state/work/retired.json {key: {question_id, at, by, why}}
takes it out of the bank (build_bank.py), so out of the Bank and new exams; deleting the entry brings it back.

### Message Batches mode (1 Dec, trial t1; owner: "ALso starting doing the batch mode import trial concurrently.")
Context: on 30 Nov the owner was told the API's batch mode (Message Batches API: every token at 50% of the list price, results
asynchronous, usually within an hour, at most 24 h) could roughly halve a Standard batch (s16-s19: US$53.70-58.13 for 9 papers; diagrams
44-49%, verify 20-23%, parse 15-17%; by kind about half output and 40% cache writes), and that multi-turn steps and single-paper retries
may not fit it. His 1 Dec message is the go for ONE trial batch (run t1); imports otherwise stay paused.
- **Switch**: `api_import.py <step> <batch> --msg-batches`, or `QG_MSG_BATCHES=1`, or `run_batch.py ... --msg-batches` (sets it for every
  model step). Default OFF: without it nothing changes (same streaming calls, 5-minute cache, fallbacks).
- **Design: a round per turn, for every step.** Every step is a loop of turns (single-turn steps too: a failed submit check is a second
  turn; gen and verify use the python tool), so one engine serves all: `run_rounds()` sends the next turn of every live run (paper or
  chunk) as one Message Batch, polls it every 15 s, hands each reply to the same `Run.take()` the stream uses (tool calls run locally:
  page renders, crops, TikZ compiles, LaTeX checks), and the runs that need another turn make the next round. No step is kept
  synchronous; the price is wall time: one round's queue latency per turn (smoke test 1 Dec: 61 s a round, measured with the 15 s
  poll). s18/s19 turns per run, max (mean): parse 10 (7), diagrams 14 (4-5), verify 4 (2), gen 3, the rest 1-2; so a step takes about
  as many rounds as its longest run has turns, plus the primer round.
- **Caching**: as the 18 Nov fix, the first run goes alone in round 1 and the others join in round 2, so they read the shared
  instructions from the cache. A round can outlast the 5-minute cache, so in this mode every marker is the 1-hour TTL (`cc()`: a 1-hour
  write costs 2x input instead of 1.25x, at half price 1.0x; reads refresh it). Smoke test: the primer wrote 6,657 tokens to the
  1-hour cache, and the run in the next round (61 s later) read all 6,657.
- **What cannot go in a batch**: `fallbacks` (the server-side refusal fallback) and streaming. A refusal in a batch is logged (it was
  billed) and that run repeats the turn on the stream with fallbacks, then finishes there (its later turns at full price). A request
  that errors, expires or is cancelled goes again in the next round (up to 3 times).
- **Money**: every call is logged in calls.jsonl exactly as before plus `"batch": true` (priced at 50%) and `cache_1h_tokens` (1-hour
  writes at 2x); `usd` already holds the discounted price, so costs.py totals stay right. `cost <batch>` adds `msg_batches` (US$ and
  calls in batch mode, by step), `cache_hit` (share of input tokens read from the cache) and `rounds` (per step: rounds, summed and
  longest queue latency, from rounds.jsonl). Before every round the spend guard runs for every run in it (monthly cap, US$12 a paper,
  and `QG_RUN_STOP_USD` for the whole run: US$60 for t1); a credit or billing error, at submit or in a result, stops the step at once.
- **Trial run s20 (1 Dec; the trial was briefed as "t1")**: the next unimported current-syllabus Standard batch, lane `standard|12`
  Batch 27 at the time: docs 5856, 6044, 5870, 5933, 5958, 5984, 6029, 5844, 5855 (2021 Ascham, Sydney Grammar, Barker, Kambala,
  Merewether, Newington, Shore AT4; 2020 Abbotsleigh, Ascham AT4). Named s20, not t1: costs.py counts only b<N>/s<N> runs as batches and
  the page labels a Standard batch by the digits after its first letter, so "t1" would have shown as a second "Standard batch 1".
  Run in its own worktree and database (/home/user/qg-trial, QG_DB=/home/user/questions_trial.db) with
  `QG_RUN_STOP_USD=60 TZ=Australia/Sydney python3 tools/run_batch.py s20 <ids> --msg-batches`. 2021 Newington AT4 (5984) was dropped
  mid-run (owner: "lets  xdrop newington"; "Partial copies" above), so 8 papers were imported, 325 questions.
- **s20 result (8 papers, every call in batch mode)**: US$27.50, US$3.44 a paper, against US$5.97-6.46 for s16-s19 (42-47% less);
  plus US$1.06 spent on 5984 before the drop. Per paper by step, s20 against s16-s19: parse 0.54 (0.94-1.00), tag 0.20 (0.36-0.37),
  solfmt 0.07 (0.15-0.20), difficulty 0.18 (0.32-0.34), diagrams 1.66 (2.67-3.18), verify 0.71 (1.21-1.44), gen 0.06 (0.01-0.15: two
  papers had no solutions). The same tokens at list price with 5-minute writes would have cost US$44.90, so the saving on equal work is
  39%, not 50%: the 1-hour cache writes (2x input) are now the biggest item (US$13.47 of 27.50; output 12.10, reads 1.15, input 0.77).
  Cache hit (input tokens read from the cache) 0.763 (s19: 0.768). No refusals, no errored or expired requests.
- **Wall time**: the model steps took 3 h 12 min (09:25-12:37) against 68 min for s19. Queue wait per step (rounds, total, longest
  round): parse 13 rounds, 78 min, 9.9 min (s19 parse: 14 min); diagrams 9, 45 min, 8.1 min (s19: 36 min); verify 3, 16 min (s19: 5);
  difficulty 2, 9 min (s19: 4); tag/solfmt/gen in parallel 2/2/6 rounds, about 22 min (s19: 6); split 2, 7 min. A round of 1-30
  requests waited 2-10 min, whatever its size. Diagrams also spent about 4 min a round on local work: run_rounds() runs each reply's
  tool calls one after another (TikZ compiles, overlays), where the stream mode runs papers in parallel; a thread pool there is the
  next fix. Verdict for the owner: batch mode cuts a Standard batch by about 40-45% and triples its wall time; fine for overnight or
  unattended runs, not for a batch the checker is waiting on.
- **Wall time: start the driver detached.** Batch rounds queue (parse round 2: 579 s for 9 requests), so a batch-mode run takes hours;
  a session's background command is killed after 2 hours. Start run_batch.py with `setsid nohup ... &` (or resume a stopped one with
  `--from <step>` once its child has finished), never inside a tool call with a timeout.
- **Restarts (2 Dec, s21 = Standard batches 20 + 21).** The session's machine restarts while the session is idle, and a restart kills the
  driver however it was started. s21 (16 papers, batch mode from midnight) died three times: every unfinished paper started its step
  again from turn 1, and one in-flight round was sent again and paid twice. Batch 19 (s20) ran with the session busy and never restarted.
  Owner 2 Dec: "do the normal way and create a fix so on the next import I can use batch import for the next few pls." s21 finished in
  normal mode (from parse, 14:45). The fix (tools/api_import.py `Run.ckpt_save` / `ckpt_load`): after every turn, in both modes, each
  run's conversation is written to work/api_import/<batch>/ckpt/<step>_<doc>_<chunk>.json (turns, cost, nudges; the first message, the
  attached PDFs, is rebuilt by the step); a restart with `--from <step>` loads it and carries on from the last turn, and in batch mode
  every resumed run goes in round 1, so the round in flight (inflight_<step>.json) is picked up, not sent again. The checkpoint goes when
  the run is saved. Tested 2 Dec with a fake API: a stream run stopped at turn 3 finished at turn 4 without repeating a turn; a batch run
  stopped mid-round picked up that round's batch and sent no turn twice. Still to resume by hand (or by a scheduled check-in) after a
  restart: nothing restarts the driver itself. The mode stays the owner's call per run ("batch" or "normal").
- **Keep the session busy while an import runs (8 Dec).** Owner 8 Dec: "why does it keep getting killed? Find a way to prevent it when
  jobs like import are running". Cause: the session's machine is stopped while the session is IDLE (no turn running) and booted again on
  the next message or scheduled check-in (b25: the driver died after 21:15; `uptime` showed the machine booted at 21:43, when the owner's
  message arrived). A background task or agent does not count as busy (they died with it on 7 Dec); a turn does (s20 ran 3 h busy).
  Rule: the session that starts a detached import stays in its turn until the run ends, calling
  `TZ=Australia/Sydney python3 tools/watch_import.py <batch>` in the FOREGROUND again and again (each call blocks up to 9 min, returns early
  on a step change, and restarts the driver from its last step via work/<batch>/start.sh if it finds it dead). Messages from the owner
  still reach the running turn. Scheduled check-ins (:09 and :39 for b25) stay as the fallback if the turn ends anyway.
## Imports never hold up flag fixes: the import hold (18 Nov)
Owner 18 Nov: "We have to find a way for imports to be independent of flag checking, it shouldn't stall flagging and checking".
An import writes into the shared questions.db step by step, and every publish rebuilds the bank from the whole database. So at the
start of an import, hold its papers: `python3 tools/import_hold.py hold <batch> <doc ids>` (state/work/import/hold.json). Held
papers are left out of the bank (build_bank.py), their page-scan packs are not published (publish_set.py), batch_check skips them,
and Processes shows them as "Importing" (inventory imp; owner 18 Nov, screenshot of Batch 11 showing "7 of 7 cleared review"
mid-import). Flag fixes and page changes publish at any time. When the batch has passed its checks: `import_hold.py release <batch>`,
then its publish. First used for Batch 11 (v258 published the checker's flag fixes without it).
The import's own later steps (homes.js, difficulty) read the bank, so they run on a build that includes the held papers:
`QG_WITH_HELD=1 python3 tools/build_bank.py && python3 tools/bank_split.py`. Such a bank never goes live: tools/prepublish.sh rebuilds it
without the held papers before testing (owner 18 Nov: "yeah fix whatever needs fixing first"), and batch_check blocks one that slips
through. Publishing during an import works in the same session only: each session has its own questions.db. Since 30 Nov the other
sessions publish anyway through the lanes (CLAUDE.md "Publish procedure"): they rebuild from the newest Drive backup, which holds no row of
a held batch until the batch's own publish replays its delta ("The batch's publish goes through the lanes").
- **Second cause, 9 Dec (b25 publish).** The driver itself was never killed again once the session stayed busy, but the publish's last
  step stalled: the first Drive upload (L5 a) came up for approval at about 1 am and nobody answered; while the turn waited, the machine
  was restarted, and every later scheduled check-in turn was cut off after one or two calls by another restart. v418 was live at 00:50,
  but the backup, push and lock release only finished at 07:31. Lessons: (1) a long unattended run must not end in a step that can ask
  for approval: check that every tool the publish uses runs without a prompt in this session BEFORE the import starts (a dry Drive
  search_files plus one create_file of a tiny test file into the scratch folder); (2) when a check-in turn wakes, send the remaining
  outward calls in ONE message (all uploads + push together): a turn may get only one round of calls before the next restart.


## Big PDFs wait outside the batches (18 Nov)
Owner 18 Nov: "for Batch 8,9, and future, if the pdf is too big, just move it somewhere else for later (big pdfs)". A ready paper
whose question file is over the Drive connector's 10 MB download limit (inventory "big", in MB) is taken out of its stored batch and
never assigned one (tools/batches.py, logged in state/work/batches.json); Processes › Papers lists it under "Big PDFs, for later".
Nothing moves in the school drive: the list is ours. 17 papers on 18 Nov, including 2023 Independent AT4 (Batch 8) and King's 2023
AT4 (Batch 9). A smaller copy of the same paper (recorded as the paper's file), or a workaround like CSSA 2023's marked copy below,
makes it fetchable and the next run puts it in a new batch at the end.

## Figure crops are build output, not backed up (17 Nov)
Owner 17 Nov: "What is realistic coding best practice in this case?" then "yeah build it and run the test". The crops
(`figures/<id>.png`) are cut from the exam PDFs at each figure's recorded page and bbox, so they are regenerated, not archived:
`python3 tools/recrop.py <doc ids>` re-cuts them (a solution figure from the file its parse output names). Before a batch is
published, with its PDFs in src/: `python3 tools/recrop.py --check --fix-bbox <batch doc ids>` must exit 0. It re-cuts every crop,
compares pixel by pixel, and where a parser padded its cut or cut from another page it finds where the crop really sits and
corrects the database. A crop edited after cutting (masked, greyscale, another rendering) is kept as source in
`state/figures_kept/` (git). Batch 6 test, 17 Nov: 173 of 175 identical after 28 bbox corrections (Manly and St George parsers
padded their cuts by 2-4 pt), 2 kept (382_q23_s1 masked strip, 416_q13_1 greyscale from the draft page), 5 blank grids under
new solution sketches (no recipe needed). The 992 older crops stay in the 14 Nov Drive tar until they are checked the same way.

## Mistakes we have made, and the rule each one taught

Each of these happened. `batch_check.py` catches the ones a script can catch.

### Pipeline

- **Redraws produced but never merged** (12 Nov). Batch 5's last redraw file was never run through `apply_diagrams.py`, so 9 questions sat as triage "pending". No review queue shows pending questions, so they were invisible. Rule: merge every `result_*.json`. *Checked: unmerged redraws, figures with no redraw, pending questions.*
- **Republished `bank.json` but not the SVG packs** (12 Nov). The page showed "Redraw missing". Rule: publish every changed file under `site/data/` in the same call. *Checked: the manifest diff.*
- **Re-triage reshuffled the spot-check sample** (12 Nov). It would have thrown away samples the owner had already reviewed. Rule: samples are locked in `work/sample_locked.json` once picked. *Checked.*
- **Moving a figure to another question drops the owner's approval.** Decisions are stored per question. Rule: when a figure moves, copy its `fig` decision to the new question's review doc.
- **Stale triage after DB edits.** *Checked: triage older than its inputs.*
- **Wrong workflow script launched** (12 Nov). It would have overwritten the main gate outputs. Rule: before starting a workflow, check which files it writes; pilot work writes to `work/*_pilot`.

- **Formatter notes flooded Decide** (16 Nov, Batch 6). The solution formatters put "needs drawn solution", "rubric written by us" and "working completed" in `content_flags`, which triage reads as a possible source error, so Batch 6 showed 63 Decide items for 8 real ones. Rule: `content_flags` only for a possible error in the source; everything else in `format_note` (SOLUTION_SPEC output). *Check: count Decide per batch after triage; more than ~1 per paper means look at the reasons.*
- **Solution figures recorded but never cut** (16 Nov, Batch 6). Two parsers listed solution figures by bbox without writing the PNG, so prep_batch left them out of every diagram group. Rule: after load, every `solution_figures` entry has its crop in `figures/` (crop any missing from its `source_pdf` page and bbox) before prep_batch.
- **Solution sketches cut but never attached** (17 Nov, Batch 7, Abbotsleigh AT1: 7 of the school's sketches were in solution_figures with no `\exfigure` in any solution; the formatter then flagged "needs drawn solution" and Write missing solutions asked for a new drawing of one that existed). Rule: after load, list every `<doc>_q*_s*` figure no solution references and attach it before the text step.
- **tables.py ran over the whole database** (16 Nov, Batch 6, via post_load.py): it re-converted the owner's display array in 2025 HSC Q8 ("the four integrals are a 2x2 layout ... not a table") and an approved solution's sign tables (reverted). Rule: after post_load, diff the older papers' text against the pre-batch backup; anything changed outside the batch is reverted unless the owner asked for it. **It happened again on 17 Nov (Batch 7: the same 2025 HSC Q8 and sign tables, plus a Batch 6 solution): fixed at the source; tables.py now takes doc ids and post_load.py passes the batch.**
- **An import's full re-triage reopened finished batches; a batch-mode run was published with no names and no tiers** (9 Dec, b25 /
  v418). Owner, seeing Batches 3 and 11 open again: "why are batches 3 and 11 open again?"; to the three fixes: "yes go ahead with all
  three, I'll get the checker to leave batch 3 and 11 alone and to start on batch 22". What happened:
  - a full `triage.py` run during b25 moved 80 tiers on 56 papers already in Review (new spot-check picks on cleared papers);
  - b25 was never written into the run log (state/work/import/batches.json), and triage took Advanced papers only from there, so its
    24 papers (and 1763/1772, swapped into Batch 20 on 13 Nov without a run-log update) had no tiers;
  - exam_name.py could not name them (no school_formal / task_code), so v418 showed 24 blank labels;
  - doc 567 (Baulkham Hills "H1 Adv 2024") had the same label as doc 566, so Review merged the two papers into Batch 3's row.
  Fixed 9 Dec: v417's tiers put back on every other paper; b25 named; 567 -> "2025 Baulkham Hills High School AT1" and 1761 (cover
  "HSC Assessment Task 1 2025") -> "2026 Baulkham Hills High School AT1" (graduation-year rule, exam_name.py); triage run for the
  new papers only. Rules:
  - `triage.py` keeps every existing entry by default and takes every lane paper with questions (tools/triage.py); `--all` re-triages
    everything and is never run during an import;
  - after naming, no two papers of a course share a label (Review groups papers by label): check
    `select course, display_label, count(*) from documents ... group by 1, 2 having count(*) > 1` before the publish;
  - a batch is not released until exam_name.py reports 0 papers needing attention and triage has an entry for every question of the
    batch (the driver stops at `cost`; naming, triage and homes are the session's steps after it).
- **Parallel diagram groups corrupted overlay_scores.json** (16 Nov). overlay.py rewrites one shared file; seven groups at once left trailing data. Rule: groups score into their own work/ file, or run overlay.py after the groups finish.

### Tables (owner flags, 12 Nov)

Table cells are typeset as maths. That causes:

- Words in italics ("why are some words in the table italicised randomly?"). Wrap words in `\text{}`.
- A bare `%` starts a TeX comment and silently deletes the percent signs (found 12 Nov in 6 rate tables). Write `\%`.
- A stray `[2ex]` printed literally ("there is a [2ex] in one of the cells").

*All three are checked.*

Layout must match the paper:

- Merged cells: spans `[row, col, colspan, rowspan]`. "Interest rate needs to span all columns", "time period should be a merged cell".
- A two-line header is one cell with `\\` ("Delivery Time X (days) should be one cell but across two lines").
- No header shading when the paper has none.

Not every grid is a table:

- A stem-and-leaf plot renders as a plot when its caption starts "stem-and-leaf" ("the stem and leaf is not a table").
  Checker 24 Nov: "Turn the table into a stem and leaf plot. Do this for all questions where the stem and leaf plot has been turned into a
  table": two parsed tables lacked the caption (Oakhill 2021 AT1 Q7 Tq4725_1, 1307 Q15(a) 1307_q15a_t1, which also had a Stem/Leaf header
  row); both now captioned, header dropped, leaves plain spaces. Parse: always caption a stem-and-leaf table "stem-and-leaf plot of ...". Owner 30 Nov: "fix stem and leaf plots, stop producing them as tables": the parse prompt (api_import.py) now also says no Stem / Leaf heading row, leaves with plain spaces (no \ or \text{}), and how to store a back-to-back plot; the page draws any of the old shapes as a plot anyway (UI_SPEC 30 Nov).
  Owner 1 Dec: "I thought we fixed stem and leaf plots, another onecame through like a table again": Kings 2022 AT3 Q6 (Tp11319_1, imported
  before 30 Nov: no caption, no heading, one leaf per cell) fixed by flag script 20261201-1510_slp_kings_1201; batch_check now BLOCKS any table
  that looks like a plot (increasing whole-number stems, short leaves) but that the page would draw as a grid.
- Western Mathematics topic booklets ("Western Mathematics/Standard/<topic>.pdf", 18 files, year level unknown): owner 1 Dec: "leave them out".
  Excluded as not question papers (flag script 20261201-1525_western_out_1201).
- Folder-scan rules v4 (owner 1 Dec: "do the scan rules and pair the epping one yeah, do that" = Accept of v4, state/work/rules_accepted.json):
  Standard 2 is also read from the file name: Std, S2 (between spaces only: "...-CRS-S2.pdf" is Advanced), MS2, St2, MST, "Standard Maths",
  "Maths Standard". It reclassifies only files the stage-0 rules decided by name. Copies it would have queued again are recorded as copies
  (flag script 20261201-1555_copies_1201: WME 2023 = 308, Barker 2022 copy = 9, CTHS 2024 Std AP3 189/190 = 719). Epping Boys 2023 HSC
  Standard Trial: exam and solutions now pair (school read from the folder; flag script 20261201-1552_schools_1201, also CHHS, Manly,
  St George, Barker, WME), and classify_paths knows Epping Boys and Barker.
- Display maths laid out on a grid (e.g. four integrals) is an `array`, not a table.

Captions show above tables. Keep only captions printed on the paper. 70 still need a sweep.

### Diagrams

- Every diagram is checked by the owner. Nothing is cleared automatically ("I need to check every diagram and table").
- Redraw what the sketch means, not the sketch ("meant to be a prism ... don't be too wonky"). The full rules are in DIAGRAM_SPEC and the feedback log.

### Tagging

- **Tag the question, not the parts.** Each question has one home topic (the most marks across its parts' main dot points). A tie goes to the later part. The "hence integrate" rule puts it under integration, and the owner's pick wins ("shouldn't we be tagging questions as a whole instead of parts?").
- **"Also" dot points stay**, collapsed in review. Can-use dot points never gate.
- **Spec gaps cause disagreements, not tagger error.** When two taggers disagree, look for a missing rule, ask the owner, and write the ruling into TAG_SPEC with his words (the CDF skill, the product/quotient/chain rule split, reciprocal trig graphs, the 8 gap rulings).
- **Course boundaries:**
  - 3D trigonometry is removed whole (Extension 1).
  - The first new-syllabus HSC is 2027, so every paper is old-syllabus.
  - Limits are kept, under Y11-122.
  - Percentiles from cumulative frequency go to Y11 Data.

### Review workload

Owner, 12 Nov: "I don't have time to check 6000 questions".

- **Triage tiers.** Decide is for calls only the owner can make. Check is what a script can't clear. Spot-check covers 10% of each paper, with a minimum of 3. Auto is approved when the paper's sample is clean.
- **Approving papers.** The Review header shows "N papers ready" with "Approve all". The per-question banner only appears inside spot-check.
- **Auto-clear before the owner looks.** Table cells are matched against the PDF text (`check_tables.py`). An agent then checks wording and solutions (strict; any hedged "ok" is held back). Auto-approvals are logged with `auto_clear:true`.
- **Fix the source without asking** when you are certain (`overwritten_from_source`). Infer missing criteria from similar questions (`criteria_inferred`). Make the smallest edit to fix a flawed question (`edited_from_original`; it goes to Check).
- **Don't bring back the cropped side-by-side Check view.** The owner said "so much worse and unusable", and it was rolled back.
- **Flagging:** F opens a one-line box, Enter sends. When the owner says "check my flags", fix them, record the rule, then clear the flag so it comes back for approval.
- **Owner calls are Your calls, never loose notes** (owner 13 Nov, about the 11 "Needs your decision" notes on the import dashboard: "isn't that the point of your calls? or is your decision different"). Anything only the owner can decide is raised in `site/project/open_decisions.json`, nowhere else (no `issues` list in `work/import/batches.json` / `progress.json`, no notes in the log or a report):
  - a question: key `"<question id>"`, `{"text": "<the call, one or two sentences, ending in what he can answer>", "raised": "<UTC ISO time>"}`. It shows at the top of that question in Review › the paper › **Your calls** ("Needs your decision: …") and counts in the paper's track, the papers list and the Inbox. `raised` re-opens a question he had already approved (until he answers it: `reviews/q<id>.call_at`).
  - a whole paper (its label, task, course, what file it really is): key `"paper_<doc>"`, same fields. It shows as a card at the top of the paper's Your calls step ("Keep as is" or a typed answer, stored in `reviews/paper_<doc>.call`) and counts there too.
  - a tagging rule: write it into TAG_SPEC as an open owner question, and raise one Your call on a question it affects if it blocks anything.
  - Before raising one, check it is not settled already: the owner's rulings in the specs, and the page database (export `reviews`, `tools/sync_pagedb.py`): an approved question whose edit or solution note answers the point is settled.
  - When he answers: apply it, delete the entry, `build_bank.py`. A duplicate note is one call.
  - The 13 Nov move (11 notes → 2 paper calls, 9 already settled): `archive/import_issues_moved_20261113.json` holds the old list.
- **Check what the auto-clear agents found.** On 12 Nov the owner approved 4 questions the agents had flagged (1384 "sea" for "tea", 1272 speed versus velocity, 1504 k ≠ -1, 1020 intercepts). Fix such findings before the owner reaches them, or put the finding at the top of the question.

## Standing rules

- Never trash Drive files. Rename old copies "(superseded <date>, safe to delete)".
- Keep the bank private. Get copyright advice before sharing.
- Never send the owner's email to external services.
- Record every owner ruling in the matching spec, quoting him.
- Sync to Drive after major changes. The `questgen_repo.bundle` only when asked (`batch_check.py --mark-published --bundle`): since 30 Nov
  GitHub holds the history (owner 30 Nov: "add them in, we need to cut publish time down a lot safely").
- Import resumed 16 Nov for supervised sessions (owner: "go"); the night run still skips it. Knox AT1 waits for the owner's PC.
- Your review decisions (approvals, flags, home picks) are stored **only** in the page's database. On every Drive sync, export them to `project/reviews_backup.json` inside project_files.zip. The first backup was made on 12 Nov and holds 1,065 docs.

## Database integrity and the page mirror (14 Nov)
The owner said "ok fix these issues" after the data-model diagram showed three weak points. The fixes:
- **Page decisions now live in SQLite too.**
  - Before every rebuild, export the page collections reviews, difficulty, exams and reports (ArtifactData `list` with `out_dir`; page through `next_cursor`), then run `python3 tools/sync_pagedb.py <export_dir>`.
  - This replaces the `page_*` tables with an exact copy and records the time in `page_sync`.
  - `apply_difficulty_reviews.py` with no argument reads `page_difficulty`.
  - batch_check warns when a collection has not been copied in the last 24 h.
- **Integrity rules are enforced by triggers.** `tools/integrity.py` installs them and re-running it is safe:
  - a tag, solution, figure or difficulty row with a part always carries that part's question, filled in automatically;
  - a row whose question differs from its part's question is refused;
  - moving a part to another question carries its rows with it;
  - data_tables must have a real owner, and an owner can't be deleted while it owns a table;
  - nearest_anchor must be an HSC reference part.
- **One-off repairs, 14 Nov.**
  - 5 owner-less solution tables were given their solution.
  - 4 figure-tables got an explicit `redraw_table_id`.
  - 4 MCQ tables superseded by `options_table_json` were moved to `data_tables_retired`, not deleted.
  - question_id was filled on 14,270 tag and solution rows.
- **Before any publish,** batch_check runs `integrity.check()`; any violation is a blocker.
- **Tools that split or move questions must update parts first.** The triggers then move the tags, solutions, figures and difficulty rows. Writing a child row with a different question is refused, so a wrong order fails loudly instead of corrupting data.

## Pre-publish page test (14 Nov, hardening)
The owner said "no more importing for a while until we iron these out". Every publish of the review page now goes through an automated test of the built page.

**Run it before every publish:**

```
bash tools/prepublish.sh
```

It runs, and stops at the first failure:
1. `python3 tools/build_page.py`: builds `site/review.html` from `page_src/` and checks `site/vendor/`. An unchanged build leaves the file and its date alone.
2. (removed 16 Nov: `export_src.py` copied `page_src/` to `site/project/page_src/` for publishing; nothing publishes it since 14 Nov)
3. `python3 tools/page_test_fixture.py`: refreshes `work/page_test/fixture.json`, the seed for the fake page database, from the `page_*` mirror tables in questions.db (run `sync_pagedb.py` first if the mirror is old).
4. `node tools/page_test.js`: the test, about 1 minute.
5. `python3 tools/batch_check.py`: it BLOCKS if the page test failed, was a `--quick` run, never ran, or tested a different `review.html`, `bank.json` or `dotpoints.json` (it compares the sha256 recorded in the result, and the result must be newer than `review.html`).

**What `tools/page_test.js` does.** It runs headless Chromium through Playwright, fully offline:
- It serves `site/` itself on a free localhost port, wrapping `review.html` in the doctype skeleton the artifact publish adds.
- Every request that leaves localhost is aborted and listed. Any request to a CDN fails the run. Google Fonts would only be tolerated (it is linked on purpose from Download HTML).
- `window.claude.use()` is faked. `db` is in memory and seeded from the fixture; every write is logged. `user` returns `u_pagetest` (and `isOwner` / `canEdit` by role, 15 Nov). `downloads` captures the filename, size and bytes.

These are the named checks; each passes or fails:

| Area | What it checks |
|---|---|
| Every tab | Bank (a subtopic), Exams setup / pick / mine, Review, Reports, Papers, Processes, Difficulty, Guide users / developers, at 1280 and 390 px, light and dark: no page or console errors, no horizontal page scroll, the view's container is visible and not empty, maths typeset where expected (Bank, Pick, Review, Difficulty, Guide users), no MathJax errors. |
| Bank | open a subtopic; search "annuity"; "+ Add to exam" puts the question in the exam. |
| Exams | generate 60 marks with 6 multiple choice (asserts both); the exam paper and the marking guide preview have sheets, none taller than 297 mm and none empty; Swap replaces the question; Lock sticks; Regenerate keeps the locked question; Save, then My exams lists it; rename and delete in My exams reach the database. |
| Exports | PDF: `%PDF-` … `%%EOF`, with one page per preview sheet. Word, for the exam and the guide: a valid .docx whose `word/document.xml` has `<m:oMath>` and no maths fallback (no "kept as pictures"). Download HTML: no `contenteditable`, no `.scr-only`, the same number of sheets. |
| Review and Difficulty | Approve (Review; under "Every question" when the queues are empty) and Agree (Difficulty) write to the database and move to the next item. |
| Reports | report a question from the paper, starting from its ⓘ card (Wrong difficulty, band 5, Problem solving, note): one `reports/` doc is written with `suggested_wm: 'PR'` and the ⓘ is marked "1 open report"; the Reports tab lists it with "Problem solving", and the tab badge matches. |
| Phone menu | at 390 px it opens with 6 links under Teach (Bank, Exams, Guide) and Curate (Review, Papers, Processes) and goes to Papers. |
| Teach / Curate (15 Nov) | the fake `user` takes a role (`editor` by default, `viewer`, `none` = no user capability). Editor: the switch shows, Teach and Curate each show their 3 tabs, the switch highlight sits on the chosen area, each area returns to its last page; Difficulty and Reports are Review steps after Tags with their counts and open `#review/difficulty` / `#review/reports`; `#levels`, `#difficulty`, `#reports`, `#import` land on their page; a bare reload reopens the last Curate page. Viewer and none: no switch, only Bank/Exams/Guide, no jobs pills, no review bar, "Open in Review" hidden on bank cards; 9 Curate hashes go to `#bank`; a viewer opening `#review/difficulty` lands on the Bank and the phone menu has only Teach. |
| Processes (14 Nov) | `#import` lands on `#processes`; the header shows "2 running" and "3 queued" from the seeded progress/jobs and progress/queue (the "Queued: …" pseudo-job is ignored); the hover list names every queued item and a click goes to Processes; the page shows Running now, Queued (in order, quotes in italics), Recently done (collapsed), then Import; with both docs emptied the pills hide and the empty states show; on a touch phone the first tap shows the list and "Open Processes" goes there. |
| Availability table (14 Nov) | Exam setup at 1280, 1000 and 390 px, all topics chosen: the drawn text of each row label ends at least 4 px before the B2 cell, never overlaps it, and wraps onto at most 2 lines. |
| Diagram resize (14 Nov) | on a generated paper: no − / + pill; hovering shows the handle on the diagram's corner; a mouse drag out changes `EX.figscale` and the image width in proportion, shows a live % only while dragging, and lays the paper out once, after the drag; a drag in shrinks it; far out / far in clamp to 200% / 30%; double-click resets to 100%; → → on the focused handle gives 110%; a 150% diagram keeps `--fs:1.5` in the HTML download. At 390 px on a touch phone, a finger drag resizes it. |
| ⓘ card (14 Nov) | no dot-point line or Report link left in any question; every source line ends with an ⓘ (`.scr-only`); the ⓘ opens a card with a dot point, band, kind and Report, one row per part, inside the window, without selecting the question; outside click closes it; Enter opens, Tab reaches Report, Esc closes and refocuses the ⓘ with the preview still open; Report opens the form; the grading panel's question detail lists the dot points. At 390 px on a touch phone the tapped card fits the screen and the ⓘ stays 20 px. Download HTML has no handle, live % or ⓘ. |
| Papers: lanes (14 Nov) | the fixture's small inventory (page_test_fixture.py `sample_papers`, served in place of `data/inventory.json`): the four summary numbers equal a recount of the statuses and add up to the folder total (and the live inventory's statuses add up); one lane "Year 12 Advanced" with its line, squares (cleared b4, waiting b5, batches 6-8) and buttons; Needs a check lane; "Locked · 3 courses, 8 papers"; the legend; cleared vs waiting (owner 14 Nov: "I would like to see how many of the batches have cleared checks on the import page too, its good to know."): the fixture's imported papers are real bank papers (`LANE_REVIEW`), 1601 cleared only through `k_`/`p_` key docs and 323 with its decisions taken off; Review's own track decides; the batch panels' chips and "N of M cleared review"; a key doc deleted and restored flips the square, the lane line and the queue's waiting count live; a square opens Batch 6 with 9 papers, Swap writes `batches/advanced_12` and the page's batches equal tools/batches.py `apply_swaps` (fixture `swap_expect`); +1 / +2 batches write `queue/advanced_12_6..8` in order, ↓ and × reach the db, no lock text (owner 14 Nov: "Maybe remove the lock for now since I'm in charge of import"): "Runs top to bottom until the queue is empty. Stops early only if a batch comes back with unusual problems.", "1 batch is waiting for review" as plain text beside an enabled Start, the API line, the estimate; Start the queue writes one `runs` doc {kind:'queue', stop_early} with no `limit`, Cancel; a queued "Batch 10" stays on one line at 1280 px; Run the cover-page check writes {kind:'cover_check'}; #processes/papers/check: Accept writes `scans/rules`, the rules' course guess (Advanced) is pre-picked and not saved, Year 12 and Not in scope write `paperfix`, the summary follows and still adds up; the cover + 3 pages (fixture pack for 9140, served in place of `data/check_pages.json` / `data/check/9140.json`) and 4 placeholders for 9601; the viewer opens on a click, ← / → step through the 4 (wrapping), Esc and × close it and focus returns to the page clicked; "Open the whole PDF in Drive" → https://drive.google.com/file/d/<id>/view in a new tab; Import history collapsed; 390 px phone (fits, panel one column, queue under the lanes, +1 by tap); a viewer: nothing shown, fetched, subscribed or written. `node tools/page_test.js --only papersLanes` while you work (recorded as quick). |
| Rescan drive (13 Nov) | a fake Google Drive connector (`use('mcp')`, a 6-folder tree from page_test_fixture.py `sample_drive`, 2 items a page): the button sits on the Papers first line; progress "N of M folders" and Cancel (nothing saved); a full scan finds the 5 new files and 1 same-size file, groups them by course x year as tools/classify_paths.py does, makes only read-only `search_files` parentId queries with pageToken, skips "Claude outputs", and writes one `scans/s<time>` doc with the right fields and counts; the page's classifier equals classify_path on every recorded path; a rate limit is retried once then stops; 7 error codes each give their own message; the last scan shows after a reload; no connector → "Ask Claude to rescan"; 390 px touch phone fits; a viewer gets no button, no `use('mcp')`, no write. |
| Question keys (14 Nov, Fix 2) | the CSSA 2022 copies 44/274 and 45/275 share keys and the approvals on 274/275 make 44/45 approved; old q<id>/paper_<doc> docs merge as a fallback and a k_ doc wins; an approval is written to `reviews/k_<key>` and every copy follows; an old-format saved exam (ids only) loads, a keyed one finds the copy the Bank shows, every fixture exam loads, Save writes `keys`. |
| Offline | no request left localhost. |

**Results:**
- `work/page_test/last_result.json`: ok, the time, the sha256 of the files tested, and each check with its detail and duration.
- `work/page_test/shots/<check>.png`: a screenshot for each failed check.
- `work/page_test/downloads/`: the PDF, .docx and HTML files from the last run.

**Options:**
- `--quick`: no exports and no dark theme, for while you work; batch_check will not accept it.
- `--headed`: watch it run (needs a display).
- `--page FILE`: test another build, for example `work/hardening/review.before.html`, to compare. Its result goes to `other_result.json`, `shots_other/` and `downloads_other/`, and batch_check ignores it.

Exit codes: 0 means all passed, 1 means a check failed, and 2 means the test could not run.

**When a check fails.** Look at its screenshot and detail. Fix the page in `page_src/` (never in `site/review.html`), rebuild, and run `prepublish.sh` again. If the page is right and the check is out of date (an owner ruling changed what the page should do), change the check in `tools/page_test.js` and say why in a comment. Add a check for every new page feature the owner asks for.

**Size budget (13 Nov health pass; CODE_HEALTH rule 6, owner: "keep the code proper and [lean] as we develop").** Since 14 Nov
(Fix 1, owner: "Ok we should run Fix 1 and 2"; plan: keep the published page small; fetch data only when needed) the budget in
`tools/size_budget.json` is what the page loads at start: `review.html`, the course index `data/bank/<course>/index.json` and
`data/assets.json`, each and together ("start load"), plus `data/inventory.json`. Anything over its budget is a BLOCKER. Shrink it,
or ask the owner; when he agrees, raise that budget in the file and add his words and the date under `agreed`. Topic files,
image packs, the old `bank.json` and the whole published set are printed as info. batch_check also blocks a split bank older than
`bank.json` (run `python3 tools/bank_split.py`; `build_bank.py` runs it) and a stale `data/assets.json` entry.

**Asset store (14 Nov, Fix 1).** Image packs move out of the published files into the review page's asset store, step by step:
1. `python3 tools/asset_upload_plan.py`: lists every `data/img`, `data/svg`, `data/cmp` pack not yet in `data/assets.json` at its
   current sha256 (path, size, sha256; anything over the 20 MiB per-file limit is flagged) into `work/assets/upload_plan.json`.
2. Upload each with the Artifact tool: `url` = the review page, `asset: true`, `file_path` = the plan's `local` path, one JSON file
   per call (the tool takes JSON only singly). Append each result `{path, id, url, sizeBytes}` to `work/assets/upload_results.json`.
3. `python3 tools/asset_manifest.py` writes `site/data/assets.json` (path → url, sha256, bytes). Publish the page with
   `capabilities` including `"assets": {}` (with db and its rules, user, downloads, mcp as now). `publish_set.py` then leaves the
   uploaded packs out and sends null for each once.
4. After a rebuild changes a pack, batch_check blocks: re-plan and re-upload it, or `python3 tools/asset_manifest.py --prune` (the
   page then reads the published file again; publish it).
5. After the publish, delete each blob step 3 printed as "superseded: <id>" (Artifact `delete`, `path` = the id; never before: the live
   page reads the old blob until then). Owner 25 Nov: "fix the image store issue as well" (362 old copies, 876 MB, had filled the 1 GB
   store). `python3 tools/asset_prune.py <listing>` prints every blob data/assets.json no longer names.
The store's total quota and file count are not in the capability contract (only `usage.maxBytes` / `maxFiles` at runtime): check
them before uploading the full set (UI_SPEC "Data on demand").

**Needs:** `node` with `playwright` and its Chromium (preinstalled in the sandbox; elsewhere run `npm i playwright` and `npx playwright install chromium`), and `python3`. No network is needed.

### Faster page tests (30 Nov)
Owner 30 Nov: "add them in, we need to cut publish time down a lot safely" and "Yes do 1 and 2." (1: "Run the checks in parallel: today they
run one at a time in one browser; split across 4 browsers, the full set would take roughly 4–5 minutes instead of 15, every check still
run"; 2: "Map more files to their own checks: the renderer and the Review styles count as 'shared', so they trigger everything; most
changes to them only need the review and text checks (the full set still runs every night)").
- Tiers (tools/prepublish.sh picks): DATA when no page code changed since the last publish (`page_test.js --data`), else CORE plus the
  groups CORE_MAP lists for each changed page file; a file in SHARED (start-up, core state and data loading, router, MathJax set-up, base
  styles and palette, page skeleton) or not mapped runs everything. The night run runs everything.
- `--jobs N` (prepublish and the night run: 4): the groups run in N worker processes, each with its own browser and port, balanced by the
  last measured unit times (work/page_test/unit_times.json); results merge into the same last_result.json. A check that fails only in
  parallel goes into SERIAL in page_test.js (it then runs alone after the workers), never dropped. Each worker runs at most 3 groups at
  once, longest first (with no limit the kernel killed a renderer for lack of memory), and the longest group (flows, ~285 s, its checks
  depend on each other's order) gets a worker of its own: it sets the floor. Measured 30 Nov on this 4-core, 16 GB machine: full suite
  422 s at --jobs 1, 355 s at --jobs 4; CORE 311 s -> 279 s; DATA 45 s -> 42 s.
- One page test per machine at a time: a lock file in SCRATCH (page_test.lock). A second run prints "waiting: another page test is
  running ..." and waits (30 Nov: three heavy jobs at once made 236 checks time out).

## Version control (15 Nov)
Nothing to do by hand. `batch_check.py --mark-published` (after every publish) commits everything and tags `publish-vNNN` via `tools/snapshot.py`; on a Drive sync also upload `/mnt/user-data/outputs/questgen_repo.bundle`. Never `git add -f` anything under src/, work/ or site/data/img: `.gitignore` is an allow-list on purpose. To undo a bad publish: `python3 tools/snapshot.py --rollback publish-vNNN` (plan only), then `--yes`. Details: RESUME.md "Version control".

## New papers in the shared folder, and choosing what to import next (13 Nov)
Owner, 13 Nov (dictated): "New exams are gonna be added to this folder periodically we need a way to ... see what we actually
haven't ingested yet", "Should we also order what's in standard and also extension one and extension two while we're scanning
anyways?" and "Can the import queue be dynamic, me choosing which set of papers to import next? We can always [build the]
framework for the courses standard extension and extension two [later] right?"

**The folder is not ours.** G:\Shared drives\CMC Resources\Exams\External Exams Stage 6 is a school shared drive other staff
use. NEVER move, rename or reorganise anything there; the owner agreed we keep the record on our side instead (documents table,
`work/scan/`, `site/data/inventory.json`). Nothing below writes to the folder.

**Import is still paused** (owner 14 Nov: "no more importing for a while until we iron these out"). Steps 1-5 are safe now;
step 6 waits until the owner resumes import.

**Two ways to rescan (no PC needed for either)** (owner 13 Nov: "Where is the button to rescan the drive?"):
- **The page's Rescan drive button** (Curate > Processes > Papers, next to "last folder scan"). It walks the folder read-only
  with the owner's own Google Drive connector, FINDS and LISTS the new files (classified with the same rules as the tools) and
  saves the scan to db collection `scans`. It does not change the record: Claude adds those files to it at the next import
  step (step 3 "Or from the page" below).
- **Ask Claude ("rescan the drive").** Claude lists the folder with the Google Drive connector (read-only: `search_files`
  only, never move / rename / copy / trash / share) and ADDS the new files to the record directly: the steps below, then 3-4.
1. `python3 tools/drive_listing.py next` prints a query for the folders not listed yet (the first one is the root, folder id
   `1yItEV6bFpGyrJDpDrAle0RgPKqsfjTOZ`). Run it with `search_files`, `excludeContentSnippets: true`, `pageSize: 100` and
   **`orderBy: "modifiedTime desc"`** (without it, a query over many parents is ranked by relevance and its pages repeat and
   drop files: the first walk missed 56 Kings files that way until every folder was re-listed). Save every page (the tool saves a big result to a file; write
   a small inline one to a file yourself), `python3 tools/drive_listing.py add <page.json>...`, follow `nextPageToken` with the
   same query, then `done`. Repeat `next` until it says every folder is listed (about 40 folders per query; the 13 Nov walk
   took about 70 queries for 385 folders and 3,818 files).
2. `python3 tools/drive_listing.py build` writes `work/scan/drive_listing_<date>.json` (relative paths with `/` like
   documents.source_path; size, modifiedTime, createdTime, Drive id). A `/` inside a Drive name becomes a space, as Drive for
   desktop shows it on the PC ("w/ Solutions" is "w  Solutions" there); `scan_folder.py` also treats `: * ? " < > |` as spaces.
3. `python3 tools/scan_folder.py work/scan/drive_listing_<date>.json` (dry run), read the report, then `--apply`, then
   `python3 tools/inventory.py` (steps 3-4 below). With a Drive listing, `--apply` also stores each new file's Drive id in
   documents.drive_file_id and fills it on recorded rows that match by path and size and have none yet (never overwrites one),
   so any paper can be fetched with the Drive connector. The Drive walk has no 2,000-entry cap, so the missing check covers
   the whole folder.
First Drive scan (13 Nov): 3,352 PDFs; 1,684 new rows (843 uploaded that day, mostly "<School> Yr12 MA 2026 AT4 w
Solutions.pdf"; the rest older files the stage-0 PC listing never reached, mostly deep Knox, Oakhill and Kings folders);
36 copies held; 2 Hornsby Girls files moved into "Yr 11 Adv"; every recorded row except those 2 now has its Drive id.
`classify_paths.py` learnt the "MA" course code, the school at the start of that file name, and 1980s-90s years, as
fallbacks only where the stage-0 rules find nothing (`RULES['fallback']`, plain data, so the page's Rescan drive applies them
too; the page test checks the page's port against the Python on every recorded path) (`--selftest`: 0 of the 1,632 stage-0 paths change status; 26 only gain a field the old rules left empty).

The PC route (when the Drive connector is not available):
1. **Connect the PC.** The owner opens Claude on his PC with the shared drive mounted, so the session has the remote-device tools.
2. **List the folder.** `device_list_dir` with `path` = the folder above and `recursive: true`. Save the result exactly as
   returned with Write to `work/scan/listing_<date>.json` (entries with name / type / size / mtimeMs / depth; names only is fine,
   `scan_folder.py` rebuilds the paths from the depth order). The tool returns at most 2,000 entries and walks 5 levels: the
   folder has about 1,630 PDFs plus folders, so it will usually hit the cap. Then list each top-level folder separately
   (`.../External Exams Stage 6\Kings`, `...\Trial Exams`, ...) and save each as `work/scan/listing_<date>_<folder>.json`, plus a
   non-recursive listing of the root for loose files. A listing of a subfolder is passed as `file@Subfolder`. If
   `device_bash` works on the PC, a tab-separated list (relative path, size, mtimeMs per line) is accepted too.
3. **Scan.** `python3 tools/scan_folder.py work/scan/listing_<date>.json [work/scan/listing_<date>_Kings.json@Kings ...]`
   is a dry run (report `work/scan/scan_<date>_dry.json`). Read it: `new` (classified by the stage-0 path and file-name rules in
   `tools/classify_paths.py`), `held` (`moved?` = same size and similar name as a recorded file that is no longer listed,
   `copy?` = the recorded file is still there; with `--apply` a copy is recorded as status `duplicate_file`, "copy of document
   <original>", and a moved row follows its file (old path kept in failure_reason); owner 16 Nov: "duplicate exams will never be
   batched and imported right?": tools/inventory.py keeps copies out of every paper's files and batch, batch_check blocks one
   that got back in, and Processes > Papers > "Copies and missing files" lists each copy beside its original with both Drive
   links. "Same file" = same size in bytes + similar name; the Drive connector gives no checksum, so it is not a byte
   comparison), `missing` (recorded but not listed; the 5 owner
   uploads under `HSC 2024-2026/` are always here) and `cover_check` (new files whose course the name does not tell). Then
   `--apply`: it copies questions.db to `archive/questions_before_scan_<time>.db`, inserts the new rows (status `discovered` for
   Advanced or not-yet-known, `excluded` with course and year level for the rest, as stage 0 did) and logs the scan in table
   `folder_scans`, and writes `state/work/scan/held.json` (tracked: the copies, moved files and missing rows of that scan; the
   full report stays in work/scan/, untracked). Running it again inserts nothing (and never overwrites an earlier backup, even within the same second). A cover-page check of the `cover_check` files needs their PDFs (Drive
   connector or the PC); that is a later, separate step.
   **Or from the page (13 Nov, owner: "Where is the button to rescan the drive?").** Curate > Processes > Papers has
   **Rescan drive**: it walks the folder read-only with the owner's Google Drive connector and saves each scan to db collection
   `scans` (UI_SPEC "Rescan drive"). At the next import step: export the latest doc (ArtifactData `get` on `scans/<id>`, or `list`
   with `out_dir`), save it as JSON, and run `python3 tools/scan_folder.py <that file>` (dry run, then `--apply`). scan_folder
   reads a scans doc as a PARTIAL listing (new files only: no missing check), re-classifies with the same rules, makes the
   moved?/copy? calls, and records each file's Drive id in documents.drive_file_id. Then step 4 rebuilds the inventory, so the
   page's "Found in the last scan, not yet in the record" drops to 0.
4. **Inventory.** `python3 tools/inventory.py` writes `site/data/inventory.json` (every paper, course x year level, state,
   "new" = added by the latest scan). `batch_check.py` warns when it is stale. Files whose names carry different years are never
   one paper, even when documents.year gives them the same key (review 13 Nov: "H1 Adv 2023 (for 2024 HSC)" + "H1 Adv 2024",
   "2020 (for 2021 HSC)" + "2021 (for 2021 HSC)", CTHS 2022 + 2023 AT1, and "2024 Y12 MA AT1 solns", recorded as 2023, which had
   joined Knox 2023 AT1 instead of 2024). A split-off file moves to the paper of the year its name gives (the "for 20xx HSC"
   rule), else it is its own paper labelled by its file name. documents rows are not changed.
5. **Publish** (normal rules: `bash tools/prepublish.sh`, then the `publish_set.py --json` map, which includes
   `data/inventory.json`). The owner opens Curate > Processes > Papers, ticks Year 12 Advanced papers, old-syllabus ones included (Year 11 cannot be ticked: owner ruling below) (or a school, or a whole group) and
   presses "Add to import queue"; he reorders or removes them there. The page stores the order in db collection `importq`
   (one doc per paper, `d<doc_id>`: `{doc_id, label, course, year_level, order, added_by, at}`). Standard, Extension 1 and
   Extension 2 are listed but cannot be queued until their course is set up (topics, dot points, difficulty references).
6. **Import next** (only once import resumes). **Since 14 Nov: see "Queue" below** (fixed batches, one queue, the 3-batch
   limit); the rest of this step describes the 13 Nov import order and is kept for history. Export the queue with ArtifactData `list` on `importq` with `out_dir`, then
   `python3 tools/import_next.py <export_dir>` (or run `tools/sync_pagedb.py <export_dir>`, which now mirrors `importq` into
   `page_importq`, and then `import_next.py` with no argument). It prints the next batch (default 9 papers) in the owner's
   order with every file and its Drive id, lists anything it skips (already imported, no longer importable) with the reason,
   and writes `work/import/next.json`. Stage those papers into `work/import/papers.json` and run the pipeline above. This
   replaces picking rows by hand from `import_manifest.csv`. An active Go run request (db `runs`, 13 Nov) comes first: see "Go" below.

Cost per paper: measured 17 Nov on Batch 8 through the API (see "Import through the API" below): US$0.88–5.19 a paper, mean
US$2.83; `COST_PER_PAPER` in tools/inventory.py is [0.9, 5.2].


- **Year 11 stays out of the import queue (owner 13 Nov).** Asked whether to let the 177 (now ~700 after the Drive rescan) Year 11 Advanced papers into the queue: "Year 11 papers leave alone for now, would like to finalise Y12 first." Keep inventory.py's queueable set to Year 12 Advanced until he says otherwise.

## Go: import a whole year and course, with batch pauses (13 Nov; SUPERSEDED 14 Nov by "Queue" below: no Go button, no per-batch pause)
Owner, 13 Nov: "We need a general summary at the top of the Paper's tab of processes as well. How many papers found, how many imported, a brief breakdown and stuff. Set it up so that once the API is set up, we can choose a grade 11 or 12 and course Adv / std/ extension 1 and extesnion 2 and hit Go and the API would get called to import all papers which are on file but not imported from that level and grade. Is that the best way ? I'm getting CONFUSED with our current papers page". Chosen: "Yes, with batch pauses".
- **On the page** (Processes › Papers › Import a course): the owner picks Year and Course and presses Go, then Confirm. That
  writes one **run request** to db collection `runs` (`r<ms>`: `{year, course, papers:[doc ids in order], batch_size:9,
  pause_after_each_batch:true, status:'requested', by, at}`). One active run at a time; Cancel request sets `cancelled`.
- **Who starts it.** Today Claude, when importing resumes (import is still paused: owner 14 Nov). Later, once a model API is set
  up, the API will start it directly from the doc; the doc shape is the hand-off, so keep it stable.
- **Claude's loop** (when import resumes):
  1. Export `runs` and `importq` (ArtifactData `list` with `out_dir`, both into one folder) and run
     `python3 tools/import_next.py <folder>` (or `tools/sync_pagedb.py <folder>`, which mirrors `runs` into `page_runs`, then
     `import_next.py` with no argument). An active run (requested / running / paused, newest) **takes precedence over the import
     order**: the next batch is the next `batch_size` papers of the run in its order, skipping imported ones. No active run → the
     import order, as before.
  2. Set the run doc's status to `running` (ArtifactData update) and run the pipeline above on the batch.
  3. **Batch pause.** When the batch is published, set status `paused`. The run waits until the owner has **cleared that batch's
     Review track** (every paper of the batch approved: no Your calls, Flagged, Topics, Diagrams or Spot-check left; check with the
     `reviews` export / Review Inbox). `import_next.py` cuts nothing while the run is `paused`. When it is clear, set `running` and
     cut the next batch.
  4. When no paper of the run is left, set status `done`. Finished batches go into progress.json as before.
- **Cost.** The page shows US$12–17 a paper as an estimate until a real figure is recorded (`COST_PER_PAPER` in
  tools/inventory.py, written to inventory `cost_per_paper`: a number or [lo, hi]).
- **db rule:** `runs` is editors only (read admin, write admin).

## Old-syllabus papers, one import list, and what the Papers words mean (13 Nov)
Owner, 13 Nov: "I can't tell. So does not imported and new mean not in scope? We should take questions too, we'll just have to
disretard out of scope things", then "but we already have 15 waiting batches?"
- **Old-syllabus Year 12 Advanced papers are imported.** Advanced papers from before the 2017 syllabus took effect (old 2 Unit,
  last HSC 2019; 245 pre-2019 Year 12 papers were "Not in scope", plus 11 from 2019 that were already waiting) are WAITING and can
  be queued; tools/inventory.py marks them `old: 1` and the page labels them "old syllabus". The other 13 Year 12 Advanced "Not in
  scope" papers stay out (not a question paper, solutions only, other course). Course-not-known papers before 2019 stay out until a
  cover-page check. Year 11 is still never queueable (owner: "Year 11 papers leave alone for now, would like to finalise Y12 first").
- **Import rule for them.** Old-syllabus papers carry `syllabus_version 'pre2017'` (documents; tools/import_next.py writes it on
  each paper in work/import/next.json). Parse and load the whole paper as usual. At tagging (TAG_SPEC), a part with no matching
  current dot point is **dropped (not loaded into the bank)**; a question that mixes current and removed content becomes a **Your
  call** for the owner (Review step 1) instead of being trimmed silently. Content that is in the Standard course still follows
  PARSE_SPEC's standard_topic rule.
- **One list.** The 15 pre-planned waiting batches (b6-b20, 133 papers in progress.json) were folded into the page's import order
  (db `importq`, seeded in batch order from work/importq_seed.json by work/importq_seed.py; 132 papers, since 2020 Knox AT3 is a
  research project, not a question paper). progress.json now holds finished batches only (b1-b5). `tools/import_next.py` cuts the
  next 9 importable papers from the top and numbers the batch after the last finished one (b6, b7, ...); the page shows the same
  "Batch 6", "Batch 7", ... dividers every 9 rows. Import history shows finished batches only. When a batch finishes, add it to
  progress.json (and db progress/import) as done and remove its papers from `importq`.
- **Words on the Papers grid** (one legend line): Imported: in the bank · Waiting: will be imported · Not in scope: set aside ·
  New: found by the latest scan (a "+N new" badge on the number, not a column).

## Question keys and the database's text history (14 Nov, Fix 2)
Owner 14 Nov, approving the plan "Questgen architecture plan: before imports resume": "Ok we should run Fix 1 and 2". Page decisions now follow a question by a permanent key, not its id (UI_SPEC "Question keys").
- **Keys:** `tools/qkeys.py` (format and rules in its header). `build_bank.py` calls `qkeys.attach()` in one block, so new imports get keys at step 9 and a re-parsed question re-attaches to its old key by paper + number. Never edit `question_keys` by hand; a key is never given to a different question.
- **First time (migration):** copy questions.db into archive/ first, then `python3 tools/qkeys.py --assign --bank site/data/bank.json` (the Bank's kept copy gives a group its key). Export the `reviews` collection (ArtifactData `list` with `out_dir`), then `python3 tools/migrate_reviews_to_keys.py <export dir> --out work/keys_migration`: it writes `batch_NNN.json` files (≤50 writes each) and a dry-run report, and exits 1 if any question approved before would not be approved after. Apply each batch file with ArtifactData `batch` (its `writes`). Old q<id>/paper_<doc> docs stay (fallback and history).
- **Reconcile / mirror:** `reconcile.py` applies a `k_<key>` doc to every question with that key; `sync_pagedb.py` mirrors k_/p_ docs.
- **batch_check** blocks when any review, difficulty, exam or report in the page mirror points at a key no live question has, or bank.json keys differ from question_keys (warns while question_keys does not exist yet).
- **Text history:** `tools/export_db_text.py` writes questions.db as text, one file per paper, to `dbtext/` (tracked in git). `batch_check.py --mark-published` → `snapshot.py` runs it before every publish commit, so `git diff publish-vA publish-vB -- dbtext/` shows what changed in the database.

## Queue: fixed batches, one queue, runs until empty (14 Nov)
Owner, 14 Nov: "I like A's design much more" (mockup A: course lanes, batch panel, queue, Needs a check), "there seems to be
some inconsistencies in paper numbers", then "we might want to run multiple batches over the night" and **"Let's do 3 batches
before the lock"**. This replaces the 13 Nov per-batch pause ("Yes, with batch pauses") and the Go button. Page: UI_SPEC
"Papers: course lanes".
**Owner, 14 Nov, later (supersedes the 3-batch lock): "Maybe remove the lock for now since I'm in charge of import".** The queue runs every batch in it, top to
bottom, until it is empty. There is no waiting-for-review limit; the early stop on unusual problems stays. The page shows
"N batches are waiting for review" beside Start the queue as information only.
- **One status per paper.** `tools/inventory.py` gives every paper exactly one of imported / ready_current / ready_old /
  needs_check / held_y11 / held_course / not_in_scope / duplicate, with one reason; batch_check blocks when the statuses do not
  add up to the folder total or the lanes' ready papers differ from the summary.
- **Fixed batches.** `tools/batches.py` (called by inventory.py) puts each ready paper of a course + year lane in a numbered
  batch of 9 ONCE (`work/batches.json`, and `lanes` in site/data/inventory.json, which restores the store in a new sandbox).
  Year 12 Advanced: 1-5 = finished b1-b5; 6 on = the owner's import order (page_importq mirror if it has rows, else
  work/importq_seed.json: 132 papers), then current syllabus newest first, then old syllabus. New papers start new batches at
  the end; numbering never reshuffles. `--reset <lane>` only before any of its batches is queued, and tell the owner.
- **Batch numbers (1 Dec).** Owner 30 Nov, on Review's "Papers to review" going Batch 12 -> Batch 21: "why do the batch numbers not line up
  straight?"; owner 1 Dec, to the proposal (imported batches first without a gap, then current syllabus, then old syllabus): "lets do fast publish now, and renumbering."
  "Never reshuffles" is relaxed for this one rule: imported batches are numbered 1..N without a gap. `python3 tools/batches.py
  --renumber "<course>|<yl>"` reorders WHOLE batches (no paper changes batch; statuses untouched): batches with an imported paper first, in
  their order, then those with a current-syllabus paper to import, then any other, then the old-syllabus ones; empty batches are dropped.
  It logs the old -> new map in work/batches.json and writes work/renumber/map.json; then `python3 tools/inventory.py`, `costs.py`,
  build_bank, bank_split. The page db names queue docs by number ('<course>_<yl>_<n>'): export `queue` and `runs`, run
  `python3 tools/batches.py --renumber-pagedb <export dir>` and apply work/renumber/pagedb_batch.json (ArtifactData batch). batch_check
  blocks a lane whose imported batches have a gap (import a batch out of order and it says so). Import RUN ids (s14, b8, t1) are not lane
  numbers and never change; Costs names a run by the lane batch it imported, with the run id beside it when they differ.
  Done for Standard on 1 Dec: 21-26 (runs s14-s19) -> 13-18, 27-29 -> 19-21, old syllabus 13-19 -> 22-28 and 30-42 -> 29-41, empty 20
  dropped. Advanced is already gap-free (its old-syllabus batches sit between current ones, 32-60 / 61-68; not renumbered: not asked).
- **Swap** (page, db `batches/<lane>`): the paper goes to the end of the lane and every later batch passes its first paper back
  one; batches holding an imported paper are fixed. `batches.apply_swaps` = the page's `swapsApply` (page test).
- **The queue** (db `queue/<lane>_<n>`, ordered) and **Start the queue** (db `runs` {kind:'queue', status:'requested', stop_early,
  ...}; no `limit` since the owner's 14 Nov ruling; run docs written before it may still carry `limit: 3`: ignore it). Claude's loop, once import resumes:
  1. Export `queue`, `runs`, `batches`, `reviews` (ArtifactData `list` with `out_dir`, one folder) and run
     `python3 tools/import_next.py <folder>` (or `tools/sync_pagedb.py <folder>`, then import_next.py with no argument).
  2. It prints how many imported batches wait for review (information only) and whether to STOP, and writes work/import/next.json with the next
     batch (lane, number, papers with files and Drive ids). Set the run doc to `running` and run the pipeline on that batch.
  3. When the batch is published: add it to progress.json as done with `ids` (every file's doc id) and `failed_papers`,
     `failed_pages`, `your_calls`; delete its `queue` doc; run import_next.py again.
  4. **Carry on** with the next batch: no review lock (owner 14 Nov: "Maybe remove the lock for now since I'm in charge of import"). **Stop early** only when
     the batch that just finished had unusual problems: **a paper that loaded no questions, 3 or more pages the parser could
     not read, or more than 12 Your calls** (`STOP_EARLY`; chosen 14 Nov while the owner was away; b1, the first batch, had 11
     Your calls for 8 papers, later batches far fewer). Set the run doc to `paused` and tell the owner; after an early stop he
     has seen, set `stop_ack: true` on that progress.json batch and carry on.
  5. When the queue is empty set the run doc `done`.
- **Review state on the lanes** (owner 14 Nov: "I would like to see how many of the batches have cleared checks on the import page too, its good to know."). An imported batch's
  square is solid green once every paper in it has cleared Review (Review's own per-paper track: every step done, no open Your
  calls; key docs `k_`/`p_` count), pale green with a green border while any paper waits. Nothing to run: the page works it out
  from the reviews collection, live. import_next.py prints its own approval-based count, as information.
- **Cost.** US$12–17 a paper until a real figure is recorded (`COST_PER_PAPER` in tools/inventory.py).
- **Needs a check.** Run the cover-page check writes `runs` {kind:'cover_check', papers}: Claude reads each front page (Drive
  connector) and records course / year level; what it can't settle stays for the owner. His answers are db `paperfix/p<id>`
  {id, files, yl, course, out}; `tools/sync_pagedb.py` mirrors them (page_paperfix) and inventory.py applies them.
- **Page pictures for Needs a check** (owner 14 Nov: Needs a check rows show "the cover + 3 pages picked at random from the
  question pages (enlarge on click) and an 'Open the whole PDF in Drive' link"; "The cover-page check renders the 4 images and
  stores them in the asset store"). During the cover-page check, for each paper: download its PDF from Drive to a local path
  (never src/ in place of Drive), then `python3 tools/check_pages.py --pdf <local.pdf> --paper <paper id>` (repeat the pair for
  several). It writes `site/data/check/<id>.json` (cover + 3 question pages, WebP, 180 px and 1100 px wide; blank,
  instructions, reference-sheet and writing-booklet pages skipped; seed `qg-check-<id>`, so the pages never reshuffle) and lists
  it in `site/data/check_pages.json` {papers: {id: {path, sha256, bytes, pages}}}. To serve them from the asset store, run the
  "Asset store" steps (asset_upload_plan.py includes `data/check/*.json`). batch_check blocks a listed pack that is missing or
  changed. The Drive link needs no step: inventory.py writes each Needs a check paper's Drive ids (`g`).
- **CSSA 2023 AT4 from its marked copy (17 Nov).** The paper (doc 515, 14 MB scan) is over the Drive connector's 10 MB limit; the "Solutions" file (doc 514, 9 MB) is the whole printed paper with the teacher's red-ink working on it. Owner: "CSSA 2023 find a work around". The questions and solutions are parsed from 514 and loaded under doc 515; locally `src/515.pdf` is a link to `src/514.pdf`, so page numbers, crops and page images refer to the marked copy. A fresh session restores it the same way (download 514 by Drive id, link 515 to it).
- **Abbotsleigh AT1 years (17 Nov).** Abbotsleigh sets Year 12 AT1 in Term 4 of Year 11 and files it under that calendar year ("2023 AT_Task1 ...", cover "2023 Term 4 Higher School Certificate Assessment Task 1"). By the graduation-year rule it belongs to the next year. Owner: "rename both papers": doc 159 is 2024 Abbotsleigh AT1, doc 163 (filed 2024) is 2025 Abbotsleigh AT1. Their question keys keep the first names (2023-/2024-Abbotsleigh-AT1-*; keys never change). A future "<year> AT_Task1" Abbotsleigh file is <year>+1: check the cover before parsing.
- **Paper 5 left out (17 Nov).** "Adv Math - Graphing Techniques and Trig Functions and Graphs.pdf" (top of the folder; cover: only "Practice Assessment Task 2" and topics, no year or school). Owner: "yeah leave that paper out then" (db paperfix/p5 out: true).
- **Proposed rule fixes** (`RULES_PROPOSED` in tools/classify_paths.py: "EXT1" without a space / "Y12 Ext1" → Extension 1; a
  folder named "11" → Year 11; "Std"/"Standard" folder → Standard; "Ext 2"/"Ext2" folder → Extension 2) apply only after the
  owner presses Accept (db `scans/rules`); `tools/sync_pagedb.py` writes it to `work/rules_accepted.json`, then run
  `tools/inventory.py`. `python3 tools/classify_paths.py --selftest` checks the fixes only fill what the stage-0 rules left
  empty (one known exception: "Baulkham Hills/11/Ext1/P1 Adv 2020 Yearly Exams solutions.pdf", Advanced → Extension 1, held
  either way).
  **21 Nov: v3 accepted and applied.** The owner pressed Accept for v2 on 16 Nov, but nothing copied scans/rules into
  work/rules_accepted.json, so the fixes never applied. On 20 Nov a colleague added about 1,800 PDFs in "Yr 12 Ext 1" / "Yr 11 Ext 1"
  folders (Ext 1 with a space, which v2 missed) and "Baulkham Hills/12/..." folders. v3 = v2 + "Ext 1" with a space + a folder named
  "12". Owner 21 Nov: "fix the questions and do the suggested work yeah" (the suggestion was to teach the folder scan the new folder
  names) = Accept of v3, recorded in scans/rules and state/work/rules_accepted.json. Result: 2,119 files placed (1,878 Extension 1,
  133 Standard, 36 Extension 2, 69 year levels); Needs a check 6 papers. Then 26 Extension 1 files of one paper with the same size
  were recorded as copies (the same-size rule), and two Abbotsleigh re-files (2023 AT1, 2024 AT1, same size in bytes as imported
  docs 159 and 163) as copies of them. Whenever a session reads scans/rules, it writes state/work/rules_accepted.json too.
- **db rules at publish:** `queue`, `batches`, `paperfix`: read admin, write admin. (`runs`, `scans`, `importq` already are.)
  The 14 Nov follow-ups add no collection (the review state reads `reviews`, which every viewer already reads).


## Z-score table at the back of an exam (17 Nov)
Owner 17 Nov, verbatim: "Some questions say refer to the z score table at the back of the exam. For THOSE specifically, we
arenot adding the z score table in (I've already told the reviewer this run). We need a way to append a z score table at the
back of exams which ahve those questions tho. Ok? Also add a rule for future imports. Questions which have a pportion of the
ztable in there arleady we will keep. Makes sense?"
- **Rule for every import** (after load, before the bank build): run `python3 tools/ztable.py`. It marks a question when its
  text points to a normal / z-score table printed elsewhere in the paper ("table on page 33", "table provided", "at the back",
  "z-score table", "probability table") and the question prints no table of its own (no `\extable`, no figure classed as a
  table). Do NOT transcribe or crop the paper's z-table into such a question. A question that prints its own portion of the
  table keeps it and is not marked. Change a page reference in the wording ("the table on page 33") to "the table at the back
  of this exam" (the page number is wrong in any exam built from the bank). `python3 tools/ztable.py --check` exits 1 while a
  candidate is unmarked.
- The marks live in state/work/ztable.json {question key: reason}; build_bank.py sets q.zt. Review has a "Z-score table at the
  back" button (reviews zt, wins over the file) for anything the detector misses.
- The exam builder appends one computed table (P(Z <= z), z = 0.00 to 3.49, 4 dp; page_src/js/19_ztable.js) on its own last
  page of any exam paper holding a marked question; never in the marking guide.
- 17 Nov first run: 2 marked (Baulkham Hills 2024 AT4 Q19, Sydney Tech 2025 AT4 Q27; wording changed to "at the back of this
  exam"). Kept with their own table: Q798, Q865, Q1099, Q1954.
- 17 Nov, checker flags under the same ruling: Sydney Girls 2024 AT4 Q30 ("remove the z-table") and Sydney Tech 2024 AT4 Q30
  ("Remove this table") printed the whole z-table inside the question. Both tables retired (data_tables_retired; the Sydney
  Tech figure row is in archive/removed_figures_1117.json), the wording now points to "the table at the back of this exam", and
  both are marked in state/work/ztable.json. A whole table printed with the question goes the same way when the checker asks.
- Owner 17 Nov 13:45: "QID 1099 2025 Sydney Girls High School AT4 Q28 still has the table in the question". So the rule is: a
  question that prints the WHOLE z-table (30+ rows, e.g. "the table on page 25" printed as a full Phi(z) table) loses it like
  Q1954/Q1991; a PORTION (a few rows: Q865 21 rows of selected z, Q798 2 rows) stays. tools/ztable.py lists any whole table
  left ("WHOLE TABLE") and `--check` fails on it. Q1099: table Tf652 retired, figure 1373_q28_1 row archived, wording "(The
  table at the back of this exam can be used for this question)", marked.

## Standard batches (23 Nov; STANDARD_SPEC.md)
Owner 23 Nov: "we need to start working on the standard course", "Standard 2 first", pilot "once setup is done".
- **Lane and papers.** tools/inventory.py + batches.py: lane `standard|12` (Year 12; Standard 1 papers held; papers before 2019 are
  General Mathematics = old syllabus, owner: "Yes import them later"). Its Batch 1 (the pilot) starts with the 5 NESA HSC Standard 2
  papers 2020-2024. A batch is one course: api_import.py reads it from documents.course and stops on a mix.
- **Run names.** Standard runs are `s<N>` (state/work/api_import/s1/ ...), never `b<N>`: costs.py shows them as "Standard batch N".
- **Same pipeline as Advanced**, with these differences, all automatic once the papers' course is 'standard':
  - tag: TAG_SPEC_STANDARD.md, Year 11 + Standard 2 dot points, the 136 approved skills (api_import.py tag_inputs);
    merge_tags_v2.py / reconcile.py look dot points up in tools/course_dots.py (Standard coverage = examinable).
  - difficulty: the course has no references yet, so the FIRST `difficulty` run rates only its NESA HSC papers, as references
    (is_anchor = 1 after difficulty-apply); run `difficulty` AGAIN for the batch's other papers, against them. The owner reviews the
    new references on the Difficulty tab (Standard course) before more Standard batches. A later batch with NESA HSC papers (24 Nov,
    run s2: 2019, 2025, 2026; owner: "go on one") does the same: its HSC papers are rated first, as more references, on their own
    merits beside the existing ones; then `difficulty` again for its other papers. Advanced is unchanged (new parts are never references).
  - homes: `node tools/homes.js <docs> --course=standard` (the Standard questions are only in the Standard bank).
  - bank_split.py writes Standard questions to site/data/bank/standard/ (with Standard skill gates); Advanced keeps the rest.
- **Old syllabus**: TAG_SPEC_STANDARD "Old syllabus" (owner: "keep them out but don't drop yet").
- **Guideline drawings are cropped, never retold (23 Nov).** The pilot left 18 solution figures with no original, all drawn by Claude;
  7 had one. The guidelines drew the answer by hand on the printed diagram (722 Q12 network, Q13 spanning tree; 16 Q15 line of best fit,
  Q20 network), but the parse described them in words and the formatter then asked for "Sketch still to draw"; for 15 Q36 and Q41 the
  parse had cropped the drawing and the formatter swapped the crop for a sketch id of its own. Owner rulings, verbatim:
  "I want the school drawing kept as the comparison so checker can check claude's drawing against it." and, to cropping them,
  redrawing the two invented network layouts and fixing the import, "Yes, do that." Fixed in tools/api_import.py: PARSE_TASK says a
  hand-drawn or coloured answer on a printed diagram is a solution figure (crop it with the ink); solfmt keeps every `\exfigure` the
  source has (its check rejects a dropped one) and writes "Sketch still to draw" only when the source has no drawing (a drawing the
  source only describes goes to content_flags as "Guideline drawing not cropped"). The 6 found are cropped (figures.page/bbox; 0-based
  page as recrop.py); Claude's redraw stays beside each as the redrawn version. 271_q23_s2 stays Claude's: the guidelines have one
  drawing for Q23 ("Line added above", already 271_q23_s1).
- **HSC papers use NESA's marking guidelines (23 Nov).** Owner: "for HSC, we want to use the hsc's marking guideline solutions unless if
  there aren't any." The inventory had left 2021 (doc 38) and 2024 (doc 40) Standard 2 without guidelines, so every solution there was
  Claude's: their guidelines sit in "HSC Paper Solutions/" (docs 42 and 45), which classify_paths did not read as NESA HSC. It does now,
  so they pair by course and year; where a paper's own folder has the same file, that copy stays the original (inventory.same_size_copies).
  A guidelines file for a paper already in the bank is parsed on its own: `api_import.py parse <batch> <guidelines doc>` (documents.task_type
  'solutions') gets the paper's stored question numbers, part paths and sketch ids (api_import.linked_note) and writes state/out/<doc>.json
  with links_to_document_id, as the Advanced HSC guidelines (226, 267, 295) were; a drawing that reuses a Claude sketch id becomes that
  sketch's original (post_load.py), and recrop.py cuts it from the guidelines file. Then delete the paper's non-MCQ solutions (MCQ working
  stays: the guidelines give only the key), load.py <guidelines doc>, post_load.py, prep_batch/solfmt, prep_verify/verify, triage.
  Done 23 Nov for 2021 (doc 38 from doc 42; run s1r, US$1.85: parse 0.31 Sonnet, solfmt 0.16 Sonnet, 3 network redraws 0.40 and verify
  0.98 Opus). 2024 (doc 40 from doc 45, byte-identical to the owner's upload) was run the same way (US$1.35) and then set back to its
  previous state on the main session's instruction (owner to confirm the guidelines file first). Applied 23 Nov 17:20-17:50 (owner: "go"),
  v308, from those prepared outputs (work/s1r/doc40_ready/; no new model calls): solfmt ids were remapped to the reloaded solution ids
  (old 6774-6811 -> 6852-6889, same order, checked per solution) and applied with `apply_text.py s1r_40` (the glob then skips 38's files);
  triage was run and only doc 40's entries kept (a full re-triage still flips 16 unrelated questions); add_to_bank.py 40 refreshed the
  skeleton and image pack. 40_q18_s1: Claude's tree used BC where the guidelines' tree uses FC; hand-edited to FC on the same layout
  (overlay 0.886/0.895 against the guideline crop). Q39(c): NESA answers 8 h, the checker and Claude get 9 h: raised as a Your call
  (open_decisions 4359), not changed. Approved questions whose solution was replaced (Q20, Q21, Q24, Q37) were handed back for a look. Diagram notes: the guidelines' own drawings replaced Claude's
  invented layouts for 38_q23_s1 and 38_q36_s1 (redrawn on the crop: overlays 0.84 and 0.79); 38_q37_s1 and 38_q39_s1 had no guideline
  drawing and were dropped with Claude's solutions (MG answer only); for 2024 the same for 40_q36_s1 and 40_q40_s1 (working only in the
  guidelines), and 40_q41_s1 is the guidelines' time line (new). A dropped sketch is also taken out of its old tikz/result_*.json, or
  batch_check blocks it as an unmerged redraw.

## AP is not AT: CTHS assessment periods (25 Nov)
Owner 25 Nov, verbatim: "AP3 is assessment period 3, AT3 is assessment task 3. I'm pretty sure they do it in the order AT1, AP3, AT3,
AP4. AP1 and 2 are in Y11"; on how to name them: "You choose i dont' care as long as its clear" (the main session chose: name them exactly
as the school does, "AP3" / "AP4").
- **The bug.** Cherrybrook Technology High School (CTHS) numbers some Year 12 tasks by assessment period. The file-name rule
  (tools/classify_paths.py task_of: `ap4` -> AT4, `ap<n>` -> AT<n>) and the parse (cover "AP3" written as task_code AT3, "trials are AT4")
  turned AP3 into AT3 and AP4 into AT4, so 16 CTHS papers took the AT name, and the school's real AT3 papers (same year, same school)
  would have merged into them under one paper key. They were never imported: 2020 Adv AT3 (doc 631), 2024 Adv AT3 (643), 2024 Std AT3 (721).
- **The rule now.** task_code AP1-AP4 is a task of its own: classify_paths.task_of returns AP<n> for an "AP<n>" file name, before the
  trial rule; exam_name.py accepts AP1-AP4; PARSE_SPEC "Naming" and api_import's parse task say a cover's AP<n> stays AP<n>; the Papers tab
  reads AP<n> as a task (filter and school name). Labels: "2024 Cherrybrook Technology High School AP3"; keys 2024-Cherrybrook-AP3-Q5,
  Standard 2024-CTHS-AP3-STD-Q5. Year 12 order at CTHS: AT1, AP3, AT3, AP4 (AP4 is the trial); AP1-AP2 are Year 11.
- **Renamed 25 Nov** (documents.task_code, display_label, question_keys, review docs): Advanced AP3 629 (2020), 632 (2021), 634 (2022),
  637 (2023), 640 (2024), 644 (2025); AP4 635 (2022), 638 (2023). Standard AP3 710 (2021), 713 (2022), 716 (2023), 719 (2024), 722 (2025);
  AP4 711 (2021), 714 (2022), 717 (2023). Each was checked against its cover (state/out/<doc>.json cover.title says AP3 / AP4).
  **Not renamed:** 641, the file "2024 Y12 Adv AP4 Trial Exam" in the CTHS folder, is the CSSA 2024 Trial (its cover: "CSSA 2024 Trial
  Higher School Certificate Examination") and keeps "2024 CSSA AT4" (owner 11 Nov: "CSSA papers should be labelled CSSA"). 722's
  question keys stay `doc722-Q<n>` (given before its cover was read; they carry no task name) and its paper key stays `doc722`; only its
  label changed.
- **How the keys moved** (tools/qkeys.py: a key is never given to a different question; here the paper itself was renamed): 401 rows of
  question_keys renamed by prefix (work/cths_ap_1125/key_map.json, untracked; copies in other papers that share a CTHS key moved with
  it), 93 review docs (85 k_, 8 p_) copied to the new key with their data unchanged (fields renamed_from / renamed_at / renamed_why
  added), 5 saved exams and 1 report rewritten to the new keys, then the old docs deleted (pinned to their versions, each checked
  unchanged since the export) after a local build showed every paper's approvals, figure decisions and paper approval unchanged under
  the new keys (work/cths_ap_1125/verify.txt). The checker reviewed 2024 CTHS AP3 (doc 719) from 9:00 on the old page: those 18 docs
  (k_2024-CTHS-AT3-STD-Q*, now the real AT3's key) were moved to k_2024-CTHS-AP3-STD-Q* right after the v345 publish. 111 docs in all.
  difficulty docs are keyed by part id and held no CTHS keys. Lesson: rename keys and publish before the checker's day starts, and
  move the docs in the same minute; a key freed by a rename must not be reused by a new paper until its old docs are gone.
- **Imported 25 Nov** (v345): 2020 Adv AT3 (631, 16 questions) and 2024 Adv AT3 (643, 16) as run b21, US$5.35; 2024 Std AT3 (721, 18;
  cover read: "CHERRYBROOK TECHNOLOGY HIGH SCHOOL 2024 YEAR 12 AT3 MATHEMATICS STANDARD 2", course set to standard) as run s11, US$3.59.
  Verifier: 0 issues in 50 questions.
- **Left for the owner:** 639 ("2023 Y12 Adv AT1" in the file name) is filed under year 2022; not imported (the graduation-year rule Owner 25 Nov, cover check: "The cover says 2022 Y12 AT1": sat as Year 12 AT1 in 2022 (Term 4 of Year 11), so by the graduation-year rule (PARSE_SPEC) it is **2023 Cherrybrook AT1** (the file name agrees; 636 stays 2022 AT1). Import it as 2023 AT1 in the next Advanced batch (imports paused 25 Nov).
  may make it 2023: check its cover).

- **QID 6403, 2023 CTHS AP4 Q4 (25 Nov).** Owner: "question with ID 6403 is wrong, the AI reads the 6 in the wheel as a 9, and thus the answer is wrong", then "It's a 6: fix the options". The second wheel reads 4, 1, 2, 6, so P(even score of at least 40) = 2/5 x 3/4 = 3/10, which none of the printed options gave (the school keyed B, 1/5, as if the 6 were a 9; the import's generated working took the digit as 9 to match that key). Option C changed from 1/4 to 3/10 and keyed; solution rewritten; meta edited_from_original. Lesson: a generated solution that bends a figure reading to fit the school's key (meta.self_check says so) is a Decide item, not a pass.

## Year 11 lanes (9 Dec)
Owner 9 Dec: "I need you to open Y11 advanced and Y11 standard (it's not called Y11 standard 2), i need to balance out Y11 questions a bit
more", then "I mean in the processes papers page, it says locked". This lifts the 13 Nov ruling ("Year 11 papers leave alone for now, would
like to finalise Y12 first") for Advanced and Standard; Extension 1 and 2 stay held for course setup.
- tools/inventory.py `Y11_OPEN`: a Year 11 paper of these courses is ready (current or old syllabus) and gets its own lane
  (`advanced|11`, `standard|11`, tools/batches.py, batches of 9: current syllabus first, newest year first). A Year 11 file the first
  stock-take excluded only for its year level ("non-target course/year") is a candidate again. A Year 11 file whose course is not known
  goes to Needs a check (the cover-page check sorts it), as a Year 12 one does. The Standard 1 hold is for Year 12 only.
- Names: Year 11 Standard is one common course, "Mathematics Standard" (inventory `courses[].yl`, `YL_NAMES`); the lane reads
  "Year 11 Standard", Year 12 stays "Year 12 Standard 2".
- Old syllabus: a Year 11 paper carries the year it was sat (the file year), one year before its cohort's HSC, so its cut-off is a year
  earlier: Advanced before 2019 (the 2 Unit course), Standard before 2018 (General Mathematics).
- Opening is not an import go-ahead: imports stay paused until the owner names course, mode and batches (CLAUDE.md "Imports").
- Before the first Year 11 import (to do in that session): (1) labels must say Year 11, or a Year 11 "2024 Abbotsleigh AT1" collides
  with the Year 12 paper of the same name (Review groups papers by label); (2) the tag step must offer a Year 11 paper Year 11 dot points
  only (TAG_SPEC "Y11 Qs can never be tagged with Y12 tags"); (3) which year a Year 11 paper is labelled with (sat or graduating) is the
  owner's call (Next up note year-rule-at1-0909).
