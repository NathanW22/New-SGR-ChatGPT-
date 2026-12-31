"""Compact transport for immutable workshop revisions. Installed paths stay unchanged."""
from hashlib import sha256
from pathlib import Path
import os
import re
import tempfile

FORMAT = "shared-sha256-v1"
PREFIX = "assets/workshop/"
MAX_MEMBERS = 9600
MAX_BYTES = 512 * 1024**2
MAX_PATHS = 24000
MAX_INSTALLED = 1024 * 1024**2


def aliases(meta):
    """The first workshop path in lexical order owns that digest's bytes."""
    if 'workshop' not in meta:
        return {}  # Original fully populated archives.
    if meta['workshop'] != FORMAT or len(meta['files']) > MAX_PATHS:
        raise ValueError("Unsupported workshop archive or too many installed files")
    owners, result, seen = {}, {}, set()
    for name, digest in sorted(meta['files'].items()):
        if not name.startswith(PREFIX):
            continue
        parts = name.split('/')
        if (name.lower() in seen or not all(
                re.fullmatch(r"[A-Za-z0-9_.+-]+", part) and not part.endswith(".")
                and not re.fullmatch(r"(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\..*)?",part.upper())
                for part in parts) or not re.fullmatch('[a-f0-9]{64}',digest)):
            raise ValueError("Invalid workshop path or digest")
        seen.add(name.lower())
        source = owners.setdefault(digest, name)
        if source != name:
            result[name] = source
    return result


def check_sizes(sizes, links):
    """Bound physical input and reconstructed bytes independently, including repeats."""
    if not set(links.values()) <= sizes.keys() or links.keys() & sizes.keys():
        raise ValueError("Missing or duplicated workshop payload")
    physical = sum(sizes.values())
    if len(sizes) > MAX_MEMBERS or physical > MAX_BYTES:
        raise ValueError("Release exceeds the supported package size")
    if physical + sum(sizes[source] for source in links.values()) > MAX_INSTALLED:
        raise ValueError("Workshop expansion exceeds installed size limit")


def expand(data, meta):
    links = aliases(meta)
    check_sizes({n:len(b) for n,b in data.items()}, links)
    for name, source in links.items():
        data[name] = data[source]


def restore(core, meta):
    """First launch materializes verified copies. Never overwrite an existing path."""
    core = Path(core)
    links = aliases(meta)
    if not links:
        return
    sizes = {n:(core/n).stat().st_size for n in meta['files'] if n not in links}
    sizes['sgr-update.json'] = (core/'sgr-update.json').stat().st_size
    check_sizes(sizes, links)
    for name, source in links.items():
        target = core / name
        if target.is_symlink() or target.parent.resolve() != target.parent:
            raise ValueError("Linked workshop destination")
        if target.exists():
            continue  # Launcher verifies every path, including existing copies.
        data = (core/source).read_bytes()
        if sha256(data).hexdigest() != meta['files'][name]:
            raise ValueError("Workshop source checksum mismatch")
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
            stage = Path(tmp)/'copy'
            stage.write_bytes(data)
            try:
                os.link(stage, target)
            except FileExistsError:
                pass  # Another launcher won publication. Both verify the result.

