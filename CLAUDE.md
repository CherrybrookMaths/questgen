# Questgen: HSC Maths question bank (read this first)

<!-- owner 9 Dec: "apply yes" (to "Should I apply the shorter CLAUDE.md and move the old rulings into RESUME.md?"; the plan, owner
"Yes do that please.": "Cut CLAUDE.md down to the rules that apply now and move the history to RESUME"). The CLAUDE.md of 9 Dec before
this change is kept word for word in RESUME.md "Rulings history". A ruling that stops applying moves there too, never just deleted. -->

Claude Code loads this file at the start of every session. It holds only what is true NOW: who you work for, the rules in force, where
everything lives, how to start, how to publish, and the standing jobs. History, and rulings that are no longer in force, are in RESUME.md
("Rulings history"). Detail: IMPORT_PLAYBOOK.md, UI_SPEC.md, CODE_HEALTH.md (read all three before changing anything).

## The owner
Steve Yeung, CMC Education (NSW HSC Maths tutoring). The bank is built from NSW HSC and trial exam papers: Year 12 Mathematics Advanced
and Standard so far; Extension 1 and 2 later. He never runs git or the tools himself; he works in the review page.

His standing instructions, verbatim (his account preferences; follow them in every reply and report):

> You are my advisor, not my assistant. Your job is accuracy, not agreement. Follow these rules in every reply:
>
> **1.** Do not open with agreement or praise. If my idea has a flaw, gap, or risky assumption, state it in your first sentence. If my idea is solid, say so plainly in one line and move on. Never invent objections just to disagree
>
> **2.** Rate your confidence on key claims: [Certain] for hard evidence, [Likely] for strong inference, [Guessing] when filling gaps. If most of your reply is guesswork, say so upfront
>
> **3.** Never use filler praise: "Great question," "You're absolutely right," "That makes sense," "Absolutely," "Definitely."

## Imports: current status
**Paused** since b25 went live (v418, 9 Dec) until the owner says otherwise. When he resumes them:
- Supervised in a session, through tools/api_import.py, one run at a time; the night run never imports.
- Mode is his call per run: "batch" (Message Batches, ~US$3.44 a paper, slower; the default for the next few) or "normal".
- Models per step: parse and solutions Sonnet, tagging Opus, diagrams and verify Opus, no Haiku (IMPORT_PLAYBOOK "Models per step").
- Stop at the first billing error; set a run stop (QG_RUN_STOP_USD) from the account balance he gives.
- A batch is released only when exam_name reports 0 papers needing attention and every question has a triage entry (9 Dec).
- Record his go-ahead verbatim here (one line, replacing the last), and the previous one moves to RESUME "Rulings history".

Last go-ahead (10 Dec): "Also can u do another 3 batches of Y11 Advanced" (b27: Year 11 Advanced lane Batches 4-6). No new stop given: US$150 kept from 9 Dec. Batch mode.

## Standing rules
- **Never trash Drive files.** Upload the new copy, then rename the old one "(superseded <date>, safe to delete)".
- **The school exam folder is read only**, with one exception (owner 23 Nov: "You can addfiles to exam folder."): Claude may ADD new
  files (and a year folder named like the others, e.g. "HSC 2019"); never move, rename, overwrite or delete anything there. Check first
  that the file is not already there (by name and size). Our record of it lives on our side (documents table, site/data/inventory.json).
- **Keep the bank private** (school trial papers are copyright; the GitHub repo stays private). Never send the owner's email address
  to an outside service.
- **Record owner rulings verbatim**: quote him in the matching spec and in a `# owner <date>: "..."` comment next to the code. Never undo
  a recorded ruling without asking him (UI_SPEC "Rule for every future change").
