# Upstream frontend sync

The frontend in `html/` comes from ADSBexchange/tar1090 (git remote `upstream`, branch `master`). A sync merges a newer upstream commit into this fork, pins it in `tar1090/versions.json` and records the review in `VALIDATION.md`. PR #3 (merge `f723a57`, upstream `78bfa3f..dab346e`) is the worked example.

## Files that stay deleted

On 2026-12-07 this fork removed upstream's Progress Kendo UI files, the Kendo-based feeder leaderboard, and ADSBx's advertising, subscriber and Beacon files, together with the tests that depend on them. `docs/decisions.md` explains why, and `REMOVED` in `tests/test_hosted_removal.py` lists the paths. A merge keeps a deleted file deleted unless upstream changed it. When upstream did change it, git reports a modify/delete conflict and leaves upstream's copy in the working tree, so the file comes back if it is added by mistake.

## Steps

1. Fetch and branch. Run `git fetch upstream`, then create `sync/upstream-frontend-YYYY-MM` from an up-to-date `master` in its own worktree. Note the old commit (`frontend_upstream` in `tar1090/versions.json`) and the new one (`git rev-parse upstream/master`).
2. Review before merging. Read `git log --oneline OLD..NEW` and `git diff --name-status OLD NEW`, and list the files upstream added with `git diff --name-status --diff-filter=A OLD NEW`.
3. Merge. Run `git merge --no-ff upstream/master -m "Merge upstream ADSBexchange/tar1090 OLD..NEW into the HA app fork"`.
4. Resolve conflicts.
   - A modify/delete or rename/delete conflict on a removed file: run `git rm <path>`. Never add it back.
   - `LICENSE`: take upstream's credits and GPL text unchanged, and leave out any Kendo UI section or other third-party section that covers removed files. Take any other upstream change to `LICENSE`.
   - `html/index.html`, `html/details.html` and other upstream files: take upstream's version without hand edits. The staging build removes hosted elements from the app's page, so edits there would only create conflicts at the next sync.
   - `cachebust.list`: take upstream's changes, but drop any line that names a deleted file.
   - `.gitignore`: keep both sides' entries.
5. Classify every file upstream added (step 2). Delete it in the merge with `git rm` if any of these applies:
   - It is Kendo UI or Telerik code, or it depends on Kendo.
   - It serves advertising: Freestar or any other ad vendor, ad slots, ad tests.
   - It checks ADSBx subscriber status to change ads.
   - It loads analytics or a third-party agent, such as Beacon, Google Tag Manager or Google Analytics.
   Also delete tests and Playwright specs that require a deleted file, because `node --test` fails when a required module is missing. For each new deletion, add the path to `REMOVED` in `tests/test_hosted_removal.py`, with a code signature if the file has a distinctive one. If the file could be staged, add the signature to `HOSTED` in `tools/build_frontend.py`. Then add a sentence to the decisions entry. Upstream has more ad work in progress (branch `AX-1287-replace-wunderkind-with-kargo-exit-interstitial`), and a new vendor may not match the existing signatures. This review, not the test, is the main control.
6. Run the checks from `AGENTS.md`:
   - `python -m unittest discover -s tests -v` (includes `tests/test_hosted_removal.py`; run it alone with `python -m unittest tests.test_hosted_removal -v` while resolving)
   - `node --test`
   - `python tools/fetch_database.py work/database`
   - `python tools/build_frontend.py --database work/database --output work/web`
   - `node tools/browser_check.cjs`
   - `docker build -f tar1090/Dockerfile -t ha-tar1090:test .`
   - `python tools/container_smoke.py`
   If the build stops with `hosted code staged` on a file the app needs, such as `script.js`, patch the hosted code out in `build_frontend.py` with `replace_once`. Do not weaken `HOSTED` or the guard to get a passing run.
7. Review the rest as `AGENTS.md` requires: the `build_frontend.py` patch anchors, new third-party requests, script order, capabilities and licences.
8. Record the sync. Update `frontend_upstream` and `frontend_version` in `tar1090/versions.json`. Add a dated section to `VALIDATION.md` with the commit range, the conflicts, the files deleted again and the check results. Add a `docs/decisions.md` entry for any new removal.
9. Open the pull request against `master`. CI must pass before merging.
