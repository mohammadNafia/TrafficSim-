# -*- coding: utf-8 -*-
"""Content of the TrafficSim team defence guide — SHORT edition (max 20 A4 pages).

Single source for HTML/PDF and DOCX. Block types (tuples):
  ("h1", ar, en)            bilingual section heading (no automatic page break)
  ("h2", ar, en)            bilingual sub-heading
  ("p", ar)                 Arabic paragraph (RTL)
  ("en", en)                English paragraph (LTR)
  ("ul", [ar...]) / ("ol", [ar...])
  ("code", path, a, b, must)  verbatim excerpt of repo file lines a..b; `must` must occur in line a
  ("pre", text, caption)    LTR block (program output, commands)
  ("img", path, cap_ar, cap_en, width_cm)
  ("table", headers, rows, "rtl"|"ltr")
  ("tip", ar) / ("warn", ar)  callout boxes
  ("say", ar, en)           a script to say aloud, in both languages
  ("qa", q_ar, a_ar, q_en, a_en)   numbered question with model answers
  ("cols", [blocks], [blocks])     two columns side by side in the PDF (sequential in DOCX)
  ("toc",)                  compact list of the h1 headings
  ("pagebreak",)
Inline markup inside text: `code` and **bold**.
All numbers come from web/deliverables/FACTS.md, from the code, or from running the unchanged engine
(the build script re-runs the examples and checks them).
The full 61-page edition is kept outside the repo; this edition keeps only what is needed on the day.
"""

TITLE_AR = "دليل الفريق للمناقشة — النسخة المختصرة"
TITLE_EN = "TrafficSim — Team Defence Guide (short edition)"

COVER = {
    "uni_ar": "جامعة النهرين — كلية الهندسة",
    "uni_en": "Al-Nahrain University — College of Engineering",
    "dept_ar": "قسم هندسة الذكاء الاصطناعي والإنسان الآلي — المرحلة الثالثة / شعبة A",
    "dept_en": "Department of Artificial Intelligence and Robotics Engineering — Third stage, Section A",
    "project_ar": "مشروع TrafficSim: محاكاة مرور لمدينة شبكية مع مدينة حيّة مشتركة على الويب",
    "project_en": "TrafficSim: a grid-city traffic simulator with a shared live web city",
    "students": [
        ("محمد نافع ناظم", "Mohammed Nafea Nadhem"),
        ("محمد باقر", "Mohammed Baqir"),
        ("كرار احمد عبيس", "Karrar Ahmed Obais"),
        ("مصطفى لازم صيوان", "Mustafa Lazim Saiwan"),
    ],
    "supervisor": ("د. ماهر", "Dr. Maher"),
    "blanks": [
        ("اسم المادة / رمزها", "Course name / code"),
        ("الأرقام الجامعية", "Student IDs"),
        ("تاريخ المناقشة", "Defence date"),
    ],
    "note_ar": "هذا الدليل داخلي للفريق فقط — للتحضير، وليس للتسليم.",
    "note_en": "Internal team document for preparation — not a submission.",
}

S1, S2, S3, S4 = "محمد نافع ناظم", "محمد باقر", "كرار احمد عبيس", "مصطفى لازم صيوان"

B = []  # the blocks
add = B.append


def qa(q_ar, a_ar, q_en, a_en):
    add(("qa", q_ar, a_ar, q_en, a_en))


# =====================================================================================
# 1. Summary + pitches
# =====================================================================================
add(("toc",))
add(("h1", "١. ملخص المشروع في صفحة", "1. One-page project summary"))
add(("table", ["البند", "الخلاصة"], [
    ["الفكرة", "محاكاة مرور لمدينة شبكية W×H، دقيقة بدقيقة: إشارات، طوابير، مركبات أولوية (إسعاف)، أعمال طرق، وأقصر مسار لكل مركبة."],
    ["المحرك `TrafficSim/`", "Python بالمكتبة القياسية فقط (`heapq`, `dataclasses`, `enum`). ١٣ ملفًا، ٢٧٣٣ سطرًا. **٥٩ اختبار وحدة — كلها ناجحة**."],
    ["الإشارة", "أخضر ٣ ← أصفر ١ ← أحمر ٥ دقائق. الأخضر يمرّر `flow` = ٢، الأصفر `flow // 2` = ١، الأحمر ٠. الدورة ٩ دقائق مع دقيقة حمراء للجميع."],
    ["الأولوية", "الإسعاف يُدرج في **أول** الطابور (`insert(0, …)`) ويعبر الأحمر إذا الشارع التالي فيه مكان."],
    ["المسار", "دايكسترا (Dijkstra) مع كومة ثنائية `heapq`؛ الوزن = زمن السير؛ الطرق المغلقة تُتخطّى؛ كل المسارات يعاد حسابها عند تغيير أي طريق."],
    ["الويب `web/`", "خادم FastAPI يستورد المحرك **بدون تغيير أي سطر** (٢٥/٢٥ ملفًا متطابقة بـ SHA-256) + واجهة React و three.js."],
    ["المدينة الحية", "مدينة واحدة مشتركة عبر WebSocket؛ الخادم صاحب الحالة (server-authoritative) وساعته وحدها تحرّك الزمن. الانضمام بمسح QR."],
    ["النشر", "Railway (Docker من `web/Dockerfile`، نسخة واحدة، europe-west4، HTTPS بشهادة Let's Encrypt)."],
    ["الاختبارات", "المحرك ٥٩ OK · الخادم ٤٨ ناجحًا · الواجهة tsc نظيف + ١١ Vitest · الإنتاج ١٦/١٦ فحصًا (٨ عملاء معًا)."],
    ["الرابط", "https://trafficsim-web-production.up.railway.app (رابط الانضمام في QR: `/?join`)"],
], "rtl"))
add(("h2", "نص الـ٣٠ ثانية", "30-second pitch"))
add(("say",
     "مشروعنا TrafficSim يحاكي المرور في مدينة شبكية دقيقة بدقيقة: لكل تقاطع أربع إشارات (أخضر ٣، أصفر ١، أحمر ٥) ولكل إشارة طابور، "
     "والإسعاف يتقدم لأول الطابور، وكل مركبة تختار طريقها بدايكسترا. المحرك بايثون نقي مع ٥٩ اختبارًا ناجحًا، "
     "وفوقه بنينا مدينة حية واحدة على الويب يدخلها أي شخص بمسح رمز QR، والخادم وحده يملك حالتها.",
     "TrafficSim simulates a grid city minute by minute: four lights per crossroad (green 3, yellow 1, red 5), a queue per light, "
     "ambulances jump to the front, and every vehicle routes with Dijkstra. The engine is pure Python with 59 passing tests, "
     "and on top of it we built one shared live web city that anyone can join by scanning a QR code; the server alone owns its state."))
