# HSC Advanced Question Bank: how to resume

**Start with CLAUDE.md** (repo root, loaded automatically): the owner's rules, where everything lives, the fresh-session steps,
the publish procedure and the open items. Since 14 Nov the repo runs from any clone path: locations come from tools/paths.py
(`$QG_DB` for the database), and the state no tool can rebuild is tracked in `state/` (it mirrors the old paths, so `work/triage.json`
below means `state/work/triage.json`, `tikz/tex/` means `state/tikz/tex/`, `out/` means `state/out/`). Paths below that start with
/home/claude/pilot or /mnt/user-data/outputs describe the first sandbox.

Owner: Steve Yeung (CMC Education). Last updated 11 Nov 2026 (UI v2, diagram redraws).

## Where things live
- **Review page (the hub):** https://claude.ai/artifact/MSd3GSrwsAqwzmBX8wSC8f
  - Since 14 Nov (Fix 1, owner: "Ok we should run Fix 1 and 2") the page reads `data/bank/advanced/index.json` at start and one
    `data/bank/advanced/<topic>.json` per topic on demand (tools/bank_split.py); image packs come from the asset store when
    `data/assets.json` lists them (IMPORT_PLAYBOOK "Asset store"). `data/bank.json` is still built for the tools.
  - Since 16 Nov (job 2, owner: "Yeah build it") the start index is `data/bank/advanced/index.gz.json` (gzip, slim: what the
    Bank needs) and the page reads `data/bank/advanced/details.gz.json` (triage, notes, full tags and difficulty) right after
    start; every view but the Bank waits for it. CODE_HEALTH "Job 2" has the details.
  - Published files: `review.html`, `data/bank.json` (all parsed questions, tags and solutions shown in the tool), `data/dotpoints.json`, `data/img/<doc>.json` (page images and figure crops, one per paper), `data/svg/g0..g7.json` (redrawn diagrams, grouped by paper id % 8) and `data/cmp/g0.json` (Review overlay / first-redraw images) since 15 Nov stage 2, `project/*` (everything below).
  - Review decisions are kept in the page's database, collection `reviews`: since 14 Nov (Fix 2) one doc per question key, `k_<key>`, and `p_<paper key>` for papers; the old `q<question_id>` / `paper_<doc>` docs are still read as a fallback (IMPORT_PLAYBOOK "Question keys").
- **Pilot report (Claude Doc):** https://claude.ai/artifact/5S6LcYaFK4h8ot2yA4WihH
- **Drive copy:** "HSC Advanced Question Bank" folder in Steve's My Drive, id `1mD-XIPf4vrrtJSFybjsjXgl_ezPq2F8S` (https://drive.google.com/drive/folders/1mD-XIPf4vrrtJSFybjsjXgl_ezPq2F8S): `questions.db.zip` (the database zipped, since 12 Nov), `project_files.zip` (same files as `project/`), `review_page_and_data.zip` (review.html, bank.json, dotpoints.json), `RESUME.md`. Page images and figure crops are NOT in Drive (upload size limit); they are stored in the review page (`data/img/*.json`) and can be re-rendered from the source PDFs. Sync after every major change: upload new copies, then rename the old ones "(superseded <date>, safe to delete)"; never trash.
- **Source PDFs:** Google shared drive "CMC Resources" › Exams › External Exams Stage 6. `stage0_manifest.csv` lists every PDF; `drive_ids.csv` (when present) maps each Year 12 Advanced paper to its Drive file id so it can be fetched with the Drive connector, no PC needed.

## Files in project/
| File | What it is |
| --- | --- |
| `questions.sql` | Full SQLite dump of questions.db (documents, questions, parts, mcq_options, tags, solutions, figures, related_questions, runs). Rebuild: `sqlite3 questions.db < questions.sql` or python `executescript`. |
| `schema.sql` | Table definitions (brief schema + agreed changes) |
| `mapping_v1.csv` | 2017 -> 2024 mapping (v1.1 rows include pilot findings). Every row still unverified against the 2017 PDF. |
| `syllabus_dotpoints.json` | 359 dot points extracted from the 2024 syllabus, ids Y11-001 … Y12-359. Tags must quote these verbatim. |
| `PARSE_SPEC.md`, `TAG_SPEC.md` | Instructions given to the parse and tag agents (prompt versions parse-v1, tag-v1) |
| `parse_outputs.json`, `tag_and_gen_outputs.json` | Raw agent outputs for the 16 pilot documents, tagging passes and generated solutions |
| `stage0_manifest.csv`, `audit_*.csv` | Inventory of all 1,627 PDFs and the audit of name-based exclusions |
| `classify.py`, `proc.py`, `syllabus.py`, `load.py`, `load_tags.py`, `dedup.py`, `reconcile.py`, `check_latex.js` | Pipeline scripts. Paths inside assume `/home/claude/pilot/`; adjust when rebuilding. |

## Resume in a new Claude session
0. Read `IMPORT_PLAYBOOK.md` and `UI_SPEC.md` first (pipeline order + every mistake made so far); run `python3 tools/batch_check.py` before any publish.
1. Give Claude the review page link and say "resume the HSC question bank". Claude reads `project/RESUME.md` and `project/questions.sql` from the artifact (Artifact tool, `read` with `path`) and rebuilds the database.
2. Pull review decisions: ArtifactData `list` on collection `reviews`, then `reconcile.py` applies them.
3. To add papers: pick rows from `stage0_manifest.csv` (status discovered), fetch each PDF by Drive id, parse with PARSE_SPEC (one agent per paper), load, tag with TAG_SPEC, dedup, then rebuild `data/bank.json` + `data/img/*.json` and republish the review page to the same link.
4. After any change, republish `project/questions.sql` and copy to Drive so the hub stays current.

## Decisions so far
- Area between two curves: examinable (tagged Y12-279).
- Old 2 Unit papers: imported since 13 Nov (owner: "We should take questions too, we'll just have to disretard out of scope things"); parts with no current dot point are dropped at tagging (IMPORT_PLAYBOOK "Old-syllabus papers").
- MA-C2.2 is a split (Y12 "Using derivatives" vs Y11 "Calculations with the derivative").
- Review write-back: the review page's database.
- Model calls run in-session (cost is estimated from agent token totals).

## Self-audit (11 Nov 2026)
80 questions (40 scan, 40 digital, stratified by paper) checked against page images by an independent agent (AUDIT_SPEC.md): 78 ok, 2 minor, 0 major. A seeded test (10 deliberate errors hidden among 20 questions) was caught 10/10 with 0 false alarms. 95% upper bound on the major-error rate: about 4.5%. Results: audit_results.json; review page queue "Self-audited".

## UI v2 + diagram redraw (11 Nov 2026, overnight)
- Page now has three views: **Papers** (`#papers`: every exam ingested, questions / marks / approved per paper; a paper filed as two PDFs is one row), **Bank** (`#bank`: topics → subheadings → question cards, search, removed content, "No questions yet" for empty subheadings) and **Review** (`#review`: filter chips, side-by-side source page, keys J/K/A/F/D).
- Review decisions doc `reviews/q<id>` now also holds `fig` {figure_key: approved|rejected} and `sol` {solution_id: approved|rejected}. Bank shows a TikZ redraw only once approved, and a generated solution only once approved. `reconcile.py` applies both.
- Diagrams: 180 figures (152 question + 28 solution) redrawn in TikZ house style (`examstyle.tex`, DIAGRAM_SPEC.md): 148 ok, 26 approx, 4 tables, 2 photos kept as crops. Independent check (CHECK_SPEC.md): 7 fixed, 1 concern. Sources: `tikz_sources.zip`; SVGs in `data/svg/g<doc % 8>.json` (per paper until 15 Nov); results `diagram_results.json`, `diagram_checks.json`.
- Tables: LaTeX arrays converted to `data_tables` (`\extable{id}` in text), rendered as HTML with a separate label column and equal-width value columns (`tables.py`, `ui_v2_data.py`). MCQ answer tables: `questions.options_table_json`.
- Marking criteria parsed to `solutions.criteria_json` (rubric rows) and `solutions.meta_json` (confidence, self-check, concern, reused_from, marker_note).
- Rebuild the page data: `python3 build_bank.py`. Do NOT re-run `ui_v2_data.py`: it re-parses every marks_breakdown and would overwrite reviewed criteria and solution notes (found 11 Nov at import). New papers: `add_to_bank.py <doc ids>` then `build_bank.py`.

