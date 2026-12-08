"""Keep Progress Kendo UI and ADSBx advertising, subscriber and Beacon files out of this fork.

docs/decisions.md (2026-12-07) records why they were removed. An upstream sync can bring them
back, as a modify/delete conflict resolved the wrong way or as new upstream files, so CI fails
when a removed path or one of the code signatures below reappears. docs/upstream-sync.md says
what to do when it does.
"""
import fnmatch
import importlib.util
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
# These two files hold the signatures themselves.
SIGNATURE_LISTS = {Path(__file__).resolve().relative_to(ROOT).as_posix(), 'tools/build_frontend.py'}
# Lower-case patterns over repository-relative POSIX paths; '*' also crosses '/'.
REMOVED = ('*kendo*', '*telerik*', 'html/leaderboard/*', 'html/libs/font-icons/*', 'html/libs/classic-silver.css',
           'html/ad-*.js', 'html/ads.txt', 'html/premium.js', 'html/panel-watcher.js', 'html/sticky-footer-*.js',
           'html/beacon-bootstrap.js*', 'test/ad-*.test.js', 'test/premium.test.js', 'test/panel-watcher.test.js',
           'test/sticky-footer-*.test.js', 'e2e/lib/ad-containers.js', 'e2e/tests/ads-manual.spec.js',
           'e2e/tests/cockpit.spec.js',
           # Images that only the leaderboard page or the Kendo theme referenced.
           'html/images/badgejoin.svg', 'html/images/lb-feeder-notification.svg', 'html/images/no_mobile_support.png',
           'html/images/search.svg', 'html/images/arrow_down.svg', 'html/images/arrow_up.svg')
KENDO = re.compile(r'Kendo UI v\d|KendoLicensing|text/x-kendo-template|\.kendo[A-Z]\w*\(|telerik\.com|'
                   r'Progress Software Corporation')
ADS = re.compile(r'data-freestar-ad|freestar\.(?:queue|config|newAdSlots|deleteAdSlots)|pub\.network|'
                 r'googletagmanager\.com|createAdSlotManager|wireAdController|PREMIUM_COOKIE_PREFIX|'
                 r'FS_STICKY_FOOTER_ID|__BEACON_|window\.__beacon|^[\w.-]+\.[a-z]{2,},\s*[^,\s]+,\s*(?:DIRECT|RESELLER)\b',
                 re.M)
# Upstream's hosted pages stay byte-identical to upstream so syncs merge cleanly. Their inline ad and
# analytics tags never ship: tools/build_frontend.py rebuilds the entry page and does not stage details.html.
VERBATIM_UPSTREAM = {'html/index.html', 'html/details.html'}
SKIP_DIRS = {'.git', 'work', 'outputs', 'node_modules', '__pycache__'}


def repository_files():
    """Tracked and untracked unignored files, or a plain walk outside a git checkout."""
    try:
        listed = subprocess.run(['git', 'ls-files', '-z', '--cached', '--others', '--exclude-standard'],
                                cwd=ROOT, capture_output=True, check=True).stdout.decode('utf-8').split('\0')
    except (OSError, subprocess.CalledProcessError):
        listed = [path.relative_to(ROOT).as_posix() for path in ROOT.rglob('*')
                  if not SKIP_DIRS.intersection(path.relative_to(ROOT).parts)]
    return sorted({name for name in listed if name and (ROOT/name).is_file()})


def signatures(pattern, names):
    found = []
    for name in names:
        if name in SIGNATURE_LISTS or name.endswith('.md'): continue
        match = pattern.search((ROOT/name).read_bytes().decode('latin-1'))
        if match: found.append(f'{name}: {match.group(0)}')
    return found


FILES = repository_files()


class RemovedHostedFilesTests(unittest.TestCase):
    def test_removed_paths_stay_removed(self):
        back = [name for name in FILES if any(fnmatch.fnmatchcase(name.lower(), pattern) for pattern in REMOVED)]
        self.assertEqual(back, [], 'removed on purpose; git rm them again (docs/upstream-sync.md)')

    def test_no_kendo_or_telerik_code(self):
        self.assertEqual(signatures(KENDO, FILES), [])

    def test_no_ad_subscriber_or_beacon_code(self):
        self.assertEqual(signatures(ADS, [name for name in FILES if name not in VERBATIM_UPSTREAM]), [])

    def test_license_keeps_gpl_without_kendo_section(self):
        text = (ROOT/'LICENSE').read_text(encoding='utf-8')
        self.assertIn('This version of tar1090 is licensed under the GPL, v2 or later.', text)
        self.assertIn('GNU GENERAL PUBLIC LICENSE', text)
        self.assertIn('Version 2, June 1991', text)
        self.assertIn('END OF TERMS AND CONDITIONS', text)
        self.assertFalse('Kendo' in text, 'LICENSE regained the Kendo UI section; remove it again (docs/upstream-sync.md)')

    def test_staged_frontend_ships_no_hosted_files(self):
        spec = importlib.util.spec_from_file_location('build_frontend', ROOT/'tools/build_frontend.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as work:
            database, output = Path(work)/'database', Path(work)/'web'
            (database/'db').mkdir(parents=True)
            (database/'db/ranges.js').write_text('', encoding='utf-8')
            module.build(output, database)  # raises ValueError when hosted code is staged
            staged = {path.relative_to(output).as_posix() for path in output.rglob('*') if path.is_file()}
        for name in ('details.html', 'cockpit-shim.js', 'ads.txt','leaderboard/index.html', 'libs/classic-silver.css',
                     'libs/font-icons/index.css'):
            self.assertNotIn(name, staged)
