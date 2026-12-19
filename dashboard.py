"""Render a self-contained, read-only Arabic report."""
from datetime import datetime
from html import escape
import subprocess
import install as kit
import hub
from guide import guide

LABEL = {"done":"مكتملة","doing":"قيد التنفيذ","blocked":"متوقفة","todo":"مخططة"}


def render(roots):
    cards = []
    installed = opened = tokens = sessions = 0
    for root in roots:
        info = hub.status(root)
        items = info["tasks"]
        rows = list(info["sessions"].values())
        count = sum(x["input_tokens"]+x["output_tokens"] for x in rows)
        sessions += len(rows)
        tokens += count
        opened += sum(t["status"]!="done" for t in items.values())
        try:
            hub.project(root)
            lock = kit.safe(root,kit.LOCK)
            version = "v"+kit.read(lock)["version"] if lock.exists() else "بانتظار التهيئة"
            profiles = kit.detect(root)["profiles"]
            installed += int(lock.exists())
            config = kit.safe(root,".hussam/project.json")
            if lock.exists() and config.exists():
                profiles = kit.read(config)["profiles"]
        except (OSError,KeyError,ValueError,subprocess.SubprocessError):
            profiles,version = [],"تعذّر الفحص"
        tags = "".join(f"<b>{escape(tag)}</b>" for tag in profiles)
        tasks = "".join(f'<li><strong>{LABEL[t["status"]]}</strong> {escape(k)} · {escape(t["title"])}<small>{escape(t["note"])}</small></li>'
                        for k,t in sorted(items.items(),key=lambda x:x[1]["updated"],reverse=True))
        total = f"{count:,}" if rows else "غير متاح"
        cards.append(f"""<article><header><h2 dir="auto">{escape(root.name)}</h2><em>{escape(version)}</em></header>
        <small dir="ltr">{escape(str(root))}</small><div dir="ltr">{tags}</div>
        <ul>{tasks or '<li>لا توجد مهام مسجلة</li>'}</ul>
        <footer>إجمالي التوكن المسجل <strong>{total}</strong></footer></article>""")
    stats = [("المشاريع",len(roots)),("تمت التهيئة",installed),("مهام مفتوحة",opened),
             ("توكن مسجل",f"{tokens:,}" if sessions else "غير متاح")]
    summary = "".join(f"<section>{k}<span>{v}</span></section>" for k,v in stats)
    return """<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>مشاريع حسام</title><style>
*{box-sizing:border-box}body{margin:0;background:#f3f6f7;color:#15324b;font:16px/1.7 Tahoma,Arial,sans-serif}
main{max-width:1160px;margin:auto;padding:4vw}aside{background:#112f46;color:white;padding:28px;border-radius:20px}
h1,h2{margin:0}h1{font-size:30px}h2{font-size:21px}aside small{color:#b1dad6}
header,footer{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px}
nav,.stats{display:grid;gap:16px;margin:22px 0;grid-template-columns:repeat(4,1fr)}
nav{grid-template-columns:repeat(auto-fit,minmax(min(100%,410px),1fr))}
article,section{padding:20px;background:white;border:1px solid #dce5e8;border-radius:16px;overflow-wrap:anywhere;min-width:0}
span{display:block;font-size:25px;color:#006f65;font-weight:bold}small{display:block;color:#536d80}
b,em{display:inline-block;font:14px Arial;padding:6px 10px;background:#e5f5ef;color:#136453;border-radius:9px;margin:4px}
div{margin-top:14px;text-align:right}ul{list-style:none;padding:0}li,footer{border-top:1px solid #e3e9ec;padding-top:12px;margin-top:10px}
strong{color:#006b63} @media(max-width:680px){.stats{grid-template-columns:repeat(2,1fr);gap:8px}section{padding:10px}span{font-size:20px}}
details{border-top:1px solid #dce5e8;padding:10px 0}summary{cursor:pointer;color:#006b63;font-weight:bold}pre{white-space:pre-wrap;overflow-wrap:anywhere;text-align:left;padding:14px;background:#112f46;color:#f4fff9;border-radius:10px;line-height:1.8}#guide{margin-top:16px}summary:focus-visible{outline:2px solid teal}
</style><main><aside><header><h1>مشاريع حسام</h1><small dir="ltr">HUSSAM AI DEVKIT · """+kit.VERSION+"""</small></header>
تقرير محلي للقراءة فقط · """+datetime.now().strftime("%Y-%m-%d %H:%M")+"""</aside><div class="stats">"""+summary+"""</div>"""+guide()+"""<nav>"""+''.join(cards)+"""</nav>
<small>يعرض التقرير سجلات الاستخدام المستوردة فقط. لإعادة توليده شغّل python hub.py dashboard</small></main></html>"""
