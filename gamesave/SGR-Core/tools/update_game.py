#!/usr/bin/env python3
"""SGR host update. Run from a trusted, unpacked release outside the save."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sqlite3
import stat
import subprocess
import tempfile
import uuid
import zipfile

VERSION = "1.21.0"
MANIFEST = "sgr-update.json"
CORE = "SGR-Core"
RESUME = "SGR-RESUME.json"
from workshop_archive import MAX_BYTES as LIMIT, MAX_MEMBERS, expand


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def files(root):
    result = {}
    for p in root.rglob("*"):
        require(not p.is_symlink(), f"Linked save path requires review: {p.name}")
        if p.is_dir():
            continue
        require(p.is_file(), "Unexpected save entry")
        with p.open("rb") as f:
            result[p.relative_to(root).as_posix()] = hashlib.file_digest(f, "sha256").hexdigest()
    return result


def release(archive):
    """Accept a single fully indexed foundation. No code is run from the ZIP."""
    data, seen = {}, set()
    with zipfile.ZipFile(archive) as z:
        members = z.infolist()
        # A complete game can update a different campaign. Never import its save.
        if 'START-HERE.md' in z.namelist() and 'gamesave/SGR-Core/sgr-update.json' in z.namelist():
            prefix='gamesave/SGR-Core/'
            members=[item for item in members if item.filename.startswith(prefix)]
        else:
            prefix=''
        require(len(members) <= MAX_MEMBERS and sum(i.file_size for i in members) <= LIMIT,
                "Release exceeds the supported package size")
        for i in members:
            n = i.filename[len(prefix):]
            parts = n.split("/")
            require(all(re.fullmatch(r"[A-Za-z0-9_.+-]+", s) and s not in (".", "..")
                        and not s.endswith(".") and s.split(".")[0].upper() not in
                        {"CON", "PRN", "AUX", "NUL", *(f"COM{k}" for k in range(1,10)),
                         *(f"LPT{k}" for k in range(1,10))} for s in parts)
                    and n.lower() not in seen
                    and stat.S_IFMT(i.external_attr >> 16) in (0,stat.S_IFREG),
                    f"Unsupported or duplicate archive path: {n}")
            require(not n.lower().endswith((".sqlite",".db",".sqlite3",".env",".jks")) and
                    parts[0].lower() not in ("saves","savegame","core_snapshot","backups"),
                    "Save content cannot be shipped as game code")
            seen.add(n.lower())
            data[n] = z.read(i)
    manifest = json.loads(data[MANIFEST])
    require(manifest["game"] == "star_gate_runner" and manifest["protocol"] == 1 and
            manifest["version"] == VERSION and manifest["sqlite"] == 3,
            "Use the trusted updater matching this release")
    expand(data,manifest)
    require(manifest["files"] == {n:digest(b) for n,b in data.items() if n != MANIFEST},
            "File list or checksum mismatch")
    require({"lib/store.dart","lib/core/gate.dart","tools/update_game.py","tools/ambitions.py","AGENTS.md",
             "assets/seed.json","assets/gear_registry.json","assets/gate_loot_pools.json","docs/SGR-AI-Generator-Guide.md","pubspec.yaml",
             "tools/verify_update.dart","tools/social.py","tools/consequences.py","tools/regions.py","tools/journeys.py","tools/spotlight.py","tools/capabilities.py",f"docs/engine/{VERSION}.json","lib/core/social.dart","tools/progression.py","lib/core/progression.dart","lib/core/faction_ledger.dart","lib/core/flight.dart","tools/flight.py","tools/factions.py","tools/corellia.py","tools/intel.py","tools/casebook.py","assets/intel_cases.json","tools/faction_gear.py","tools/faction_names.json","docs/SKILLS.md","UPDATE-GAME.md"} <= data.keys(), "Incomplete update")
    require(f"version: {VERSION}+" in data["pubspec.yaml"].decode(), "Version mismatch")
    return data


def verify_runtime(data, payload):
    # Use only the operator's local Dart verifier, matched to the incoming build.
    root = Path(__file__).resolve().parents[1]
    from local_host import command
    for n, b in data.items():
        if n.startswith("lib/core/") or n == "tools/verify_update.dart":
            require((root/n).read_bytes() == b, "Verifier and update are different builds")
    p = subprocess.run(command("verify_update"),
                       input=json.dumps(payload), text=True, capture_output=True, timeout=90)
    require(p.returncode == 0, "Gate or Dispatch did not pass native replay. Save unchanged.")
    return json.loads(p.stdout)


def clock(day, turn):
    require(type(day) is int and day >= 1 and type(turn) is int and turn >= 0,
            "Invalid campaign clock")
    return {"day":day, "turn":turn}


def rebuild_sqlite(root, data, fixes):
    path = root/"universe.sqlite"
    seed = json.loads(data["assets/seed.json"])
    places = {r["location_id"] for r in seed["locations"]}
    db = sqlite3.connect(path, timeout=1)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA trusted_schema=OFF")
        require(db.execute("PRAGMA integrity_check").fetchone()[0]=="ok", "Damaged SQLite file")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        require(version in (1,2,3), "Unknown SQLite schema. No downgrade attempted.")
        db.execute("BEGIN IMMEDIATE")
        require(not db.execute("SELECT 1 FROM sqlite_master WHERE type='trigger'").fetchone(),
                "Custom triggers require review")
        for table in ("generated_npcs", "generated_gates"):
            db.execute(f"CREATE TABLE IF NOT EXISTS {table}(id TEXT PRIMARY KEY,location_id TEXT NOT NULL,profile TEXT NOT NULL)")
        db.execute("CREATE INDEX IF NOT EXISTS gate_sites ON generated_gates(location_id)")
        db.execute("CREATE INDEX IF NOT EXISTS sgr_scene_index ON events(kind,id)")
        db.execute("PRAGMA user_version=3")
        if version < 3:
            fixes.append(f"Migrated SQLite schema {version} to 3")
        rows = db.execute("SELECT * FROM world").fetchall()
        require(len(rows)==1 and rows[0]["id"]==1, "Ambiguous world")
        w = rows[0]
        summary = clock(w["day"], w["turn"])
        active = w["active"]
        people = {row["id"]:row for row in db.execute("SELECT id,alive,profile FROM characters")}
        require(active is None or (active in people and people[active]["alive"]==1),
                "Active PC is missing or deceased")
        for row in people.values():
            require(isinstance(json.loads(row["profile"]),dict), "Malformed character")
        latest, spawned = None, set()
        for event in db.execute("SELECT * FROM events ORDER BY id"):
            require(event["turn"]<=w["turn"] and event["day"]<=w["day"], "Event ahead of world clock")
            body = json.loads(event["payload"])
            if event["kind"]=="scene":
                require(body["character"] in people, "Orphan scene")
                spawned.update(body.get("spawned",[]))
                if body["character"]==active:
                    latest = body["scene"]
        if latest:
            require(latest["locationId"] in places, "Current scene location has no mapping")
            choices = latest["choices"]
            require(isinstance(choices,list) and len(choices)==6 and
                    all(isinstance(c,str) and c.strip() for c in choices) and
                    len({c.strip().lower() for c in choices})==6, "Invalid current scene choices")
        summary.update(active=active, location=latest["locationId"] if latest else None,
                       objective=latest.get("objective") if latest else None)
        gates, ids = [], set()
        for table in ("generated_npcs","generated_gates"):
            for row in db.execute(f"SELECT * FROM {table}").fetchall():
                key, loc = row["id"], row["location_id"]
                require(loc in places and key not in ids, "Unmapped location or duplicate ID")
                ids.add(key)
                obj = json.loads(row["profile"])
                require(isinstance(obj,dict), "Malformed profile")
                changed = False
                for field, value in (("id",key),("locationId",loc)):
                    if field not in obj or obj[field] in (None,""):
                        obj[field] = value
                        changed = True
                        fixes.append(f"Recovered {key}.{field} from its row")
                    require(obj[field]==value, "Conflicting stored identity or location")
                if changed:
                    db.execute(f"UPDATE {table} SET profile=? WHERE id=?", (json.dumps(obj),key))
                if table=="generated_gates":
                    gates.append(obj)
        require(spawned <= ids, "An event references a missing NPC or Gate")
        dispatch = None
        if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='dispatch'").fetchone():
            item = db.execute("SELECT data FROM dispatch WHERE id=1").fetchone()
            if item:
                dispatch = json.loads(item[0])
        if gates or dispatch is not None:
            checked = verify_runtime(data, {"gates":gates,"dispatch":dispatch})
            for g in checked["repaired"]:
                db.execute("UPDATE generated_gates SET profile=? WHERE id=?", (json.dumps(g),g["id"]))
            fixes.extend(checked["changes"])
            summary["dispatch"] = checked.get("dispatch")
        summary["openGates"] = [{"id":g["id"], "status":g["status"],"room":g["currentRoom"]+1}
                                for g in gates if g["status"]!="cleared"]
        summary["npcCount"] = len(ids)-len(gates)
        require(not db.execute("PRAGMA foreign_key_check").fetchall(), "Broken references")
        db.execute("REINDEX")
        db.commit()
        require(db.execute("PRAGMA integrity_check").fetchone()[0]=="ok", "Rebuild failed")
        return summary
    finally:
        db.close()


def rebuild_folder(base, fixes):
    if not (base/'campaign_state.json').exists() and (
            (base/'campaign_previous.json').exists() or (base/'appearance.json').exists()
            or (base/'world_sim.json').exists()):
        raise ValueError('Authoritative campaign snapshot missing')
    if (base/"campaign_state.json").exists():
        from campaign_save import load
        from recovery import idle,projection_issues
        idle(base)
        snapshot = load(base)
        from asset_bridge import campaign_assets
        for _ in campaign_assets(base):
            pass
        require(not (base/'pending_save_flush.json').exists() or read(base/'pending_save_flush.json')==[], 'Pending campaign writes')
        if (base/'ui/ui_state.json').exists():
            from ui_edit import load as load_ui
            load_ui(base/'ui')
        from backfill import migrate, review
        from campaign_save import atomic, project, encode
        snapshot, additions = migrate(snapshot)
        if additions:
            atomic(base/"campaign_state.json", snapshot)
            require(encode(load(base)) == encode(snapshot), "Backfill verification failed")
            fixes.extend(additions)
        stale_keys=projection_issues(base,snapshot)
        if stale_keys:
            project(base,snapshot)
            fixes.append("Rebuilt projections from verified snapshot: "+", ".join(stale_keys))
    current, context = read(base/"clock_state.json"), read(base/"context_pack.json")
    state = clock(current["day"],current["turn"])
    require(all(context.get(k)==v for k,v in state.items()), "Conflicting clock and story. Keep branches separate.")
    if (base/"pending_save_flush.json").exists():
        require(not read(base/"pending_save_flush.json"), "Pending game writes. Finish the save first.")
    if (base/"campaign_state.json").exists():
        state["profileReview"] = review(snapshot["records"])
        state["campaignDigest"] = snapshot["sha256"]
        state["localTime"] = current.get("local_time")
    state["location"] = context.get("loc")
    state["openGates"] = []
    if (base/"gate_run.json").exists():
        gate = read(base/"gate_run.json")
        if gate.get("active"):
            require(gate.get("id") and 1<=gate["current_room"]<=gate["rooms_total"],"Invalid active Gate")
            other = context.get("gate")
            if isinstance(other,dict):
                for k in ("id","current_room","rooms_total","active"):
                    require(k not in other or other[k]==gate[k], "Conflicting Gate context")
            state["openGates"].append({"id":gate["id"],"room":gate["current_room"]})
    # CSV is a projection only when the canonical clock and scene agree.
    csvpath = base/"clock.csv"
    if csvpath.exists():
        with csvpath.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        require(len(rows)==1 and {"day","turn"} <= rows[0].keys(), "Unexpected clock CSV format")
        row = rows[0]
        recorded = (int(row["day"]),int(row["turn"]))
        target = (current["day"],current["turn"])
        require(all(x<=y for x,y in zip(recorded,target)), "CSV may be a later branch")
        if recorded != target:
            for k in ("turn","day","o66","band"):
                if k in current and k in row:
                    row[k] = current[k]
            with csvpath.open("w",encoding="utf-8-sig",newline="") as f:
                writer = csv.DictWriter(f,fieldnames=reader.fieldnames)
                writer.writeheader()
                writer.writerow(row)
            fixes.append("Aligned older clock.csv with matching clock and story")
    stale = []
    for filename,key in (("game_brain_state","clock"),("pc_derived_cache","last_refresh_turn"),
                         ("next_scene","turn"),("nearby_snapshot","turn"),("location_dossier","turn"),
                         ("credits_display","turn")):
        path = base/(filename+".json")
        if path.exists():
            obj = read(path)
            value = obj.get(key)
            if isinstance(value,dict):
                value = value.get("turn")
            if value!=current["turn"]:
                stale.append(path.name)
    state["ignoreUntilRefreshed"] = stale
    return state



def rebuild(root, data):
    fixes = []
    folders = [d for d in (root,root/"core_snapshot") if (d/"clock_state.json").is_file() or (d/"campaign_state.json").is_file()]
    sql = (root/"universe.sqlite").is_file()
    require(int(sql)+len(folders)==1, "Select exactly one current SGR save directory")
    if sql:
        summary = rebuild_sqlite(root, data, fixes)
        mode = "sqlite"
    else:
        summary = rebuild_folder(folders[0], fixes)
        mode = "folder"
    return {"format":mode, "checkpoint":summary}, fixes


def identity(source):
    return digest(json.dumps(source, sort_keys=True).encode())


def ensure_idle(root):
    from recovery import idle
    for folder in (root,root/'core_snapshot'):
        if folder.is_dir():
            idle(folder)


def verify_candidate(root,report):
    ensure_idle(root)
    expected=report['checkpoint'].get('campaignDigest')
    if expected:
        from campaign_save import load
        from recovery import projection_issues
        folder=root if (root/'campaign_state.json').exists() else root/'core_snapshot'
        snapshot=load(folder)
        if snapshot['sha256']!=expected or projection_issues(folder,snapshot):
            raise ValueError('Staged records changed before installation')


def journal_path(src):
    return src.with_name('.'+src.name+'.sgr-switch.json')


def begin_switch(src,backup,original,installed):
    # Exclusive publication. A crash cannot expose a half-written transaction.
    marker=journal_path(src)
    with tempfile.TemporaryDirectory(dir=src.parent) as tmp:
        record=Path(tmp)/'receipt'
        from campaign_save import atomic
        atomic(record,dict(schema=1,save=src.name,backup=backup.name,
                           original=identity(original),installed=identity(installed)))
        try:
            os.link(record,marker)
        except FileExistsError:
            raise ValueError('Unfinished campaign switch')
    return marker


def recover_switch(save,check=False):
    """Recover only the recorded switch. Never search for a likely backup by date."""
    src=Path(save).absolute()
    marker=journal_path(src)
    require(marker.is_file() and not marker.is_symlink() and not src.is_symlink(),
            'No trusted recovery marker')
    record=read(marker)
    name=record['backup']
    pattern=re.escape(src.name)+r'\.(?:before-SGR-\d+\.\d+\.\d+|before-restore)-[a-f0-9]{10}'
    require(record['schema']==1 and record['save']==src.name and re.fullmatch(pattern,name),
            'Invalid backup reference')
    backup=src.with_name(name)
    require(not backup.is_symlink(),'Invalid backup reference')
    if src.exists():
        ensure_idle(src)
        fingerprint=identity(files(src))
        if fingerprint==record['installed']:
            status='installation verified'
        elif fingerprint==record['original']:
            status='original intact'
        else:
            raise ValueError('Campaign changed after interrupted switch')
    else:
        require(backup.is_dir() and identity(files(backup))==record['original'],
                'Backup missing or changed')
        ensure_idle(backup)
        status='restore original'
        if not check:
            backup.rename(src)
            require(identity(files(src))==record['original'],'Final verification failed')
            status='original restored'
    if not check:
        marker.unlink()
    return dict(status=status,preview=check)


def update(archive, save, check=False):
    data = release(archive)
    src = Path(save).absolute()
    require(src.is_dir() and not src.is_symlink(), "Existing, local save folder required")
    src = src.resolve()
    require(src.parent!=src and src not in Path(archive).resolve().parents and
            src not in Path(__file__).resolve().parents, "Keep updater and attached ZIP outside the save")
    if journal_path(src).exists() or journal_path(src).is_symlink():
        raise ValueError('Unfinished campaign switch')
    ensure_idle(src)
    original = files(src)
    require(not any(n.endswith(("-wal","-shm","-journal")) for n in original),
            "Close SGR and finish pending database writes first")
    core, stamp = src/CORE,src/RESUME
    release_id = digest(data[MANIFEST])
    previous = None
    if stamp.exists() or core.exists():
        require(stamp.is_file() and core.is_dir(), "Existing untracked update folder requires review")
        previous = read(stamp)
        require(previous.get("owner")=="SGR" and
                tuple(map(int,previous["version"].split(".")))<=tuple(map(int,VERSION.split("."))),
                "Refusing downgrade or unrecognized update record")
        if previous["version"]==VERSION:
            require(previous["release"]==release_id, "Different packages have the same version")
    with tempfile.TemporaryDirectory(dir=src.parent,prefix=".sgr-stage-") as tmp:
        staged = Path(tmp)/"campaign"
        shutil.copytree(src, staged, symlinks=True)
        ensure_idle(staged)
        require(files(staged)==original, "Save changed during staging")
        target = staged/CORE
        if target.exists():
            shutil.rmtree(target)
        for name,content in data.items():
            path = target/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(content)
        expected = {n:digest(b) for n,b in data.items()}
        require(files(target)==expected,"Installed file mismatch")
        report, fixes = rebuild(staged,data)
        # A second independent read must reproduce the same checkpoint with no new repairs.
        verified, more = rebuild(staged,data)
        require(verified==report and not more, "Migration did not converge")
        ensure_idle(src)
        require(files(src)==original, "Save changed. Retry with the game closed.")
        current = {"owner":"SGR","version":VERSION,"release":release_id,**report}
        if previous and all(previous.get(k)==v for k,v in current.items()) and not fixes and files(core)==expected:
            return {"status":"already current",**current}
        if previous and files(core)!=expected and previous["version"]==VERSION:
            fixes.append("Restored changed or missing release files")
        backup = src.with_name(src.name+".before-SGR-"+VERSION+"-"+uuid.uuid4().hex[:10])
        current.update(fixes=fixes,backup=backup.name,backupFingerprint=identity(original))
        write(staged/RESUME,current)
        installed = files(staged)
        verify_candidate(staged,report)
        ensure_idle(src)
        require(files(src)==original, "Save changed. Retry with the game closed.")
        require(files(target)==expected,"Installed file mismatch")
        if check:
            return {"status":"validated only","files":len(data),**report,"fixes":fixes,"version":VERSION}
        marker=begin_switch(src,backup,original,installed)
        try:
            ensure_idle(src)
            src.rename(backup)
            require(files(backup)==original,"Concurrent change detected")
            ensure_idle(backup)
            verify_candidate(staged,report)
            require(files(staged)==installed, "Final verification failed")
            staged.rename(src)
            require(files(src)==installed, "Final verification failed")
        except BaseException:
            if backup.exists() and src.exists() and not staged.exists():
                src.rename(staged)
            if backup.exists() and not src.exists():
                backup.rename(src)
            if src.exists() and not backup.exists():
                marker.unlink()
            raise
        marker.unlink()
        return {"status":"updated","files":len(data),**current}


def rollback(save):
    root = Path(save).absolute()
    if journal_path(root).exists():
        raise ValueError('Unfinished campaign switch')
    require(root.is_dir() and not root.is_symlink(), "Save directory required")
    info = read(root/RESUME)
    name = info["backup"]
    require(info["owner"]=="SGR" and re.fullmatch(re.escape(root.name)+r"\.before-SGR-\d+\.\d+\.\d+-[a-f0-9]{10}",name),
            "Invalid backup reference")
    backup = root.with_name(name)
    require(backup.is_dir() and not backup.is_symlink() and identity(files(backup))==info["backupFingerprint"],
            "Backup missing or changed")
    require(not any(n.endswith(("-wal","-shm","-journal")) for n in files(root)), "Close SGR before restoring")
    ensure_idle(root)
    ensure_idle(backup)
    retained = root.with_name(root.name+".before-restore-"+uuid.uuid4().hex[:10])
    original=files(root)
    marker=begin_switch(root,retained,original,files(backup))
    try:
        root.rename(retained)
        ensure_idle(retained)
        require(files(retained)==original,'Concurrent change detected')
        backup.rename(root)
    except BaseException:
        if retained.exists() and not root.exists():
            retained.rename(root)
        if root.exists() and not retained.exists():
            marker.unlink()
        raise
    marker.unlink()
    return {"status":"restored","laterCopy":retained.name}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--save",type=Path,required=True)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--zip",type=Path)
    group.add_argument("--recover-switch",action="store_true")
    group.add_argument("--rollback",action="store_true")
    parser.add_argument("--check",action="store_true")
    args = parser.parse_args()
    try:
        require(not (args.check and args.rollback),"Rollback cannot be combined with --check")
        if args.recover_switch:
            output=recover_switch(args.save,args.check)
        else:
            output = rollback(args.save) if args.rollback else update(args.zip,args.save,args.check)
    except Exception as exc:
        parser.exit(2, f"Update stopped — {exc}\n")
    print(json.dumps(output,indent=2,ensure_ascii=False))


if __name__=="__main__":
    main()
