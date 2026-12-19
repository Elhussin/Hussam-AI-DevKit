"""Explicit local path mapping. Never move project files or guess by basename."""
from datetime import datetime, timezone
import os
from pathlib import Path
import shutil
import tempfile
import hub
import identity


def audit(file):
    roots = hub.registry(file)
    for root in roots:
        label = "OK" if (root/".git").exists() else "CHECK"
        print(label, root)
    if not roots:
        print("No registered projects")


def migrate(file, source, target, apply=False):
    if not target or not source.is_absolute() or not target.is_absolute():
        raise ValueError("Use two absolute paths")
    if file.name != "projects.json" or not file.is_file():
        raise ValueError("Expected an existing projects.json")
    old = source.resolve()
    new = hub.project(target)
    roots = hub.registry(file)
    if old == new or old not in roots:
        raise ValueError("Select a different registered source")
    if (old/".git").exists():
        raise ValueError("Source still exists. Move it first or register the copy separately.")
    doc = hub.kit.read(file)
    identity.rebind(doc, old, new)
    src, dst = hub.folder(old), hub.folder(new)
    if src.is_symlink() or dst.is_symlink() or dst.exists():
        raise ValueError("Destination already has history. No automatic merge.")
    if src.exists() and (not src.is_dir() or any(p.is_symlink() for p in src.rglob("*"))):
        raise ValueError("Invalid local history folder")
    snaps = list((src/"backups").glob("*.json"))
    for p in snaps:
        if Path(hub.kit.read(p)["root"]) != old:
            raise ValueError("Snapshot belongs to another project")
    if snaps and not (new/hub.kit.LOCK).is_file():
        raise ValueError("Missing .hussam/managed.json. Check the moved folder and hidden files.")
    print("FROM",old,"\nTO",new,"\nSnapshots",len(snaps),"Activity",(src/"activity.json").exists())
    print("Check the target identity before applying. No repository files will change.")
    if not apply:
        return
    identity.assign(doc,new)
    doc["projects"] = list(dict.fromkeys(str(new if p==old else p) for p in roots))
    archive = hub.STATE/"registry-history"/datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f.json")
    hub.atomic(archive,file.read_bytes())
    if src.exists():
        with tempfile.TemporaryDirectory(dir=hub.STATE) as temp:
            stage = Path(temp)/"history"
            shutil.copytree(src,stage)
            for p in (stage/"backups").glob("*.json"):
                data = hub.kit.read(p)
                data["root"] = str(new)
                hub.save(p,data)
            if dst.exists():
                raise ValueError("Destination history changed")
            os.rename(stage,dst)
    try:
        hub.save(file,doc)
    except OSError:
        if src.exists():
            os.rename(dst,archive.with_suffix(".pending"))
        raise
    if src.exists():
        os.rename(src, archive.with_suffix(".history"))
    print("Registry backup:",archive)
