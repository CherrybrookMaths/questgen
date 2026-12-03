# Checker flag sweep (hourly, owner 17 Nov)

Owner, 17 Nov: "no he can check it live after flagging a bit" (the checker flags in Review and checks the fix on the live page
a little later; he does not use GitHub). Run on request (owner 17 Nov: "just fix it and put it back in the review list, drop the
sweep": no scheduled task).
Follow CLAUDE.md's standing rules exactly. Stamp times with `TZ=Australia/Sydney date -Iminutes`.

## Scheduled check (owner 19 Nov)
Owner 19 Nov: "I need a way for the reviewer to run flags, he couldn't do it all of his last shift" -> "Button + checks in shift",
"monday, tuesday, wednesday, friday 9-5 all those days". The checker presses "Fix my flags now" on Review, which writes
`runs/flags_<ms>` {kind: 'flags', status: 'requested', by, at}. The scheduled task "Questgen flag check" (trig_01J5E9pn3VHBVu8zf2wFg5Jh, fresh session,
hourly 9:00-16:00 Sydney, Mon Tue Wed Fri; since 24 Nov every 15 minutes (owner: "Lets make it a 15 minute thing, it sends flags every 15"):
three copies "Questgen flag check (:19)", "(:34)", "(:49)" beside the original at :04, because one task may not fire more than hourly; when the schedule changes, update page db progress/night
flagcheck, which Review's "Fix my flags now" line shows) runs this section; the night run (NIGHT.md step 1) clears any request still waiting.
1. **Cheap check first, before any setup.** ArtifactData `query` on `runs` (where `kind == 'flags'`), on the review page. No doc with
   `status: 'requested'`: stop here (no repo, no database, no reply beyond "No flag request."). A doc with `status: 'running'`
   whose `started` is under 2 hours old: another session has it; stop.
2. Set every requested flags run to `status: 'running'`, `started: <now>` (pinned with `if_version`). Then the repo and setup:
   NIGHT.md step 0.1 (attach and clone the repo if missing; CLAUDE.md "Fresh session: start here" 0-5 and 7, image packs included); in a
   session that is already set up (the checkout, database and packs are there): `tools/warm_start.py` instead ("Standing flag session").
   Write `progress/jobs` {jobs: [{name: "Flag fixes", started}]}.
3. Steps 1-5 below. If step 1 finds nothing open: no publish.
4. Each run doc: `status: 'done'`, `done_at: <now>`, `result: "<n> fixed, <m> wait for Steve"` (or "Nothing open", or
   "Not published: <first failure>" with `status: 'failed'`). Clear `progress/jobs`. Never leave a run `running`.
   Since 25 Nov also `fixed: <n>` and `waiting: <m>` (numbers): Review shows the checker one plain line from them ("Fixed 3 flags; live
   since 3:47 pm. 1 waits for Steve."), and `result` only behind the owner's "Details" (owner 25 Nov, relaying the checker: "The Curate
   page shows a developer log to users. It's full of jargon ..."). Keep `result` short and plain anyway; no trailing full stop needed.

## Instant runs (23 Nov)
Owner 23 Nov: "I need the checker approving fixed tonight. That is priority number 1" -> "get a way for claude to instantly run flags
when checker needs them done". "Fix my flags now" (page_src/js/08_review.js FLR.ask) still writes `runs/flags_<ms>`, and, when the page's
comments capability says a Claude session can take it (`canSendToClaude` = "available"), first posts a comment on the page and sends it
to Claude: "Fix my flags now: N flags in M questions waiting (request runs/flags_<ms>). ..."; the runs doc then has `instant: true`.
That wakes every Claude session watching the review page at once. The standing session "Questgen flag watcher" watches it for this
(ArtifactComments watch; a watch survives restarts). On a comment that starts "Fix my flags now":
1. Reply in that thread "On it." (ArtifactComments reply), then run "Scheduled check" above from step 1 (the claim in step 2 stops a
   second session from doing the same run; a session that finds the run already `running` replies nothing and stops).
2. When the run ends, reply with the result line (the version published and what came back for approval) and resolve the thread.
Any other comment sent to Claude is not for the watcher: leave it for the owner's session (no reply). With no watching session,
the button falls back to the hourly shift check and the night run, as before.

## Lanes: flags, imports and page updates run at the same time (23 Nov; lanes 30 Nov)
Owner 23 Nov (verbatim): "we cannot be pinned down by imports. We should be able to run flags concurrently with imports".
Owner 30 Nov: "I don't want flags to block this session's publishes and vice versa. There has to be a way for them to run
concurrently: import, flags and page updates"; to the plan (database backup inside every publish + a "publishing now" marker): "Yeah
lets implement those."
In use since 1 Dec (owner 1 Dec: "lets do fast publish now, and renumbering. ALso starting doing the batch mode import trial
concurrently."): every flag run, from "Fix my flags now", the four flag-check tasks (:04, :19, :34, :49) or the night run, publishes ONLY
through the lanes and the lock below; never the old prepublish-publish-push sequence on its own database.
The 23 Nov rules assumed one shared questions.db on one machine. Since the move to the cloud every session (this flag run, the supervised
import/page session, the night run) has its OWN copy, restored from the newest Drive backup, so (30 Nov) a flag fix never publishes
"its" database. It works in its own copy, records what it changed, and publishes through CLAUDE.md "Publish procedure" (lanes), which
restores the newest backup under the publish lock and replays the fix onto it:
- A flag fix never waits for an import. The import's papers stay off the published page while they are mid-import
  (tools/import_hold.py, state/work/import/hold.json; owner 18 Nov: imports "shouldn't stall flagging and checking"), and the import's
  rows reach the backup only through its own publish.
- Before the first fix: copy questions.db to archive/ (the BASE for the record step). Edit with the usual tools, with
  `export QG_LANE=flags` in the same shell line, or a hand INSERT with an id from `python3 tools/flag_edits.py new-id <table>`
  (>= 50,000,000, so it can never collide with an import's ids; record also renumbers any row inserted lower).
- After the fixes: `python3 tools/flag_edits.py record flags_<ms of the runs doc> --base <that archive copy>` writes
  state/work/flag_edits/<stamp>_<run>.json (guarded row before -> after). Commit it with the tikz sources.
- Publish: CLAUDE.md "Publish procedure" L1-L5 with `--lane flags`. Another lane holding the lock: **wait** (poll every 60 s, up to 45 min;
  a stale lock is taken over), never fail the run for it. `begin` replays the script onto the newest backup; a conflict (the row changed
  since, e.g. the import re-ran it) stops with the row named: redo that fix on the newer row, record again, begin again.
- Only another FLAG-FIX job stops a flag fix (step 1 below); a running import in `progress/jobs` does not. The page's "Fix my flags now"
  toast shows the database's error code when the request cannot be written (23 Nov: the checker reported the button "not working").

## Standing flag session (warm; 30 Nov)
Owner 30 Nov: "add them in, we need to cut publish time down a lot safely" (to: keep the flag-run machine warm; a short test when only
data changed; drop the 120 MB history copy). A fresh container spends ~10-15 min on setup before a fix. When the flag-check tasks wake one
standing session ("Questgen flag watcher") instead of starting a fresh one, step 2's setup becomes:
`TZ=Australia/Sydney python3 tools/warm_start.py --newest <newest questions_*.db.xz set on Drive>`: fast-forwards the code, keeps the
database when Drive has nothing newer (else names the parts to download; run again with `--backup-dir`), and lists only the packs another
session changed (read them, `fetch_published.py --place`, run again). Exit 0 = ready; exit 2 = not set up: the fresh-container path
(NIGHT.md step 0.1). A run that stopped half-way leaves its database changed: warm_start sees it (work/db_from.txt holds the backup's
sha256) and restores. The publish itself is still CLAUDE.md "Publish procedure" (lanes); its page test runs the short DATA tier because a
flag fix changes no page code.
Setting it up (a supervised session, once; the tasks cannot be switched in place: update_trigger has no target field):
1. create_session (this environment, the repo as source, title "Questgen flag watcher (standing)") and set it up by "Fresh session: start
   here" 0-5 and 7 (it must hold the Google Drive connector, as the flag-check tasks do);
2. for each flag-check task (:04 trig_01J5E9pn3VHBVu8zf2wFg5Jh, :19 trig_01RNM5jiDb9XPHYLGumuLFRx, :34 trig_01Kc57bbNUQ9MvEe1jaQeE1W, :49
   trig_01DBkja1MFEfUo3KJH4zZk8G): create_trigger with the same cron and `persistent_session_id` = that session, prompt "Flag check: FLAGS.md
   Scheduled check; setup is tools/warm_start.py (Standing flag session); fall back to a fresh setup if it exits 2", then update_trigger
   `enabled: false` on the old one (do not delete it: deleting a task deletes the sessions it started);
3. update page db progress/night `flagcheck` if the wording of the schedule changes. A wake that arrives while a run is still going waits
   for it (no second run). To go back: enable the old tasks, disable the new ones.

1. **Anything to do?** ArtifactData `query` on `reviews` (where `at >= <yesterday>`, limit 1000, `out_dir` work/pagedb_flags_<date>/).
   Open items = a doc with `status: 'flagged'` and no `fixed`, or a `fig` value `'changes'`. None: stop here (no publish, no note).
   If another FLAG-FIX job is running (a `runs/flags_*` doc with `status: 'running'` and `started` under 2 hours old), stop and say so;
   an import job in `progress/jobs` never blocks a flag fix (see "Lanes").
2. **Fix each open item**, as on 17 Nov (UI_SPEC "Flags hold back the paper"):
   - Diagram change request: one Opus agent edits the existing `state/tikz/tex/<id>.tex` to do exactly what the request says (DIAGRAM_SPEC),
     renders, writes `tikz/result_<date>_flags<n>.json`; `python3 tools/apply_diagrams.py` on it; once the edited sources are committed,
     `python3 tools/redraw_before.py --auto <ids>` renders the version the checker reviewed for Review's "Before" picture (owner 18 Nov:
     the middle box said "Not kept" for that morning's fixes because this step was missing); when work-in-progress commits hold half-done edits, pass `<id>=<last publish commit>` instead of `--auto` (18 Nov:
     --auto picked a WIP commit and would have shown a half-fixed "Before") (and `asset_upload_plan.py` / upload /
     `asset_manifest.py` for changed svg packs, as in the publish procedure; after that publish, delete each "superseded: <id>" blob it printed).
     **Always, after any redraw** (30 Nov: v375 published 21 redraws whose svg packs were never rebuilt or re-uploaded, so none went live
     while all were handed back as fixed): `tools/tikz_render.sh <id>` for each, `python3 tools/build_bank.py` (the packs now hold the new
     drawings), then `python3 tools/asset_upload_plan.py`, one Artifact upload per pack it lists, `python3 tools/asset_manifest.py`, before
     the publish. batch_check blocks (in a lane publish) a changed redraw that is not rendered or not in its pack, and a pack whose upload is
     missing; handback_check.py (step 4) refuses to call it live when the pack's sha256 did not change in that publish.
     **Only this lane's redraws are rebuilt** (1 Dec: the v387 lane rebuild put this checkout's 30 Nov tikz/ outputs over 5 redraws a flag run
     had published in v386; caught by hand; owner: "Yeah lets do that, can u make those fixes"): build_bank.py builds a pack entry from
     tikz/svg only when the live pack lacks it or its `state/tikz/tex` source changed since the last publish commit AND the render is newer
     than the source; otherwise it keeps the live copy and prints the ids kept. batch_check blocks any svg/cmp entry that differs from the
     live copy while its source did not change (tools/packs.py `live_entries`, `build_from_local`, `live_reverts`; the live entries are noted
     in work/live_packs.json whenever the local pack is the live copy, e.g. after `fetch_published.py --place-assets`). Self-test:
     `python3 tools/packs.py --test-keep-live`.
     After each diagram fix `python3 tools/label_overlap.py <ids>` must exit 0 (DIAGRAM_SPEC 3a; owner 25 Nov via the checker: "MOST of the issues in diagrams come from the label overlapping with the graph or with anotehr label. this SHOULD NOT happen on initial draw, check for this specifically."); a label it names is moved before the hand-back.
   - Text or solution flag: edit the database (copy questions.db into archive/ first; `QG_LANE=flags` for tools that insert rows). Mistakes in
     the paper are fixed (PARSE_SPEC "Mistakes in the paper are fixed"); record the change in the solution meta (`edited_from_original` /
     `overwritten_from_source`). When every fix is in: `python3 tools/flag_edits.py record <run> --base <that archive copy>` (owner 30 Nov,
     lanes: the script, not this session's database, is what reaches the publish).
   - An explicit formatting ask on one question (bolder line, remove a label's white outline, drop an arrowhead) is DONE for that drawing
     only, even where DIAGRAM_SPEC says otherwise (owner 3 Dec: "if you're asked to make those specific changes, you really should, anything that is said as leave for steve, that can go somewhere else, but if explicitly told to format a certin way in a question, make it a change ONLY for that question."; DIAGRAM_SPEC "Checker asks beat the house style"). It is not a
     'needs the owner' item. A checker note that says "Leave for Steve" is not Claude's: leave it alone; the page shows it under
     'Waiting for Steve', not 'Waiting for Claude'.
   - A flag that needs the owner's judgement (it would undo a recorded ruling, or the request is unclear): do not guess. Leave it
     flagged and write `fixed: {note: 'Claude <time>: needs the owner: <why>'}` so the checker sees why it is still open.
3. **Publish** (CLAUDE.md "Publish procedure", lanes, `--lane flags`): lock (wait for it, never fail for it), begin (newest backup + the flag
   scripts, build, prepublish: 0 blockers), publish_set, publish, end (mark-published, database backup to Drive, push), release the lock.
4. **Hand back** (only after the publish is live, and only what is live). Owner 30 Nov: "ALSO the solutions aren't changed, look at what
   claude changedand the answer" and "how can it show as fixed but the bank not be republishes" (v375 went out with a bank built before
   the fixes landed, and every item was handed back as fixed). First `python3 tools/handback_check.py --edits <this run's flag_edits
   script> --diagrams <redrawn ids> --json work/handback_check.json` (it reads the bank and the packs AT the publish commit, not the
   database). An item it marks NOT LIVE is handed back as `fixed: {note: 'Claude <time>: fixed in the database, not live yet', at}`
   (never "Approve if right"), and the run's result says how many ("<n> fixed, <k> not live yet"); fix the cause (rebuild and publish
   again through the lanes) before anything else. Then, for what is live: for each fixed diagram, delete its `fig` entry and add `fig_done[<id>] = "<request> -> Claude <time>: <what changed>"`;
   for each fixed text flag keep `status: 'flagged'` and add `fixed: {note: 'Claude <time>: <what changed>. Approve if right.', at}`.
   ArtifactData `batch`, each write pinned with `if_version` from the export (re-read and redo a write that hits a newer version: the checker may be working).
5. Commit and push. Reply in 3 lines: what was fixed, what waits on the owner, the version published.

## Flags that answer a Your call (24 Nov)
The checker's flags of 24 Nov fixed four questions that were open Your calls (2021 North Sydney Boys AT4 Q13(b) reworded, 2021 Oakhill AT1
Q4 and 2021 PEM AT4 Q10 option B changed so one option is correct, 2021 Sydney Girls AT4 Q13(d) retired). Owner 24 Nov: "keep his fixes";
the four calls are closed (site/project/open_decisions.json). Owner 24 Nov, on the open Your calls: "3. is for the reviewer": the checker decides Your calls; a flag of his that answers one closes it
(as "Trust his call on the gosford paper" did for 2020 Gosford AT4 Q30), and Claude closes the call when the fix goes live.
Owner 25 Nov (after the checker's flags changed the keys of 2023 Knox AT1 Q3(a), 2023 William Clarke AT3 Q3 and the Oakhill AT2 Q24 answer): "Give the checker autonomy to change answersa as needed, he runs them by me anyways." A flag that changes an answer or answer key is fixed as asked; do not hold it for Steve.
