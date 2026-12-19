# Hussam AI DevKit 2.1.0

أداة مركزية محلية لتوليد مهارات Codex حسب ملفات المشروع. تحتاج Git وPython 3.11 أو أحدث. لا تحتاج مكتبات خارجية أو مفاتيح. تعمل من نسخة موثوقة منفصلة عن مستودعات التطبيقات.

## تجربة مشروع واحد في PowerShell

من مجلد الحزمة، اختر جذر مشروع حقيقي على فرع عمل. راجع حالة Git أولًا.

    python -B -m unittest -v
    python install.py detect C:/code/hussam-commerce
    python install.py doctor C:/code/hussam-commerce
    python install.py init C:/code/hussam-commerce
    python install.py init C:/code/hussam-commerce --apply

يتحقق doctor من توفر الأدوات في PATH دون تثبيتها. يقتصر الكشف على ملفات Git المتتبعة، ويقرأ ملفات الحزم داخل المجلدات الفرعية. يغطي Node وReact وNext.js وTypeScript وStrapi وPython وDjango وDocker وOSM. يكتشف التجارة من تبعيات محددة مثل stripe. أضف commerce يدويًا لمشاريع Tap وتمارا التي لا تحمل مؤشرًا معروفًا.

افتح جلسة Codex جديدة من جذر المشروع بعد مراجعة الملفات. توجد المهارات في .agents/skills/hussam-*/SKILL.md. احتفظ بتعليمات AGENTS.md ومجلد أدوات المرحلة صفر. لا تعدّل الملفات المولدة يدويًا. خصص .hussam/local.json مثل المثال ثم شغّل update.

    {"add":["commerce"],"exclude":[],"checks":["Review checkout with fake payments"]}

من جذر المشروع المستهدف

    python .hussam/agent.py brief
    python .hussam/agent.py plan
    python .hussam/agent.py short python -B -m unittest

يعرض plan اقتراحات فقط. short يشغل أمرًا موثوقًا ويعرض آخر 1200 حرف كحد أقصى ويعيد رمز الخروج. تجنب أوامر الأسرار.

## التحديث المركزي

حدّث نسخة الحزمة المركزية إلى إصدار موثوق، ثم انسخ سجل المشاريع مرة واحدة وعدّل المسارات حسب جهازك. المسارات النسبية تبدأ من مجلد السجل. لا تسجل projects.json في Git. يجب تهيئة كل مشروع أولًا.

    Copy-Item projects.example.json projects.json
    python install.py update C:/code/hussam-commerce
    python install.py update-all projects.json
    python install.py update-all projects.json --apply

الوضع الافتراضي معاينة. لا دمج أو نشر أو رفع تلقائي. يراجع كل مشروع مستقلًا، ويوقف الكتابة فيه عند تعارض بصمة ملف مُدار، ويتابع المشاريع الأخرى. الرمز 2 يدل على تعارض أو خطأ. انقل تخصيصاتك إلى local.json أو مهارة مستقلة ثم استرجع الملف المولد من نسخة موثوقة بعد مراجعة الفرق. لا تُحذف المهارات القديمة تلقائيًا وقد تظل ظاهرة حتى تراجعها يدويًا. الكتابة ذرية لكل ملف فقط. استخدم فرعًا نظيفًا وراجع git status والتغييرات والملفات الجديدة قبل تسجيلها.

## حدود الإصدار

لا يقرأ بيانات العملاء ولا يشغل scripts من package.json تلقائيًا. يقرأ ملفات تعريف المشروع ولا يستنتج كل قواعد العمل. اختبارات الوحدة تستخدم مستودعات مؤقتة. لا يوجد قياس لتوفير التوكن أو ضمان اكتشاف المهارات في إصدار محدد من تطبيق سطح المكتب.

## الإصدار 2.1.0 • إدارة عدة مشاريع