add(("h2", "نص الدقيقتين", "2-minute pitch"))
add(("say",
     "مشروعنا اسمه TrafficSim، وهو محاكاة مرور لمدينة على شكل شبكة (grid). كل تقاطع (crossroad) فيه أربع إشارات مرور: شمال وشرق وجنوب وغرب، "
     "وكل إشارة تدور بين الأخضر ٣ دقائق، والأصفر دقيقة واحدة، والأحمر ٥ دقائق. بين كل تقاطعين متجاورين يوجد شارعان باتجاه واحد (one-way). "
     "عند كل إشارة طابور (queue) للمركبات القادمة من تلك الجهة، والأخضر يمرّر مركبتين في الدقيقة، والأصفر مركبة واحدة، والأحمر لا شيء. "
     "المركبات ذات الأولوية مثل الإسعاف تدخل في أول الطابور ويمكنها عبور الأحمر إذا كان الشارع التالي فيه مكان. "
     "كل مركبة تختار طريقها بخوارزمية دايكسترا (Dijkstra) باستخدام كومة ثنائية (binary heap)، وإذا أُغلق طريق بسبب أعمال طرق (roadworks) يُعاد حساب مسارات كل المركبات فورًا. "
     "المحرك مكتوب ببايثون فقط بدون مكتبات خارجية، وفيه ٥٩ اختبار وحدة (unit tests) كلها ناجحة. "
     "بعدها بنينا طبقة ويب: خادم FastAPI يغلّف المحرك الأصلي بدون أن نغيّر فيه سطرًا واحدًا، وواجهة React و three.js تعرض المدينة ثلاثية الأبعاد. "
     "والميزة الأهم: «مدينة حية» واحدة مشتركة عبر WebSocket — الخادم هو صاحب الحالة الوحيد (server-authoritative)، وأي شخص يمسح رمز الـQR بهاتفه يرى نفس المدينة ويضيف سيارات. "
     "المشروع منشور على Railway، واختبرناه بثمانية عملاء في نفس الوقت ونجحت ١٦ فحصًا من ١٦.",
     "Our project, TrafficSim, simulates traffic in a grid city. Every crossroad has four traffic lights — North, East, South and West — "
     "cycling Green 3 minutes, Yellow 1, Red 5. Neighbouring crossroads are joined by two one-way streets. Each light has a queue of the vehicles arriving from its side; "
     "green releases two vehicles per minute, yellow one, red none. Priority vehicles such as ambulances join the front of the queue and may pass a red light if the next street has room. "
     "Every vehicle plans its route with Dijkstra's algorithm using a binary heap, and when roadworks close a road every route is replanned at once. "
     "The engine is pure Python, standard library only, with 59 passing unit tests. On top of it we built a web layer: a FastAPI backend that wraps the original engine without changing a single line, "
     "and a React and three.js frontend that draws the city in 3D. The key feature is one shared live city over WebSockets: the server owns the state, "
     "and anyone who scans the QR code sees the same city and can add vehicles. It is deployed on Railway, and a production test with eight simultaneous clients passed 16 of 16 checks."))
add(("tip", "احفظوا الأفكار بالترتيب لا النص حرفيًا: مدينة ← إشارات ← طوابير ← أولوية ← دايكسترا ← اختبارات ← ويب ← مدينة حية ← نشر. "
            "قاعدة ذهبية: إذا لا تعرف الجواب قل «الذي نعرفه بالتأكيد هو كذا، والجزء الآخر لم نختبره» — لا تخترعوا أرقامًا."))

# =====================================================================================
# 2. Who presents what
# =====================================================================================
add(("h1", "٢. مَن يعرض ماذا", "2. Who presents what"))
add(("p", "هذا هو التوزيع المقترح الموجود في الدليل الكامل (**اقتراح فقط** — عدّلوه حسب شرائحكم). المجموع حوالي ١٨ دقيقة + الأسئلة. "
          "كل طالب «مرجع» في جزئه، لكن **الجميع** يجب أن يعرف نص الدقيقتين، توقيت الإشارة، ترتيب الدقيقة، ومثال دايكسترا."))
add(("table", ["المجموعة", "الطالب (اقتراح)", "الوقت", "المحتوى", "جملة المفتاح"], [
    ["١. الافتتاح والمشكلة", S1, "٢:٣٠", "الفريق، المشرف، الفكرة، لماذا محاكاة المرور",
     "«نريد نموذجًا نرى فيه كيف تتفاعل الإشارات والطوابير والطرق المغلقة وسيارات الطوارئ دقيقة بدقيقة.»"],
    ["٢. نموذج المدينة والإشارات والطوابير والأولوية", S3, "٤:٠٠", "الشبكة، الإشارة ٣/١/٥، FIFO، الإسعاف، مخطط الأصناف وآلة الحالات",
     "«الإشارة آلة حالات؛ الدورة ٩ دقائق مع دقيقة حمراء للجميع.»"],
    ["٣. الخوارزميات: الدقيقة ودايكسترا وأعمال الطرق", S4, "٤:٠٠", "ترتيب الدقيقة، دايكسترا مع الكومة، المثال، إعادة التخطيط",
     "«الترتيب الثابت يمنع أي مركبة من عبور شارعين في دقيقة واحدة.»"],
    ["٤. الويب والمدينة الحية والنشر + العرض الحي", S2, "٥:٠٠", "المعمارية، WebSocket، الأمان، Railway، العرض الحي بالـQR",
     "«ساعة الخادم وحدها تحرّك المدينة؛ المتصفحات ترسل نوايا وترسم.»"],
    ["٥. النتائج والاختبارات والقيود والخاتمة", S1, "٢:٣٠", "الاختبارات، القياسات، التدقيق A1–A8، التطوير المستقبلي",
     "«وثّقنا ثماني ملاحظات على المحرك بصراحة ولم نغيّره.»"],
], "rtl"))
add(("h2", "توزيع الأسئلة على المراجع (اقتراح)", "Who answers which questions (suggested)"))
add(("table", ["نوع السؤال", "يجيب أولًا", "أرقام الأسئلة في القسم ٥"], [
    ["الفكرة العامة، الاختبارات، القيود", S1, "س١–س٤، س٢٨–س٣١"],
    ["الأصناف، الإشارة، الطابور، الأولوية", S3, "س٥–س٧، س١٥–س١٨، س٣٣"],
    ["دايكسترا، التعقيد، ترتيب الدقيقة، أعمال الطرق", S4, "س٨–س١٤، س١٩–س٢٠"],
    ["الويب، WebSocket، الأمان، النشر، الصلاحيات", S2, "س٢١–س٢٧، س٣٢، س٣٤–س٣٥"],
], "rtl"))
add(("warn", "إذا سُئل زميلك ولم يكمل الجواب، أكمِل بلطف بجملة واحدة: «وأضيف أن…». لا تقاطع، ولا تتناقضوا في الأرقام — الأرقام كلها في هذا الدليل."))

