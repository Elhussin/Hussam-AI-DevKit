"""Self-contained, no scripts, no automatic command execution."""
from html import escape


def guide():
    steps = [
        ("تجهيز الجهاز", "افتح PowerShell في مجلد الحزمة. تأكد من وجود Git وPython 3.11 أو أحدث. إذا كانت نسختك من GitHub، حدّثها قبل البدء.", "python --version\ngit --version\ngit pull --ff-only\npython -B -m unittest -q", "تظهر OK عند نجاح الاختبارات. تجنب git pull في نسخة ZIP."),
        ("تحديد المجلدات", "عدّل القيم أدناه لتطابق جهازك. نفّذها مرة في كل نافذة PowerShell. الأول مجلد يجمع المشاريع والثاني جذر مشروع واحد.", '$Base = "C:\\code"\n$Project = "C:\\code\\hussam-commerce"\ngit -C "$Project" status -sb', "راجع اسم الفرع. إذا انتقلت مشاريع سابقة ابدأ بخطوة نقل المسار قبل إعادة التسجيل."),
        ("اكتشاف المشاريع وتسجيلها", "نفّذ السطر الأول للمعاينة. نفّذ الثاني بعد مراجعة الأسماء. يمكن تكراره لمجلد رئيسي آخر.", 'python hub.py scan "$Base"\npython hub.py scan "$Base" --apply\npython hub.py paths', "OK تعني وجود علامة Git. CHECK تعني أن المسار يحتاج مراجعة. التسجيل لا يثبّت الأدوات."),
        ("تهيئة مشروع للمرة الأولى", "اختر فرع عمل نظيفًا. لا تكرر init على مشروع سبق تجهيزه. عاين القائمة قبل تنفيذ آخر سطر.", 'python install.py detect "$Project"\npython install.py doctor "$Project"\npython install.py init "$Project"\npython install.py init "$Project" --apply', "راجع ملفات .hussam والمهارات داخل .agents ثم افتح جلسة Codex جديدة."),
        ("تحديث مشروع أو جميع المشاريع", "اختر update لمشروع واحد أو update-all للجميع. أضف --apply إلى نهاية الأمر المختار بعد مراجعة المعاينة.", 'python install.py update "$Project"\npython install.py update-all projects.json', "عند CONFLICT راجع الملف المعدل. لا تفرض استبداله. ضع إعداداتك في .hussam/local.json."),
        ("نقل المسار أو تغيير اسم المجلد", "انقل المشروع بنفسك أولًا مع .git و.hussam و.agents. تحقق أن المسار الجديد للمشروع نفسه. عاين النقل ثم نفّذ سطر التطبيق مرة واحدة لكل مشروع.", '$Old = "C:\\code\\hussam-commerce"\n$New = "D:\\Projects\\Hussam Store"\ngit -C "$New" status -sb\npython hub.py relocate "$Old" --to "$New"\npython hub.py relocate "$Old" --to "$New" --apply\n$Project = $New\npython hub.py paths\npython hub.py memory "$Project"', "تُحدّث أداة النقل السجل وتنسخ الذاكرة والنسخ الاحتياطية. لا تغيّر مسارات التطبيق الداخلية. إذا بقي الأصل، سجّل النسخة كمشروع مستقل."),
        ("حفظ المهمة واستئناف العمل", "عدّل الرقم والعنوان. أعد استخدام الرقم نفسه لتغيير الحالة إلى doing أو blocked أو done.", 'python hub.py task "$Project" --id A01 --title "مراجعة المشروع" --status doing\npython hub.py memory "$Project"', "تظهر المهام المحلية في اللوحة بعد إعادة توليدها."),
        ("استيراد استهلاك التوكن عند توفره", "اختياري. استخدم ملف جلسة JSONL يحتوي أحداث turn.completed مع usage. لا تشارك ملف الجلسة.", 'python hub.py usage "$Project" --file "D:\\Private\\session.jsonl"', "غياب بيانات الاستخدام يظهر كقيمة غير متاحة."),
        ("التراجع عن آخر تثبيت أو تحديث", "تحقق من عدد الملفات في المعاينة قبل تطبيق التراجع. يتوقف الأمر عند وجود تعديل محلي متعارض.", 'python hub.py rollback "$Project"\npython hub.py rollback "$Project" --apply', "يستعيد ملفات الحزمة فقط. لا يعكس نقل المجلد أو بيانات التطبيق."),
        ("تحديث اللوحة", "أعد تنفيذ الأمرين بعد كل تغيير. هذه الصفحة محلية للقراءة فقط.", 'python hub.py dashboard\nStart-Process .\\dashboard.html', "تظهر الحالة وقت إنشاء التقرير.")
    ]
    body = "".join(f'<details><summary>{i} · {escape(title)}</summary><p>{escape(intro)}</p><pre dir="ltr">{escape(code)}</pre><small>{escape(note)}</small></details>'
                   for i,(title,intro,code,note) in enumerate(steps,1))
    return '<article id="guide"><h2>دليل التشغيل خطوة بخطوة</h2><p>اضغط على عنوان لعرض التعليمات. انسخ الأوامر سطرًا بسطر إلى PowerShell بعد تعديل المسارات. لا تنفذ جميع الخطوات بالتتابع، فالنقل والتراجع اختياريان.</p>'+body+'</article>'
