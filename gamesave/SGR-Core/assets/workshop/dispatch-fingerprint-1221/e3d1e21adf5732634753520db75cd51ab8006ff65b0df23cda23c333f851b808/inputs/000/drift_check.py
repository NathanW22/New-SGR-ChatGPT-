"""Drift checker for SGR's three-deep tree and Dispatch fingerprint.

The tree is deliberately three copies deep: the working root, the
pinned gamesave/SGR-Core copy, and the assets/workshop provenance
archive, plus sgr-update.json (the release manifest) and the compiled
SGR-Gate-Dispatch.html. tools/check_integration.py is the strict
release gate (root == core == manifest, byte for byte); it fails on
any unreleased PR by design. This checker is the PR-time complement:
it verifies the invariants that must hold on every branch, and
reports root-vs-release drift as information instead of an error.

Errors (must hold on every branch):
  * Version agreement: pubspec.yaml, lib/core/release.dart, README and
    UPDATE-GAME titles, tools/update_game.py VERSION, and the
    manifest version all name the same release.
  * Pinned-copy integrity: every manifest entry hashes to the file in
    gamesave/SGR-Core, the core copy carries the identical manifest,
    and the core file set is exactly the manifest set plus the
    manifest itself. (Skipped with a note when no core copy exists.)
  * Workshop provenance: every assets/workshop revision's stamp.json
    entries (inputs/source/output) match the archived files' SHA-256
    and size, and no unlisted files hide in a revision beyond the
    derived SKILL.md/annotated copies.
  * Dispatch fingerprint: tools/dispatch_fingerprint.json records the
    SHA-256 of SGR-Gate-Dispatch.html and a fingerprint of its source
    closure (tools/preview/web.dart + page.html and every relative
    import/part they reach in lib/). Editing a closure source without
    rebuilding Dispatch and refreshing the record is an error; so is
    changing the HTML without refreshing the record.

Warnings (reported, not errors): root files that differ from, are
missing from, or are extra to the release manifest — i.e. the
unreleased change set check_integration.py will gate at packaging.
Pass --strict to make warnings errors (release-time use).

Read-only; parses text and hashes bytes, never imports game code.
tools/test_drift_check.py wraps it for CI.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

# (check, key) -> reason, same convention as cross_reference.py.
# Empty today: every invariant above holds without exception. The
# test suite fails if a waiver is added and later stops being used.
WAIVERS = {}

MANIFEST = 'sgr-update.json'
CORE = 'gamesave/SGR-Core'
FINGERPRINT = 'tools/dispatch_fingerprint.json'
DISPATCH = 'SGR-Gate-Dispatch.html'
# Root areas that are not part of the release manifest by design:
# the save (contains the pinned core), derived exports, reference.
UNPACKAGED = ('gamesave/', 'exports/', 'reference/')


class Report:
    def __init__(self):
        self.errors = []    # (check, key, message)
        self.waived = []    # (check, key, message, reason)
        self.warnings = []  # (check, key, message)
        self.skipped = []   # check families absent on this tree

    def error(self, check, key, message):
        reason = WAIVERS.get((check, key))
        if reason:
            self.waived.append((check, key, message, reason))
        else:
            self.errors.append((check, key, message))

    def ok(self):
        return not self.errors


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _read(root, rel):
    path = root / rel
    return path.read_text(encoding='utf-8') if path.exists() else ''


def dispatch_closure(root):
    """Source files compiled into SGR-Gate-Dispatch.html.

    tools/preview/build.py compiles web.dart into page.html; follow
    relative import/export/part directives from both entry points.
    """
    seen, stack = [], ['tools/preview/web.dart', 'tools/preview/page.html']
    while stack:
        rel = stack.pop()
        if rel in seen or not (root / rel).exists():
            continue
        seen.append(rel)
        src = _read(root, rel)
        for target in re.findall(r"(?:import|export|part)\s+'([^']+)'", src):
            if ':' in target:  # dart:/package: — not tree sources
                continue
            joined = Path(rel).parent / target
            parts = []
            for part in joined.parts:
                if part == '..':
                    if parts:
                        parts.pop()
                elif part != '.':
                    parts.append(part)
            stack.append('/'.join(parts))
    return sorted(seen)


def closure_fingerprint(root, sources):
    digest = hashlib.sha256()
    for rel in sources:
        digest.update(rel.encode())
        digest.update(b'\0')
        digest.update(_sha((root / rel).read_bytes()).encode())
        digest.update(b'\n')
    return digest.hexdigest()


def check(root):
    root = Path(root)
    rep = Report()

    # --- version agreement ---------------------------------------------
    versions = {}
    m = re.search(r'^version:\s*(\d+\.\d+\.\d+)\+', _read(root, 'pubspec.yaml'),
                  re.M)
    if m:
        versions['pubspec.yaml'] = m.group(1)
    m = re.search(r"sgrVersion\s*=\s*'(\d+\.\d+\.\d+)'",
                  _read(root, 'lib/core/release.dart'))
    if m:
        versions['lib/core/release.dart'] = m.group(1)
    m = re.search(r'Star Gate Runner · (\d+\.\d+\.\d+)',
                  _read(root, 'README.md'))
    if m:
        versions['README.md'] = m.group(1)
    m = re.search(r'SGR (\d+\.\d+\.\d+) · Update game',
                  _read(root, 'UPDATE-GAME.md'))
    if m:
        versions['UPDATE-GAME.md'] = m.group(1)
    m = re.search(r'^VERSION = "(\d+\.\d+\.\d+)"',
                  _read(root, 'tools/update_game.py'), re.M)
    if m:
        versions['tools/update_game.py'] = m.group(1)
    manifest = {}
    if (root / MANIFEST).exists():
        manifest = json.loads(_read(root, MANIFEST))
        versions[MANIFEST] = manifest.get('version')
    if len(set(versions.values())) > 1:
        rep.error('version.agreement', 'versions',
                  f'version disagreement: {versions}')

    # --- pinned core copy vs manifest ------------------------------------
    core = root / CORE
    manifest_files = manifest.get('files', {})
    if not core.exists():
        rep.skipped.append('pinned core copy (gamesave/SGR-Core absent)')
    elif manifest_files:
        if _read(root, f'{CORE}/{MANIFEST}') != _read(root, MANIFEST):
            rep.error('core.manifest', MANIFEST,
                      'gamesave/SGR-Core manifest differs from root '
                      'manifest')
        core_files = {p.relative_to(core).as_posix()
                      for p in core.rglob('*') if p.is_file()}
        expected = set(manifest_files) | {MANIFEST}
        for rel in sorted(expected - core_files):
            rep.error('core.missing', rel,
                      f'{rel} in manifest but missing from {CORE}')
        for rel in sorted(core_files - expected):
            rep.error('core.extra', rel,
                      f'{rel} in {CORE} but not in the manifest')
        for rel, want in sorted(manifest_files.items()):
            path = core / rel
            if path.exists() and _sha(path.read_bytes()) != want:
                rep.error('core.hash', rel,
                          f'{CORE}/{rel} does not hash to the manifest '
                          f'entry (pinned copy was edited)')

    # --- workshop provenance stamps ---------------------------------------
    workshop = root / 'assets/workshop'
    if not workshop.exists():
        rep.skipped.append('workshop stamps (assets/workshop absent)')
    else:
        for stamp_path in sorted(workshop.rglob('stamp.json')):
            revision = stamp_path.parent
            stamp = json.loads(stamp_path.read_text(encoding='utf-8'))
            listed = set()
            entries = list(stamp.get('inputs', []))
            entries += [stamp.get('source'), stamp.get('output')]
            for entry in entries:
                if not entry:
                    continue
                listed.add(entry['path'])
                path = revision / entry['path']
                if not path.exists():
                    rep.error('workshop.missing',
                              f"{revision.name}/{entry['path']}",
                              f"stamped file {entry['path']} missing "
                              f'from workshop revision {revision.name}')
                    continue
                data = path.read_bytes()
                if _sha(data) != entry['sha256'] \
                        or len(data) != entry['size']:
                    rep.error('workshop.hash',
                              f"{revision.name}/{entry['path']}",
                              f"workshop file {entry['path']} in "
                              f'{revision.name} does not match its '
                              f'stamp (archive was edited)')
            for path in revision.rglob('*'):
                if not path.is_file():
                    continue
                rel = path.relative_to(revision).as_posix()
                if rel in listed or rel == 'stamp.json' \
                        or rel == 'SKILL.md' \
                        or rel.startswith('annotated/'):
                    continue
                rep.error('workshop.unlisted', f'{revision.name}/{rel}',
                          f'unlisted file {rel} in workshop revision '
                          f'{revision.name}')

    # --- Dispatch fingerprint ----------------------------------------------
    record_text = _read(root, FINGERPRINT)
    if not record_text:
        rep.skipped.append('dispatch fingerprint (record absent)')
    else:
        record = json.loads(record_text)
        html = root / DISPATCH
        if not html.exists():
            rep.error('dispatch.missing', DISPATCH,
                      'fingerprint record exists but Dispatch HTML '
                      'is absent')
        elif _sha(html.read_bytes()) != record.get('dispatch_sha256'):
            rep.error('dispatch.hash', DISPATCH,
                      'SGR-Gate-Dispatch.html changed without '
                      'refreshing tools/dispatch_fingerprint.json')
        sources = dispatch_closure(root)
        if sources != record.get('sources'):
            rep.error('dispatch.sources', 'closure',
                      f'Dispatch source closure changed: recorded '
                      f"{record.get('sources')}, now {sources}; "
                      f'rebuild Dispatch and refresh the record')
        elif closure_fingerprint(root, sources) \
                != record.get('closure_fingerprint'):
            rep.error('dispatch.fingerprint', 'closure',
                      'a Dispatch closure source changed without '
                      'rebuilding SGR-Gate-Dispatch.html and '
                      'refreshing tools/dispatch_fingerprint.json')

    # --- root vs release manifest (informational) ---------------------------
    if manifest_files:
        changed, extra = [], []
        for rel, want in sorted(manifest_files.items()):
            path = root / rel
            if not path.exists() or _sha(path.read_bytes()) != want:
                changed.append(rel)
        for path in root.rglob('*'):
            if not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if rel == MANIFEST or rel.startswith(UNPACKAGED) \
                    or rel.startswith(('.git/', 'build/', '.dart_tool/')) \
                    or '/__pycache__/' in rel or rel.endswith('.pyc'):
                continue
            if rel not in manifest_files:
                extra.append(rel)
        for rel in changed:
            rep.warnings.append(
                ('release.drift', rel,
                 f'{rel} differs from the release manifest '
                 f'(unreleased change)'))
        for rel in sorted(extra):
            rep.warnings.append(
                ('release.drift', rel,
                 f'{rel} is not in the release manifest '
                 f'(unreleased addition)'))

    return rep


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    strict = '--strict' in argv
    argv = [a for a in argv if a != '--strict']
    root = Path(argv[0]) if argv else Path(__file__).resolve().parent.parent
    rep = check(root)
    for check_name, key, message in rep.errors:
        print(f'ERROR [{check_name}] {message}')
    for check_name, key, message, reason in rep.waived:
        print(f'WAIVED [{check_name}] {message} -- {reason}')
    for check_name, key, message in rep.warnings:
        print(f'{"ERROR" if strict else "DRIFT"} [{check_name}] {message}')
    for family in rep.skipped:
        print(f'SKIPPED {family}')
    print(f'{len(rep.errors)} error(s), {len(rep.waived)} waived, '
          f'{len(rep.warnings)} unreleased-drift warning(s)')
    return 1 if rep.errors or rep.waived or (strict and rep.warnings) else 0


if __name__ == '__main__':
    raise SystemExit(main())