## Diagram rules
New or revised diagrams follow `DIAGRAM_SPEC.md` (rules grouped by topic, numbers 1–27 kept). Every owner correction is logged in `DIAGRAM_FEEDBACK_LOG.md`: when a Review note leads to a change, add a row there and, if it is a general lesson, a rule in the spec under its topic. Agents read only the spec, never the log (owner 12 Nov, bloat cleanup).

Tagging follows `TAG_SPEC.md` (one file since 12 Nov; v1 and v2 are in archive/specs/). Tag disagreements (tagger vs checker, 169 parts in work/tag_full/disagreements.json) are settled in Review step 5 Tags: reviews/q<id>.tagres = {partId: 'A' | 'B' | {note}}; apply 'A' choices and notes back into the DB with a small script before the next bank build.

Stale specs and one-off files live in `archive/` (not published): AUDIT/CHECK/MCQ/NOTES_FIX/OVERLAY_FIX/REVISE specs, ui_v2_data.py, questions.sql, audit_* files.

## Multiple-choice layout
Every MCQ has one `options_layout` (text / table / graph); see `MCQ_SPEC.md`. New papers: set it when parsing.

## What the owner checks (11 Nov)
Steve reviews **questions and solutions only, not syllabus tags**. Approving a question means stem, parts, options and solutions are right; tags stay model-assigned (`tag_source='model'`) and are unverified unless a tag was changed in review. In Review, tags are folded away. If tags ever need checking, that is a separate pass.

## Decisions waiting for the owner
Review › a paper › **Your calls** (the decide queue) = questions with an entry in `site/project/open_decisions.json` (shown as a callout at the top), triage tier `decide` (a `source_flag` or an unconfirmed correction on a source solution), or status `flagged`; plus calls on a whole paper (`"paper_<doc>"` entries, a card at the top of the step). Entries are `{text, raised}`; `raised` re-opens a question or paper approved before the call. Since 13 Nov every owner call from an import goes there, never into a loose list (owner: "isn't that the point of your calls?"; IMPORT_PLAYBOOK "Owner calls are Your calls"). When Steve decides, apply it, remove the entry and rebuild the bank. Open on 13 Nov: 2024 North Sydney Boys (AT3 on the cover, but a trial) and 2025 Cherrybrook (cover "AP3").

## House style
After loading or editing papers run `house_style.py` (fractions, multiplication dots, paragraph breaks) `para_detect.py` (lost paragraph breaks vs page images) and `coverage_check.py` (every MCQ and part has working; must report 0). house_style also converts $A\hat{B}C$ to $\angle ABC$. Product/quotient-rule solutions use the u/v grid (`uv_grid.py`). Tables: `rowspan` for merged header cells, `\\` for line breaks where the paper wraps, never shade empty cells, answer-table key shown as a badge (never bold). No transcription notes in question text (PARSE_SPEC). Judgement rules are in `SOLUTION_SPEC.md`, `MCQ_SPEC.md`, `DIAGRAM_SPEC.md`; every owner correction is in `DIAGRAM_FEEDBACK_LOG.md`.