# =====================================================================================
# 3. Cheat sheet
# =====================================================================================
add(("h1", "٣. ورقة المفاهيم الأساسية (Cheat sheet)", "3. Key concepts cheat-sheet"))
add(("h2", "الأصناف ومسؤولياتها", "Classes and responsibilities (engine + web)"))
add(("table", ["الملف / الصنف", "المسؤولية", "تفصيلة يسأل عنها الممتحن"], [
    ["`side.py` — `Side` (Enum)", "الجهات N/E/S/W، الخطوة لكل جهة، الجهة المقابلة", "(0,0) أعلى اليسار، x نحو الشرق، y نحو الجنوب ← الشمال `(0, -1)`"],
    ["`street.py` — `Street`", "شارع باتجاه واحد: `travel_time` (١)، `capacity` (١٠٠)، `closed`", "لا تجاوز (FIFO)؛ `enter` يرجع False إذا مغلق أو ممتلئ"],
    ["`traffic_light.py` — `TrafficLight`", "آلة حالات أخضر/أصفر/أحمر + طابور (سعة ٥٠)", "`add_to_queue`: الأولوية `insert(0)` والعادية `append`"],
    ["`vehicle.py` — `Vehicle` (`@dataclass`)", "الاسم، البداية، الوجهة، الأولوية، المسار، الأزمنة", "`field(default_factory=list)` حتى لا تشترك المركبات بقائمة واحدة"],
    ["`crossroad.py` — `Crossroad`", "٤ إشارات + حتى ٤ شوارع خارجة؛ يطلق المركبات من مقدمة الطوابير", "إذا الشارع التالي ممتلئ ينتظر الطابور كله خلف الأولى"],
    ["`city.py` — `City`", "تبني الشبكة، تضيف المركبات، `tick()`، أعمال الطرق، إعادة التخطيط", "القيم الافتراضية في الأسطر ١١–١٤؛ `tick` في الأسطر ٢٠٥–٢٢٤"],
    ["`shortest_path.py`", "دالة `find_shortest_path` (دايكسترا)", "ترجع `(path, minutes)` أو `([], None)` إذا لا يوجد طريق"],
    ["`menu.py`, `commands.py`, `reports.py`, `texts.py`", "واجهة الكونسول، الأوامر، الطباعة، النصوص بالعربي والإنكليزي", "فصل الاهتمامات: لذلك أضفنا الويب بدون تغيير المنطق"],
    ["`web/backend/app/engine.py`, `simulation.py`", "يستورد المحرك الأصلي، يحوّل الحالة إلى JSON، رقم نسخة `version`", "مُحوّلات (adapters) لا تغيّر السلوك"],
    ["`web/backend/app/live.py` — `LiveRoom`", "المدينة الحية: الساعة، المضيف/الضيف، الحدود، منع التكرار، البث", "كل تغيير تحت `ENGINE_LOCK`؛ تجديد المدينة عند ٢٠٠٠ مركبة"],
    ["`web/frontend/src/` (`store.ts`, `live/client.ts`)", "مخزن zustand، عميل WebSocket، الرسم ثلاثي الأبعاد", "المتصفح **يرسم فقط** ولا يحاكي"],
], "rtl"))

add(("h2", "الإشارة: أخضر ٣ / أصفر ١ / أحمر ٥", "Traffic light: Green 3 / Yellow 1 / Red 5"))
add(("cols",
     [("img", "web/deliverables/assets/diagrams/fig3-light-state-machine.png",
       "آلة حالات الإشارة (`traffic_light.py:22-24`)", "Light state machine", 9)],
     [("ul", ["العدّاد `minutes_in_state` يبدأ من ١؛ عندما يصبح أكبر من مدة اللون (`>`) ننتقل للون التالي.",
              "الشمال/الجنوب يبدآن **أخضر**؛ الشرق/الغرب يبدآن **أحمر عند الدقيقة ١ من ٥** فيصبحان أخضر في **الدقيقة ٥**.",
              "الدورة **٩ دقائق** (٣+١+٥)، ومعها دقيقة حمراء للجميع: الدقائق ٩، ١٨، ٢٧…",
              "الإطلاق: أخضر = `flow` (٢)، أصفر = `flow // 2` (١)، أحمر = ٠."])]))
add(("pre", "minute  1 2 3 4 5 6 7 8 9 | 10 11 12 13 14 15 16 17 18\nN/S     G G G Y R R R R R |  G  G  G  Y  R  R  R  R  R\nE/W     R R R R G G G Y R |  R  R  R  R  G  G  G  Y  R",
     "Light phases (ENGINE-AUDIT.md A5): minutes 9, 18, 27 ... are red in every direction"))

add(("h2", "طابور الأولوية: الإدراج في الموقع 0", "Priority queue: insert at index 0"))
add(("cols",
     [("code", "TrafficSim/traffic_light.py", 66, 72, "if self.is_queue_full()")],
     [("ul", ["العادية: `append` ← آخر الطابور (FIFO).",
              "الأولوية: `insert(0, …)` ← أول الطابور. إسعافان؟ الأحدث يصبح أمام الأقدم (LIFO بينهما — A2).",
              "عند الإطلاق: الإسعاف يعبر حتى **بدون فتحة** (حتى على الأحمر) إذا الشارع التالي غير ممتلئ؛ على الأخضر يستهلك فتحة عادية.",
              "الإسعاف **ينتظر** إذا الشارع التالي ممتلئ."])]))

add(("h2", "ترتيب الدقيقة الواحدة `City.tick()`", "Tick order (city.py:205-224)"))
add(("cols",
     [("img", "web/deliverables/assets/diagrams/fig4-tick.png", "الدقيقة الواحدة", "One tick", 8.6)],
     [("ol", ["`minute += 1` ومسح الأحداث.",
              "**(٠)** كل مركبة تعدّ الدقيقة **سيرًا أو انتظارًا** — قبل أي حركة.",
              "**(١)** كل تقاطع يحدّث إشاراته الأربع.",
              "**(٢)** كل شارع يتقدم: الواصلة لنهايته تصل لوجهتها أو تنضم لطابور الإشارة التالية (أو تنتظر على الشارع إذا الطابور ممتلئ).",
              "**(٣)** كل تقاطع يطلق مركبات من مقدمة كل طابور إلى شارعها التالي.",
              "إرجاع الأحداث."]),
      ("tip", "لماذا هذا الترتيب؟ الشوارع تتقدم **قبل** الإطلاق، فالمركبة التي دخلت شارعًا الآن لا تتقدم عليه في نفس الدقيقة ← لا عبور لشارعين في دقيقة واحدة.")]))
add(("p", "**المركبة الجديدة** تنتظر عند الإشارة **المقابلة** لأول حركة: إذا ستتحرك شرقًا تنتظر عند إشارة الغرب. "
          "**مثال حقيقي من المحرك** (مدينة ٣×١، `Car1` و `Car2` ثم `Amb` من (0,0) إلى (2,0)): الطابور في الدقيقة ٠ هو `['Amb', 'Car1', 'Car2']`؛ "
          "الإسعاف عبر الأحمر في الدقيقة ١ ووصل بعد **٣ دقائق** (سير ٢ + انتظار ١)؛ السيارتان خرجتا معًا عندما صار الشرق/الغرب أخضر في الدقيقة ٥ ووصلتا بعد **٧ دقائق** (سير ٢ + انتظار ٥). "
          "المخرج الكامل في `verified-outputs.txt`."))

