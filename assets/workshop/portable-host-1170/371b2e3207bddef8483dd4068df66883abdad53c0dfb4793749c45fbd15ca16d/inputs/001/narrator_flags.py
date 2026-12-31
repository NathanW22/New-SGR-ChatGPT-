#!/usr/bin/env python3
"""Narrator flags: validator + local-first reference tooling (SGR).

Contract: docs/narrator-flags.md, fixture test/fixtures/narrator_flags.json.

The narrator complies with engine results in prose and may attach an
optional ``flags`` list when it disagrees. Flags are stored locally in an
append-only sidecar (``gamesave/narrator_flags.jsonl``), never resent in
narrator context, and leave the machine only through a user-triggered
export that this tool writes to a local file. This tool performs no
network access and never uploads anything.

Usage:
  narrator_flags.py check [fixture.json]
  narrator_flags.py append --save GAMESAVE --json '{"flag": {...},
      "turn": N, "day": N, "revision": N, "version": "1.12.1+29"}'
  narrator_flags.py count --save GAMESAVE
  narrator_flags.py compact --save GAMESAVE
  narrator_flags.py export --save GAMESAVE --out-prefix PATH
      [--redact TERM ...]   # writes PATH.json + PATH.md locally
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

CATEGORIES = {
    "formula": "formula/result dispute",
    "lore": "lore/canon conflict",
    "state": "state inconsistency",
    "choice": "choice quality",
    "missing": "missing data",
    "tone": "tone/voice",
    "other": "other",
}
SEVERITIES = ["low", "med", "high"]
SEV_RANK = {s: i for i, s in enumerate(SEVERITIES)}
MAX_PER_TURN = 2
FIELD_CAPS = {"engine": 120, "expect": 120, "why": 160}
MAX_FLAG_CHARS = 512
MAX_STORE_LINES = 500
MAX_STORE_BYTES = 256 * 1024
MAX_AGGREGATES = 200
MAX_EXPORT = 50
STORE_NAME = "narrator_flags.jsonl"
STATUSES = ["new", "confirmed", "wontfix", "fixed"]
LOC_RE = re.compile(r"^LOC\d{3}$")
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9:_-]{0,39}$")
VERSION_RE = re.compile(r"^\d+\.\d+\.\d+(\+\d+)?$")
EMISSION_KEYS = {"cat", "sev", "engine", "expect", "why", "refs"}
REF_KEYS = {"loc", "npc", "mission"}
# Only these aggregate fields may ever leave the machine in an export.
EXPORT_FIELDS = ["id", "fp", "cat", "sev", "engine", "expect", "why",
                 "refs", "count", "first_seen", "last_seen"]


class FlagError(ValueError):
    pass


def _norm(text):
    return " ".join(str(text).lower().split()).strip(" .")


def fingerprint(flag):
    refs = flag.get("refs") or {}
    basis = [flag["cat"], _norm(flag["engine"]), _norm(flag["expect"]),
             refs.get("loc") or "", sorted(refs.get("npc") or []),
             refs.get("mission") or ""]
    return hashlib.sha256(
        json.dumps(basis, ensure_ascii=False).encode()).hexdigest()[:16]


def sanitize_flag(raw):
    """Return (clean_flag, None) or (None, drop_reason). Never raises."""
    if not isinstance(raw, dict):
        return None, "not_an_object"
    if set(raw) - EMISSION_KEYS:
        return None, "unknown_keys"
    if not isinstance(raw.get("cat"), str) or raw["cat"] not in CATEGORIES:
        return None, "bad_category"
    if raw.get("sev") not in SEVERITIES:
        return None, "bad_severity"
    flag = {"cat": raw["cat"], "sev": raw["sev"]}
    for field in ("engine", "expect", "why"):
        value = raw.get(field)
        if not isinstance(value, str) or not value.strip():
            return None, f"missing_{field}"
        value = " ".join(value.split())
        if len(value) > FIELD_CAPS[field]:
            if field != "why":
                return None, f"{field}_too_long"
            value = value[:FIELD_CAPS[field] - 1].rstrip() + "…"
        flag[field] = value
    refs = raw.get("refs", {})
    if not isinstance(refs, dict) or set(refs) - REF_KEYS:
        return None, "bad_refs"
    clean_refs = {}
    if refs.get("loc") is not None:
        if not isinstance(refs["loc"], str) or not LOC_RE.match(refs["loc"]):
            return None, "bad_loc_ref"
        clean_refs["loc"] = refs["loc"]
    if refs.get("npc") is not None:
        npc = refs["npc"]
        if (not isinstance(npc, list) or len(npc) > 4
                or any(not isinstance(n, str) or not ID_RE.match(n)
                       for n in npc)):
            return None, "bad_npc_refs"
        if npc:
            clean_refs["npc"] = sorted(set(npc))
    if refs.get("mission") is not None:
        if not isinstance(refs["mission"], str) \
                or not ID_RE.match(refs["mission"]):
            return None, "bad_mission_ref"
        clean_refs["mission"] = refs["mission"]
    if clean_refs:
        flag["refs"] = clean_refs
    if len(json.dumps(flag, ensure_ascii=False)) > MAX_FLAG_CHARS:
        return None, "flag_too_large"
    return flag, None


def sanitize_emission(raw):
    """Validate a narrator ``flags`` value.

    Returns (kept, dropped) where dropped is [{index, reason}]. Malformed
    flags are dropped individually; this never fails the scene. At most
    MAX_PER_TURN flags survive, highest severity first, then emission
    order; same-turn duplicates of one fingerprint collapse to one.
    """
    if raw is None:
        return [], []
    if not isinstance(raw, list):
        return [], [{"index": None, "reason": "flags_not_a_list"}]
    kept, dropped, seen = [], [], set()
    for index, item in enumerate(raw):
        flag, reason = sanitize_flag(item)
        if flag is None:
            dropped.append({"index": index, "reason": reason})
            continue
        fp = fingerprint(flag)
        if fp in seen:
            dropped.append({"index": index, "reason": "duplicate_in_turn"})
            continue
        seen.add(fp)
        kept.append((index, flag))
    kept.sort(key=lambda pair: (-SEV_RANK[pair[1]["sev"]], pair[0]))
    for index, _flag in kept[MAX_PER_TURN:]:
        dropped.append({"index": index, "reason": "over_turn_cap"})
    return [flag for _i, flag in kept[:MAX_PER_TURN]], \
        sorted(dropped, key=lambda d: (d["index"] is None, d["index"]))


def stamp(flag, *, turn, day, revision, version):
    """Engine-stamp a sanitized flag into a stored occurrence record.

    Turn/day/revision/version come from the engine, never from the AI, so
    a flag cannot forge its provenance.
    """
    for name, value in (("turn", turn), ("day", day), ("revision", revision)):
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise FlagError(f"{name} must be a non-negative integer")
    if not isinstance(version, str) or not VERSION_RE.match(version):
        raise FlagError("version must look like 1.12.1 or 1.12.1+29")
    fp = fingerprint(flag)
    return {"v": 1, "id": f"FLG-{fp[:12]}", "fp": fp, **flag,
            "turn": turn, "day": day, "revision": revision,
            "version": version}


def _seen_of(occ):
    return {"turn": occ["turn"], "day": occ["day"],
            "revision": occ["revision"], "version": occ["version"]}


def aggregate(occurrences):
    """Dedupe occurrences by fingerprint into counted aggregates."""
    by_fp = {}
    for occ in occurrences:
        agg = by_fp.get(occ["fp"])
        if agg is None:
            agg = {k: occ[k] for k in
                   ("id", "fp", "cat", "sev", "engine", "expect", "why")}
            if occ.get("refs"):
                agg["refs"] = occ["refs"]
            agg.update(count=0, first_seen=_seen_of(occ),
                       last_seen=_seen_of(occ), status="new")
            by_fp[occ["fp"]] = agg
        agg["count"] += occ.get("count", 1)
        if SEV_RANK[occ["sev"]] > SEV_RANK[agg["sev"]]:
            agg["sev"] = occ["sev"]
        seen = _seen_of(occ)
        if (seen["turn"], seen["revision"]) < \
                (agg["first_seen"]["turn"], agg["first_seen"]["revision"]):
            agg["first_seen"] = seen
        last = occ.get("last_seen") or seen
        if (last["turn"], last["revision"]) >= \
                (agg["last_seen"]["turn"], agg["last_seen"]["revision"]):
            agg["last_seen"] = last
    return sorted(by_fp.values(),
                  key=lambda a: (-SEV_RANK[a["sev"]], -a["count"],
                                 -a["last_seen"]["turn"], a["fp"]))


def read_store(path):
    """Read occurrence/aggregate lines; corrupt lines are skipped, counted."""
    occurrences, corrupt = [], 0
    if not Path(path).exists():
        return occurrences, corrupt
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
            if row.get("meta"):
                continue
            flag, reason = sanitize_flag(
                {k: row[k] for k in EMISSION_KEYS if k in row})
            if flag is None or row.get("fp") != fingerprint(flag):
                raise FlagError(reason or "fingerprint mismatch")
            occ = stamp(flag, turn=row["turn"], day=row["day"],
                        revision=row["revision"], version=row["version"])
            if row.get("agg"):
                occ["count"] = row["count"]
                occ["last_seen"] = row["last_seen"]
            occurrences.append(occ)
        except (ValueError, KeyError, TypeError, AttributeError):
            corrupt += 1
    return occurrences, corrupt


def append_flags(save_dir, flags, *, turn, day, revision, version):
    """Append sanitized flags to the save sidecar; compact when over cap."""
    save = Path(save_dir)
    if not save.is_dir():
        raise FlagError(f"save directory does not exist: {save}")
    store = save / STORE_NAME
    rows = [stamp(f, turn=turn, day=day, revision=revision, version=version)
            for f in flags]
    with store.open("a", encoding="utf-8") as fh:
        for row in rows:
            fh.write(json.dumps(row, ensure_ascii=False,
                                sort_keys=True) + "\n")
    stats = {"appended": len(rows), "compacted": False}
    if store.stat().st_size > MAX_STORE_BYTES or \
            len(store.read_text(encoding="utf-8").splitlines()) \
            > MAX_STORE_LINES:
        stats.update(compact_store(store))
        stats["compacted"] = True
    return stats


def compact_store(store, max_aggregates=MAX_AGGREGATES):
    """Rewrite the log as capped aggregate lines (rotation)."""
    occurrences, corrupt = read_store(store)
    aggregates = aggregate(occurrences)
    kept, dropped = aggregates[:max_aggregates], aggregates[max_aggregates:]
    lines = [json.dumps({"meta": True, "kind": "narrator_flags_compaction",
                         "dropped_aggregates": len(dropped),
                         "corrupt_lines_dropped": corrupt},
                        sort_keys=True)]
    for agg in kept:
        row = {k: agg[k] for k in EXPORT_FIELDS if k in agg}
        row.update(v=1, agg=True, turn=agg["first_seen"]["turn"],
                   day=agg["first_seen"]["day"],
                   revision=agg["first_seen"]["revision"],
                   version=agg["first_seen"]["version"])
        lines.append(json.dumps(row, ensure_ascii=False, sort_keys=True))
    tmp = Path(str(store) + ".tmp")
    tmp.write_text("\n".join(lines) + "\n", encoding="utf-8")
    tmp.replace(store)
    return {"aggregates_kept": len(kept),
            "aggregates_dropped": len(dropped),
            "corrupt_lines_dropped": corrupt}


def _redact(value, terms):
    if isinstance(value, str):
        for term in terms:
            if term:
                value = re.sub(re.escape(term), "[redacted]", value,
                               flags=re.IGNORECASE)
        return value
    if isinstance(value, list):
        return [_redact(v, terms) for v in value]
    if isinstance(value, dict):
        return {k: _redact(v, terms) for k, v in value.items()}
    return value


def export_batch(aggregates, redact_terms=(), max_flags=MAX_EXPORT):
    """Build a privacy-stripped, GitHub-ready batch from aggregates.

    Allowlist only: any field outside EXPORT_FIELDS (prose, player name,
    action text, paths, endpoints, wall-clock times) is dropped, and
    caller-supplied redact terms (e.g. the PC's name) are scrubbed from
    the remaining free text. Triage fields start at status ``new``.
    """
    flags = []
    for agg in aggregates[:max_flags]:
        flag = {k: agg[k] for k in EXPORT_FIELDS if k in agg}
        flag.update(status="new", linked_version=None, issue=None,
                    resolution=None)
        flags.append(_redact(flag, list(redact_terms)))
    versions = sorted({f[s]["version"] for f in flags
                       for s in ("first_seen", "last_seen")})
    return {"schema": 1, "kind": "narrator_flag_batch",
            "game_versions": versions, "flag_count": len(flags),
            "flags": flags}


def issue_markdown(batch):
    lines = [
        "## Narrator flags batch",
        "",
        f"{batch['flag_count']} flag(s) from game version(s) "
        f"{', '.join(batch['game_versions']) or 'unknown'}. "
        "Exported by the player from a local save; review before posting "
        "— rationale text may quote scene details.",
        "",
        "| ID | Category | Severity | Count | First–last turn | Status |",
        "|---|---|---|---|---|---|",
    ]
    for f in batch["flags"]:
        lines.append(
            f"| {f['id']} | {CATEGORIES[f['cat']]} | {f['sev']} | "
            f"{f['count']} | {f['first_seen']['turn']}–"
            f"{f['last_seen']['turn']} | {f['status']} |")
    for f in batch["flags"]:
        refs = f.get("refs") or {}
        ref_text = ", ".join(
            [refs["loc"]] if refs.get("loc") else []
            + list(refs.get("npc") or [])
            + ([refs["mission"]] if refs.get("mission") else [])) or "—"
        lines += [
            "", f"### {f['id']} · {CATEGORIES[f['cat']]} · {f['sev']}",
            "", f"- Engine result: {f['engine']}",
            f"- AI expectation: {f['expect']}",
            f"- Rationale: {f['why']}",
            f"- Refs: {ref_text}",
            f"- Seen {f['count']}×, turns {f['first_seen']['turn']}–"
            f"{f['last_seen']['turn']}, versions "
            f"{f['first_seen']['version']}–{f['last_seen']['version']}",
            "- Triage: status `new` → `confirmed` / `wontfix` / `fixed`; "
            "record linked version and resolution in the batch JSON.",
        ]
    lines += ["", "Triage per docs/narrator-flags.md: confirmed flags "
              "become a validator check or regression fixture naming the "
              "flag ID; wontfix needs a recorded rationale; fixed is "
              "stamped with the shipping version."]
    return "\n".join(lines) + "\n"


def check_fixture(fixture):
    """Validate the contract fixture; return a list of error strings."""
    errors = []

    def err(msg):
        errors.append(msg)

    if fixture.get("schema") != 1 or \
            fixture.get("kind") != "narrator_flags_contract":
        err("fixture schema/kind mismatch")
    emission = fixture.get("emission") or {}
    if emission.get("max_per_turn") != MAX_PER_TURN:
        err("emission.max_per_turn drifted from validator")
    if emission.get("categories") != CATEGORIES:
        err("emission.categories drifted from validator")
    if emission.get("severities") != SEVERITIES:
        err("emission.severities drifted from validator")
    if emission.get("field_caps") != FIELD_CAPS:
        err("emission.field_caps drifted from validator")
    policy = emission.get("policy_text") or ""
    for phrase in ("binding", "flags", "never argue", "never override"):
        if phrase not in policy.lower():
            err(f"policy_text missing {phrase!r}")
    if len(policy) > 600:
        err("policy_text over 600-char budget")

    examples = fixture.get("examples") or []
    cats = {e.get("flag", {}).get("cat") for e in examples}
    if cats != set(CATEGORIES):
        err(f"examples must cover every category, got {sorted(cats)}")
    for example in examples:
        kept, dropped = sanitize_emission([example["flag"]])
        if dropped or len(kept) != 1:
            err(f"example {example.get('name')} not clean: {dropped}")
            continue
        occ = stamp(kept[0], **example["stamp"])
        if occ["fp"] != example["expect_fp"] or occ["id"] != example["expect_id"]:
            err(f"example {example.get('name')} fingerprint drift")

    for case in fixture.get("emission_cases") or []:
        kept, dropped = sanitize_emission(case["input"])
        if len(kept) != case["expect_kept"]:
            err(f"emission case {case['name']}: kept {len(kept)} "
                f"!= {case['expect_kept']}")
        reasons = [d["reason"] for d in dropped]
        if reasons != case["expect_drop_reasons"]:
            err(f"emission case {case['name']}: drops {reasons} "
                f"!= {case['expect_drop_reasons']}")

    dedupe = fixture.get("dedupe_case") or {}
    occurrences = []
    for raw in dedupe.get("occurrences") or []:
        kept, dropped = sanitize_emission([raw["flag"]])
        if dropped:
            err(f"dedupe occurrence dropped: {dropped}")
            continue
        occurrences.append(stamp(kept[0], **raw["stamp"]))
    aggregates = aggregate(occurrences)
    expect = dedupe.get("expect") or {}
    if len(aggregates) != expect.get("aggregates"):
        err("dedupe aggregate count mismatch")
    elif aggregates:
        top = aggregates[0]
        for key in ("count", "sev"):
            if top[key] != expect.get(key):
                err(f"dedupe {key} {top[key]} != {expect.get(key)}")
        if top["first_seen"]["turn"] != expect.get("first_turn") or \
                top["last_seen"]["turn"] != expect.get("last_turn"):
            err("dedupe first/last turn mismatch")

    cap = fixture.get("cap_case") or {}
    if cap.get("max_store_lines") != MAX_STORE_LINES or \
            cap.get("max_store_bytes") != MAX_STORE_BYTES or \
            cap.get("max_aggregates") != MAX_AGGREGATES or \
            cap.get("max_export") != MAX_EXPORT:
        err("cap_case drifted from validator constants")

    export = fixture.get("export_case") or {}
    batch = export_batch(export.get("aggregates") or [],
                         redact_terms=export.get("redact") or [])
    blob = json.dumps(batch, ensure_ascii=False)
    for absent in export.get("expect_absent") or []:
        if absent in blob:
            err(f"export leaked {absent!r}")
    for present in export.get("expect_present") or []:
        if present not in blob:
            err(f"export missing {present!r}")
    markdown = issue_markdown(batch)
    for absent in export.get("expect_absent") or []:
        if absent in markdown:
            err(f"issue markdown leaked {absent!r}")
    for flag in batch["flags"]:
        if flag["status"] not in STATUSES or \
                flag["linked_version"] is not None:
            err("export triage fields not initialised")
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("check")
    p.add_argument("fixture", nargs="?",
                   default="test/fixtures/narrator_flags.json")
    p = sub.add_parser("append")
    p.add_argument("--save", required=True)
    p.add_argument("--json", required=True)
    for name in ("count", "compact"):
        p = sub.add_parser(name)
        p.add_argument("--save", required=True)
    p = sub.add_parser("export")
    p.add_argument("--save", required=True)
    p.add_argument("--out-prefix", required=True)
    p.add_argument("--redact", action="append", default=[])
    args = parser.parse_args(argv)

    if args.command == "check":
        fixture = json.loads(Path(args.fixture).read_text(encoding="utf-8"))
        errors = check_fixture(fixture)
        for error in errors:
            print(f"ERROR {error}")
        print(f"narrator_flags fixture: {len(errors)} error(s)")
        return 1 if errors else 0
    store = Path(args.save) / STORE_NAME
    if args.command == "append":
        payload = json.loads(args.json)
        kept, dropped = sanitize_emission(
            payload["flags"] if "flags" in payload else [payload["flag"]])
        stats = append_flags(args.save, kept, turn=payload["turn"],
                             day=payload["day"],
                             revision=payload["revision"],
                             version=payload["version"])
        print(json.dumps({**stats, "dropped": dropped}))
        return 0
    if args.command == "count":
        occurrences, corrupt = read_store(store)
        print(json.dumps({"occurrences": len(occurrences),
                          "open_flags": len(aggregate(occurrences)),
                          "corrupt_lines": corrupt}))
        return 0
    if args.command == "compact":
        print(json.dumps(compact_store(store)))
        return 0
    if args.command == "export":
        occurrences, _corrupt = read_store(store)
        batch = export_batch(aggregate(occurrences),
                             redact_terms=args.redact)
        json_path = Path(args.out_prefix + ".json")
        md_path = Path(args.out_prefix + ".md")
        json_path.write_text(
            json.dumps(batch, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8")
        md_path.write_text(issue_markdown(batch), encoding="utf-8")
        print(json.dumps({"exported": batch["flag_count"],
                          "json": str(json_path),
                          "markdown": str(md_path),
                          "note": "local files only; review before "
                                  "posting anywhere"}))
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
