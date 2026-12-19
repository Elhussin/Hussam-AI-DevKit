"""Arabic project tools and usage panels."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from types import SimpleNamespace
from pathlib import Path
import contextlib
from io import StringIO
import hub, install, features

NAMES={"todo":"مخططة","doing":"قيد التنفيذ","blocked":"متوقفة","done":"مكتملة"}


def open_panel(win,root,kind,palette,refresh):
    bg,card,fg,accent=palette
    w=tk.Toplevel(win,bg=bg)
    w.title(root.name+"  /  "+kind)
    w.transient(win)
    w.geometry("610x600")
    w.grab_set()
    def label(text,size=11):
        tk.Label(w,text=text,font=("Segoe UI",size),bg=bg,fg=fg,wraplength=550,justify="right").pack(anchor="e",padx=24,pady=5)
    def btn(text,fn):
        tk.Button(w,text=text,command=fn,font=("Segoe UI",11,"bold"),bg=accent,fg="white",relief="flat",pady=7).pack(fill="x",padx=24,pady=8)
    def done():
        w.destroy()
        refresh(root)
    label(kind+"   ·   "+root.name,16)
    if kind=="المهارات" or kind=="MCP":
        skills=kind=="المهارات"
        try:
            if skills:
                if not install.safe(root,install.LOCK).exists():
                    raise ValueError("ثبّت الحزمة أولًا")
                active=install.read(install.safe(root,".hussam/project.json"))["profiles"]
                items={k:v[0] for k,v in install.SKILLS.items()}
                label("سيُعطّل إلغاء التحديد المهارة المولدة ويحتفظ بنسخة احتياطية.")
            else:
                active=features.mcp(root)
                items={k:v[0] for k,v in features.SERVERS.items()}
                label("يتطلب تفعيل الخادم تثبيته مسبقًا. قد يرسل Context7 استعلامات إلى خدمة خارجية. راجع إعدادات المشروع قبل مشاركتها.")
        except Exception:
            w.destroy()
            raise
        flags={}
        for key,title in items.items():
            flags[key]=tk.BooleanVar(value=key in active)
            tk.Checkbutton(w,text=key+"   ·   "+title,variable=flags[key],bg=card,fg=fg,selectcolor=bg,
                           anchor="w",font=("Segoe UI",10),pady=4).pack(fill="x",padx=24,pady=1)
        def save():
            selected={k for k,v in flags.items() if v.get()}
            if not messagebox.askyesno(kind,"حفظ الإعدادات للمشروع المحدد؟",parent=w,default="no"):
                return
            if skills:
                out=StringIO()
                with contextlib.redirect_stdout(out):
                    if install.sync(root,"update",True,selected):
                        raise ValueError(out.getvalue()[-500:])
            else:
                features.mcp(root,selected)
            done()
        btn("حفظ التغييرات",save)
    elif kind=="المهام":
        tasks=hub.status(root)["tasks"]
        ids=list(tasks)
        box=tk.Listbox(w,height=6,bg=card,fg=fg,font=("Segoe UI",11),exportselection=False)
        box.pack(fill="x",padx=24)
        for k,t in tasks.items():
            box.insert("end",k+"   ·   "+NAMES[t["status"]]+"   ·   "+t["title"])
        entries=[]
        for name in ["المعرّف","عنوان المهمة","ملاحظات"]:
            label(name)
            e=tk.Entry(w,font=("Segoe UI",11),justify="right",bg=card,fg=fg,insertbackground=fg)
            e.pack(fill="x",padx=24)
            entries.append(e)
        state=ttk.Combobox(w,values=list(NAMES.values()),state="readonly",justify="right")
        state.current(0)
        state.pack(fill="x",padx=24,pady=10)
        def load(event):
            if not box.curselection():
                return
            k=ids[box.curselection()[0]]
            t=tasks[k]
            for e,value in zip(entries,[k,t["title"],t["note"]]):
                e.delete(0,"end")
                e.insert(0,value)
            state.set(NAMES[t["status"]])
        box.bind("<<ListboxSelect>>",load)
        def save_task():
            key,title,note=[e.get().strip() for e in entries]
            if key in tasks and not messagebox.askyesno("تعديل","تحديث المهمة "+key+"؟",parent=w):
                return
            hub.activity(SimpleNamespace(cmd="task",path=root,id=key,title=title,note=note,status=list(NAMES)[state.current()]))
            done()
        btn("حفظ مهمة جديدة أو تعديل المحددة",save_task)
    else:
        rows=list(hub.status(root)["sessions"].values())
        label("سجلات مستوردة فقط   ·   "+str(len(rows)))
        canvas=tk.Canvas(w,bg=card,height=290,highlightthickness=0)
        canvas.pack(fill="x",padx=24,pady=10)
        values=[sum(row[k] for row in rows) for k in ("input_tokens","output_tokens")]
        if rows:
            for i,(title,count,color) in enumerate(zip(["المدخلات","المخرجات"],values,["#119c91","#517bd9"])):
                y=55+i*108
                canvas.create_text(530,y,text=f"{title}    {count:,}",anchor="e",fill=fg,font=("Segoe UI",13,"bold"))
                canvas.create_rectangle(530-495*count/max(*values,1),y+20,530,y+46,fill=color,outline="")
            label(f"الإجمالي   {sum(values):,}   توكن")
        else:
            canvas.create_text(280,138,text="استورد سجل جلسة لعرض الرسم",fill=fg,font=("Segoe UI",14))
        def load_usage():
            f=filedialog.askopenfilename(parent=w,filetypes=[("JSONL","*.jsonl")])
            if f:
                hub.activity(SimpleNamespace(cmd="usage",path=root,file=Path(f)))
                done()
                open_panel(win,root,kind,palette,refresh)
        btn("استيراد سجل JSONL",load_usage)
    return w