add(("h2", "دايكسترا مع `heapq`", "Dijkstra with heapq (shortest_path.py)"))
add(("code", "TrafficSim/shortest_path.py", 28, 46, "while to_visit:"))
add(("cols",
     [("pre", "(0,0) --4-- (1,0) --1-- (2,0)\n  |           |           |\n  1           1           1\n  |           |           |\n(0,1) --1-- (1,1) --1-- (2,1)",
       "Example: 3x2 city, road (0,0)-(1,0) = 4 min"),
      ("pre", "@@DIJ_TRACE@@", "Real heap trace of the original find_shortest_path")],
     [("ul", ["**الكومة** `(distance, position)`: نسحب دائمًا الأصغر بـ O(log n).",
              "**إرخاء (relaxation):** إذا `distance + travel_time` أصغر ← نحدّث `distances` و `previous` وندفع.",
              "**الحذف الكسول (lazy deletion):** `heapq` لا تدعم decrease-key؛ ندفع نسخة أفضل، والقديمة `(4, (1,0))` تُسحب لاحقًا وتُتجاهل لأنها في `visited`.",
              "**التوقف عند سحب الهدف** لا عند دفعه: المسافة نهائية فقط عند السحب (الأوزان موجبة). لاحظوا `(1,0)`: ٤ ثم ٣.",
              "**التعادل:** مقارنة الـtuple — `(3,(1,0))` قبل `(3,(2,1))` ← نتيجة حتمية.",
              "**النتيجة:** `(0,0) -> (0,1) -> (1,1) -> (1,0) -> (2,0)` = **٤ دقائق** بدل الطريق المباشر ٥.",
              "**التعقيد:** `O((V+E) log V)`؛ في الشبكة E ≈ 4V. القياس: ٢٥ عقدة ٠٫١٠٥ ms، ١٦٠٠ عقدة ١٠٫٣٦١ ms.",
              "**طريق مغلق؟** يُتخطّى (`street.closed`). لا طريق؟ `([], None)` والمركبة تنتظر."])]))

add(("h2", "الويب والمدينة الحية في سطور", "Web / live architecture in a few lines"))
add(("img", "web/deliverables/assets/diagrams/fig2-architecture.png",
     "المعمارية: المحرك الأصلي ← عملية FastAPI واحدة ← حافة Railway ← المتصفحات", "Architecture", 12.5))
add(("ul", [
    "**server-authoritative:** مدينة واحدة (`LiveRoom`) في عملية واحدة؛ ساعة الخادم كل `1/speed` ثانية (السرعات ٠٫٥، ١، ٢، ٤) تستدعي `City.tick()` وتبث الحالة. المتصفح يرسل **نوايا** (intents) فقط ويرسم.",
    "**رقم النسخة `version`:** يزيد مع كل تغيير؛ المتصفح يتجاهل أي حالة أقدم. **منع التكرار:** كل أمر له `id`، والخادم يحفظ الجواب بمفتاح `client:id` (آخر ٣٠٠٠) فلا يُطبّق مرتين.",
    "**العميل البطيء:** تُرسل له أحدث حالة فقط (coalescing)؛ إرسال أطول من ١٠ ثوانٍ يغلق الاتصال (4408) والمتصفح يعيد الاتصال بتأخير أسي حتى ٨ ثوانٍ.",
    "**REST** للمدينة الخاصة فقط؛ أي كتابة على المدينة الحية عبر REST ← `403 live_readonly`.",
    "**نسخة واحدة (1 replica):** المدينة في ذاكرة عملية واحدة؛ نسختان = مدينتان مختلفتان.",
]))
add(("h2", "الصلاحيات في المدينة الحية (من `live.py`)", "Live-city permissions"))
add(("table", ["الدور", "ماذا يستطيع", "الحدود"], [
    ["ضيف (guest)", "**فقط:** إضافة مركبة (`add_vehicle`) وأعمال طرق على طريق واحد (`roadworks`: إغلاق، أو إعادة فتح طريق)",
     "مركبة كل **١٫٥ ث**؛ تغيير طريق كل **٤ ث**؛ **٣** طرق مغلقة كحد أقصى؛ **٦** مركبات نشطة لكل ضيف"],
    ["مضيف (host)", "كل ما سبق + `playback` (إيقاف/تشغيل/السرعة)، `step`، `reset`، `new_city`، `ambient`، `street`، `light`، `reopen_all`",
     "يُعرف بمفتاح سري `TRAFFICSIM_HOST_KEY` في متغيرات Railway، يُقارن بـ `hmac.compare_digest`"],
    ["المدينة كلها", "—", "١٥٠ شخصًا، ١٢ اتصالًا لكل IP، ١٢٠ مركبة نشطة، رسالة ≤ ٤٠٩٦ بايت، فحص Origin"],
], "rtl"))

add(("h2", "أرقام يجب حفظها", "Numbers to remember (FACTS.md)"))
add(("table", ["ماذا", "الرقم"], [
    ["الاختبارات", "المحرك ٥٩ OK · الخادم ٤٨ ناجحًا (٤١ دالة) · الواجهة ١١ Vitest + tsc نظيف · الإنتاج ١٦/١٦"],
    ["الإنتاج (٨ عملاء)", "الانضمام: الوسيط ٧٠١ ms · المركبة الجديدة عند الآخرين: الوسيط ١٠٠ ms · إعادة الاتصال ٤٣٩ ms"],
    ["E1 (٥×٥، ضغط المرور)", "نسبة الانتظار ٥٤٫٦٪ (١٠ مركبات) ← ٦٨٫٢٪ (١٦٠ مركبة)"],
    ["E2 (الأولوية)", "متوسط انتظار الإسعاف ١٫٠٠ دقيقة مقابل ٤٫٨٤ للعادية"],
    ["E3 (إغلاق ٤ طرق حول (2,2))", "متوسط الرحلة ٧٫٦٦ ← ٨٫١٧ دقيقة"],
    ["E5 (`tick`، ٧×٥)", "٤٠٠ مركبة ٠٫٧٤٨ ms؛ المدينة الحية: الوسيط ٠٫٦٠ ms"],
], "rtl"))

# =====================================================================================
# 4. Demo plan
# =====================================================================================
add(("pagebreak",))
add(("h1", "٤. خطة العرض الحي (Live demo)", "4. Demo plan"))
add(("cols",
     [("h2", "قبل العرض بساعة", "One hour before"),
      ("ol", ["افتحوا الرابط على حاسوب العرض؛ الحبة العلوية تقول «مباشر / Live».",
              "كونوا مضيفًا: افتحوا الرابط مرة واحدة مع `?host=<key>` **قبل توصيل جهاز العرض** — المفتاح عندكم بشكل خاص ولا يُكتب على أي شاشة أو شريحة أو محادثة. يجب أن يظهر تاج المضيف.",
              "جرّبوا من هاتف: امسحوا QR ← تفتح المدينة ولوحة الانضمام.",
              "الخطة (ب) والخطة (ج) جاهزتان في تبويب/نافذة أخرى."])],
     [("img", "web/deliverables/assets/qr/trafficsim-live-qr.png", "QR ← /?join",
       "https://trafficsim-web-production.up.railway.app/?join", 4.2)]))
