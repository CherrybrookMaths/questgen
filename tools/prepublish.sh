#!/usr/bin/env bash
# (16 Nov: export_src.py removed: project/ copies of the page code stopped being published on 14 Nov (v217); GitHub holds page_src/)
# Before EVERY publish of the review page (hardening action 1, 14 Nov). Stops at the first step that fails.
#   1. tools/build_page.py        assemble site/review.html from page_src/ (and check site/vendor/)
#   2. tools/page_test_fixture.py refresh the fake page database from the questions.db mirror (page_* tables)
#   3. tools/page_test.js         the automated page test (offline, about 1 minute): every tab, bank, exams, exports, reports
#   4. tools/batch_check.py       end-of-batch checks; blocks on a failed or stale page test
#   then tools/publish_set.py prints what to publish (files changed since the last publish, with counts against the limits)
# Usage: bash tools/prepublish.sh            exit 0 = safe to publish (DATA page-test tier when no page code changed since the last
#                                            publish, else CORE: see page_test.js --data / --core)
#        bash tools/prepublish.sh --core     CORE even for a data-only publish
#        bash tools/prepublish.sh --full     every page test group (the night run)
#        bash tools/prepublish.sh --quick    faster test without exports (batch_check will still block: run the full one)
set -euo pipefail
cd "$(dirname "$0")/.."
# owner 19 Nov ("fix the second problem you just raised"): another session (the night run) may have published and pushed since this
# checkout last pulled; its publish commit (and the manifest in it) must be merged before this one can tell what is live
if git fetch -q origin main 2>/dev/null && ! git merge-base --is-ancestor origin/main HEAD; then
  echo 'STOP: GitHub has commits this checkout lacks (another session published?): git merge origin/main, then python3 tools/fetch_published.py --verify'; exit 1
fi
# owner 18 Nov ("yeah fix whatever needs fixing first"): mid-import, the bank may have been built WITH the held papers (QG_WITH_HELD=1, for
# the import's own homes / difficulty steps). Such a bank must never go live, so it is rebuilt without them here first (batch_check
# still blocks one that slips through)
if python3 -c "
import json, sys; sys.path.insert(0, 'tools'); import import_hold
h = import_hold.held_docs()
sys.exit(0 if h and any(int(q['doc']) in h for q in json.load(open('site/data/bank.json'))['questions']) else 1)"; then
  echo '== 0/4 the bank holds papers still mid-import: rebuilding it without them'
  python3 tools/build_bank.py | tail -1 && python3 tools/bank_split.py | tail -1
fi
# owner 9 Dec: "Yes do that please." (to "about 10 small tests of the tools that make decisions, run as part of every pre-publish check")
echo '== 0 tests';                   python3 -m unittest discover -s tests -q 2>&1 | tail -1; python3 -m unittest discover -s tests -q >/dev/null 2>&1 || { echo 'TESTS FAILED: python3 -m unittest discover -s tests -v'; exit 1; }
echo '== 0 costs';                   python3 tools/costs.py   # owner 21 Nov: costs per paper and batch, always from the call logs
echo '== 1/4 build page';            python3 tools/build_page.py | sed -n '1,2p'
echo '== 2/4 page test fixture';     python3 tools/page_test_fixture.py
# owner 25 Nov: "Do you want the core-set-per-publish plus full-suite-at-night setup? yes i want this": --core by default (the core groups
# plus those for the page code changed since the last publish); --full runs every group (the night run does, NIGHT.md)
# owner 30 Nov: "add them in, we need to cut publish time down a lot safely": when no page code changed since the last publish (a flag fix,
# an import batch: data only), the short DATA tier (page_test.js --data: every view once, the split bank, keys, and every changed question
# drawn) replaces CORE; batch_check still runs in full and blocks a DATA result if page code did change. --core forces CORE.
PT_ARGS=(); for a in "$@"; do case "$a" in --full|--core) ;; *) PT_ARGS+=("$a") ;; esac; done
case " $* " in
  *' --full '*) ;;
  *' --core '*) PT_ARGS+=(--core) ;;
  *) if python3 tools/publish_set.py --page-code-changed >/dev/null; then PT_ARGS+=(--core); else PT_ARGS+=(--data); echo '   no page code changed since the last publish: DATA tier'; fi ;;
esac
# owner 30 Nov: "Yes do 1 and 2." (1: run the checks in parallel across 4 browsers, every check still run): --jobs 4 unless given
case " $* " in *' --jobs '*) ;; *) PT_ARGS+=(--jobs 4) ;; esac
echo '== 3/4 page test';             node tools/page_test.js "${PT_ARGS[@]}" | grep -v '^PASS  tab ' || { echo 'PAGE TEST FAILED: see work/page_test/last_result.json and work/page_test/shots/'; exit 1; }
echo '== 4/4 batch check';           python3 tools/batch_check.py
echo '== publish set';               python3 tools/publish_set.py | sed -n '1,6p'; echo '   (full files map: python3 tools/publish_set.py --json)'
