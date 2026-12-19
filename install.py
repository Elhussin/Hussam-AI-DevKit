"""Hussam AI DevKit. Python 3.11+, Git. Run from a trusted central checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tomllib

VERSION = "2.3.0"
HOME = Path(sys.executable if getattr(sys,"frozen",False) else __file__).resolve().parent
BASE = ".hussam"
LOCK = BASE + "/managed.json"
SKILLS = {
    "review": ("Review changes and prepare handoff", "Inspect git status, staged and unstaged diffs. Read project rules. Test changed paths including failures. Report evidence, blockers and next step. Never publish without approval."),
    "python": ("Python services or tests", "Inspect pyproject and lockfile. Use the existing environment and targeted tests. Check exceptions, types and edge cases. Avoid unrelated formatting."),
    "django": ("Django models, views and migrations", "Check service authorization, tenant boundaries, migrations and atomic rollback. Test on isolated databases only. Exercise concurrent requests when inventory or money changes."),
    "node": ("Node package changes", "Use the existing workspace manager and lockfile. Inspect scripts before execution. Verify affected packages, types, tests and build. Avoid changing dependencies outside scope."),
    "next": ("Next.js routes or components", "Check server/client boundaries, cache invalidation, metadata and RTL at mobile and desktop widths. Verify build with synthetic data. Keep private variables server-side."),
    "strapi": ("Strapi content types or APIs", "Check locale, draft/publish, media links, field permissions and API consumers. Test anonymous and editor views without publishing live content."),
    "react": ("React user interface changes", "Exercise loading, empty, error, keyboard, focus and RTL states. Verify cleanup and state preservation after navigation."),
    "docker": ("Docker deployment configuration", "Review service networks, persistent volumes, health checks and rollback. Validate config quietly. Do not print secrets or start production services."),
    "commerce": ("Commerce checkout or payment changes", "Test guest and signed-in cart merge, stock contention, duplicate payment events, tax rounding and refunds with local fakes only. Never initiate real charges."),
    "osm": ("OSM order lifecycle", "Follow AGENTS.md and the active rebuild checklist. Verify branch and shift, prescription version, stock reservation, cost journal and reversal. Use isolated PostgreSQL; no external submissions.")
}
SKILLS["typescript"] = ("TypeScript contract changes", "Review tsconfig and affected consumers. Check runtime parsing and null cases. Use the repository typecheck script and avoid bypassing errors with casts.")


def git(root, *args):
    return subprocess.check_output(["git", "-C", str(root), *args], encoding="utf8")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def dump(obj):
    return json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def safe(root, rel):
    root = Path(root).resolve()
    p = root / rel
    if not p.resolve().is_relative_to(root) or any(
        x.is_symlink() for x in (p, *p.parents) if x.is_relative_to(root)
    ):
        raise ValueError(f"unsafe path {rel}")
    return p


def detect(root):
    root = Path(root).resolve()
    tags = {"review"}
    checks = set()
    evidence = []
    tools = {"git"}
    names = {"package.json","pyproject.toml","requirements.txt","manage.py",
             "tsconfig.json","Dockerfile","compose.yaml","compose.yml",
             "docker-compose.yml","docker-compose.yaml","pdm.lock"}
    for rel in sorted(git(root,"ls-files","-z").split("\0")):
        name = Path(rel).name
        if name not in names or set(Path(rel).parts) & {"node_modules","vendor","osmBack","osmFront",".venv","dist","build"}:
            continue
        file = safe(root, rel)
        if not file.is_file():
            continue
        evidence.append(rel)
        folder = file.parent.relative_to(root).as_posix()
        if name == "package.json":
            pkg = read(file)
            tags.add("node")
            tools.add("node")
            deps = set(pkg.get("dependencies",{})) | set(pkg.get("devDependencies",{}))
            tags.update(deps & {"next","react","typescript"})
            if "@strapi/strapi" in deps:
                tags.add("strapi")
            if deps & {"stripe","@medusajs/medusa","@shopify/shopify-api"}:
                tags.add("commerce")
            for script in pkg.get("scripts",{}):
                if script in {"test","lint","build","typecheck","test:unit"}:
                    checks.add(f"{folder} package script {script}")
        elif name == "tsconfig.json":
            tags.add("typescript")
        elif name in {"manage.py","requirements.txt","pyproject.toml","pdm.lock"}:
            tags.add("python")
            if name == "pdm.lock":
                tools.add("pdm")
            if name == "manage.py":
                tags.add("django")
            if name == "pyproject.toml":
                data = tomllib.loads(file.read_text(encoding="utf8"))
                for task in data.get("tool",{}).get("pdm",{}).get("scripts",{}):
                    if task.startswith("test"):
                        checks.add(f"{folder} pdm run {task}")
            if name in {"requirements.txt","pyproject.toml"} and "django" in file.read_text(encoding="utf8").lower():
                tags.add("django")
        else:
            tags.add("docker")
    if "rebuild/manage.py" in evidence and (root/"docs/rebuild/STATUS.json").is_file():
        tags.add("osm")
    return dict(profiles=sorted(tags), evidence=evidence, tools=sorted(tools), checks=sorted(checks))


def digest(data):
    return hashlib.sha256(data.replace(b"\r\n",b"\n")).hexdigest()


def sync(root, action, apply, selection=None):
    root = Path(root).resolve()
    if Path(git(root,"rev-parse","--show-toplevel").strip()).resolve() != root or root == HOME:
        raise ValueError("Choose a target Git repository root, separate from this kit")
    cfg = detect(root)
    override = safe(root, BASE+"/local.json")
    if override.exists():
        custom = read(override)
        cfg["profiles"] = sorted((set(cfg["profiles"]) | set(custom.get("add",[]))) - set(custom.get("exclude",[])))
        cfg["checks"] += custom.get("checks",[])
    if selection is not None:
        cfg["profiles"] = sorted(selection)
    if set(cfg["profiles"]) - SKILLS.keys():
        raise ValueError("Unknown profile in local.json")
    print(root, dump(cfg).strip())
    if action == "detect":
        return 0
    lock = safe(root, LOCK)
    if action == "doctor":
        missing = [t for t in cfg["tools"] if not shutil.which(t)]
        print("Missing:", missing, "installed:", read(lock)["version"] if lock.exists() else "no")
        return int(bool(missing))
    if (action == "update") != lock.exists():
        raise ValueError("Use init once, then update")
    old = read(lock)["files"] if lock.exists() else {}
    files = {BASE+"/project.json":dump(cfg), BASE+"/agent.py":(Path(__file__).resolve().parent/"agent.py").read_text(encoding="utf8")}
    for name in cfg["profiles"]:
        desc, body = SKILLS[name]
        files[f".agents/skills/hussam-{name}/SKILL.md"] = f"---\nname: hussam-{name}\ndescription: {desc}\n---\n\n{body}\n"
    changes = {}
    hashes = dict(old)
    conflicts = []
    for rel, body in files.items():
        path = safe(root,rel)
        target = digest(body.encode())
        current = digest(path.read_bytes()) if path.exists() else None
        if current != target:
            if current != old.get(rel):
                conflicts.append(rel)
                continue
            changes[rel] = body
        hashes[rel] = target
    if selection is not None:
        for name in SKILLS.keys() - set(selection):
            rel = f".agents/skills/hussam-{name}/SKILL.md"
            if rel not in old:
                continue
            path = safe(root,rel)
            if path.exists():
                if digest(path.read_bytes()) != old[rel]:
                    conflicts.append(rel)
                    continue
                changes[rel] = None
            hashes.pop(rel,None)
        prefs = read(override) if override.exists() else {}
        prefs.update(add=sorted(selection),exclude=sorted(SKILLS.keys()-set(selection)))
        changes[BASE+"/local.json"] = dump(prefs)
    if conflicts:
        print("CONFLICT - no writes",conflicts)
        return 2
    if not override.exists() and selection is None:
        changes[BASE+"/local.json"] = dump(dict(add=[],exclude=[],checks=[]))
    meta = dump(dict(version=VERSION, files=hashes))
    if not lock.exists() or lock.read_text(encoding="utf8") != meta:
        changes[LOCK] = meta
    print("Retained inactive skills (review manually):", sorted(old.keys()-files.keys()))
    print("APPLY" if apply else "PREVIEW", list(changes))
    if apply:
        from hub import apply_files
        apply_files(root, changes)
    return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action",choices=["detect","doctor","init","update","update-all"])
    p.add_argument("root",nargs="?",default=".")
    p.add_argument("--apply",action="store_true")
    a = p.parse_args()
    roots = [a.root]
    if a.action == "update-all":
        registry = Path(a.root).resolve()
        from hub import registry as registered
        projects = registered(registry)
        if not isinstance(projects,list) or not projects:
            raise ValueError("Expected a nonempty projects list")
        roots = [registry.parent / r for r in projects]
    rc = 0
    for root in roots:
        try:
            if a.action == "update-all":
                import identity
                identity.verify(read(registry), Path(root).resolve())
            rc = max(rc,sync(root,"update" if a.action=="update-all" else a.action,a.apply))
        except (OSError,ValueError,KeyError,TypeError,subprocess.CalledProcessError) as exc:
            print(root,exc,file=sys.stderr)
            rc = 2
    return rc


if __name__ == "__main__":
    sys.exit(main())
