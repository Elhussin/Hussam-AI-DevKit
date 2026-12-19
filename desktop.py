"""Hussam DevKit local desktop. No web server or external assets."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
import sys
import webbrowser

import hub
import identity
import install
import relocation

REG = hub.HOME/"projects.json"


def rows(file):
    data = install.read(file) if file.exists() else {}
    for root in hub.registry(file):
        uid = identity.known(data,root)
        status = "المسار مفقود"
        version = "—"
        if (root/".git").is_dir():
            try:
                identity.verify(data,root)
                status = "متصل" if uid else "بحاجة إلى معرّف"
                lock = install.safe(root,install.LOCK)
                if lock.exists():
                    version = install.read(lock)["version"]
                elif uid:
                    status = "جاهز للتثبيت"
            except (ValueError,KeyError,OSError):
                status = "افحص الهوية أو الإعدادات"
        yield root,uid or "—",status,version


def execute(file,action,root=None,dest=None,apply=False):
    if action=="add":
        identity.register(file,[dest],apply)
    elif action=="scan":
        hub.scan(SimpleNamespace(path=dest,registry=file,depth=2,apply=apply))
    elif action=="ids":
        identity.register(file,[r for r in hub.registry(file) if (r/".git").is_dir()],apply)
    elif action=="move":
        relocation.migrate(file,root,dest,apply)
    else:
        doc=install.read(file)
        if root not in hub.registry(file) or not identity.known(doc,root):
            raise ValueError("اختر مشروعًا مسجلًا، ثم استخدم ترقية المعرّفات إن لزم")
        identity.verify(doc,root)
        hub.project(root)
        if action=="rollback":
            hub.rollback(root,apply)
        elif action in {"init","update","doctor"}:
            if install.sync(root,action,apply):
                raise ValueError("افحص المتطلبات أو تعارض الملفات")
        elif action=="memory":
            print(install.dump(hub.status(root)))
        else:
            raise ValueError("Unknown operation")


def capture(*args):
    buf=StringIO()
    with redirect_stdout(buf):
        try:
            execute(*args)
        except Exception as exc:
            raise ValueError(buf.getvalue()+"\n"+str(exc)) from exc
    return buf.getvalue()


def main():
    import tkinter as tk
    from tkinter import ttk, filedialog, messagebox
    win=tk.Tk()
    win.title("حسام  |  Hussam AI DevKit "+install.VERSION)
    win.geometry("1100x720")
    win.minsize(860,610)
    win.configure(bg="#edf3f5")
    font=("Segoe UI",11)
    style=ttk.Style(win)
    style.theme_use("clam")
    style.configure("Treeview",rowheight=35,font=("Segoe UI",10),background="white",fieldbackground="white")
    style.configure("Treeview.Heading",font=font,foreground="#173d50",padding=6)
    style.map("Treeview",background=[("selected","#096e68")],foreground=[("selected","white")])
    top=tk.Frame(win,bg="#123247",padx=22,pady=15)
    top.pack(fill="x")
    tk.Label(top,text="إدارة مشاريع حسام",font=("Segoe UI",18,"bold"),bg="#123247",fg="white").pack(side="right")
    tk.Label(top,text="DEVKIT  /  "+install.VERSION,bg="#123247",fg="#9be3ce",font=font).pack(side="left")
    body=tk.Frame(win,bg="#edf3f5")
    body.pack(fill="both",expand=True,padx=16,pady=10)
    def bar():
        frame=tk.Frame(body,bg="#edf3f5")
        frame.pack(fill="x",pady=4)
        return frame
    def button(frame,label,fn,color="#135f63"):
        tk.Button(frame,text=label,command=fn,bg=color,fg="white",relief="flat",
                  font=font,padx=11,pady=5,cursor="hand2").pack(side="right",padx=3)
    first=bar()
    counter=tk.StringVar()
    tk.Label(body,textvariable=counter,bg="#edf3f5",fg="#274760",anchor="e",font=font).pack(fill="x",pady=5)
    grid=bar()
    table=ttk.Treeview(grid,columns=("path","ver","state","name"),show="headings",height=7,selectmode="browse")
    for key,title,width in [("path","المسار",380),("ver","الإصدار",90),("state","الحالة",170),("name","المشروع",170)]:
        table.heading(key,text=title)
        table.column(key,width=width,anchor="e" if key!="path" else "w")
    scrollbar=ttk.Scrollbar(grid,command=table.yview)
    table.configure(yscrollcommand=scrollbar.set)
    scrollbar.pack(side="left",fill="y")
    table.pack(fill="x",expand=True)
    meta=tk.StringVar()
    tk.Label(body,textvariable=meta,bg="#edf3f5",fg="#274760",anchor="w",font=("Consolas",10)).pack(fill="x")
    actions=bar()
    from tkinter.scrolledtext import ScrolledText
    log=ScrolledText(body,height=8,wrap="word",font=("Segoe UI",11),bg="white",fg="#163c4d",padx=10,pady=8)
    log.pack(fill="both",expand=True,pady=8)
    records={}
    def show(text):
        log.configure(state="normal")
        log.delete("1.0","end")
        log.insert("end",text)
        log.configure(state="disabled")
    def selected():
        if not table.selection():
            raise ValueError("اختر مشروعًا من الجدول أولًا")
        return records[table.selection()[0]][0]
    def details(event=None):
        if table.selection():
            path,uid=records[table.selection()[0]]
            meta.set(f"UUID   {uid}    |    {path}")
    table.bind("<<TreeviewSelect>>",details)
    def refresh(focus=None):
        table.delete(*table.get_children())
        records.clear()
        meta.set("")
        for path,uid,status,version in rows(REG):
            item=table.insert("","end",values=(str(path),version,status,path.name))
            records[item]=(path,uid)
            if path==focus:
                table.selection_set(item)
                table.see(item)
        counter.set(f"عدد المشاريع   {len(records)}     •     اختر صفًا ثم اختر الإجراء المطلوب")
    def report():
        import dashboard
        page=hub.HOME/"dashboard.html"
        hub.atomic(page,dashboard.render(hub.registry(REG)).encode())
        webbrowser.open(page.as_uri())
    def run(action,label):
        path=selected() if action not in {"add","scan","ids"} else None
        dest=None
        if action in {"scan","add","move"}:
            title={"scan":"اختر المجلد الذي يجمع المشاريع","add":"اختر جذر مشروع Git","move":"اختر المجلد الجديد بعد نقل المشروع كاملًا"}[action]
            value=filedialog.askdirectory(title=title,mustexist=True)
            if not value:
                return
            dest=Path(value).resolve()
        preview=capture(REG,action,path,dest,False)
        show(preview or "لا توجد مشاريع جديدة")
        if action in {"doctor","memory"} or (not preview and action in {"add","ids"}):
            return
        msg={"move":"سيُحدّث ارتباط المسار والذاكرة دون نقل ملفات المشروع.",
             "scan":"سيُسجّل ما تم اكتشافه ويُضاف معرّف محلي للمشاريع المتاحة في السجل.",
             "add":"سيُضاف المشروع ومعرّف محلي داخل مجلد Git.",
             "ids":"ستُضاف المعرّفات للمشاريع القديمة المتاحة.",
             "rollback":"سيُستعاد آخر تغيير للحزمة وقد تُزال ملفات أنشأتها الحزمة."}.get(action,"ستُكتب أدوات الحزمة والمهارات بعد حفظ نسخة احتياطية.")
        win.update_idletasks()
        if not messagebox.askyesno(label,f"{msg}\n{path or ''}\n{dest or ''}\n\n{preview[:480]}\n\nهل تريد التطبيق؟",default="no"):
            return
        result=capture(REG,action,path,dest,True)
        refresh(dest or path)
        show("تم تنفيذ العملية\n"+result)
    def batch():
        jobs=[]
        summary=[]
        for path,uid,state,version in rows(REG):
            if state!="متصل" or version=="—":
                summary.append(f"تخطي  {path}  {state}")
                continue
            try:
                preview=capture(REG,"update",path,None,False)
                jobs.append((path,preview))
                summary.append(f"تحديث  {path}  {version}")
            except ValueError as exc:
                summary.append(f"تخطي  {path}  {exc}")
        show("\n".join(summary) or "لا توجد مشاريع مسجلة")
        win.update_idletasks()
        if not jobs or not messagebox.askyesno("تحديث جماعي",
                f"عدد المشاريع المؤهلة {len(jobs)}. راجع القائمة قبل التطبيق. متابعة؟",default="no"):
            return
        for path,preview in jobs:
            try:
                if capture(REG,"update",path,None,False)!=preview:
                    raise ValueError("تغيرت المعاينة")
                capture(REG,"update",path,None,True)
                summary.append(f"تم التحقق والتطبيق  {path}")
            except ValueError as exc:
                summary.append(f"تعذّر التحديث  {path}  {exc}")
        refresh()
        show("\n".join(summary))
        log.see("end")
    def errors(kind,exc,tb):
        show(str(exc))
        messagebox.showerror("تعذّر إكمال العملية",str(exc)[-650:])
    win.report_callback_exception=errors
    for frame,items in [(first,[("add","إضافة مشروع"),("scan","اكتشاف المشاريع"),("ids","ترقية المعرّفات")]),
                        (actions,[("doctor","فحص"),("init","تثبيت"),("update","تحديث"),("move","نقل المسار"),("memory","الذاكرة"),("rollback","تراجع")])]:
        for action,label in items:
            button(frame,label,lambda a=action,l=label:run(a,l),"#914831" if action=="rollback" else "#135f63")
    button(actions,"تحديث الكل",batch,"#355672")
    button(first,"تحديث القائمة",refresh,"#355672")
    button(first,"التقرير والدليل",report,"#355672")
    refresh()
    show("ابدأ بإضافة مشروع أو اكتشاف المشاريع. للمشاريع السابقة اختر ترقية المعرّفات.\n"
         "عند نقل مشروع اختر الصف القديم ثم نقل المسار قبل اكتشاف المجلد الجديد.\n"
         "الأوامر المعروضة في التقرير اختيارية للمستخدم المتقدم.")
    win.mainloop()


if __name__=="__main__":
    main()