add(("h2", "الخطوات أثناء العرض (حوالي ٤ دقائق)", "Steps (about 4 minutes)"))
add(("table", ["#", "ماذا تفعل", "ماذا تقول"], [
    ["١", "اعرضوا المدينة ثلاثية الأبعاد ٧×٥ وهي تتحرك.", "«مدينة واحدة يشغّلها الخادم بالمحرك الأصلي، دقيقة كل ثانية.»"],
    ["٢", "اعرضوا رمز QR (مطبوع أو زر «ادعُ الآخرين»).", "«امسحوا الرمز وستكونون في نفس المدينة.»"],
    ["٣", "راقبوا عدد المتصلين يزيد.", "«كل اتصال WebSocket؛ العدد يأتي من الخادم.»"],
    ["٤", "«أرسل سيارة» ثم «أرسل إسعافًا».", "«أُضيفت عبر `City.add_vehicle` وخُطط مسارها بدايكسترا؛ الكل يراها خلال حوالي ١٠٠ ms.»"],
    ["٥", "اتبعوا الإسعاف عند إشارة حمراء.", "«يُدرج في أول الطابور ويعبر الأحمر إذا الشارع التالي فيه مكان.»"],
    ["٦", "أداة «إغلاق طريق» (R) على طريق مزدحم.", "«الاتجاهان يُغلقان وكل المسارات يعاد حسابها فورًا — وهذا متاح للضيوف أيضًا ضمن الحدود.»"],
    ["٧", "طبقة Dijkstra (المفتاح 5) أو أداة أقصر مسار (P).", "«تتبّع حقيقي للكومة من الدالة الأصلية: push و pop والتجاهل الكسول.»"],
    ["٨", "كمضيف: إيقاف/تشغيل أو تغيير السرعة.", "«الوقت بيد المضيف فقط؛ الضيوف يضيفون مركبات ويغلقون طرقًا فقط.»"],
], "rtl"))
add(("h2", "الخطة (ب): لا يوجد إنترنت — التشغيل محليًا", "Plan B: no internet — run locally"))
add(("cols",
     [("pre", "cd web\npython start.py                  # serves on :8000\npython start.py --host 0.0.0.0   # phones on hotspot\n\n# frontend/dist already built (no Node needed):\ncd web\\backend\npython -m app --host 0.0.0.0 --port 8000",
       "Plan B commands (web/start.py, web/README.md)")],
     [("ul", ["افتحوا http://127.0.0.1:8000. يحتاج Python 3.10+، و Node.js 20+ فقط إذا الواجهة غير مبنية.",
              "للهواتف: نقطة اتصال (hotspot) + `--host 0.0.0.0`، وافتحوا `http://<laptop-IP>:8000` ثم «ادعُ الآخرين» — QR داخل التطبيق يشير للخادم المحلي (المطبوع يشير لـ Railway).",
              "محليًا لا مضيف إلا إذا ضبطتم المتغير `TRAFFICSIM_HOST_KEY` قبل التشغيل بمفتاح محلي خاص بكم.",
              "جرّبوها قبل يوم المناقشة — ليس لأول مرة أمام اللجنة."])]))
add(("h2", "الخطة (ج): صور الشاشة والكونسول", "Plan C: screenshots and console"))
add(("ul", ["صور الإنتاج: `assets/screenshots/prod-live-desktop-ar.jpg`, `prod-live-drawer-ar.jpg`, `prod-live-phone-ar.jpg`؛ وصور محلية في `web/docs/screenshots/v2/`.",
            "الكونسول الأصلي لا يحتاج إنترنت: `cd TrafficSim` ثم `python main.py --lang ar` ← الخيار ١ (عرض جاهز) ← «سيارة إسعاف وأعمال طرق».",
            "الاختبارات أمام اللجنة: `python -m unittest discover -s tests` داخل `TrafficSim` (٥٩ OK)، و `python -m pytest -q` داخل `web/backend` (٤٨ ناجحًا)."]))

# =====================================================================================
# 5. Q&A
# =====================================================================================
add(("h1", "٥. أهم الأسئلة والإجابات النموذجية (٣٥ سؤالًا)", "5. Top 35 questions and model answers"))
add(("p", "اخترناها من ٧٦ سؤالًا في الدليل الكامل. افهموا الفكرة وقولوها بأسلوبكم؛ الإنكليزي تحت كل جواب إذا سُئلتم بالإنكليزي."))

add(("h2", "أ) أساسيات", "A) Basics"))
qa("ما هدف المشروع؟",
   "محاكاة حركة المرور في مدينة شبكية بإشارات وطوابير وأولويات وأعمال طرق، مع إيجاد أقصر مسار لكل مركبة، ثم عرضها على الويب كمدينة حية مشتركة.",
   "What is the goal of the project?",
   "To simulate traffic in a grid city — lights, queues, priority vehicles, roadworks, shortest routes — and show it on the web as one shared live city.")
qa("كيف تُمثَّل المدينة؟",
   "شبكة W×H من التقاطعات، (0,0) أعلى اليسار، x نحو الشرق وy نحو الجنوب. بين كل جارين شارعان باتجاه واحد. في الكود: قاموس `crossroads` وقاموس `streets` بمفتاح (بداية، نهاية) — بحث O(1).",
   "How is the city represented?",
   "A W×H grid, (0,0) top-left; two one-way streets between neighbours, stored in dictionaries keyed by position and by (start, end).")
qa("ما القيم الافتراضية؟",
   "زمن السير ١ دقيقة، سعة الشارع ١٠٠، التدفق ٢ مركبة/دقيقة، سعة الطابور ٥٠ (`city.py` ١١–١٤). الإشارة أخضر ٣، أصفر ١، أحمر ٥.",
   "What are the defaults?", "Travel time 1 min, street capacity 100, flow 2 per minute, queue capacity 50; lights 3/1/5.")
qa("ما الفرق بين المحرك وتطبيق الويب؟",
   "المحرك برنامج كونسول أصلي لم يتغير (مكتبة قياسية فقط). الويب طبقة فوقه: خادم FastAPI يستورده ويحوّل حالته إلى JSON، وواجهة React ترسمها. كل قواعد المرور تبقى في المحرك.",
   "Engine vs web app?", "The engine is the unchanged console program; the web app imports it, serialises its state and draws it. All rules stay in the engine.")

add(("h2", "ب) البرمجة الكائنية وهياكل البيانات", "B) OOP and data structures"))
qa("ما الأصناف الرئيسية والعلاقات بينها؟",
   "`City` تملك `Crossroad` و `Street` وسجل `Vehicle` (تركيب composition). كل `Crossroad` يملك ٤ `TrafficLight` وحتى ٤ شوارع خارجة. الإشارة فيها طابور مركبات، والشارع فيه `VehicleOnStreet`.",
   "Main classes and relations?", "City owns crossroads, streets and the vehicle register; each Crossroad owns 4 lights and up to 4 outgoing streets; lights hold queues.")
qa("ما هيكل البيانات للطابور؟ ولماذا؟",
   "قائمة بايثون `list`، المقدمة هي الموقع 0. العادية `append` (FIFO) والأولوية `insert(0, …)`. الطوابير صغيرة (≤ ٥٠) فالقائمة كافية؛ `pop(0)` تكلفته O(n) و `deque` تحسين ممكن.",
   "Queue data structure?", "A Python list, front at index 0: append for regular, insert(0) for priority. Small queues (≤ 50); a deque would make pop(0) O(1).")
qa("لماذا `@dataclass` للمركبة و Enum للجهات والألوان؟",
   "المركبة غالبًا بيانات: `__init__` يُولَّد تلقائيًا، و `field(default_factory=list)` يعطي كل مركبة قائمتها. و Enum لقيم محدودة: لا أخطاء إملائية، مفاتيح آمنة للقواميس، وترجمة سهلة.",
   "Why a dataclass and Enums?", "Vehicle is mostly data, so the init is generated; Enums give a fixed, typo-proof set of values usable as dictionary keys.")