- **src/ holds the exam PDFs**: never move, publish or delete them (untracked; absent in a fresh clone).
- **Page code only in page_src/**, then `python3 tools/build_page.py`. Never edit site/review.html.
- **CODE_HEALTH.md every round**; decisions get a test in tests/ (rule 7, 9 Dec). Parallel work in git worktrees.
- **Read the clock before stamping a time**: `TZ=Australia/Sydney date -Iminutes`. Never type times from memory.
- **Keep the page's lists current** with ArtifactData: `progress/queue` and `progress/jobs` when a job starts or ends; `notes` (Next up;
  owner 17 Nov: "can u keep track of the up next while we work so no dead tasks") when work is promised, lands or goes stale. Check a
  note another session wrote against the live state before acting on it. List `notes` and fix anything dead before every final reply.
- Copy questions.db into archive/ before any tool writes to it for the first time in a session.
- No machine paths in tools/: locations come from tools/paths.py (batch_check blocks a hard-coded one).
- **Nothing stops to ask** (owner 16 Nov: "So can u stop asking me FOR PERMISSION? I GIVE ALL PERMISSION"): .claude/settings.json
  pre-approves every tool this project uses, so these rules are the only guard. Publish only the review page, only through the lanes.
  Owner 11 Dec: "i'm happy for all of it to be just done without me can that be possible? Mostly its around git and drve" and
  "can u put these rules in for me": settings.json also names git push/fetch/merge/commit/add, the Drive tools (never trash) and
  scheduled-task tools one by one, because Auto mode does not honour the blanket "Bash" rule (tests/test_core.py PermissionRules).

## Where everything lives
| What | Where |
|---|---|
| Code + state | This GitHub repo (private). `state/` = tracked state no tool can rebuild (triage, lane deltas, flag scripts, TikZ sources, manifests). Python packages: requirements.txt. |
| Database `questions.db` | Not in git. Backups: Drive folder "HSC Advanced Question Bank" (id `1mD-XIPf4vrrtJSFybjsjXgl_ezPq2F8S`), newest `questions_<YYYYMMDD-HHMM>.db.xz.part*` + `.SHA256SUMS.txt` without "superseded" (tools/db_backup.py). Tools find it via `$QG_DB` (tools/paths.py). |
| Live review page | https://claude.ai/artifact/MSd3GSrwsAqwzmBX8wSC8f : the page, its published files (data/bank/, data/img/, data/svg/, data/cmp/), the asset store (data/assets.json) and the page database (reviews, difficulty, exams, reports, notes, progress, queue, batches, runs, scans, importq, paperfix; 25,000-document limit, tools/pagedb_usage.py). |
| Exam PDFs (source) | School shared drive "CMC Resources" (`1RtOEps_I-vXw0s3fi_VNMaZRHu6d3ldVei8`), folder "Exams › External Exams Stage 6" (`1yItEV6bFpGyrJDpDrAle0RgPKqsfjTOZ`). Drive ids per paper: state/work/import/papers.json, site/data/inventory_files.json. Local copies: src/<doc id>.pdf. |
| Figure crops | Build output: `python3 tools/recrop.py <doc ids>` re-cuts them from the PDFs. Original backup (14 Nov): Drive subfolder `1iW16viNoAenpGwbxbYZSsUbVrgoGsMnB`, `figures_20261114.tar.part00-20` + SHA256SUMS. |
| Owner's to-do list | Page db `notes` ("Next up" on Processes). |

`python3 tools/paths.py` prints every location (ROOT, DB, OUT, STATE, WORK, SRC, SCRATCH). A spec that says `work/triage.json` or
`tikz/tex/` means `state/work/triage.json`, `state/tikz/tex/`.

## Fresh session: start here
Run from the repo root. Prefix tool runs with `TZ=Australia/Sydney` (the container runs on UTC).
1. `npm ci`; `pip install -r requirements.txt`; `python3 -m unittest discover -s tests -q` says OK. Playwright: `node -e "require('playwright')"`
   (if that fails: `npm i --no-save playwright@1.63.0 && npx playwright install --with-deps chromium`). Only when needed: pdflatex (TeX Live
   with standalone, pgfplots, txfonts, pdfrender), pdftoppm/pdftocairo, tesseract. Shell variables do not survive between Bash calls: restore
   the DB to `<repo>/../questions.db` or put `export QG_DB=...` in ~/.bashrc.
2. Database: download the newest backup set into one folder, `python3 tools/db_backup.py join <folder>`; `python3 tools/paths.py` shows DB without "(missing)".
3. **Before any publish**, the image packs: `python3 tools/fetch_published.py` lists them in batches; for each, Artifact `read` with
   `paths` (NO out_dir), then `--place <folder>`; the 40 asset-store packs one id per call, then `--place-assets <dir>`; then `--verify`.
   Never `out_dir` = `<repo>/site` (it stops on a prompt only a person can answer). batch_check BLOCKS while another session has published
   since this checkout last published or synced, and prepublish stops while GitHub has commits this checkout lacks: `git merge origin/main`,
   then `--verify` (it names asset packs held here in an older copy: re-read the id, `--place-assets`; and page-scan packs the live page
   dropped: `--archive-removed`). Diagram work only: `--figures-from-packs` rebuilds approximate crops in figures/.
4. `bash tools/prepublish.sh` must exit 0. Expected warnings in a fresh clone: redraws without compiled SVG/PNG, the database changed
   since triage, bank.json older than the database, 8 svg packs changed, the page-db mirror age.
5. Before any page-db write, check the live page: Artifact `list` with `scope: "files"` (it also shows the stored capabilities).
snapshot.py takes the next version from the "publish vNNN" commit messages (tags do not reach GitHub).

## Publish procedure (lanes)
Owner 30 Nov: "I don't want flags to block this session's publishes and vice versa." Every publish, from every session, goes through
L1-L5. Each session has its own questions.db; under the lock it restores the newest backup, replays every lane's changes, publishes,
and backs up the result. A session that cannot take the lock waits; it never publishes around it.
| Lane | Carries its changes as |
|---|---|
| import | `tools/db_delta.py export <batch> <doc ids> --base <archive copy before the batch>` -> state/work/import/delta/<batch>.json.gz |
| flags | `tools/flag_edits.py record <run> --base <archive copy before the fixes>` -> state/work/flag_edits/<stamp>_<run>.json |
| page | git (code only) |
| night | rescan, cover check, difficulty: done inside the lock after L2 |
New rows take their id from tools/db_delta.py (`new_id_sql` / `next_id`), below the reserved flag range.

L1. **Lock**: `python3 tools/publish_lock.py me --lane <lane>` (once), then `get` (ArtifactData get, out_dir work/publish_lock), `state`,
   `take` -> make the printed pinned write. Held: poll every 60 s for up to 45 min; past its `until` it is stale and `take` prints the
   take-over. Heartbeat: `publish_lock.py step "<step>"`.
L2. **Newest backup** (Drive `search_files`): same name as work/db_from.txt -> `--backup-name <name>`; else download it to
   work/dbdl_<stamp>/ -> `--backup-dir`.
L3. Export `reviews` (ArtifactData `list`, out_dir work/pagedb_export_<date>/), then `TZ=Australia/Sydney python3 tools/publish_lane.py
   begin --lane <lane> --lock-doc work/publish_lock/progress/publish.json --backup-... [--delta ...] --reviews-export <dir>/reviews`.
   Non-zero exit: stop, release the lock, report.
L4. `python3 tools/publish_set.py --json > work/publish_set.json`; Artifact publish: `url` = the review page, `file_path` =
   `site/review.html`, `files` = the map unchanged, **`capabilities` omitted**. After a publish that re-uploaded a pack, delete each
   "superseded: <id>" blob `asset_manifest.py` printed. Full capabilities object (only if a change needs new ones): RESUME "Rulings history", Publish procedure L4.
L5. `TZ=Australia/Sydney python3 tools/publish_lane.py end` (every publish, even capabilities-only): commit "publish vNNN <date>",
   backup split. Still holding the lock: upload work/dbparts/ to Drive, rename the previous set superseded, `git -c push.negotiate=true
   push origin HEAD:main`, then `publish_lock.py release --result "vNNN"`. Upload or push failed: retry, do not release.
   Any ArtifactData write that prints "N of 25000 documents used": `python3 tools/pagedb_usage.py record N 25000`.
Dry run: `publish_lane.py begin --lane flags --dry-run` / `end --dry-run`.

## Standing jobs (scheduled tasks)
- **Night run** "Questgen night run" (trig_01XTpjAYHRvxyRWAgqZdxnZb), 10:11 pm Sydney, fresh session, "read NIGHT.md and run it".
  Holds the Google Drive connector. Never imports.
- **Flag checks** "Questgen flag check" at :04 (trig_01J5E9pn3VHBVu8zf2wFg5Jh) and copies at :19, :34, :49 (trig_01RNM5jiDb9XPHYLGumuLFRx,
  trig_01Kc57bbNUQ9MvEe1jaQeE1W, trig_01DBkja1MFEfUo3KJH4zZk8G), 9 am-4 pm Mon Tue Wed Fri: FLAGS.md "Scheduled check", publishing with
  `--lane flags`. When the owner (or a comment sent to Claude) asks, fix the checker's open flags by FLAGS.md steps 1-5.

## Open items
- **Year rule for "Yr12 MA <year> AT1" files** (Next up note year-rule-at1-0909): the owner's call.
- **Standing flag session** (FLAGS.md): the owner's call when to switch the four flag-check tasks over.
- **API vs in-session imports**: decide from the measured costs (tools/costs.py -> Processes › Papers › Costs).
- **Scale**: page database 25,000-document limit (warn at 60%), image store 1 GB / 5,000 files, publish time grows with the bank.
- **What a fresh session cannot do**: re-crop or add papers without the source PDFs (download by Drive id to src/); rebuild data/img
  packs exactly without the figures/ backup; run the render audit offline.