شغّل الأوامر من نسخة الحزمة المركزية. استخدم Python 3.11 أو أحدث. لا تستبدل projects.json الموجود بالملف التجريبي. نفّذ جميع أوامر الإدارة على مستودعات موثوقة وبالتتابع. احتفظ بنسخة محلية من المجلد المخفي .devkit قبل نقل الحزمة إلى جهاز آخر. يحتوي على بيانات المهام والنسخ الاحتياطية محليًا دون تشفير. يمكن تعيين HUSSAM_STATE إلى مجلد خاص خارج المستودع قبل أول استخدام.

### الفحص والتسجيل على Windows

    git pull --ff-only
    python -B -m unittest -v
    python hub.py scan C:/code
    python hub.py scan C:/code --apply
    python hub.py dashboard
    Start-Process .\dashboard.html

يفحص المجلد حتى عمق مستويين ويمكن تغييره باستخدام --depth. يتجاهل الحزمة والمستودعات المتداخلة ونسخ العمل المرتبطة بملف .git. التسجيل يضيف المسارات إلى projects.json دون حذف القديم أو تعديل المشاريع. اعمل من فروع نظيفة. نفّذ init للمشاريع الجديدة فقط. وجود أدوات OSM القديمة وحدها لا يعتبر تثبيتًا للإصدار 2.

    python install.py init C:/code/hussam-commerce --apply
    python install.py update-all projects.json
    python install.py update-all projects.json --apply

### النسخ والتراجع

يحفظ كل تطبيق تغييرات فعلية نسخة للملفات المتأثرة قبل الكتابة. التراجع يستعيد آخر عملية لهذا المسار ويزيل فقط الملفات التي أنشأتها تلك العملية إذا بقيت مطابقة. يتوقف عند وجود تعديلات محلية متعارضة. لا يعيد سجل Git أو التطبيق أو قواعد البيانات. لا توجد نسخ رجعية لعمليات الإصدار 2.0.

    python hub.py rollback C:/code/hussam-commerce
    python hub.py rollback C:/code/hussam-commerce --apply

### مهام وذاكرة محلية

    python hub.py task C:/code/hussam-commerce --id CART-01 --title "اختبار دمج السلة" --status doing --note "مراجعة الكميات"
    python hub.py memory C:/code/hussam-commerce

الحالات todo وdoing وblocked وdone. إعادة استخدام المعرف تحدّث المهمة نفسها. هذا سجل مساعد لا يعدّل STATUS.json المعتمد في OSM. أعد توليد dashboard بعد التغييرات. التقرير ثابت للقراءة فقط ويعرض مسارات الجهاز، فلا ترفعه مع المستودع.

### استيراد استهلاك التوكن

    python hub.py usage C:/code/hussam-commerce --file C:/private/session-01.jsonl
    python hub.py dashboard

اختر ملف JSONL مستقلًا لكل جلسة يحتوي أحداث turn.completed مع usage.input_tokens وusage.output_tokens. تُجمع المدخلات والمخرجات دون إضافة cached_input_tokens مرة ثانية. لا يُحفظ نص المحادثة. إعادة استيراد المسار نفسه تستبدل الإجمالي، ونقل الملف لمسار آخر قد يكرر العد. لا يقرأ التطبيق السجل الشخصي تلقائيًا ولا يحسب تكلفة الاشتراك.

### التحديثات والتكاملات

    python hub.py latest

يستعلم فقط عن وسوم الإصدارات المستقرة في GitHub بصيغة vX.Y.Z أو X.Y.Z. عند غياب الوسوم يقارن معرّف main بالإصدار المحلي ويطلب المراجعة عند اختلافهما. يتطلب الوصول إلى المستودع عبر Git. لا ينزّل أو يشغّل تحديثًا تلقائيًا.