add(("h2", "ج) الخوارزميات والتعقيد", "C) Algorithms and complexity"))
qa("اشرح دايكسترا كما في الكود.",
   "نبدأ بمسافة ٠ للبداية في كومة ثنائية `heapq` (تعطي الأصغر بـ O(log n)). نسحب الأصغر؛ إذا زرناه نتجاهله؛ إذا هو الهدف نتوقف؛ وإلا نُرخي (relax) كل شارع **مفتوح**: إذا المسافة الجديدة أصغر نحدّثها ونحفظ السابق وندفع. ثم نعيد بناء المسار من `previous`.",
   "Explain Dijkstra as implemented.", "Pop the smallest; skip if visited; stop at the goal; otherwise relax every open street, pushing improvements; rebuild the path from `previous`.")
qa("ما التعقيد الزمني لدايكسترا هنا؟",
   "`O((V+E) log V)`، وفي الشبكة `E ≈ 4V` فيصبح عمليًا `O(V log V)`. القياس E4: ٢٥ عقدة ٠٫١٠٥ ms، ١٦٠٠ عقدة ١٠٫٣٦١ ms.",
   "Time complexity?", "O((V+E) log V); on a grid about O(V log V). Measured 0.105 ms (25 nodes) to 10.361 ms (1 600 nodes).")
qa("ما هو الحذف الكسول (lazy deletion)؟",
   "`heapq` لا تدعم decrease-key. ندفع نسخة جديدة بمسافة أصغر وتبقى القديمة، وعندما تُسحب نتجاهلها لأن العقدة في `visited` — في مثالنا سُحب `(4, (1,0))` وتُجوهل.",
   "What is lazy deletion?", "Instead of decrease-key we push a better entry; the stale one is skipped when popped because the node is already visited.")
qa("لماذا نتوقف عند سحب الهدف وليس عند دفعه؟",
   "لأن المسافة نهائية فقط عند السحب (والأوزان موجبة). عند الدفع قد يوجد طريق أقصر لم نكتشفه — مثل `(1,0)` في المثال: ٤ ثم ٣.",
   "Why stop at pop, not push?", "A distance is final only when popped; at push time a shorter path may still appear, as (1,0) did: 4 then 3.")
qa("متى تُحسب دايكسترا؟",
   "عند إضافة مركبة، وعندما يجد التقاطع أن الشارع المخطط مغلق، ولكل المركبات النشطة عند كل إغلاق/فتح/تعديل طريق (`replan_all_routes`).",
   "When is Dijkstra run?", "When a vehicle is added, when its planned street is closed, and for every active vehicle whenever a road changes.")
qa("هل مسار دايكسترا هو الأسرع فعلًا؟",
   "هو الأقصر في **زمن السير**؛ الانتظار عند الإشارات غير محسوب في الوزن (A7). في مثالنا التقدير ٢ دقيقة والفعلي ٧ للسيارات العادية. التطوير: وزن يشمل طول الطابور.",
   "Is the chosen route really the fastest?", "It is the shortest in driving time; waiting is not in the weight. Example: estimate 2 minutes, real trip 7.")

add(("h2", "د) منطق المحاكاة", "D) Simulation logic"))
qa("ما ترتيب الخطوات في الدقيقة الواحدة؟",
   "(٠) كل مركبة تعدّ الدقيقة سيرًا أو انتظارًا، (١) الإشارات، (٢) الشوارع تتقدم والواصلون يصلون أو ينضمون للطوابير، (٣) التقاطعات تطلق من مقدمة الطوابير (`city.py` ٢٠٥–٢٢٤). هذا يمنع عبور شارعين في دقيقة.",
   "Order of a tick?", "Count driving/waiting, lights, streets advance, crossroads release — so nothing crosses two streets in one minute.")
qa("عند أي إشارة تنتظر المركبة الجديدة؟",
   "عند الإشارة **المقابلة** لأول حركة: إذا ستتحرك شرقًا تنتظر عند إشارة الغرب، كأنها دخلت التقاطع مستقيمًا.",
   "Which light does a new vehicle wait at?", "The light opposite to its first move: going East, it waits at the West light.")
qa("متى تصبح إشارات الشرق/الغرب خضراء ولماذا؟",
   "في الدقيقة ٥: تبدأ أحمر وقد مضت دقيقة (`minutes_already_in_state=1`)، فتنهي الأحمر بعد أخضر ٣ + أصفر ١ للشمال/الجنوب. الدورة ٩ دقائق وفيها دقيقة حمراء للجميع (٩، ١٨، …).",
   "When do East/West turn green?", "At minute 5; the cycle is 9 minutes with one all-red minute (9, 18, …).")
qa("كيف تعمل الأولوية بالضبط؟",
   "تُدرج في الموقع 0. عند الإطلاق إذا لا توجد فتحات (مثلًا الأحمر) تستمر وتمر إذا الشارع التالي غير ممتلئ، ويُسجّل حدث «عبرت الإشارة». على الأخضر تستهلك فتحة عادية. E2: انتظارها ١٫٠٠ دقيقة مقابل ٤٫٨٤.",
   "How does priority work?", "Inserted at index 0; with no free slot it may still pass if the next street is not full; on green it uses a slot. Measured wait 1.00 vs 4.84 min.")
qa("ماذا يحدث إذا الشارع التالي ممتلئ أو الطابور التالي ممتلئ؟",
   "شارع ممتلئ: المركبة الأولى تنتظر والطابور كله خلفها (`break`)، حتى الإسعاف. طابور ممتلئ: المركبة تبقى على نهاية الشارع وتُحسب منتظرة، ولا تجاوز.",
   "What if the next street or queue is full?", "Full street: the front vehicle and everyone behind wait, even an ambulance. Full queue: the vehicle waits at the end of its street.")
qa("ماذا يحدث عند إغلاق طريق (roadworks)؟",
   "يُغلق الشارعان (الاتجاهان)، ثم `replan_all_routes`: المركبة عند إشارة تخطط من تقاطعها، والمركبة على شارع تخطط من نهايته. التي لا تجد طريقًا تنتظر. المركبات الموجودة على الشارع المغلق تكمل (A4).",
   "What happens when a road closes?", "Both directions close and every active route is replanned; a vehicle with no route waits; vehicles already on the street finish it.")
qa("كيف تُحسب أزمنة المركبة؟",
   "في بداية كل دقيقة (الخطوة ٠): على شارع ولم تصل نهايته ← سير، وإلا ← انتظار. المجموع `travel_time`. لذلك عدّ الإسعاف في مثالنا دقيقة انتظار واحدة رغم أنه عبر الأحمر.",
   "How are vehicle times counted?", "At the start of each minute: on a street and not at its end is driving, otherwise waiting; the sum is travel time.")

add(("h2", "هـ) الويب والزمن الحقيقي والأمان", "E) Web, real-time and security"))
qa("ماذا يعني server-authoritative؟",
   "الخادم وحده يملك حالة المدينة وساعتها. المتصفحات ترسل نوايا فقط وترسم ما يرسله الخادم، فكل الشاشات ترى نفس المدينة ولا أحد يغش بتعديل الحالة محليًا.",
   "What does server-authoritative mean?", "Only the server owns the state and the clock; clients send intents and draw what they receive.")
qa("لماذا WebSocket وليس طلبات REST متكررة؟",
   "اتصال دائم في الاتجاهين، فالخادم يدفع الحالة فور حدوثها. قسنا: المركبة الجديدة تظهر عند الآخرين خلال ١٠٠ ms (الوسيط). REST للمدينة الخاصة فقط.",
   "Why WebSocket instead of polling?", "A persistent two-way connection lets the server push each state immediately; 100 ms median to other clients.")
