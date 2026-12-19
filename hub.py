"""Local project registry, rollback and activity. Python standard library only."""
import argparse
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import uuid

import install as kit

HOME = Path(sys.executable if getattr(sys,"frozen",False) else __file__).resolve().parent
STATE = Path(os.environ.get("HUSSAM_STATE") or HOME / ".devkit").resolve()
REMOTE = "https://github.com/Elhussin/Hussam-AI-DevKit.git"


def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as fp:
        fp.write(data)
    os.replace(fp.name, path)


def save(path, data):
    atomic(path, kit.dump(data).encode())


def project(path):
    root = Path(path).resolve()
    if Path(kit.git(root, "rev-parse", "--show-toplevel").strip()).resolve() != root or root == HOME:
        raise ValueError("Expected a target repo root")
    return root


def folder(root):
    root = Path(root).resolve()
    return STATE / hashlib.sha256(os.fsencode(os.path.normcase(str(root)))).hexdigest()


def registry(path):
    rows = kit.read(path)["projects"] if path.exists() else []
    if not isinstance(rows, list) or not all(isinstance(x,str) and x.strip() for x in rows):
        raise ValueError("Invalid registry")
    return list(dict.fromkeys((path.parent / x).resolve() for x in rows))


def scan(args):
    base = args.path.resolve(strict=True)
    file = args.registry.resolve()
    roots = registry(file)
    before = len(roots)
    for here, dirs, files in os.walk(base):
        p = Path(here)
        if ".git" in dirs or ".git" in files:
            dirs.clear()
            if p != HOME and (p/".git").is_dir() and not (p/".git").is_symlink():
                try:
                    root = project(p)
                except (ValueError, subprocess.CalledProcessError):
                    continue
                if root not in roots:
                    print("+",root)
                    roots.append(root)
        elif len(p.relative_to(base).parts) >= args.depth:
            dirs.clear()
        else:
            dirs[:] = sorted(d for d in dirs if not d.startswith(".") and
                              d not in {"node_modules","vendor","dist","build"} and
                              (p/d).resolve().is_relative_to(base))
    if args.apply:
        if file.name != "projects.json":
            raise ValueError("Use projects.json")
        import identity
        identity.register(file,[r for r in roots if (r/".git").is_dir()],True)
    print("Registered" if args.apply else "Preview",len(roots)-before,"new;",len(roots),"total")


def content(path):
    return path.read_bytes() if path.exists() else None


def checksum(data):
    return None if data is None else hashlib.sha256(data).hexdigest()


def apply_files(root, changes):
    root = Path(root).resolve()
    if not changes:
        return
    entries = {}
    for rel, body in changes.items():
        old = content(kit.safe(root,rel))
        entries[rel] = {"old":None if old is None else base64.b64encode(old).decode(),
                        "new":checksum(body.encode() if body is not None else None)}
    snap = folder(root)/"backups"/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")+"-"+uuid.uuid4().hex[:6]+".json")
    save(snap,dict(root=str(root),entries=entries))
    print("Backup",snap.stem)
    try:
        for rel, body in changes.items():
            target = kit.safe(root,rel)
            if body is None:
                target.unlink()
            else:
                atomic(target,body.encode())
    except OSError:
        rollback(root,True)
        raise


def rollback(root,apply):
    root = Path(root).resolve()
    snaps = sorted((folder(root)/"backups").glob("*.json"))
    if not snaps:
        raise ValueError("No active snapshot")
    snap = snaps[-1]
    data = kit.read(snap)
    if data["root"] != str(root):
        raise ValueError("Wrong project")
    plan = []
    for rel,row in data["entries"].items():
        if rel not in {kit.LOCK,".codex/config.toml",".hussam/project.json",".hussam/local.json",".hussam/agent.py"} and not re.fullmatch(r"\.agents/skills/hussam-[a-z]+/SKILL\.md",rel):
            raise ValueError("Invalid snapshot path")
        p = kit.safe(root,rel)
        old = base64.b64decode(row["old"],validate=True) if row["old"] is not None else None
        current = content(p)
        if current == old:
            continue
        if checksum(current) != row["new"]:
            raise ValueError("Local change; rollback stopped: "+rel)
        plan.append((p,old))
    print("Restore" if apply else "Preview",snap.stem,len(plan),"files")
    if apply:
        for p,old in plan:
            if old is None:
                p.unlink()
            else:
                atomic(p,old)
        snap.rename(snap.with_suffix(".restored"))