ملف mcp.example.toml قالب اختياري معطل. لا يجري المثبت أي تعديل لإعدادات Codex. راجع الأمر المتاح عبر serena start-mcp-server --help أو context7-mcp --help بعد تثبيته من المصدر الرسمي. انسخ فقط الجزء المطلوب إلى إعدادات Codex وعدّل enabled بعد المراجعة. قد يرسل Context7 استعلامات إلى خدمة خارجية، فلا تدخل بيانات خاصة أو كود الشركة. لا تُضمّن مفاتيح في المستودع. لم يتم تشغيل أي من الخادمين أثناء التحقق.

مراجع [Codex MCP](https://developers.openai.com/codex/mcp/) و[Serena](https://github.com/oraios/serena) و[Context7](https://github.com/upstash/context7).

## 2.1.1 • لوحة التعليمات وتغيير المسارات

من PowerShell داخل مجلد DevKit، نفّذ الأمرين حتى إن لم تسجل أي مشروع بعد. افتح أي عنوان في دليل التشغيل لرؤية الأوامر والنتيجة المتوقعة.

    python hub.py dashboard
    Start-Process .\dashboard.html

### مثال لترحيل مشروع واحد

قبل النقل أغلق الأدوات التي تغيّر السجل واحتفظ بنسخة من مشاريعك وملفي projects.json ومجلد .devkit داخل الحزمة (أو HUSSAM_STATE إذا خصصته). انقل مجلد المشروع كاملًا مع الملفات المخفية. عند نقل الحزمة نفسها إلى جهاز آخر استرجع السجل والحالة أولًا مع الاحتفاظ بالمسارات الأصلية في السجل. النقل المدعوم هنا بين مسارات مطلقة على نظام التشغيل نفسه. لا تستخدم init لإصلاح مسار قديم.

    python hub.py paths
    $Old = "C:\code\hussam-commerce"
    $New = "D:\Projects\Hussam Store"
    git -C "$New" status -sb
    python hub.py relocate "$Old" --to "$New"

تحقق من المسارين ووجود السجل وعدد النسخ. تأكد من هوية المشروع بنفسك، فالأداة لا تستطيع إثبات هوية مستودع لم يعد موجودًا. إذا كان لديك سجل سابق وظهرت Activity False وSnapshots 0، فتأكد من استرجاع .devkit أولًا. عند صحة المعاينة نفذ التالي.

    python hub.py relocate "$Old" --to "$New" --apply
    python hub.py paths
    python hub.py memory "$New"
    python install.py update "$New"
    python hub.py dashboard
    Start-Process .\dashboard.html

كرر ذلك لكل مسار تغيّر. تحفظ الأداة نسخة من السجل في .devkit/registry-history، وتنسخ الحالة المحلية مع إعادة ربط النسخ الاحتياطية النشطة، وتترك الأصل محفوظًا. ترفض دمج سجلين أو استبدال ارتباط مشروع لا يزال موجودًا. لا تستخدم المسار القديم لمشروع مختلف قبل أرشفة حالته القديمة. إذا بقي المشروع القديم فاعتبر النسخة الجديدة مستقلة وسجلها عبر scan. لا تغيّر هذه الأوامر سجل المشاريع داخل تطبيق Codex أو أي إعدادات خاصة بالتطبيقات.

### مسارات داخل التطبيق

راجع مسارات وحدات التخزين في Docker وملفات الإعداد المحلية وأوامر البناء. فضّل المسارات النسبية عندما يسمح التطبيق بذلك. للبحث عن أسماء الملفات المتتبعة التي تذكر المسار القديم دون طباعة محتواها استخدم:

    git -C "$New" grep -l -F -e "$Old" -e ($Old.Replace('\','/'))

افحص الملفات غير المتتبعة مثل .env محليًا دون إرسال محتواها. لا تستبدل كل النتائج تلقائيًا، فقد تكون إحداها مسار خادم أو مرجعًا تاريخيًا. اختبر التطبيق بعد تعديل الإعدادات في بيئة تطوير.