qa("ما فائدة رقم النسخة `version`، وكيف تمنعون تطبيق الأمر مرتين؟",
   "النسخة تزيد مع كل تغيير، والمتصفح يتجاهل أي حالة أقدم فلا ترجع الشاشة للوراء. وكل أمر له `id`؛ الخادم يحفظ الجواب بمفتاح `client:id` ويرجعه للتكرار بدون تطبيق (اختبار `test_repeated_action_id_is_applied_once`).",
   "Version and duplicate actions?", "Older states are dropped by version; a repeated client:id gets the stored answer and is not applied again.")
qa("ماذا يستطيع الضيف وماذا يستطيع المضيف؟",
   "الضيف: **فقط** إضافة مركبة وأعمال طرق على طريق واحد (إغلاق/إعادة فتح)، بحدود: مركبة كل ١٫٥ ث، تغيير طريق كل ٤ ث، ٣ طرق مغلقة كحد أقصى، ٦ مركبات نشطة. "
   "المضيف فقط: `playback`، `step`، `reset`، `new_city`، `ambient`، `street`، `light`، `reopen_all` — كلها تستدعي `_require_host`، والضيف يأخذ `not_host`.",
   "Guest vs host?", "Guests: only add vehicles and roadworks on one road, with limits (1.5 s, 4 s, 3 closed roads, 6 active vehicles). Host only: playback, step, reset, new city, ambient, street, light, reopen all.")
qa("كيف تحمون مفتاح المضيف؟",
   "ليس في الكود؛ متغير سري `TRAFFICSIM_HOST_KEY` في Railway. يُقارن بـ `hmac.compare_digest` بزمن ثابت ضد هجوم التوقيت (timing attack). في المتصفح يُحذف من شريط العنوان بعد الاستخدام.",
   "How is the host key protected?", "A secret Railway variable, never in the repo; compared in constant time with hmac.compare_digest; removed from the address bar.")
qa("كيف تمنعون الإساءة أو الإغراق (flooding)؟",
   "حدود في الخادم: ١٥٠ شخصًا، ١٢ اتصالًا لكل IP، ١٢٠ مركبة نشطة، حدود الضيف أعلاه، رسالة ≤ ٤٠٩٦ بايت، وفحص Origin (أجنبي ← رُفض في اختبار الإنتاج). و REST لا يكتب على المدينة الحية (`403`).",
   "How do you prevent abuse?", "Server-side limits (150 people, 12 per IP, 120 active vehicles, guest limits, 4 KB messages), an origin check, and a read-only REST view of the live city.")
qa("لماذا نسخة واحدة (1 replica) وعامل واحد فقط؟",
   "المدينة الحية في ذاكرة عملية واحدة؛ عاملان أو نسختان = مدينتان مختلفتان. التوسع يحتاج مخزنًا مشتركًا (مثل Redis) وساعة واحدة منتخبة — تطوير مستقبلي غير منفّذ.",
   "Why one replica and one worker?", "The live city lives in one process's memory; scaling needs shared state and one elected clock, not implemented.")

add(("h2", "و) الاختبارات والقيود", "F) Testing and limitations"))
qa("كم اختبارًا عندكم وما نتائجها؟",
   "المحرك ٥٩ اختبار وحدة — كلها ناجحة. الخادم ٤٨ ناجحًا (٤١ دالة، بعضها بمعاملات). الواجهة: tsc نظيف و١١ Vitest. الإنتاج: ١٦/١٦ فحصًا بثمانية عملاء.",
   "How many tests?", "Engine 59 OK; backend 48 passed; frontend tsc clean and 11 Vitest tests; production 16/16 checks.")
qa("كيف تأكدتم أن المحرك لم يتغير وأن الويب يطابق الكونسول؟",
   "قارنّا ٢٥ ملفًا بـ SHA-256 قبل وبعد: ٢٥/٢٥ متطابقة، والـ٥٩ تنجح قبل وبعد. واختبارات تطابق (parity) مثل `test_web_console_matches_original_console`: نفس الأوامر عبر الكونسول وعبر الويب تعطي نفس النتيجة.",
   "Engine unchanged? Web = console?", "25/25 files identical by SHA-256, 59 tests pass before and after, and parity tests compare console and web results.")
qa("ما أهم قيود المحرك، ولماذا لم تصلحوها؟",
   "السجل لا يحذف الواصلين (A1)، LIFO بين الإسعافات (A2)، انسداد رأس الطابور (A3)، دايكسترا تتجاهل الانتظار (A7). المتطلب أن يبقى المحرك الأصلي كما هو، فوثقناها وعالجنا أثرها في الويب (تجديد المدينة عند ٢٠٠٠ مركبة).",
   "Main limitations and why not fixed?", "A1, A2, A3, A7; the original engine had to stay unchanged, so we documented them and handled the effects in the web layer.")
qa("هل يتحمل النظام ١٥٠ مستخدمًا؟",
   "الحد مضبوط على ١٥٠ لكن **لم نختبر ١٥٠ فعليًا** — اختبرنا ٨–١٢. المحرك ليس عنق الزجاجة (٠٫٦٠ ms للدقيقة)؛ البث هو التكلفة: حوالي ٥٣ KB لكل حالة، أي تقديريًا ~٨ MB/s صادرة — تقدير وليس قياسًا.",
   "Can it handle 150 users?", "The limit is 150 but only 8–12 were tested; the engine is not the bottleneck, broadcasting is (about 8 MB/s estimated, not measured).")

add(("h2", "ز) أسئلة فخ", "G) Trap questions"))
qa("«المتصفح هو الذي يحسب حركة السيارات، صح؟»",
   "لا. كل دقيقة تُحسب في الخادم بالمحرك الأصلي؛ المتصفح يحسب **مكان الرسم** فقط من الحالة (موقع الطابور أو التقدم على الشارع) ويحرّك بين حالتين حقيقيتين.",
   "\"The browser computes the traffic, right?\"", "No: the server runs every minute with the original engine; the browser only computes where to draw.")
qa("«الإسعاف لا ينتظر أبدًا؟»",
   "خطأ. ينتظر إذا الشارع التالي ممتلئ، وإذا وصل إسعاف ثانٍ فالأحدث يصبح أمامه (A2). وفي مثالنا عدّ دقيقة انتظار واحدة لأن العدّ يتم قبل الحركة.",
   "\"An ambulance never waits?\"", "Wrong: it waits if the next street is full, and it counted one waiting minute in our example.")
qa("«غيّرتم المحرك حتى يعمل مع الويب؟»",
   "لم نغيّر أي ملف: ٢٥/٢٥ متطابقة بـ SHA-256. في عملية الويب فقط نغلّف دالة النص `t` (ترجع نفس النص مع تذكّر المفتاح) و `tick` على مستوى الكائن، بدون تغيير السلوك — واختبارات التطابق تثبت ذلك.",
   "\"You modified the engine?\"", "No file changed (25/25 identical); the web process only wraps the text function and the instance's tick at runtime, and parity tests prove the behaviour is the same.")
qa("«الضيف يقدر يغيّر زمن الشوارع أو الإشارات أو يوقف الوقت؟»",
   "لا: `street` و `light` و `playback` و `reopen_all` وغيرها تستدعي `_require_host`. الضيف يضيف مركبات ويعمل أعمال طرق على طريق واحد فقط ضمن الحدود.",
   "\"Can a guest change streets, lights or the clock?\"", "No; those are host-only (`_require_host`). Guests only add vehicles and do roadworks within limits.")