def usage(file):
    result = dict(input_tokens=0,output_tokens=0,turns=0)
    cached = 0
    known = True
    with file.open(encoding="utf-8-sig") as fp:
        for line in fp:
            if not line.strip():
                continue
            event = json.loads(line)
            if event.get("type") != "turn.completed":
                continue
            row = event.get("usage") or {}
            for k in ("input_tokens","output_tokens","cached_input_tokens"):
                if k not in row and k=="cached_input_tokens":
                    known = False
                    continue
                if type(row.get(k)) is not int or row[k]<0:
                    raise ValueError("Invalid token count")
            result["turns"] += 1
            result["input_tokens"] += row["input_tokens"]
            result["output_tokens"] += row["output_tokens"]
            cached += row.get("cached_input_tokens",0)
    if not result["turns"]:
        raise ValueError("No completed turns with usage")
    result["cached_input_tokens"] = cached if known else None
    return result


def status(root):
    f = folder(root)/"activity.json"
    return kit.read(f) if f.exists() else {"tasks":{},"sessions":{}}


def activity(a):
    root = project(a.path)
    data = status(root)
    if a.cmd == "task":
        if not a.id or not a.title or not a.status:
            raise ValueError("Provide --id --title --status")
        data["tasks"][a.id] = dict(title=a.title,status=a.status,note=a.note,
                                   updated=datetime.now(timezone.utc).isoformat())
    elif a.cmd == "usage":
        if not a.file:
            raise ValueError("Provide --file")
        key = hashlib.sha256(os.fsencode(str(a.file.resolve()))).hexdigest()
        data["sessions"][key] = usage(a.file)
        print(data["sessions"][key])
    else:
        print(kit.dump(data))
        return
    save(folder(root)/"activity.json",data)


def latest():
    env = dict(os.environ,GIT_TERMINAL_PROMPT="0")
    raw = subprocess.check_output(["git","ls-remote","--tags","--refs",REMOTE],
                                  text=True,timeout=20,env=env)
    versions = [tuple(map(int,m)) for m in re.findall(r"refs/tags/v?(\d+)\.(\d+)\.(\d+)$",raw,re.M)]
    if not versions:
        remote = subprocess.check_output(["git","ls-remote",REMOTE,"refs/heads/main"], text=True,timeout=20,env=env).split()
        if not remote:
            raise ValueError("No main ref")
        head = kit.git(HOME,"rev-parse","HEAD").strip() if (HOME/".git").exists() else None
        print("No stable tags. GitHub main:",remote[0],"same revision" if head==remote[0] else "compare before updating")
        return
    print("Installed",kit.VERSION,"Latest",".".join(map(str,max(versions))),
          "Update available" if max(versions)>tuple(map(int,kit.VERSION.split("."))) else "Current")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("cmd",choices=["paths","relocate","scan","rollback","dashboard","task","memory","usage","latest"])
    p.add_argument("path",type=Path,nargs="?",default=Path.cwd())
    p.add_argument("--registry",type=Path,default=HOME/"projects.json")
    p.add_argument("--to", type=Path)
    p.add_argument("--depth",type=int,default=2)
    p.add_argument("--apply",action="store_true")
    p.add_argument("--id")
    p.add_argument("--title")
    p.add_argument("--note",default="")
    p.add_argument("--status",choices=["todo","doing","blocked","done"])
    p.add_argument("--file",type=Path)
    a = p.parse_args()
    if a.cmd=="paths":
        from relocation import audit
        audit(a.registry.resolve())
    elif a.cmd=="relocate":
        from relocation import migrate
        migrate(a.registry.resolve(),a.path,a.to,a.apply)
    elif a.cmd=="scan":
        scan(a)
    elif a.cmd=="rollback":
        rollback(project(a.path),a.apply)
    elif a.cmd=="latest":
        latest()
    elif a.cmd=="dashboard":
        from dashboard import render
        roots = registry(a.registry.resolve())
        path = HOME/"dashboard.html"
        atomic(path,render(roots).encode())
        print(path)
    else:
        activity(a)


if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError,subprocess.SubprocessError) as e:
        sys.exit(str(e))
