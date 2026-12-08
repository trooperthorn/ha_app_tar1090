# Validation record

## Local development, 2026-09-08

- Baseline: master `78bfa3f58f97c1694b190e66a400604e8b0f0b81`; clean checkout before work.
- Existing Node activity/date tests: 31 passed on Node v26.8.1.
- Python collector/exporter tests: 21 passed locally. Collector tests cover source freeze, rollback, unknown fields, metadata normalization, invalid data, retention, encoded/decompressed response limits, redirects, and one shared fetch schedule.
- Headless Chrome mock-data test: map loaded at zoom 9, orientation 150 degrees, extended labels 2, altitude filter 10,000 feet; no missing assets, browser exceptions or external requests in blank-basemap mode. Expiry cleared aircraft, recovery restored them, clock rollback recovered. Nested ingress paths and the dashboard card session flow were also exercised. This is a controlled rendered test, not an identical comparison against the installed Pi bundle.
- WSL amd64 container build and smoke tests: startup, Nginx configuration, source-outage health, ingress rejection for unauthorized source, and clean shutdown passed. WSL Docker does not expose AppArmor enforcement, so that check cannot qualify HA OS here.
- Receiver metadata and both JSON/binary endpoints were read successfully. Receiver advertises readsb, binary/Zstandard and one-second refresh. The app normalizes its own capabilities instead of copying these flags.
- Three sequential quiet-period measurements: plain JSON 676 bytes; gzip JSON 466–468 bytes; binary/Zstandard 150–154 bytes. Request duration 0.68–3.90 seconds. These are encoded body sizes only, sampled at different times; no busy-period or interface-level benchmark. Pacing can reduce requests, but JSON is not inherently smaller than the existing binary format.

## Upstream frontend sync, 2026-12-07

Decision record for merging ADSBexchange/tar1090 `78bfa3f..dab346e` (148 commits) on branch `sync/upstream-frontend-2026-12`. No separate decisions log exists; this section is the record.

- `frontend_upstream`: `78bfa3f58f97c1694b190e66a400604e8b0f0b81` -> `dab346ed1bc7637d0b2f671be464694ee97a14a0`. `frontend_version`: 3.14.1794 -> 3.14.1818. `app`, `database`, `base_image` unchanged.
- Merge conflict: `.gitignore` only; both sides' entries kept.
- Anchor moved: upstream replaced `const feed = usp.get('feed');` in `early.js` with `if (usp.has('feed')) {`. The hosted-mode parameter strip (`feed`, `uuid`, `replay`, `heatmap`, `showtrace`, `reapi`, `globe`, `customtiles`, `tfrs`, `uk_advisory`) is now inserted before the new anchor, so the feed block never runs. Same intent as before.
- Neutralised in staging (`tools/build_frontend.py`):
  - New Airports tab (`#airports_link`, root-relative `/airports`, an ADSBx-hosted page that resolves to the HA host under ingress) and Tailvision tab (`#tailvision_link`, ADSBx app promotion) are removed from the entry page.
  - Kendo UI files (`libs/classic-silver.css`, `libs/font-icons/`, rendered `libs/kendo-ui-license.js`) are no longer staged. Upstream's LICENSE now states they are licensed only for redistribution inside the ADSBx web application; the local page never used them. Earlier beta images shipped them, including a rendered Kendo script key in `libs/kendo-ui-license.js`.
  - Parser fix: a self-closing tag (SVG `<path/>`) inside a removed subtree was pushed on the skip stack and never popped, silently dropping the rest of the page. Self-closing tags are no longer pushed, and the build now fails if the staged page is truncated.
- Already neutral, no change needed: Turnstile gate and 403 token re-mint paths (`turnstile-gate.js` is not staged; every call is guarded by `typeof globeGateActive === 'function'`); Google Analytics WebGL probe and Beacon bootstrap (inline/template scripts, dropped by the parser); ad slots, sticky footer, premium and panel watchers, cockpit shim JS (not loaded; files are staged but unreferenced); airline lookup (one-time load of `operators.js` from the pinned local database); SAT-E source (local rendering only). Upstream disabled CARTO Voyager ("no longer available"); the app's CARTO dark/light tiles answered 200 on 2026-12-07 but remain a watch item.
- Local checks (Windows, Node v26.8.1, Python 3): `python -m unittest discover -s tests` 21 passed; `node --test` 93 passed; `tools/fetch_database.py` + `tools/build_frontend.py` succeeded; `tools/browser_check.cjs` (Playwright 1.55.0, local Chrome) passed with no errors, missing assets, or external requests. Docker daemon unavailable, so the image build and `tools/container_smoke.py` did not run; CI and HA OS acceptance remain required.

## Required live acceptance before stable promotion

- Install the versioned image on the user's HA OS architecture; validate enforced AppArmor, boot/restart, settings and watchdog.
- Load the companion card through authenticated HA, including navigation away/back, session renewal, app restart, HTTPS remote access and relevant user roles/mobile devices.
- Compare the old and new map with identical receiver data, selected basemap and viewport. Current browser tests use a controlled blank basemap, not a screenshot of the production dashboard.
- Measure busy-period wireless interface counters and other feeder uploads, then choose the final interval and any Pi-side filters against the actual capacity budget.
- Run the Supervisor 2026.12 reduced-capability device test in `tar1090/DOCS.md` (both feature flags on, CapBnd bits 13, 27, 29 and 31 clear, no `Operation not permitted`). Not run yet.
- Test actual wireless interruption/recovery. No changes have been made to decoder, radio, feeder configuration, or Pi exporter service.

Release remains experimental until these checks pass. CI results must be recorded separately from live receiver/dashboard evidence.

## Remote CI evidence

Native amd64 and ARM64 container builds, ordinary smoke tests, and enforced AppArmor smoke tests passed in GitHub Actions. The complete suite (Python, Node 22, staged browser checks, both architectures) passed in runs 34198784679 and 34198930475. These validate the pre-release implementation; subsequent final-head/tag runs are authoritative for a published image. They do not replace HA OS acceptance.

## Controlled installed-Pi frontend comparison

The Pi's existing frontend and the app were rendered at 1440x900 with identical synthetic aircraft, receiver position, query parameters and blank-basemap request. Both reported zoom 9, orientation 150 degrees, extended labels 2 and altitude ceiling 10,000 feet; aircraft placement and labels matched visually with no browser errors. The blank background differed between implementations; this does not validate parity for the user's selected production basemap. The comparison caught the new status badge overlapping the scale bar; beta.2 moves it above the scale. Original screenshots and measurements are local research artifacts.

Beta.1 publishing run 34199210233 completed successfully, including validation on both architectures, signed image and prerelease creation. Anonymous registry inspection confirmed amd64/arm64 manifests. Beta.2 uses a new immutable version for the visual correction.