## Open
Human spot-check of ~20 audited questions to confirm the self-audit (it shares the parser's model, so shared blind spots are possible); real pricing or API key; verify mapping against 2017 PDF; solution-generation scope; copyright advice before any sharing.

## Full Year 12 Advanced import (started 11 Nov, owner: "run the rest of the papers as well")
- All 169 remaining papers' PDFs are staged (no PC needed): `work/import/papers.json` lists id, separate solutions doc id, label, scan, has_sol; PDFs at `src/<id>.pdf`.
- Parse: workflow script `parse-batch` (args = slice of papers.json, 9 per batch). Batch 1 (8 papers: 2024–2026 HSC + five 2025 trials) parsed and loaded; batch 2 = papers.json[0:9] parsing.
- After parse, per batch: `load.py <ids> [--force for never-loaded]` → `house_style.py` → `tables.py` → `dedup.py <ids>` → tag (TAG_SPEC, tag/in_<g>.json, `load_tags_batch.py`) → solution formatting (SOL_FMT_TASK) → missing solutions → TikZ redraws (DIAGRAM_SPEC, tikz/group_<g>.json) → `add_to_bank.py <ids>` → `build_bank.py` → publish.

## Triage and the four-step review (12 Nov, owner: "I don't have time to check 6000 questions")
- Per batch after the text stage: `prep_verify.py <b> <ids>` → workflow `batch-verify` {batch, groups} (VERIFY_SPEC.md) → `node tools/render_audit.js > work/verify/render.json` (needs `python3 -m http.server 8765` in site/ and MathJax 4.1.3 in /tmp/claude-0/mj via npm) → `triage.py` → `build_bank.py` (attaches q.tri) → publish.
- Review page: 1 Decide · 2 Check · 3 Spot-check (clean sample → reviews/paper_<doc> approves the paper's cleared questions) · 4 Diagrams grid. figDec/solDec fall back to q.tri.ok_figs / ok_sols.
- Running-jobs bar (owner 12 Nov): whenever a background workflow starts or finishes, update db doc progress/jobs ({jobs:[{name,detail,affects,started}]}) with ArtifactData; affects = the review step it changes ('diagrams', 'decide', 'check', 'sample', 'tags' or ''). Clear finished jobs. Queue (owner 14 Nov, "need a pill for current jobs and queued jobs"): keep db doc progress/queue current too ({items:[{id,title,detail,status:'queued'|'running'|'done',order,asked}],updated}); it feeds the "N queued" pill and the Processes tab (was Import). Once it exists, drop the "Queued: N tasks" entry from progress/jobs.
- Diagram flag hand-off (owner 12 Nov): the Diagrams step shows "N flags waiting for Claude"; it turns amber at 15. When Steve says "check my diagram flags": pull reviews, redraw every fig marked 'changes' from its note, add any new rule to DIAGRAM_SPEC/feedback log, sweep the matching diagram type for that rule, then clear the flags (delete fig[k], set fig_done[k]) so the counter resets.
- Source errors (owner 12 Nov: "if you are certain the source is wrong and your maths is right, just overwrite it"): when independent working + a numerical check agree the source solution/key is wrong, overwrite it and set meta "overwritten_from_source" (one line: what it was, what it is now); no owner decision. Only genuine judgement calls (flawed/ambiguous questions, criteria wording, syllabus) go to Decide.
- Missing marking criteria (owner 12 Nov: "If source is missing one marking criteria row, infer from other questions in the bank of similar type what it should be"; extended to whole rubrics: "yeah do that"): fill missing/cut-off/inconsistent rows, or the whole rubric when the source has none, from 3-6 similar questions (same skill and marks), keep every source row word for word, note meta "criteria_inferred". Not a Decide item.
- Flawed or ambiguous source questions (owner 12 Nov: "fix it"): make the smallest edit so the question has one clear answer, following the setter's evident intent (the guideline's answer where consistent); set meta "edited_from_original" so the owner approves it in Check. Not a Decide item.

**12 Nov pm (tags settled).** Every question has ONE home topic: `questions.home_topic` ("sub:<year>|<focus area>|<subheading>"), `home_source` = computed | owner:<pick> | owner-parts. Computed in the review page (qHome: most marks across the parts' main dot points, tie -> later part, owner pick wins) and exported with Playwright. Gates for the 144 disputed parts settled with quoted evidence (work/gates). Review > Tags is empty. Guide tab on the page explains the tagging model with live examples. Pending: product/quotient/chain-rule rule (proposed), "hence" rule (owner unsure), the 4 tagger gaps, pilot questions not re-tagged.

**12 Nov night.** Rule-fix re-tag (244 parts, work/retag3) and pilot re-tag (554 parts, work/tag_pilot, tools/merge_tags_pilot.py; gates work/gates_pilot) applied. Every part is now on tag-v2.x. build_bank reads both disagreement files and both gate files. 18 pilot questions wait in Review > Tags. First new-syllabus HSC is 2027 (owner), so all papers are old-syllabus. Pending owner calls: standalone limits (keep under Y11-122 or remove), borderline 3D parts (proposed: 863(c), 525(c) back in course), 8 spec gaps from the pilot taggers (area between curves mapping, T_n from S_n, bouncing ball overlap, transformed trig equations year, CDF vs variable-limit skill, hence-or-otherwise integrals, univariate statistics, mode of discrete distribution).

## 12 Nov — Check queue auto-clear (owner: "yeah")
- tools/check_tables.py: every table number must appear in the PDF text on the question's pages, and most of its words. Results are in work/checkpass/tables.json.
- An agent pass checked wording and solutions on 52 questions. 43 came back ok, and caveated oks were held. Results are in work/checkpass/agent.json.
- 95 questions were approved with auto_clear:true and the note "Auto-cleared by Claude 12 Nov". 74 questions stay in Check.
- Agent issues for the owner:
  - 1020: intercepts missing in the solution.
  - 1272: the answer gives maximum velocity, but the question asks for maximum speed.
  - 1384: page mismatch, and "sea" should be "tea".
  - 1504: k ≠ -1 is ignored.
  - 1678: the function can't be verified.
- 1033: f(3) was deliberately corrected from the paper's -20.0537 to -20.0357. It stays in Check for the owner.

## 12 Nov — 9 "pending" questions (Knox AT2 x6, Normanhurst AT4 x3)
- Cause: the diagram redraws in tikz/result_b5_5.json (and 2 in b5_4) were never merged into all_results.json. Batch 5 was the last import batch before import was paused. Triage marks any question with an unmerged diagram as 'pending', and no queue shows pending questions.
- Fix: merged them with apply_diagrams.py (result_b5_missed.json). 373_q28_1 went through result_fixb5_q28.json; it was re-cropped by 6 px, and the owner will review it.
- Re-ran triage. Samples are now locked (work/sample_locked.json), so new questions never reshuffle a sample the owner already reviewed.
- Carried the owner's approvals over to 6 solution sketches that had moved between questions (1392, 1393, 1395, 1398, 1425).
- Still to do: progress.py / prep_batch should alert when a result_*.json has ids missing from all_results.json.

## 13 Nov — difficulty pilot and exam builder
- **Difficulty.** NESA's 2020–2025 mapping grids have no targeted-performance-band column, so there are no official bands. The pilot rated the 182 Sequences and series parts against 34 HSC anchor parts whose bands Claude judged (work/difficulty/pilot_report.md; ratings in pilot_ratings.json, with nearest_anchor kept so they can be re-rated). The owner must approve the anchor table before the full run. The full run adds fluency/problem-solving per part. The pilot cost about 0.25M tokens.
- **Exam builder stage 1** is live (see UI_SPEC "Exam builder"). Code: page_src/js/20_exam.js (was site/exam.js.txt). Capabilities are now db, user and downloads.
- **13 Nov: Rescan drive** (owner: "Where is the button to rescan the drive?"): Processes › Papers walks the shared folder read-only with the viewer's Google Drive connector and saves each scan to db `scans` (UI_SPEC "Rescan drive"; IMPORT_PLAYBOOK step 3). It needs the `mcp` capability too: publish with `capabilities` = db (its rules, unchanged), downloads, user, and `mcp: {servers: [{server: "Google Drive", tools: ["search_files"]}]}`.
- **13 Nov night: full difficulty run launched** (workflow difficulty-full, run wf_a4ec6628-5b2). It covers 2,292 leaf parts: 312 HSC anchors across 14 areas, then 1,985 others in 24 batches, then a merge. It follows DIFFICULTY_SPEC.md (diff-v1). Outputs: work/difficulty/full/anchors_*.json and ratings_*.json, and work/difficulty/ratings_all.json plus full_report.md. Old-syllabus and Standard-course questions (131) were skipped. Nothing goes into the page until the owner has reviewed the anchors.
- **14 Nov early: difficulty run finished.** 2,292/2,292 parts were rated (307 anchors), using about 3.9M tokens in 26 min. The results are loaded into the new DB table `part_difficulty` (diff-v1), but nothing is shown on the page yet. Report: project/difficulty_report.md. The owner reviews anchors first; the thin areas are Exponential & log (3 anchors), Trig identities (3) and Sequences (no band-5 anchor). Flags to check: 2066 (maybe band 4); 1137, 2209, 2547 and 2625 were rated without their figure; 2303, 2817, 1311 and 1587 look like homing errors.

- **14 Nov: integrity.** Page decisions are mirrored into SQLite with `tools/sync_pagedb.py` (`page_*` tables), and integrity triggers are installed with `tools/integrity.py`. See IMPORT_PLAYBOOK "Database integrity". `project/questions.sql` and `schema.sql` were re-dumped.
- **14 Nov: import paused for hardening.** The owner said: "no more importing for a while until we iron these out." Running now, in order:
  1. Done: the page is split into page_src/ modules (src/ holds the exam PDFs) and built by tools/build_page.py. **Edit page_src/, then run `python3 tools/build_page.py`; never edit site/review.html directly.** The old *.js.txt / *.css.txt files and tools/patch_*.py are in archive/pre_src_1114/. Equivalence proof: HARDENING_NOTES.md.
  2. Done: no public CDNs. MathJax + Termes font data, html-to-image, jsPDF, docx, mathml2omml and the web fonts are in site/vendor/ (155 files, 5.9 MB), listed in tools/vendor_manifest.json (`files` = the publish map). `python3 tools/vendor.py --check` verifies them; build_page.py and batch_check.py run that check. Publish the vendor files with the next review.html publish (once; they stay). Details: HARDENING_NOTES.md.
  3. Done: an automated pre-publish test. **Run `bash tools/prepublish.sh` before every publish**: it builds, exports page_src/, runs `node tools/page_test.js` (headless, offline, about 1 min: every tab at 1280/390 px in light and dark, Bank, exam generate/preview/swap/lock/regenerate/save/rename/delete, PDF/Word/HTML exports, Review and Difficulty writes, reports, the phone menu), then batch_check.py. batch_check blocks a failed, partial or stale test. How to run it and read the results: IMPORT_PLAYBOOK "Pre-publish page test". It found 2 page bugs, now fixed (UI_SPEC "Paper pages never run past A4"). Its last step prints the publish set: `python3 tools/publish_set.py` (changed files incl. project/, counts vs the 255-file / 64 MB limits; `--json` = the `files` map). After a publish run `python3 tools/batch_check.py --mark-published` (it now records project/ too).
  - Workflow wf_cf11c339-6ee; notes go to HARDENING_NOTES.md.
- **14 Nov: queued owner requests** for after the hardening workflow are in QUEUE.md: overlap, figure resize, UF/PS in reports, dot-point line.

## Version control (15 Nov, stage 1; owner: "would I have to manage version control? I don't want to have to do that.")
The owner never runs git. It is fully automatic:
- `/home/claude/pilot` is a git repo (author "Questgen bot" <questgen@localhost>, never a real address). First commit = tag `baseline-v199`.
- **Every publish is a snapshot.** `python3 tools/batch_check.py --mark-published` calls `tools/snapshot.py`: `git add -A`, commit "publish vNNN <date>" if anything changed, tag `publish-vNNN` (next number after the highest vNNN tag; `--version N` to set it), then rewrite the bundle. A git problem prints a WARN and never blocks a publish.
- **Drive sync:** upload `/mnt/user-data/outputs/questgen_repo.bundle` alongside `reviews_backup` on every sync (same superseded-rename rule). It holds the whole history; refresh it by hand with `python3 tools/snapshot.py --bundle`. Restore anywhere: `git clone questgen_repo.bundle pilot`.
- **Rollback:** `python3 tools/snapshot.py --rollback publish-v203` prints the plan (files that change, steps) and changes nothing; add `--yes` to do it: the current state is committed and tagged `pre-rollback-<time>` first, then every tracked file is restored to the tag and committed. Then rebuild and run `bash tools/prepublish.sh`. questions.db is not rolled back (the tag's `site/project/questions.sql` is that day's dump). `--status` shows the last tags.
- **What is tracked** (`.gitignore` is an allow-list, so `git add -A` can never pick up big files): page_src/, tools/, the root *.md specs, package*.json, site/review.html, site/vendor/ (155 files, 6 MB), site/project/ (inputs only since 16 Nov: the stale questions.sql dump and the .txt source copies were removed; the database's backup is the Drive zip, its text history dbtext/), site/structure/, site/data/bank.json, dotpoints.json, progress.json. About 26 MB on disk, 6.4 MB compressed (the bundle).
- **Not tracked:** src/ (exam PDFs), work/, archive/, node_modules/, page images and SVG packs (site/data/img, svg, focus, cmp: 150 MB, rebuilt from the DB and PDFs), site/pages, site/figures, screenshots, *.db, *.zip, *.pdf.
- **Why vendor is tracked:** `vendor.py --fetch` needs npm copies and network and may not reproduce identical bytes; the vendored files are the source of truth (HARDENING_NOTES) and are small (6 MB, they rarely change, so git stores them once).

## Fewer published files (15 Nov, stage 2; owner, via the workflow brief: "Lets do ... 4")
The artifact held 462 of its 511-file limit. Now:
- **data/focus/ (39 files, 13 MB) is gone.** Only the cropped Check view used it, and the owner rolled that back on 12 Nov (`FOCUS_STEPS=[]`). The packs are in `archive/data_unused_1115/focus/`; `tools/publish_set.py` never publishes data/focus/ (EXCLUDE).
- **data/cmp/ is NOT unused**: Review > Check's "Overlay" and "Before → now" buttons load it. It is kept, merged into one file.
- **Grouped packs** (`tools/packs.py`): redraws are `data/svg/g<paper id % 8>.json` (8 files instead of 57), overlays `data/cmp/g0.json` (1 instead of 15). The page picks the group from the paper id (`PACK_G` in page_src/js/05_figures.js, must equal `GROUPS` in tools/packs.py; batch_check blocks a mismatch or leftover per-paper files). `build_bank.py` writes the svg groups. Page images (`data/img/<doc>.json`) stay one per paper. Per-paper originals: `archive/packs_perpaper_1115/`; old → new: `work/restructure/merge_map.json`.
- **Removing published files:** `publish_set.py` now puts null in the `files` map for every path the last publish sent that no longer exists (list for this change: `work/restructure/removed_paths.json`, 111 paths). Pass the `--json` map unchanged; `batch_check.py --mark-published` then forgets them.
- Count: 464 publishable files / 177.2 MB before, 362 / 164.5 MB after (plus up to 20 legacy project/*.txt files if the live artifact still has them: the optional nulls publish_set prints).

## Teach | Curate (15 Nov, stage 3; owner: "curate should be hidden to peope except editors.", and via the workflow brief "Lets do 2 as well")
- The header has a Teach | Curate switch. Teach: Bank · Exams · Guide. Curate: Review · Papers · Processes; Difficulty and Reports are now steps 6 and 7 inside Review (`#review/difficulty`, `#review/reports`; `#levels`, `#difficulty`, `#reports` redirect).
- Curate (switch, tabs, phone-menu group, jobs pills, "Open in Review") shows only when `user.isOwner()` or `user.canEdit()` is true; unknown counts as no. It is a UI gate, not access control: the db rules still decide writes.
- Rulings and details: UI_SPEC.md "Teach | Curate split". Tests: page_test `areas (…)` checks (fake user roles editor / viewer / none).

## Review: Inbox and one paper at a time (13 Nov; owner: "It is just 7 tabs at the top and its not really clear the order / process")
- Review opens on an Inbox (`#review`: Papers to review · Reports · Difficulty). A paper is walked top to bottom on a 5-step track, `#review/paper/<doc>/<step>`: Your calls → Flagged → Topics → Diagrams → Spot-check (the internal keys decide, check, tags, diagrams, sample are unchanged, so `progress/jobs` `affects` values still match). Papers merged into Review (`#review/papers`); Curate is Review · Processes. Old `#papers`, `#reports`, `#difficulty`, `#levels`, `#import` still land.
- Rulings: UI_SPEC.md "Review: Inbox and one paper at a time". The page test's Review pages use a workload from page_test_fixture.py (WORKLOAD), since every live paper is approved.


- **13 Nov: Processes in two tabs** (owner: "The process page feels a bit bloated now" -> "Two tabs: Work | Papers"): `#processes/work` (running, queued, done, Next up) and `#processes/papers` (rescan, import order, a compact course grid, Import history collapsed). UI_SPEC "Processes in two tabs".

## Code health (owner 13 Nov)
Every feature round follows CODE_HEALTH.md: builder prompts include it and reviewers check the diff against it.

## One import list (13 Nov; owner: "but we already have 15 waiting batches?")
The planned batches b6-b20 are folded into the page's import order (db `importq`; seed work/importq_seed.json, 132 papers);
progress.json keeps finished batches only. Pre-2019 Year 12 Advanced papers are now Waiting ("old syllabus"). IMPORT_PLAYBOOK
"Old-syllabus papers, one import list", UI_SPEC "Papers: one import list, old syllabus, New badge".

## Papers summary and Go (13 Nov; owner: "I'm getting CONFUSED with our current papers page" -> "Yes, with batch pauses")
Processes › Papers now opens on a summary (imported / can be imported / set aside), an Import a course card (Year + Course + Go,
inline confirm with a cost range) and Running / next; the import order is under "Choose papers ▸" and the grid under "By course ▸".
Go writes a run request to db `runs`; tools/import_next.py takes the next 9 from an active run before the import order, and the run
pauses after each batch until the owner clears it in Review (IMPORT_PLAYBOOK "Go", UI_SPEC "Papers: summary, Import a course").
Publish needs a db rule for `runs`: read admin, write admin.

## Code health pass (13 Nov night; owner: "keep the code proper and [lean] as we develop", "run the refactor overnight")
No visible change. Dead code and files removed (bank_v1_before_split.json and focus_crops.py archived in
archive/data_unused_1113/; the next publish sends null for them), five cross-view class clashes renamed (`pr-`, `rv-`, `ex-`
prefixes), a size budget in batch_check (tools/size_budget.json; over budget blocks until the owner agrees), one shared
state object `QG` in page_src/js/01_core.js (B, db, me, EDITOR, view ... are aliases onto it), and the course as a setting
(`QG.course`, `QG.courseData`). Details, numbers and the debt left: CODE_HEALTH.md "Health pass" and "Known debt".

## Question keys (14 Nov, Fix 2; owner: "Ok we should run Fix 1 and 2")
Questions have permanent keys (`2022-CSSA-AT4-Q10`; tools/qkeys.py, table question_keys, bank q.key). Reviews, paper approvals, saved exams, difficulty checks and reports address questions by key, so approvals follow the question across copies and re-parses. questions.db is exported as text to dbtext/ at every publish. Migration and commands: IMPORT_PLAYBOOK "Question keys and the database's text history".

## Papers: course lanes, one queue (14 Nov; owner: "I like A's design much more"; the 3-batch lock was removed the same day)
Processes › Papers is now mockup A: one status per paper (tools/inventory.py; the summary adds up to the folder total), course
lanes of fixed numbered batches of 9 (tools/batches.py, work/batches.json), a batch panel with Swap, one queue across courses
with Start the queue (runs until the queue is empty, stopping early only on unusual problems; tools/import_next.py), and a
Needs a check view (#processes/papers/check) with the proposed path-rule fixes (Accept) and the owner's own answers (paperfix).
Go and the per-batch pause are gone. New db collections queue, batches, paperfix (read admin, write admin). Details: UI_SPEC
"Papers: course lanes", IMPORT_PLAYBOOK "Queue".
Owner's follow-ups, applied when import-lanes was merged onto Fix 1 + Fix 2 (14 Nov): "Maybe remove the lock for now since I'm in charge of import" (no review lock; "N
batches are waiting for review" is information only); "I would like to see how many of the batches have cleared checks on the import page too, its good to know." (imported squares: cleared review solid
green, waiting pale green with a green border; from Review's own per-paper track, live); Needs a check rows show the cover + 3
question pages (tools/check_pages.py renders them during the cover-page check into data/check/<id>.json, listed in
data/check_pages.json; placeholders until then), an in-page viewer and "Open the whole PDF in Drive"; the rules' course guess is
pre-picked. No new db collection.

## Rulings history

- Import go-ahead (9 Dec, replaced 10 Dec): "I need to import Y11 advanced papers tonight"; answers: "3 batches (Recommended)", label "2024 Abbotsleigh Y11 AT1 (Recommended)", stop "US$150". Batch mode. Done (b26, v426).
- Import go-ahead (8 Dec, replaced 9 Dec): "I need you to run another 3 batches of advanced please, using batch is fine, not needed until tomorrow." Done (b25). (CLAUDE.md before 9 Dec, verbatim)
Owner 9 Dec: "apply yes" (CLAUDE.md cut to the rules in force; this is the 9 Dec text it replaced, word for word, headings one level down).
Rulings here that no longer apply (the dated import go-aheads, the finished first jobs) are history; the ones still in force are repeated in
CLAUDE.md. A ruling that stops applying is added below with its date, never deleted.

Claude Code loads this file at the start of every session. It says who you work for, the rules, where everything lives, how to
start in a fresh session, how to publish, and what is open. History and detail: RESUME.md, IMPORT_PLAYBOOK.md, UI_SPEC.md,
CODE_HEALTH.md (read all four before changing anything).

### The owner
Steve Yeung, CMC Education (NSW HSC Maths tutoring). The bank is built from NSW HSC and trial exam papers (Year 12 Mathematics
Advanced so far; Standard, Extension 1 and 2 later). He never runs git or the tools himself; he works in the review page.

His standing instructions, verbatim (his account preferences; follow them in every reply and report):

> You are my advisor, not my assistant. Your job is accuracy, not agreement. Follow these rules in every reply:
>
> **1.** Do not open with agreement or praise. If my idea has a flaw, gap, or risky assumption, state it in your first sentence. If my idea is solid, say so plainly in one line and move on. Never invent objections just to disagree
>
> **2.** Rate your confidence on key claims: [Certain] for hard evidence, [Likely] for strong inference, [Guessing] when filling gaps. If most of your reply is guesswork, say so upfront
>
> **3.** Never use filler praise: "Great question," "You're absolutely right," "That makes sense," "Absolutely," "Definitely."

In short: flaws first, [Certain]/[Likely]/[Guessing], no filler praise.

### Standing rules
- **Never trash Drive files.** Upload the new copy, then rename the old one "(superseded <date>, safe to delete)".
- **Never move, rename or reorganise anything in the school shared drive** (the exams folder below). Read only. Our record
  of it lives on our side (documents table, site/data/inventory.json).
  One exception, owner 23 Nov: "You can addfiles to exam folder." Claude may ADD new files (and a year folder named like the
  others, e.g. "HSC 2019") to the exams folder; never move, rename, overwrite or delete anything there. Check first that the file
  is not already in the drive (by name and size).
- **Keep the bank private** (school trial papers are copyright; the GitHub repo must stay private). Never send the owner's
  email address to an outside service.
- **Record owner rulings verbatim**: quote him in the matching spec (UI_SPEC, IMPORT_PLAYBOOK, DIAGRAM_SPEC, TAG_SPEC ...) and
  in a `// owner <date>: "..."` comment (or `#` in Python) next to the code that implements it. Never undo a recorded ruling
  without asking him (UI_SPEC "Rule for every future change").
- **Import resumed 16 Nov** (owner: "I want improt to run tonight with teh optimal model layout so that my checker human can do that
  tmrw", then "go"), supervised in a session, one batch at a time. **Model per step** (IMPORT_PLAYBOOK "Models per step", from the
  16 Nov trials): parse and solutions Sonnet, tagging Opus, diagrams and verify Opus, no Haiku. The night run still skips imports
  until the owner says otherwise.
- **Imports resumed 18 Nov, through the API** (owner: "Run batch 9, keep track of cost", then "use the api yeah"; this lifts the 17 Nov
  hold "not yet. no importing until i escelate this new prediction."). Supervised in a session, one batch at a time, through
  tools/api_import.py, cost logged per step and paper (IMPORT_PLAYBOOK "Import through the API"). API key `QG_ANTHROPIC_API_KEY`; owner:
  "the monthly limit is $300 right now. I can change it later." (reminded 18 Nov before Batch 9); raised 23 Nov:
  "budget is now 600 monthly"; raised 24 Nov for 8 Standard batches (about US$320): "Just go and run 8 batches, its fine." -> US$900 (tools/costs.py MONTHLY_LIMIT_USD; a batch stops itself before the month passes the cap less US$20, now US$880). The night run still skips imports.
- **Imports paused 25 Nov** (owner: "no more imports at the moment"): no import batches, supervised or night, until he says otherwise.
- **4 Standard batches 26 Nov** (owner: "Can u import another 4 batches please. Do all the approving stuff later, just get it all done
  first."; cap: "I changed the cal to 19999" / "The cap is the max which I was allowed"; about A$276 left in the account, so ~US$180 is the
  real limit). Supervised, through the API. After these 4 the pause stands again until he says otherwise.
- **4 Standard batches 30 Nov** (owner: "Let's run 4 batches of standard, Go."; about A$200 left in the account, so ~US$130 is the
  real limit; session stop at US$120). Supervised, through the API, from the 28 Nov scan's new Standard papers. After these 4 the pause
  stands again until he says otherwise.
- **4 more Standard batches 30 Nov (afternoon)** (owner: "Can u also begin the import of a few more batches of standard, lets go with 4 more, I've
  added more credits."): lane Batches 23-26 as s16-s19 (Batches 15-18 since the 1 Dec renumber, IMPORT_PLAYBOOK "Batch numbers"), supervised, through the API, each published as it finishes; the run stops at the
  first billing error (the API reports no balance). Owner: "I added 500 AUD" (on top of about A$50 left from the morning's ~A$200, so
  about A$550, ~US$350): session stop US$300 for s16-s19. After these 4 the pause stands again until he says otherwise.
- **Batch-mode trial 1 Dec** (owner: "ALso starting doing the batch mode import trial concurrently."; "lets  xdrop newington"): Standard batch 19
  (run s20, 8 papers) imported through Message Batches and live in v387: US$3.44 a paper against ~US$6, about 3x the wall time.
- **Standard batches 20 + 21 tonight, 2 Dec from midnight** (owner 1 Dec: "So I can just tell you which mode to use next time? Since batch takes
  longer, can we do more papers at once?", then "Yeah lets do that, can u make those fixes and then queue 20 and 21 for tonight starting at
  midnight?"): one batch-mode run, supervised by the session that queued it (scheduled wake at 00:00), only after the lane diagram-revert guard
  and the import id fix are merged. The mode is the owner's call per run ("batch" or "normal"). After these the pause stands again.
  2 Dec: restarts of the idle session's machine killed the batch-mode run three times; owner: "do the normal way and create a fix so on the
  next import I can use batch import for the next few pls." s21 finished in normal mode; the driver now keeps each run's turns on disk and
  resumes from the last turn after a restart (IMPORT_PLAYBOOK "Restarts (2 Dec)"). Batch mode is the plan for the next few imports.
- **3 Advanced batches 7 Dec** (owner 7 Dec: "ok in the background import 3 new batches of advanced. Using normal import here"): lane
  Batches 17, 18, 19 (advanced|12, the next current-syllabus batches), normal mode (not Message Batches), supervised in this session,
  each published through the lanes as it finishes; stop at the first billing error. After these 3 the pause stands again until he says otherwise.
- **3 more Advanced batches 8 Dec, batch mode** (owner 8 Dec: "I need you to run another 3 batches of advanced please, using batch is fine,
  not needed until tomorrow. Find a way to not need my approval on anything until tomorrow morning. 162 aud left. is that enough?"): lane
  Batches 20, 21, 22 as ONE Message Batches run b25 (25 papers; 1831 Cranbrook 2023 AT4 recorded as a copy of 2023 CSSA AT4, so 24),
  published once when it finishes; run stop US$85 (QG_RUN_STOP_USD; ~A$162 is about US$105); stop at the first billing error. Hourly
  check-in into this session (scheduled task "Questgen b25 import check-in", trig_01RGJ1VY4Jd7NfkiKdrGVXDe) resumes the driver after a
  restart and runs the publish; delete it when b25 is live. After b25 the pause stands again until he says otherwise.
- **src/ holds the exam PDFs**: never move, publish or delete them (untracked; absent in a fresh clone).
- **Page code only in page_src/**, then `python3 tools/build_page.py`. Never edit site/review.html.
- **CODE_HEALTH.md every round**: follow its rules, list exceptions in the report, reviewers check the diff against it.
- **Parallel work in git worktrees** (CODE_HEALTH "Parallel work"); only the publish is sequential.
- **Read the clock before stamping a time**: `TZ=Australia/Sydney date -Iminutes`. Never type times from memory.
- **Processes tab stays current**: when a job starts or ends, update the page db docs `progress/queue`
  ({items:[{id,title,detail,status:'queued'|'running'|'done',order,asked}],updated}) and `progress/jobs` with ArtifactData.
- **Next up stays current** (owner 17 Nov: "can u keep track of the up next while we work so no dead tasks"): page db `notes`.
  Add a note when work is promised or deferred, tick it (done, doneAt from the clock) the moment it lands, rewrite one whose
  condition or wording went stale, and before the final reply of every request list `notes` and fix anything dead. A note
  another session wrote is checked against the live state before it is acted on (17 Nov: two 13:12 notes from another
  session were already done here).
- Copy questions.db into archive/ (or next to it) before any tool writes to it for the first time in a session.
- No machine paths in tools/: locations come from tools/paths.py (batch_check blocks a hard-coded one).
- **Unattended sessions (16 Nov)**: .claude/settings.json pre-approves every tool this project uses (owner 16 Nov: "So can u stop
  asking me FOR PERMISSION? I GIVE ALL PERMISSION"; earlier "yes night can push", "yes publishing rule"): shell, files, the
  Artifact tools, the page database and Google Drive. Nothing stops to ask, so the standing rules above are the only guard:
  follow them exactly. Publish only the review page, and only
  after `prepublish.sh` exits 0 (0 blockers). Since 25 Nov prepublish runs the CORE page test (core groups + those for page code changed
  since the last publish; owner: "Do you want the core-set-per-publish plus full-suite-at-night setup? yes i want this"); the night run
  runs the full suite (NIGHT.md 4b); `prepublish.sh --full` runs it by hand. The night task holds the Google Drive connector (owner: "yes Drive for the night
  task"): read the exam folder and the DB backup, upload the new backup; never trash, move or rename. Imports stay paused
  (owner 16 Nov: "no imports yet"); the owner resumed imports for supervised sessions on 16 Nov ("go"), not for the night run.

### Where everything lives
| What | Where |
|---|---|
| Code + state | This GitHub repo (private). `state/` = tracked state no tool can rebuild (see below). |
| Database `questions.db` | Not in git. Backups: Google Drive folder "HSC Advanced Question Bank", id `1mD-XIPf4vrrtJSFybjsjXgl_ezPq2F8S`, files `questions_<date>.db.xz.part00` (`<date>` = Sydney `YYYYMMDD-HHMM` since 25 Nov), `.part01` + `.SHA256SUMS.txt` since 23 Nov (owner: "Lets split the db backup as well"; tools/db_backup.py), one `questions.db.xz` 18-23 Nov (`questions.db.zip` before: the zip outgrew the Drive connector's ~3.1 MB upload limit; owner: "I'm happy for the db run") (newest one without "superseded" in its name). Tools find it via `$QG_DB` (tools/paths.py). |
| Live review page | https://claude.ai/artifact/MSd3GSrwsAqwzmBX8wSC8f : the page (index.html = site/review.html), its published files (data/bank/, data/img/, data/svg/, data/cmp/, project/ copies of specs and tools), and the page database (collections reviews, difficulty, exams, reports, notes, progress, queue, batches, runs, scans, importq, paperfix). |
| Exam PDFs (source) | School shared drive "CMC Resources", id `1RtOEps_I-vXw0s3fi_VNMaZRHu6d3ldVei8`, folder "Exams › External Exams Stage 6", id `1yItEV6bFpGyrJDpDrAle0RgPKqsfjTOZ`. Read only. Drive file ids per paper: site/project/drive_ids.csv, state/work/import/papers.json, site/data/inventory_files.json. Local copies go to src/<doc id>.pdf (untracked). |
| Owner's to-do list | Page db collection `notes` ("Next up" on Processes): ArtifactData `list` on `notes`. |

**tools/paths.py** (`python3 tools/paths.py` prints them): ROOT = this checkout; DB = `$QG_DB`, else the first sandbox's
`/mnt/user-data/outputs/questions.db` if it exists, else `<ROOT>/../questions.db`; OUT (bundles) = `$QG_OUT`, else that
outputs folder if it exists, else `<ROOT>/../outputs`; STATE = `<ROOT>/state`; WORK = `<ROOT>/work` (untracked scratch);
SRC = `<ROOT>/src`; SCRATCH = `$QG_SCRATCH`, else `<tmp>/questgen`.

**state/** mirrors the old paths: a spec or docstring that says `work/triage.json`, `tikz/tex/`, `tikz/all_results.json`,
`out/<doc>.json` or `site/data/bank_v1.json` means `state/work/triage.json`, `state/tikz/tex/` and so on. It holds: work/import/
(import state, papers.json, batches.json run log), triage.json + sample_locked.json + triage_inputs.json, the verifier outputs
(work/b*/verify_out_*.json, work/verify/render.json), crop flags/fixes, published_manifest.json, tag disagreements and gates,
work/skills (dotpoints, skill_prereqs), restructure/merge_map.json, decide_* and pending_rulings.md / overnight_report.md,
work/batches.json (lanes), importq_seed.json, keys_migration/ (batches + report), tikz/tex + examstyle.tex + tree_style.tex
(the only correct diagram sources; 0.6 pt style), all_results.json, overlay_scores.json, user_feedback_*.json,
site/data/bank_v1.json (build_bank.py input) and out/ (parse outputs). About 11 MB. Tools write it in place; it is committed
at every publish.

**Figure crop originals** (`figures/`, 992 PNGs, 60 MB): not in git and not published. Backed up 14 Nov to Drive, in the
folder above, subfolder "Figure crops backup 14 Nov (tar in 21 parts)", id `1iW16viNoAenpGwbxbYZSsUbVrgoGsMnB`: download
`figures_20261114.tar.part00` … `part20` and `SHA256SUMS.txt`, check with `sha256sum -c SHA256SUMS.txt`, then
`cat figures_20261114.tar.part* | tar -x` in the repo root (gives `figures/`). Since 17 Nov crops are build output:
`python3 tools/recrop.py <doc ids>` re-cuts them from the PDFs (page + bbox in the database; hand-edited ones are kept in
state/figures_kept/), proven identical on Batch 6 (IMPORT_PLAYBOOK "Figure crops are build output"). The exam PDFs' page renders are rebuilt from the PDFs (pdftoppm).

### Fresh session: start here
Run from the repo root (e.g. /home/user/questgen). Shell variables do not survive between Bash calls: either restore the DB to
the default path `<repo>/../questions.db`, or put `export QG_DB=...` in ~/.bashrc.
0. **Time zone:** a cloud container runs on UTC and most tools stamp local time (batch_check, page_test). Prefix tool runs
   with `TZ=Australia/Sydney` (e.g. `TZ=Australia/Sydney bash tools/prepublish.sh`). snapshot.py stamps Sydney time itself,
   and takes the next version from the "publish vNNN" commit messages as well as the tags (tags do not reach GitHub, so a
   fresh clone lacks the newest ones).
1. `npm ci` (katex + mathjax for tools/check_latex.js and vendor checks).
2. `pip install -r requirements.txt` (pinned versions since 9 Dec; owner: "Yes do that please."). `python3 -m unittest discover -s tests -q` must say OK.
3. Playwright for the page test: `node -e "require('playwright')"`. If that fails: `npm i --no-save playwright@1.63.0 &&
   npx playwright install --with-deps chromium`. Other tools, only when needed: pdflatex (TeX Live with standalone, pgfplots,
   txfonts, pdfrender), pdftoppm/pdftocairo, tesseract.
4. Database: download the newest set of `questions_<date>.db.xz.part*` + its `SHA256SUMS.txt` (before 23 Nov one `questions.db.xz`, before 18 Nov `questions.db.zip`) from the Drive folder above (Google Drive connector `download_file_content`;
   read only) into one folder and `python3 tools/db_backup.py join <folder>` (checks and decompresses to the DB path); a single .xz: decompress it (`xz -dc questions.db.xz > <dest>`, or `python3 -c "import lzma,shutil,sys;shutil.copyfileobj(lzma.open(sys.argv[1]),open(sys.argv[2],'wb'))" questions.db.xz <dest>`; a .zip: unzip) to `$QG_DB` (or `<repo>/../questions.db`), then `python3 tools/paths.py` must show DB without "(missing)".
5. **Required before any publish** (17 Nov: image files are not in git; a publish from a session without them deletes them from
   the live page, and batch_check blocks it). Image packs from the published page: `python3 tools/fetch_published.py` prints the missing published files (data/img/*,
   data/svg/g0..g7, data/cmp/g0, about 140 MB) in batches. For each batch: Artifact tool `action: "read"`,
   `url` = the review page, `paths` = the batch, NO out_dir (it saves under the scratchpad), then
   `python3 tools/fetch_published.py --place <the folder the result names>`. Never `out_dir` = `<repo>/site`: it stops on a
   permission prompt only a person can answer (24 Nov: the 2:43 pm flag check sat blocked on it until Steve's session stepped in). Then `python3 tools/fetch_published.py --verify`
   (must say every published file is present; a note that the 8 svg packs differ in bytes is expected: same content, older
   key order, resent at the next publish). It also records the live version this checkout is synced to (work/synced_publish.txt):
   batch_check BLOCKS while another session (e.g. the night run) has published since this checkout last published or synced
   (owner 19 Nov, after the night run's v266 re-uploaded crop packs this session still held old copies of), and prepublish stops
   while GitHub has commits this checkout lacks. To resync: `git merge origin/main`, then `--verify`; it names any asset pack held
   here in an older copy (re-read its id, then `--place-assets`) and any page-scan pack the live page dropped (`--archive-removed`). It also lists the 40 asset-store packs (data/svg g*, data/crop g*; 18 Nov, owner
   "go and fix it."): read each id in its own Artifact call (`path` = the id; a `paths` list is refused), then
   `--place-assets <dir>`. image_lifecycle.py and asset_upload_plan.py refuse to run without them. Tested 14 Nov: 4 read calls, 66 files, 138 MB, a few seconds each.
   Only for diagram work (tikz_render.sh, overlay.py): `python3 tools/fetch_published.py --figures-from-packs` rebuilds 988 of
   the 992 crops in figures/ from the packs: approximations (ink from alpha, at most 900 px wide), not the originals.
6. `bash tools/prepublish.sh` (about 5-6 min with CORE, ~2 min with the DATA tier; see "Publish procedure" L3): build, page test,
   batch_check. It must exit 0 before any publish (in a lane publish `publish_lane.py begin` runs it).
   In a fresh clone expect 0 blockers and these warnings: 979 redraws have no compiled SVG/PNG (tikz/ is rebuilt only for
   diagram work: tools/tikz_render.sh per id), the database changed since triage, bank.json older than the database (file
   dates), 8 svg packs changed since the last publish, and the page-db mirror age (export the collections, then
   tools/sync_pagedb.py; IMPORT_PLAYBOOK "Database integrity").
7. Before any page-db write, check the live page: Artifact `list` with `scope: "files"` on the review page also shows the
   stored capabilities.

### Publish procedure (lanes, 30 Nov)
Owner 30 Nov: "I don't want flags to block this session's publishes and vice versa. There has to be a way for them to run
concurrently: import, flags and page updates"; to the plan (database backup inside every publish + a "publishing now" marker): "Yeah
lets implement those." Every session has its OWN questions.db (restored from Drive), and a publish rebuilds the whole bank from the
database it runs on, so no session publishes "its" database: under the lock it restores the newest backup, replays its own changes onto
it, publishes, and the backup of the result is part of the publish. Lanes work at the same time; only L1-L5 are one at a time.
**In use since 1 Dec** (owner 1 Dec: "lets do fast publish now, and renumbering. ALso starting doing the batch mode import trial
concurrently."; merged into main the same morning): EVERY publish goes through L1-L5, from every session: the supervised session, the flag
runs (scheduled tasks "Questgen flag check" :04 and its :19, :34, :49 copies, FLAGS.md "Scheduled check" step 3) and the night run
(NIGHT.md). The old one-step procedure (prepublish, publish, --mark-published, push) is retired; a session that cannot take the lock
waits, it does not publish around it. The first lane publish creates `progress/publish` (`get` answers "not found" = free; `take` then
writes it without if_version). Imports s16-s19 (30 Nov) predate the lanes: they are in the backup questions_20261201-0820 (sha256 equal
to the v384 database), so no delta of theirs is needed; every batch from now on exports one at release (IMPORT_PLAYBOOK).
| Lane | Owns | Carries its changes as |
|---|---|---|
| import (one import at a time) | every row of the papers being imported (held by import_hold until released): questions, question_keys, parts, mcq_options, solutions, figures, tags, part_difficulty, related_questions, runs, data_tables; their documents-row fields | `python3 tools/db_delta.py export <batch> <doc ids> --base <work/delta_base.txt, or the archive copy taken before the batch>` at release -> state/work/import/delta/<batch>.json.gz (ids preserved) |
| flags | edits to existing rows (text/solution fixes; new rows get reserved ids >= 50,000,000), state/tikz sources (git), review hand-backs (page db, live) | `python3 tools/flag_edits.py record <run> --base <archive copy taken before the fixes>` -> state/work/flag_edits/<stamp>_<run>.json |
| page | code only | git |
| night | rescan, cover check, difficulty ratings | done INSIDE the lock, after L2 (they are scripted and quick) |
New rows: every tool that inserts takes its id from tools/db_delta.py (`new_id_sql` / `next_id`), below the reserved range; SQLite's own
max(id)+1 would follow one flag row into it.

L1. **Lock** (page db doc `progress/publish`; tools/publish_lock.py prints each call): `python3 tools/publish_lock.py me --lane <lane>`
   (once per session), then `get` (ArtifactData get, out_dir work/publish_lock), `state`, `take` -> make the printed pinned ArtifactData
   write. Held by another lane: **wait, never fail**: poll get + state every 60 s for up to 45 min; a lock past its `until` (45 min after
   its last heartbeat) is stale and `take` prints the take-over (say so in the run's result). If the pinned write fails on the version,
   another session won: get + state again. Heartbeat at each long step: `publish_lock.py step "<step>"`.
L2. **Newest backup**: Google Drive `search_files` in the folder "HSC Advanced Question Bank" for the newest
   `questions_*.db.xz.SHA256SUMS.txt` without "superseded". The same name as this database's (`work/db_from.txt`, written by db_backup.py
   join/split with the database's sha256): pass `--backup-name <name>`. Otherwise download its parts + sums into work/dbdl_<stamp>/
   and pass `--backup-dir work/dbdl_<stamp>`.
L3. Export `reviews` (ArtifactData `list`, out_dir work/pagedb_export_<date>/; papers cleared in Review lose their page scans, crops the
   page can still show go to data/crop/, job 3), then
   `TZ=Australia/Sydney python3 tools/publish_lane.py begin --lane <lane> --lock-doc work/publish_lock/progress/publish.json
   --backup-... [--delta state/work/import/delta/<batch>.json.gz] --reviews-export work/pagedb_export_<date>/reviews`:
   merge origin/main (derived files that conflict take origin's copy; any other conflict stops), restore the backup, replay every flag
   script and released import delta not yet in it (a conflict stops: nothing is written; redo that fix on the newer row), rebuild
   (integrity, build_bank, bank_split, inventory, tikz_sources, image_lifecycle), `fetch_published.py --verify`, `prepublish.sh`
   (exit 0 = 0 blockers; its page test runs the short DATA tier when no page code changed since the last publish, else CORE: owner 30 Nov
   "add them in, we need to cut publish time down a lot safely"). Exit non-zero = stop, release the lock, report.
L4. `python3 tools/publish_set.py --json > work/publish_set.json`: the `files` map (published path -> path relative to the repo
   root, null = remove). Pass it unchanged. Artifact publish: `url` = the review page, `file_path` = `site/review.html`, `files` = the
   map. **Omit `capabilities`** to keep what the page has. If a change needs new capabilities, send the whole object; a non-empty one
   replaces everything. Live since 14 Nov (v214); 17 Nov roles (UI_SPEC "Roles (17 Nov)"): reviews and difficulty writes raised to admin,
   notes admin, progress written by admin only (read stays view: the page reads progress/import at start for everyone):
   ```json
   {"db": {"rules": [
      {"path": "reviews",  "read": "view",  "write": "admin"},
      {"path": "difficulty", "read": "view", "write": "admin"},
      {"path": "notes",    "read": "admin", "write": "admin"},
      {"path": "progress", "read": "view",  "write": "admin"},
      {"path": "scans",    "read": "admin", "write": "admin"},
      {"path": "runs",     "read": "admin", "write": "admin"},
      {"path": "importq",  "read": "admin", "write": "admin"},
      {"path": "queue",    "read": "admin", "write": "admin"},
      {"path": "batches",  "read": "admin", "write": "admin"},
      {"path": "paperfix", "read": "admin", "write": "admin"}]},
    "downloads": {}, "user": {}, "assets": {}, "comments": {},
    "mcp": {"servers": [{"server": "Google Drive", "tools": ["search_files"]}]}}
   ```
   `"assets": {}` serves the packs in the asset store (data/assets.json). After a publish that carries a re-uploaded pack, delete each
   blob `asset_manifest.py` printed as "superseded: <id>" (Artifact `delete`, `path` = the id; owner 25 Nov: "fix the image store issue as
   well": old copies had filled the 1 GB store); `tools/asset_prune.py <listing>` lists any left behind. `"comments": {}` since v309 (owner 23 Nov: "get a way for claude
   to instantly run flags when checker needs them done"): "Fix my flags now" sends the request to Claude (FLAGS.md "Instant runs").
L5. `TZ=Australia/Sydney python3 tools/publish_lane.py end`. **Every publish, even a capabilities-only one, is followed by** it (it runs
   `python3 tools/batch_check.py --mark-published`; 16 Nov: an unrecorded settings-only publish made the next record one version behind
   the live page): records the manifest (state/work/published_manifest.json), commits everything as "publish vNNN <date>", tags
   publish-vNNN locally (the `<OUT>/questgen_repo.bundle` only with `--bundle` since 30 Nov: GitHub holds the history; owner 30 Nov "add
   them in, we need to cut publish time down a lot safely"); then `db_backup.py split`: **the database backup is part of every publish**.
   Then, still holding the lock: upload every file in work/dbparts/ to the Drive folder (as NIGHT.md step 5) and rename the previous set
   "<name> (superseded <date>, safe to delete)" (never trash); `git -c push.negotiate=true push origin HEAD:main` (tags cannot be pushed
   through the session's GitHub proxy, so the version lives in the commit message "publish vNNN ..."); then release the lock
   (`publish_lock.py release --result "vNNN"`, make the printed call). Any ArtifactData write that prints "N of 25000 documents used": `python3 tools/pagedb_usage.py record N 25000`
   (owner 9 Dec, the page database warning at 60%; batch_check warns when the record is over 14 days old). Upload or push failed: retry, do not release; the next lane
   still replays every delta and flag script from git, so nothing is lost.
L6. Export `reviews` to project/reviews_backup.json on a Drive sync (IMPORT_PLAYBOOK "Standing rules").
Dry run of the whole sequence: `python3 tools/publish_lane.py begin --lane flags --dry-run` / `end --dry-run` (no network, nothing written).

### First jobs in this session (in order; owner agreed 14 Nov)
Imports stay paused until 1-4 are done. Tick each off in the page's Next up list (db `notes`) as it lands.
1. **Prove the move.** Restore the database, fetch the published packs, `bash tools/prepublish.sh` (0 blockers), publish once
   from here, push to GitHub. Done when: a publish from this session is live and its commit is on GitHub.
2. **Split the start-up index**: done 16 Nov (owner: "Yeah build it"). Slim gzip index + details file read after start;
   ~103 KB today, ~1.0 MB projected at 538 papers of the 2.35 MB budget (CODE_HEALTH "Job 2").
3. **Images: re-render into the asset store, don't move them** (owner 14 Nov: "What if we dropped them and rerendered them in
   the new location?"). Progress 16 Nov:
   - Done: asset store on (v218; 1 GB, 5,000 files). TeX installed; all 979 redraws re-rendered from state/tikz
     (tools/render_redraws.py) and byte-identical to the published approved versions (tools/redraw_compare.js): nothing to
     list for the owner. tools/image_lifecycle.py (v219): 55 cleared papers' scan packs archived (archive/img_cleared/), 117
     crops the page can still show kept in data/crop/g<doc%8>.json, overlays of cleared papers dropped, svg regrouped 8 -> 32
     (asset store limit 20 MiB per file; batch_check warns at 15 MiB). Published files ~147 MB -> ~45 MB.
   - DONE 16 Nov (v220): the 40 permanent packs (data/svg g0..g31, data/crop g0..g7) are served from the asset store
     (data/assets.json); the page holds 15.4 MB in 221 files. A changed pack is re-uploaded by the night run (NIGHT.md step 3).
     Left: compare the hand-fixed crops (state crop_fixes) with the figures/ backup on Drive.
4. **Remove published files the page no longer uses**: done 16 Nov (v217). data/bank.json and project/ are no longer published
   (publish_set EXCLUDE / PROJECT_KEEP; project/open_decisions.json stays, Review reads it). The local site/project/ stays: tools
   read their inputs there. Live: 146.9 MB in 284 files.
5. **Reviews to key docs**: DONE 16 Nov: all 1,052 k_/p_ docs on the page; triage re-run (no tier changes). PDFs over 10 MB
   cannot come through the Drive connector: triage keeps their last wording result (6 papers).
6. **Night run (job 6)**: built 16 Nov. Scheduled task "Questgen night run" (trig_01XTpjAYHRvxyRWAgqZdxnZb), every night 10:11 pm
   Sydney, fresh session, prompt "read NIGHT.md and run it". NIGHT.md is the runbook; the Tonight card on Processes › Work shows
   its list (page db progress/night + runs requested). Imports are skipped while paused. The owner added the Google Drive
   connector in claude.ai/code/routines (16 Nov; a session cannot attach connectors to a task in this organisation: edit the
   task there, Advanced settings > Connectors).

7. **Checker flags**: owner 17 Nov: "No, just fix it and put it back in the review list, drop the sweep". The hourly sweep task was
   deleted the same day. When the owner (or a comment sent to Claude) asks, fix the checker's open flags and diagram change requests
   by FLAGS.md steps 1-5 and hand each back for approval.
   Since 19 Nov (owner: "I need a way for the reviewer to run flags" -> "Button + checks in shift", "monday, tuesday, wednesday,
   friday 9-5 all those days"): the checker's "Fix my flags now" on Review writes runs/flags_*; scheduled task "Questgen flag check"
   (trig_01J5E9pn3VHBVu8zf2wFg5Jh, fresh session, hourly 9 am-4 pm Sydney Mon Tue Wed Fri) runs FLAGS.md "Scheduled check"; the night
   run clears requests still waiting. It needs the Google Drive connector added in claude.ai/code/routines (as the night task).
   Every 15 minutes since 24 Nov (owner: "Lets make it a 15 minute thing, it sends flags every 15"): three copies at :19, :34, :49
   (trig_01RNM5jiDb9XPHYLGumuLFRx, trig_01Kc57bbNUQ9MvEe1jaQeE1W, trig_01DBkja1MFEfUo3KJH4zZk8G) beside the original at :04 (one task may not
   fire more than hourly). Each needs Drive added the same way. Instant runs do not work: no session can register a watch on the page
   ("mint_failed", 24 Nov, sessions started by Claude and by Steve); only the session that registered on 23 Nov still hears comments.
   Since 1 Dec (owner: "lets do fast publish now"): a flag run records its database edits (tools/flag_edits.py record) and publishes through
   the lanes with `--lane flags` (lock: wait up to 45 min, never fail for it); FLAGS.md "Lanes" and step 3. The tasks' stored prompts need
   no change (they say "run FLAGS.md Scheduled check"); the standing warm session (FLAGS.md "Standing flag session") is not set up yet.

### Open items (14 Nov)
- Details for jobs 2, 3, 5 and 6 above: the reviews migration has 22 ArtifactData batches (1,052 writes: k_<key> and
  p_<paper key> docs) in state/work/keys_migration/ (report.txt: 1,615 approvals kept); until applied, the page reads the old
  q<id> / paper_<doc> docs as a fallback. The old asset-store plan (IMPORT_PLAYBOOK "Asset store") is superseded by job 3.
- **Model trial (16 Nov)**: owner: "skip the trial, I'm getting someone to do it externally". Do not run it here. The Drive
  folder "Model trial 16 Nov" (brief + data pack, no answer key) and MODEL_TRIAL_BRIEF.md (scoring half) stay for whoever does it.
- **API decision** (run imports through the API or in-session): decide after 1-2 weeks of measured nightly runs (tokens,
  minutes and failures per paper; measured costs per paper and batch: tools/costs.py -> Processes › Papers › Costs, 21 Nov).
- **Review grouped by batch**: a Next up note in the page (db `notes`).
- **Fast publish lanes (1 Dec)**: live (see "Publish procedure"). Open: the standing flag session (FLAGS.md "Standing flag session",
  owner's call when to switch the four flag-check tasks over); the batch-mode import trial (owner 1 Dec: "ALso starting doing the batch
  mode import trial concurrently") runs in its own worktree (branch trial-msgbatch) with its own database: its rows reach the bank only
  through a delta and a lane publish, like any import.
- **Paper calls 644 and 377 and Q302**: resolved: all three approved in Review (checked 16 Nov); nothing is waiting there.
- **Publish manifest vs live**: resolved 16 Nov (v217): the stale project/ copies are gone. publish_set `--live FILE` (one published
  path per line, from Artifact `list` scope "files") also nulls anything the live page holds outside the publish set.
- **What a fresh session still cannot do**: re-crop or add papers without the source PDFs (download them by Drive id to src/;
  add_to_bank.py, crop_check.py, prep_verify.py and triage.py open src/<doc>.pdf, and triage.py crashes without it); rebuild
  data/img packs exactly without the figures/ backup from Drive; run the
  render audit offline (it installs MathJax 4.1.3 from npm into SCRATCH).

