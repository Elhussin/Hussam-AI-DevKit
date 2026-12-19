"""Local project identities. Markers stay in .git, never in the work tree."""
from pathlib import Path
import uuid
import hub


def marker(root):
    git = root/".git"
    p = git/"hussam-devkit.uuid"
    if git.is_symlink() or p.is_symlink() or not git.is_dir():
        raise ValueError("يتطلب التسجيل مستودعًا عاديًا بمجلد Git محلي")
    return p


def read_id(root):
    p = marker(root)
    if p.exists():
        value = p.read_text(encoding="ascii").strip()
        if str(uuid.UUID(value)) != value:
            raise ValueError("معرّف غير صالح")
        return value
    return None


def known(doc, root):
    return next((v for k,v in doc.get("identities",{}).items() if Path(k)==root),None)


def verify(doc, root):
    expected = known(doc,root)
    found = read_id(root)
    if expected and expected != found:
        raise ValueError("المجلد لا يطابق معرّف المشروع المسجل")
    if found and any(v==found and Path(k)!=root for k,v in doc.get("identities",{}).items()):
        raise ValueError("المعرّف مسجل بمسار آخر. استخدم نقل المسار أو افحص النسخة المكررة")
    return found


def assign(doc, root):
    value = verify(doc,root)
    if not value:
        value = str(uuid.uuid4())
        with marker(root).open("x",encoding="ascii") as f:
            f.write(value+"\n")
    doc.setdefault("identities",{})[str(root)] = value
    return value


def register(file, targets, apply):
    roots = hub.registry(file)
    doc = hub.kit.read(file) if file.exists() else {}
    pending = []
    seen = set()
    for path in targets:
        root = hub.project(path)
        value = verify(doc,root)
        if value and value in seen:
            raise ValueError("تكرار المعرف بين مشروعين")
        seen.add(value)
        if root not in roots or not known(doc,root):
            pending.append(root)
            print("+",root)
    if apply and pending:
        if file.exists():
            hub.atomic(hub.STATE/"registry-history"/(uuid.uuid4().hex+".json"),file.read_bytes())
        for root in pending:
            assign(doc,root)
        doc["projects"] = list(map(str,dict.fromkeys(roots+pending)))
        hub.save(file,doc)
    return pending


def rebind(doc, old, new):
    expected = known(doc,old)
    found = read_id(new)
    if expected and expected != found:
        raise ValueError("رفض النقل لأن معرّف الوجهة مختلف أو مفقود")
    if not expected and (found or known(doc,new)):
        raise ValueError("الوجهة مسجلة. لا يمكن دمج السجلات")
    if expected:
        ids = doc["identities"]
        for key in list(ids):
            if Path(key)==old:
                del ids[key]
        verify(doc,new)
