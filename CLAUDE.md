# Questgen: HSC Maths question bank (read this first)

Claude Code loads this file at the start of every session. It says who you work for, the rules, where everything lives, how to
start in a fresh session, how to publish, and what is open. History and detail: RESUME.md, IMPORT_PLAYBOOK.md, UI_SPEC.md,
CODE_HEALTH.md (read all four before changing anything).

## The owner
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

## Standing rules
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

## Where everything lives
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

## Fresh session: start here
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

## Publish procedure (lanes, 30 Nov)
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

## First jobs in this session (in order; owner agreed 14 Nov)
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

## Open items (14 Nov)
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
