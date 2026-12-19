# Hussam AI DevKit 2.0.0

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
