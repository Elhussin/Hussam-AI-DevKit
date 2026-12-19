import json
import os
from pathlib import Path
import shutil
import subprocess
import tomllib
import sys
import tempfile
import re
import uuid

import install
import hub
import identity

REPO = "Elhussin/Hussam-AI-DevKit"
SERVERS = {"serena":("serena",["start-mcp-server","--context","codex","--project-from-cwd"]),
           "context7":("context7-mcp",[])}
START="# BEGIN HUSSAM DEVKIT"
END="# END HUSSAM DEVKIT"


def mcp(root, selected=None):
    file = install.safe(root,".codex/config.toml")
    text=file.read_bytes().decode("utf8") if file.exists() else ""
    data=tomllib.loads(text)
    if START in text or END in text:
        if text.count(START)!=1 or text.count(END)!=1 or not text.rstrip().endswith(END):
            raise ValueError("راجع قسم DevKit المعدّل في إعدادات Codex")
        base,block=text.split(START)
        if block.strip()!=server_block(set(data.get("mcp_servers",{})) & SERVERS.keys()).split(START)[1].strip():
            raise ValueError("تم تعديل إعدادات الخوادم يدويًا، لن تُستبدل")
    else:
        base=text
    if set(tomllib.loads(base).get("mcp_servers",{})) & SERVERS.keys():
        raise ValueError("توجد إعدادات يدوية لهذه الخوادم. لن تُستبدل")
    if selected is None:
        return set(data.get("mcp_servers",{})) & SERVERS.keys()
    missing=[SERVERS[k][0] for k in selected if not shutil.which(SERVERS[k][0])]
    if missing:
        raise ValueError("أوامر غير مثبّتة: "+", ".join(missing))
    result=base+("\n" if base and not base.endswith("\n") else "")+(server_block(selected) if selected else "")
    tomllib.loads(result)
    if result!=text:
        hub.apply_files(root,{".codex/config.toml":result or None})


def server_block(selected):
    parts=[START]
    for name in sorted(selected):
        cmd,args=SERVERS[name]
        parts.extend([f"[mcp_servers.{name}]",f'command = "{cmd}"',"args = "+json.dumps(args),"enabled = true"])
    return "\n".join(parts+[END,""])


def find_moves(reg,base):
    doc=install.read(reg)
    missing={uid:Path(path) for path,uid in doc.get("identities",{}).items() if not (Path(path)/".git").exists()}
    found={}
    for here,dirs,files in os.walk(base):
        path=Path(here)
        if ".git" in dirs:
            dirs.clear()
            try:
                uid=identity.read_id(path)
            except (OSError,ValueError):
                continue
            if uid in missing:
                found.setdefault(missing[uid],[]).append(path)
        elif len(path.relative_to(base).parts)>=4:
            dirs.clear()
        else:
            dirs[:]=[d for d in dirs if d not in {"node_modules","vendor"} and not d.startswith(".") and (path/d).resolve().is_relative_to(base)]
    return found


def editor(root,name):
    exe=shutil.which(name)
    if not exe:
        raise ValueError("الأمر غير متاح في PATH: "+name)
    flags=subprocess.CREATE_NEW_CONSOLE if os.name=="nt" and name=="codex" else 0
    subprocess.Popen([exe] if name=="codex" else [exe,"."],cwd=root,creationflags=flags)


def upgrade():
    home=hub.HOME
    env=dict(os.environ,GIT_TERMINAL_PROMPT="0",GH_PROMPT_DISABLED="1")
    def call(*args):
        return subprocess.check_output(args,cwd=home,env=env,stderr=subprocess.PIPE,timeout=100,text=True,encoding="utf8").strip()
    if not getattr(sys,"frozen",False) and (home/".git").exists():
        if call("git","branch","--show-current")!="main" or call("git","status","--porcelain"):
            raise ValueError("استخدم فرع main نظيفًا")
        call("git","pull","--ff-only","https://github.com/"+REPO+".git","main")
        return "اكتمل الفحص. أعد فتح التطبيق لتحميل أي تغييرات."
    if not shutil.which("gh"):
        raise ValueError("لتنزيل تحديث EXE من المستودع الخاص تحتاج GitHub CLI مسجلاً للدخول")
    run=json.loads(call("gh","run","list","-R",REPO,"--branch","main","--workflow","windows.yml",
                        "--status","success","--limit","1","--json","databaseId,headSha"))[0]
    if run["headSha"]!=call("gh","api","repos/"+REPO+"/commits/main","--jq",".sha"):
        raise ValueError("انتظر نجاح بناء أحدث إصدار")
    target=home/("DevKit-"+run["headSha"][:10]+".exe")
    with tempfile.TemporaryDirectory(dir=home) as tmp:
        call("gh","run","download",str(run["databaseId"]),"-R",REPO,"-n","Hussam-AI-DevKit-Windows-x64","-D",tmp)
        exe=Path(tmp)/"Hussam-AI-DevKit.exe"
        if exe.is_symlink() or not exe.is_file():
            raise ValueError("حزمة غير صالحة")
        if target.exists():
            raise ValueError("النسخة محمّلة بالفعل "+str(target))
        exe.rename(target)
    return "تم التنزيل. أغلق النافذة وافتح "+str(target)