# =====================================================================================
# 6. Limitations / audit
# =====================================================================================
add(("h1", "٦. القيود المعروفة وتدقيق المحرك — كيف نجيب بصراحة", "6. Known limitations and engine audit"))
add(("p", "الملف `web/docs/ENGINE-AUDIT.md` يسجّل ٨ ملاحظات (A1–A8). **وثّقناها ولم نغيّر المحرك** لأن المتطلب إبقاء الأصل كما هو (٢٥ ملفًا متطابقة، و٥٩ اختبارًا تنجح قبل وبعد)."))
add(("table", ["الرمز", "الملاحظة", "النوع", "كيف تجيبون"], [
    ["A1", "المركبات الواصلة لا تُحذف من السجل", "موارد", "«صحيح، السجل ينمو. في المدينة الحية نجدد المدينة عند ٢٠٠٠ مركبة ونرسل آخر ٣٠ واصلة فقط.»"],
    ["A2", "إسعاف لاحق يتقدم على إسعاف سابق (LIFO بين الأولويات)", "قيد", "«لأن الإدراج في الموقع 0. مع إسعاف واحد لا يتغير شيء. الحل: إدراج بعد آخر مركبة أولوية.»"],
    ["A3", "انسداد رأس الطابور: مركبة بلا طريق توقف الطابور خلفها", "قيد", "«تطبيق حرفي لقاعدة FIFO. يزول فور فتح طريق لأن المسارات يعاد حسابها.»"],
    ["A4", "المركبات على شارع مغلق تكمل السير", "تصميم", "«مقصود: الأعمال تبدأ من مدخل الشارع ولا نحبس أحدًا عليه.»"],
    ["A5", "دقيقة حمراء للجميع كل ٩ دقائق", "تصميم", "«٣+١ = ٤ والأحمر ٥، فتظهر دقيقة إخلاء (all-red clearance) مثل الإشارات الحقيقية.»"],
    ["A6", "الأصفر يمرّر `flow // 2`، ومع `flow = 1` يصبح صفرًا", "تصميم", "«تقريب للأسفل؛ موثق. التدفق الافتراضي ٢ فيمرر ١.»"],
    ["A7", "أوزان دايكسترا تتجاهل الانتظار", "تصميم", "«المسار الأقصر سيرًا وليس دائمًا الأسرع. التطوير: وزن ديناميكي يشمل طول الطابور.»"],
    ["A8", "ترتيب الدقيقة", "تصميم", "«الترتيب يمنع عبور شارعين في دقيقة واحدة ويقيس الوقت قبل الحركة.»"],
], "rtl"))
add(("h2", "قيود الويب", "Web limitations"))
add(("table", ["القيد", "كيف تجيبون"], [
    ["عملية واحدة ونسخة واحدة", "«التوسع يحتاج مخزن حالة مشترك (Redis) وساعة واحدة منتخبة — تطوير مستقبلي.»"],
    ["لم نختبر ١٥٠ مستخدمًا فعليًا", "«اختبرنا ٨–١٢ عميلًا على الإنتاج (١٦/١٦). ١٥٠ هو حد مضبوط؛ الحمل عنده تقدير وليس قياسًا.»"],
    ["لا قاعدة بيانات", "«المدينة في الذاكرة وتضيع عند إعادة التشغيل — مقصود: لا بيانات شخصية، وكل تشغيل مدينة نظيفة.»"],
    ["حد الاتصالات لكل IP", "«هواتف كثيرة على Wi-Fi الجامعة قد تشترك بـIP واحد؛ الحد ١٢ اتصالًا لكل IP، ويمكن تغييره بمتغير بيئة.»"],
], "rtl"))
add(("say", "جملة جاهزة: «وجدنا هذه الملاحظات بأنفسنا وأعدنا إنتاج كل واحدة بسكربت. لم نغيّر المحرك لأن المتطلب كان إبقاء الأصل كما هو، وبدل ذلك وثقناها وعالجنا أثرها في طبقة الويب، مثل تجديد المدينة عند ٢٠٠٠ مركبة.»",
     "\"We found these ourselves and reproduced each one with a script. We did not change the engine because the requirement was to keep the original exactly as it is; instead we documented them and handled their effect in the web layer, for example by renewing the live city at 2000 vehicles.\""))
add(("h2", "التطوير المستقبلي (إذا سُئلتم)", "Future work"))
add(("ul", ["وزن ديناميكي لدايكسترا يشمل طول الطابور (يعالج A7)، وإدراج الأولوية بعد آخر أولوية (A2)، وحذف الواصلين (A1).",
            "`deque` للطوابير، وإشارات ذكية تتكيف مع طول الطابور، و A* بمسافة مانهاتن (موثّق كفكرة إضافية).",
            "مخزن مشترك (Redis) لتشغيل أكثر من نسخة."]))

# =====================================================================================
# 7. Final checklist
# =====================================================================================
add(("pagebreak",))
add(("h1", "٧. قائمة التحقق النهائية ليوم المناقشة", "7. Final checklist for the defence day"))
add(("table", ["✓", "البند", "المسؤول (اقتراح)"], [
    ["☐", "الحواسيب مشحونة + الشواحن + محوّل HDMI", "الجميع"],
    ["☐", "الرابط الحي يعمل والحبة تقول «مباشر»", S2],
    ["☐", "حاسوب العرض مضيف (التاج ظاهر) — تم **قبل** توصيل جهاز العرض، والمفتاح لا يظهر أبدًا", S2],
    ["☐", "رمز QR مطبوع بحجم كبير + على شريحة", S1],
    ["☐", "الخطة (ب) `python start.py` مجرّبة على نفس الحاسوب + نقطة اتصال (hotspot) جاهزة", f"{S2} / {S4}"],
    ["☐", "الخطة (ج): صور الشاشة في مجلد مفتوح + الكونسول `python main.py --lang ar`", S3],
    ["☐", "الاختبارات تنجح على حاسوب العرض (٥٩ و٤٨)", S4],
    ["☐", "الشرائح نهائية والتوقيت ١٥–٢٠ دقيقة مجرّب", S1],
    ["☐", "الجميع يعرف: نص الدقيقتين، الإشارة ٣/١/٥ والدورة ٩، ترتيب الدقيقة، مثال دايكسترا على السبورة", "الجميع"],
    ["☐", "الجميع يعرف صلاحيات الضيف/المضيف بالضبط", "الجميع"],
    ["☐", "الحقول الفارغة (اسم المادة، الأرقام الجامعية، التاريخ) مكتملة في الوثائق الرسمية", S1],
    ["☐", "تهجئة الأسماء بالإنكليزي مؤكدة من الفريق", "الجميع"],
    ["☐", "ماء، هدوء، ونوم كافٍ الليلة السابقة", "الجميع"],
], "rtl"))
add(("say", "تذكير أخير: تكلموا ببطء، وأشيروا إلى الكود والمخططات، وإذا لم تعرفوا الجواب قولوا ذلك بصراحة ثم قولوا ما تعرفونه. بالتوفيق!",
     "Final reminder: speak slowly, point at the code and diagrams, and if you do not know an answer, say so honestly and then say what you do know. Good luck!"))
