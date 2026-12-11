"""All text the user sees, in English and Arabic.

Use t("some.key", name=value, ...) to get a text in the current language.
Each entry in TEXTS has an "en" and an "ar" version with the same {placeholders}.

Enum values (Side.NORTH, LightState.RED, ...) passed as placeholders are translated
automatically, so a vehicle status can be shown in whichever language is active
at the moment it is printed.
"""

from enum import Enum

LANGUAGES = {"en": "English", "ar": "العربية"}

_current_language = "en"


def set_language(code):
    global _current_language
    if code not in LANGUAGES:
        raise ValueError(f"Unknown language '{code}'. Use one of: {', '.join(LANGUAGES)}.")
    _current_language = code


def get_language():
    return _current_language


def t(key, **values):
    """The text for key in the current language, with the {placeholders} filled in."""
    text = TEXTS[key][_current_language]
    if values:
        values = {name: enum_name(value) if isinstance(value, Enum) else value
                  for name, value in values.items()}
        text = text.format(**values)
    return text


def enum_name(member):
    """Translate an enum value such as Side.NORTH or LightState.GREEN."""
    return TEXTS["enum." + member.value][_current_language]


def both_languages(key, **values):
    """English and Arabic together (used before the user has chosen a language)."""
    english = TEXTS[key]["en"].format(**values)
    arabic = TEXTS[key]["ar"].format(**values)
    return f"{english}\n{arabic}"


TEXTS = {
    # ----- names of sides and light colours ------------------------------------
    "enum.North": {"en": "North", "ar": "الشمال"},
    "enum.East": {"en": "East", "ar": "الشرق"},
    "enum.South": {"en": "South", "ar": "الجنوب"},
    "enum.West": {"en": "West", "ar": "الغرب"},
    "enum.Green": {"en": "Green", "ar": "أخضر"},
    "enum.Yellow": {"en": "Yellow", "ar": "أصفر"},
    "enum.Red": {"en": "Red", "ar": "أحمر"},
    # "passed the red light" / "تجاوزت الإشارة الحمراء"
    "colour.Green": {"en": "green", "ar": "الخضراء"},
    "colour.Yellow": {"en": "yellow", "ar": "الصفراء"},
    "colour.Red": {"en": "red", "ar": "الحمراء"},

    "kind.priority": {"en": "priority", "ar": "ذات أولوية"},
    "kind.regular": {"en": "regular", "ar": "عادية"},
    "word.arrived": {"en": "arrived", "ar": "وصلت"},
    "word.on_the_way": {"en": "on the way", "ar": "في الطريق"},
    "word.open": {"en": "open", "ar": "مفتوح"},
    "word.closed": {"en": "closed (roadworks)", "ar": "مغلق (أعمال طرق)"},

    # ----- errors from the simulation ------------------------------------------
    "err.city_size": {
        "en": "The city must be at least 1 x 1.",
        "ar": "يجب أن تكون المدينة 1 × 1 على الأقل.",
    },
    "err.not_neighbours": {
        "en": "{a} and {b} are not neighbours, so there is no street between them.",
        "ar": "التقاطعان {a} و {b} غير متجاورين، لذلك لا يوجد شارع بينهما.",
    },
    "err.outside": {
        "en": "{pos} is outside the city. Use x 0-{max_x} and y 0-{max_y}.",
        "ar": "{pos} خارج المدينة. استخدم x من 0 إلى {max_x} و y من 0 إلى {max_y}.",
    },
    "err.street_load": {
        "en": "Street {street} already holds {load} vehicles; capacity cannot be lower "
              "than that.",
        "ar": "الشارع {street} فيه الآن {load} مركبة؛ لا يمكن أن تكون السعة أقل من ذلك.",
    },
    "err.light_load": {
        "en": "{count} vehicles are already waiting at that light; capacity cannot be lower.",
        "ar": "تنتظر الآن {count} مركبة عند هذه الإشارة؛ لا يمكن أن تكون السعة أقل من ذلك.",
    },
    "err.no_name": {"en": "A vehicle needs a name.", "ar": "يجب أن يكون للمركبة اسم."},
    "err.name_exists": {
        "en": "A vehicle called '{name}' already exists.",
        "ar": "توجد مركبة باسم '{name}' بالفعل.",
    },
    "err.queue_full": {
        "en": "The {side} light queue at {pos} is full. Advance the simulation and try again.",
        "ar": "طابور إشارة {side} في {pos} ممتلئ. قدّم الوقت ثم حاول مرة أخرى.",
    },
    "err.bad_side": {
        "en": "'{text}' is not a side. Use north, east, south or west (or n/e/s/w).",
        "ar": "'{text}' ليس جهة. استخدم north أو east أو south أو west (أو n/e/s/w)، "
              "أو شمال/شرق/جنوب/غرب.",
    },

    # ----- vehicle status (what a vehicle is doing right now) --------------------
    "st.waiting": {"en": "waiting", "ar": "تنتظر"},
    "st.arrived": {"en": "arrived", "ar": "وصلت"},
    "st.arrived_at_start": {
        "en": "arrived (start is the destination)",
        "ar": "وصلت (نقطة البداية هي الوجهة)",
    },
    "st.waiting_at": {
        "en": "waiting at {pos} {side} light",
        "ar": "تنتظر عند إشارة {side} في {pos}",
    },
    "st.waiting_no_route": {
        "en": "waiting at {pos} {side} light: no open route to {dest}",
        "ar": "تنتظر عند إشارة {side} في {pos}: لا يوجد طريق مفتوح إلى {dest}",
    },
    "st.no_route": {
        "en": "waiting at {pos}: no open route to {dest}",
        "ar": "تنتظر في {pos}: لا يوجد طريق مفتوح إلى {dest}",
    },
    "st.street_full": {
        "en": "waiting at {pos} {side} light: street {street} is full",
        "ar": "تنتظر عند إشارة {side} في {pos}: الشارع {street} ممتلئ",
    },
    "st.queue_ahead_full": {
        "en": "waiting on street {street}: {side} light queue at {pos} is full",
        "ar": "تنتظر على الشارع {street}: طابور إشارة {side} في {pos} ممتلئ",
    },
    "st.driving": {"en": "driving {street}", "ar": "تسير على الشارع {street}"},

    # ----- events during a minute ------------------------------------------------
    "ev.minute": {"en": "Minute {minute}: {message}", "ar": "الدقيقة {minute}: {message}"},
    "ev.arrived": {
        "en": "{name} arrived at {pos} after {minutes} min",
        "ar": "وصلت {name} إلى {pos} بعد {minutes} دقيقة",
    },
    "ev.priority_passed": {
        "en": "{name} (priority) passed the {colour} light at {pos} {side} light",
        "ar": "{name} (أولوية) تجاوزت الإشارة {colour} عند إشارة {side} في {pos}",
    },
    "ev.vehicle_status": {"en": "{name} is {status}", "ar": "{name}: {status}"},
    "msg.new_route": {
        "en": "{name} has a new route: {route}",
        "ar": "مسار جديد للمركبة {name}: {route}",
    },
    "msg.no_route": {
        "en": "{name} has no open route from {pos}; it will wait there.",
        "ar": "لا يوجد طريق مفتوح للمركبة {name} من {pos}؛ ستنتظر هناك.",
    },

    # ----- traffic light description ---------------------------------------------
    "light.not_started": {"en": "{state}, not started yet", "ar": "{state}، لم يبدأ بعد"},
    "light.minute_of": {
        "en": "{state}, minute {minute} of {total}",
        "ar": "{state}، الدقيقة {minute} من {total}",
    },

    # ----- reports (used by the menus and the command mode) --------------------------
    "rep.added": {
        "en": "Added {kind} vehicle {name}: {start} -> {dest}",
        "ar": "أُضيفت مركبة {kind} باسم {name}: {start} -> {dest}",
    },
    "rep.already_there": {
        "en": "  It is already at its destination.",
        "ar": "  المركبة في وجهتها بالفعل.",
    },
    "rep.planned_route": {"en": "  Planned route: {route}", "ar": "  المسار المخطط: {route}"},
    "rep.now": {"en": "  Now {status}", "ar": "  الحالة الآن: {status}"},
    "rep.no_route_now": {
        "en": "  No open route right now - it waits until a road reopens.",
        "ar": "  لا يوجد طريق مفتوح الآن - ستنتظر حتى يُعاد فتح طريق.",
    },
    "rep.now_at_minute": {"en": "Now at minute {minute}.", "ar": "الوقت الآن: الدقيقة {minute}."},
    "rep.all_arrived": {
        "en": "All vehicles have arrived. Now at minute {minute}.",
        "ar": "وصلت جميع المركبات. الوقت الآن: الدقيقة {minute}.",
    },
    "rep.stopped": {
        "en": "Stopped at minute {minute}: {count} vehicle(s) still on the way.",
        "ar": "توقفت المحاكاة عند الدقيقة {minute}: ما زالت {count} مركبة في الطريق.",
    },
    "rep.status_header": {
        "en": "Minute {minute} | city {width} x {height} | vehicles: {active} on the way, "
              "{arrived} arrived",
        "ar": "الدقيقة {minute} | المدينة {width} × {height} | المركبات: {active} في الطريق، "
              "{arrived} وصلت",
    },
    "rep.lights_line": {
        "en": "Lights: North/South {ns} | East/West {ew}",
        "ar": "الإشارات: الشمال/الجنوب {ns} | الشرق/الغرب {ew}",
    },
    "rep.map_legend": {
        "en": "  (number = vehicles waiting at that crossroad, X = closed road)",
        "ar": "  (الرقم = عدد المركبات المنتظرة عند التقاطع، X = طريق مغلق)",
    },
    "rep.queues_title": {"en": "Traffic light queues:", "ar": "طوابير الإشارات:"},
    "rep.none": {"en": "  (none)", "ar": "  (لا يوجد)"},
    "rep.queue_line": {
        "en": "  {pos} {side} light ({state}) queue {count}/{capacity}: {names}",
        "ar": "  إشارة {side} في {pos} ({state}) الطابور {count}/{capacity}: {names}",
    },
    "rep.streets_title": {"en": "Streets in use or closed:", "ar": "الشوارع المشغولة أو المغلقة:"},
    "rep.street_line": {
        "en": "  {street}  load {load}/{capacity}, {minutes} min{closed}",
        "ar": "  {street}  الحمل {load}/{capacity}، {minutes} دقيقة{closed}",
    },
    "rep.closed_mark": {"en": "  [CLOSED - roadworks]", "ar": "  [مغلق - أعمال طرق]"},
    "rep.vehicles_title": {"en": "Vehicles:", "ar": "المركبات:"},
    "rep.roadworks_on": {
        "en": "Roadworks started: {road} is closed in both directions.",
        "ar": "بدأت أعمال الطرق: الطريق {road} مغلق في الاتجاهين.",
    },
    "rep.roadworks_off": {
        "en": "Roadworks finished: {road} is open again.",
        "ar": "انتهت أعمال الطرق: الطريق {road} مفتوح من جديد.",
    },
    "rep.street_set": {
        "en": "Street {road}: travel time {minutes} min, capacity {capacity}.",
        "ar": "الطريق {road}: زمن السير {minutes} دقيقة، السعة {capacity}.",
    },
    "rep.light_set": {
        "en": "{side} light at {pos}: flow {flow}/min on green ({half} on yellow), "
              "queue capacity {capacity}.",
        "ar": "إشارة {side} في {pos}: التدفق {flow} مركبة/دقيقة على الأخضر ({half} على "
              "الأصفر)، سعة الطابور {capacity}.",
    },
    "rep.no_path": {
        "en": "No open route from {start} to {goal}.",
        "ar": "لا يوجد طريق مفتوح من {start} إلى {goal}.",
    },
    "rep.already_at": {
        "en": "Already at the destination: {pos}",
        "ar": "أنت في الوجهة بالفعل: {pos}",
    },
    "rep.total_zero": {"en": "Total travel time: 0 min", "ar": "زمن السير الكلي: 0 دقيقة"},
    "rep.path_title": {
        "en": "Shortest path from {start} to {goal}:",
        "ar": "أقصر طريق من {start} إلى {goal}:",
    },
    "rep.path_total": {
        "en": "Total travel time: {minutes} min ({streets} street{plural})",
        "ar": "زمن السير الكلي: {minutes} دقيقة (عدد الشوارع: {streets})",
    },
    "rep.no_vehicles": {
        "en": "No vehicles yet. Add a vehicle first.",
        "ar": "لا توجد مركبات بعد. أضف مركبة أولًا.",
    },
    "rep.stats_title": {
        "en": "Vehicle statistics at minute {minute}:",
        "ar": "إحصاءات المركبات عند الدقيقة {minute}:",
    },
    "rep.stats_line": {
        "en": "  {name} ({kind}, {state}) - {total} min ({driving} driving, {waiting} waiting)",
        "ar": "  {name} ({kind}، {state}) - {total} دقيقة ({driving} سير، {waiting} انتظار)",
    },
    "rep.route_line": {"en": "    route: {route}", "ar": "    المسار: {route}"},
    "rep.total": {
        "en": "Total: {count} vehicle(s), {arrived} arrived.",
        "ar": "المجموع: {count} مركبة، وصلت منها {arrived}.",
    },
    "rep.average": {
        "en": "Average travel time of arrived vehicles: {average} min",
        "ar": "متوسط زمن رحلة المركبات الواصلة: {average} دقيقة",
    },
    "rep.no_events": {
        "en": "  (no arrivals or special events this time)",
        "ar": "  (لا وصول ولا أحداث خاصة هذه المرة)",
    },

    # ----- command mode (advanced) ---------------------------------------------------
    "err.whole_number": {
        "en": "{what} must be a whole number, but got '{text}'.",
        "ar": "يجب أن تكون قيمة {what} عددًا صحيحًا، لكن أُدخل '{text}'.",
    },
    "err.at_least_one": {
        "en": "{what} must be 1 or more, but got {number}.",
        "ar": "يجب أن تكون قيمة {what} 1 أو أكثر، لكن أُدخل {number}.",
    },
    "err.usage": {"en": "Usage: {usage}", "ar": "طريقة الاستخدام: {usage}"},
    "err.last_word_priority": {
        "en": "The last word must be 'priority'. Usage: {usage}",
        "ar": "يجب أن تكون الكلمة الأخيرة 'priority'. طريقة الاستخدام: {usage}",
    },
    "err.too_many_minutes": {
        "en": "Please use at most {max} minutes at once.",
        "ar": "يمكنك استخدام {max} دقيقة كحد أقصى في المرة الواحدة.",
    },
    "err.on_off": {
        "en": "Write 'on' or 'off' at the end. Usage: {usage}",
        "ar": "اكتب 'on' أو 'off' في النهاية. طريقة الاستخدام: {usage}",
    },
    "err.grid_max": {
        "en": "Width and height can be at most {max}.",
        "ar": "يمكن أن يكون العرض والارتفاع {max} كحد أقصى.",
    },
    "err.program_usage": {
        "en": "Usage: python main.py [--lang en|ar] [--commands] [width height]",
        "ar": "طريقة التشغيل: python main.py [--lang en|ar] [--commands] [العرض الارتفاع]",
    },
    "cmd.error": {"en": "Error: {message}", "ar": "خطأ: {message}"},
    "cmd.unknown": {
        "en": "Unknown command '{name}'. Type 'help' to see all commands.",
        "ar": "أمر غير معروف '{name}'. اكتب 'help' لعرض جميع الأوامر.",
    },
    "cmd.intro": {
        "en": "Advanced command mode. Type 'help' for the commands, 'menu' for the "
              "numbered menus, 'exit' to quit.",
        "ar": "وضع الأوامر المتقدم. اكتب 'help' لعرض الأوامر، و'menu' للعودة إلى القوائم "
              "المرقمة، و'exit' للخروج.",
    },
    "cmd.help": {
        "en": """Commands:
  add-vehicle <name> <sx> <sy> <dx> <dy> [priority]   add a vehicle from (sx,sy) to (dx,dy)
  tick [n]                                            advance n minutes (default 1)
  run [max_minutes]                                   tick until every vehicle arrived (default max 100)
  status                                              show lights, queues, streets and vehicles
  roadworks <x1> <y1> <x2> <y2> on|off                close (on) or reopen (off) a road
  set-street <x1> <y1> <x2> <y2> <minutes> [capacity] change a road's travel time / capacity
  set-light <x> <y> <side> <flow> [queue_capacity]    change one light (side = north/east/south/west)
  path <x1> <y1> <x2> <y2>                            show the shortest route (Dijkstra)
  stats                                               route and travel time of every vehicle
  help                                                show this help
  menu                                                go to the numbered menus
  exit                                                quit the program""",
        "ar": """الأوامر (تُكتب بالإنجليزية كما هي):
  add-vehicle <name> <sx> <sy> <dx> <dy> [priority]   إضافة مركبة من (sx,sy) إلى (dx,dy)
  tick [n]                                            تقديم الوقت n دقيقة (الافتراضي 1)
  run [max_minutes]                                   التشغيل حتى تصل كل المركبات (الحد الافتراضي 100)
  status                                              عرض الإشارات والطوابير والشوارع والمركبات
  roadworks <x1> <y1> <x2> <y2> on|off                إغلاق (on) أو إعادة فتح (off) طريق
  set-street <x1> <y1> <x2> <y2> <minutes> [capacity] تغيير زمن السير أو سعة طريق
  set-light <x> <y> <side> <flow> [queue_capacity]    تغيير إشارة واحدة (side = north/east/south/west)
  path <x1> <y1> <x2> <y2>                            عرض أقصر طريق (خوارزمية دايكسترا)
  stats                                               مسار وزمن رحلة كل مركبة
  help                                                عرض هذه المساعدة
  menu                                                الانتقال إلى القوائم المرقمة
  exit                                                الخروج من البرنامج""",
    },
    "goodbye": {"en": "Goodbye!", "ar": "مع السلامة!"},

    # ----- start of the program --------------------------------------------------------
    "app.title": {
        "en": "=== Manhattan Traffic Simulation ===",
        "ar": "=== محاكاة حركة المرور في مدينة شبكية (مانهاتن) ===",
    },
    "app.city_info": {
        "en": "City of {width} x {height} crossroads, (0,0) is the top-left corner. "
              "One tick = one minute.",
        "ar": "مدينة من {width} × {height} تقاطعات، والتقاطع (0,0) في الزاوية العلوية اليسرى. "
              "كل خطوة = دقيقة واحدة.",
    },
    "lang.prompt": {"en": "Choose a number: ", "ar": "اختر رقمًا: "},
    "lang.invalid": {
        "en": "Please type 1 or 2.",
        "ar": "من فضلك اكتب 1 أو 2.",
    },
    "lang.changed": {"en": "Language: English.", "ar": "اللغة: العربية."},

    # ----- general menu helpers ----------------------------------------------------------
    "menu.choose": {"en": "Choose a number: ", "ar": "اختر رقمًا: "},
    "menu.invalid_choice": {
        "en": "Please type one of the numbers shown: {options}.",
        "ar": "من فضلك اكتب أحد الأرقام المعروضة: {options}.",
    },
    "menu.back": {"en": "Back", "ar": "رجوع"},
    "ask.cancel_hint": {
        "en": "(Leave an answer empty and press Enter to cancel.)",
        "ar": "(اترك الإجابة فارغة واضغط Enter للإلغاء.)",
    },
    "ask.whole_number": {
        "en": "Please type a whole number, for example 2.",
        "ar": "من فضلك اكتب عددًا صحيحًا، مثل 2.",
    },
    "ask.range": {
        "en": "Please type a number from {low} to {high}.",
        "ar": "من فضلك اكتب رقمًا من {low} إلى {high}.",
    },
    "ask.yes_no": {"en": "  1. Yes\n  2. No", "ar": "  1. نعم\n  2. لا"},
    "ask.yes_no_invalid": {
        "en": "Please type 1 for yes or 2 for no.",
        "ar": "من فضلك اكتب 1 للموافقة أو 2 للرفض.",
    },
    "ask.cancelled": {
        "en": "Cancelled. Nothing was changed.",
        "ar": "تم الإلغاء. لم يتغير شيء.",
    },
    "ask.press_enter": {"en": "Press Enter to continue...", "ar": "اضغط Enter للمتابعة..."},
    "ask.column": {"en": "  Column x (0-{max}): ", "ar": "  العمود x (من 0 إلى {max}): "},
    "ask.row": {"en": "  Row y (0-{max}): ", "ar": "  الصف y (من 0 إلى {max}): "},
    "ask.coordinates_help": {
        "en": "Crossroads are written (x,y): x = column counted from the left, "
              "y = row counted from the top.",
        "ar": "تُكتب التقاطعات بالشكل (x,y): x = رقم العمود من اليسار، "
              "y = رقم الصف من الأعلى.",
    },

    # ----- main menu ---------------------------------------------------------------------
    "main.title": {"en": "MAIN MENU", "ar": "القائمة الرئيسية"},
    "main.demo": {"en": "Run a ready-made demo", "ar": "تشغيل عرض توضيحي جاهز"},
    "main.configure": {
        "en": "Start or configure a simulation (new city, streets, lights)",
        "ar": "بدء محاكاة جديدة أو ضبطها (مدينة جديدة، شوارع، إشارات)",
    },
    "main.add_vehicle": {
        "en": "Add a vehicle (choose start and destination)",
        "ar": "إضافة مركبة (اختيار البداية والوجهة)",
    },
    "main.roadworks": {"en": "Close or reopen a road", "ar": "إغلاق طريق أو إعادة فتحه"},
    "main.time": {
        "en": "Advance time (make the traffic move)",
        "ar": "تقديم الوقت (تحريك المرور)",
    },
    "main.status": {"en": "View the city and vehicle status", "ar": "عرض حالة المدينة والمركبات"},
    "main.stats": {
        "en": "View routes and travel statistics",
        "ar": "عرض المسارات وإحصاءات الرحلات",
    },
    "main.help": {"en": "Help", "ar": "مساعدة"},
    "main.language": {"en": "Change language / تغيير اللغة", "ar": "تغيير اللغة / Change language"},
    "main.advanced": {
        "en": "Advanced command mode (type commands)",
        "ar": "وضع الأوامر المتقدم (كتابة الأوامر)",
    },
    "main.exit": {"en": "Exit", "ar": "خروج"},

    # ----- configure -----------------------------------------------------------------------
    "cfg.title": {"en": "START OR CONFIGURE A SIMULATION", "ar": "بدء محاكاة أو ضبطها"},
    "cfg.new_city": {
        "en": "Start a new empty city (choose its size)",
        "ar": "بدء مدينة جديدة فارغة (اختيار حجمها)",
    },
    "cfg.street": {
        "en": "Change a road's travel time and capacity",
        "ar": "تغيير زمن السير وسعة طريق",
    },
    "cfg.light": {
        "en": "Change a traffic light's flow and queue capacity",
        "ar": "تغيير تدفق إشارة مرور وسعة طابورها",
    },
    "cfg.width": {
        "en": "Width - number of columns (1-{max}): ",
        "ar": "العرض - عدد الأعمدة (من 1 إلى {max}): ",
    },
    "cfg.height": {
        "en": "Height - number of rows (1-{max}): ",
        "ar": "الارتفاع - عدد الصفوف (من 1 إلى {max}): ",
    },
    "cfg.replace_confirm": {
        "en": "This removes the current city and its {count} vehicle(s). Continue?",
        "ar": "سيؤدي هذا إلى حذف المدينة الحالية ومركباتها ({count}). هل تريد المتابعة؟",
    },
    "cfg.city_ready": {
        "en": "A new city of {width} x {height} crossroads is ready. The clock is at minute 0.",
        "ar": "المدينة الجديدة من {width} × {height} تقاطعات جاهزة. الوقت عند الدقيقة 0.",
    },
    "cfg.travel_time": {
        "en": "Travel time in minutes (1-{max}, now {now}): ",
        "ar": "زمن السير بالدقائق (من 1 إلى {max}، الآن {now}): ",
    },
    "cfg.street_capacity": {
        "en": "Capacity - vehicles that fit on the street (1-{max}, now {now}): ",
        "ar": "السعة - عدد المركبات التي يتسع لها الشارع (من 1 إلى {max}، الآن {now}): ",
    },
    "cfg.choose_side": {"en": "Which light?", "ar": "أي إشارة؟"},
    "cfg.side_option": {
        "en": "{side} light (vehicles arriving from the {side})",
        "ar": "إشارة {side} (المركبات القادمة من {side})",
    },
    "cfg.flow": {
        "en": "Vehicles per minute on green (1-{max}, now {now}): ",
        "ar": "عدد المركبات في الدقيقة على الأخضر (من 1 إلى {max}، الآن {now}): ",
    },
    "cfg.queue_capacity": {
        "en": "Queue capacity - vehicles that can wait (1-{max}, now {now}): ",
        "ar": "سعة الطابور - عدد المركبات التي يمكنها الانتظار (من 1 إلى {max}، الآن {now}): ",
    },

    # ----- add a vehicle --------------------------------------------------------------------
    "add.title": {"en": "ADD A VEHICLE", "ar": "إضافة مركبة"},
    "add.name": {
        "en": "Step 1 - Vehicle name (for example Car1): ",
        "ar": "الخطوة 1 - اسم المركبة (مثل Car1): ",
    },
    "add.start": {"en": "Step 2 - Start crossroad:", "ar": "الخطوة 2 - تقاطع البداية:"},
    "add.destination": {"en": "Step 3 - Destination crossroad:", "ar": "الخطوة 3 - تقاطع الوجهة:"},
    "add.priority_question": {
        "en": "Step 4 - Is it a priority vehicle (ambulance, fire truck)? "
              "Priority vehicles may pass red lights.",
        "ar": "الخطوة 4 - هل هي مركبة ذات أولوية (إسعاف، إطفاء)؟ "
              "يمكن للمركبات ذات الأولوية تجاوز الإشارة الحمراء.",
    },
    "add.summary": {"en": "Summary:", "ar": "الملخص:"},
    "add.summary_name": {"en": "  Name:   {name} ({kind})", "ar": "  الاسم:   {name} ({kind})"},
    "add.summary_trip": {"en": "  Trip:   {start} -> {dest}", "ar": "  الرحلة:  {start} -> {dest}"},
    "add.summary_route": {"en": "  Planned route: {route}", "ar": "  المسار المخطط: {route}"},
    "add.summary_minutes": {
        "en": "  Driving time without waiting: {minutes} min",
        "ar": "  زمن السير دون انتظار: {minutes} دقيقة",
    },
    "add.summary_light": {
        "en": "  It will first wait at: the {side} light of {pos}",
        "ar": "  ستنتظر أولًا عند: إشارة {side} في {pos}",
    },
    "add.summary_no_route": {
        "en": "  No open route right now; it will wait at {pos} until a road reopens.",
        "ar": "  لا يوجد طريق مفتوح الآن؛ ستنتظر في {pos} حتى يُعاد فتح طريق.",
    },
    "add.summary_same": {
        "en": "  Start and destination are the same, so it arrives immediately.",
        "ar": "  البداية والوجهة متطابقتان، لذلك ستصل فورًا.",
    },
    "add.confirm": {"en": "Add this vehicle?", "ar": "هل تريد إضافة هذه المركبة؟"},
    "add.next_hint": {
        "en": "Tip: choose 'Advance time' in the main menu to make it move.",
        "ar": "تلميح: اختر 'تقديم الوقت' من القائمة الرئيسية لتتحرك المركبة.",
    },

    # ----- roadworks --------------------------------------------------------------------------
    "road.title": {"en": "CLOSE OR REOPEN A ROAD", "ar": "إغلاق طريق أو إعادة فتحه"},
    "road.closed_now": {"en": "Closed roads now: {roads}", "ar": "الطرق المغلقة الآن: {roads}"},
    "road.none_closed": {"en": "Closed roads now: none", "ar": "الطرق المغلقة الآن: لا يوجد"},
    "road.first": {
        "en": "Step 1 - Crossroad at one end of the road:",
        "ar": "الخطوة 1 - التقاطع عند أحد طرفي الطريق:",
    },
    "road.which": {
        "en": "Step 2 - Which road leaves {pos}?",
        "ar": "الخطوة 2 - أي طريق يخرج من {pos}؟",
    },
    "road.option": {
        "en": "{side}: {road} - {state}",
        "ar": "{side}: {road} - {state}",
    },
    "road.confirm_close": {
        "en": "Close the road {road} in both directions?",
        "ar": "هل تريد إغلاق الطريق {road} في الاتجاهين؟",
    },
    "road.confirm_open": {
        "en": "Reopen the road {road}?",
        "ar": "هل تريد إعادة فتح الطريق {road}؟",
    },
    "road.single_crossroad": {
        "en": "This city has only one crossroad, so there are no roads.",
        "ar": "هذه المدينة فيها تقاطع واحد فقط، لذلك لا توجد طرق.",
    },

    # ----- time -------------------------------------------------------------------------------
    "time.title": {"en": "ADVANCE TIME", "ar": "تقديم الوقت"},
    "time.one": {"en": "One minute", "ar": "دقيقة واحدة"},
    "time.several": {"en": "Several minutes", "ar": "عدة دقائق"},
    "time.until_done": {
        "en": "Run until every vehicle has arrived (then show statistics)",
        "ar": "التشغيل حتى تصل كل المركبات (ثم عرض الإحصاءات)",
    },
    "time.how_many": {
        "en": "How many minutes (1-{max})? ",
        "ar": "كم دقيقة (من 1 إلى {max})؟ ",
    },
    "time.no_vehicles": {
        "en": "There are no vehicles on the way. Add a vehicle first.",
        "ar": "لا توجد مركبات في الطريق. أضف مركبة أولًا.",
    },

    # ----- statistics -------------------------------------------------------------------------
    "stats.title": {"en": "ROUTES AND STATISTICS", "ar": "المسارات والإحصاءات"},
    "stats.vehicles": {
        "en": "Route and travel time of every vehicle",
        "ar": "مسار وزمن رحلة كل مركبة",
    },
    "stats.path": {
        "en": "Find the shortest route between two crossroads (Dijkstra)",
        "ar": "إيجاد أقصر طريق بين تقاطعين (خوارزمية دايكسترا)",
    },
    "stats.from": {"en": "From crossroad:", "ar": "من التقاطع:"},
    "stats.to": {"en": "To crossroad:", "ar": "إلى التقاطع:"},

    # ----- demos ------------------------------------------------------------------------------
    "demo.title": {"en": "READY-MADE DEMOS", "ar": "عروض توضيحية جاهزة"},
    "demo.note": {
        "en": "Each demo uses its own 3 x 3 city; your simulation is not changed.",
        "ar": "كل عرض يستخدم مدينة خاصة به (3 × 3)؛ لن تتغير محاكاتك.",
    },
    "demo.directions": {
        "en": "Four directions and the two light axes",
        "ar": "أربعة اتجاهات ومحورا الإشارات",
    },
    "demo.ambulance": {"en": "Ambulance and roadworks", "ar": "سيارة إسعاف وأعمال طرق"},
    "demo.rush_hour": {
        "en": "Rush hour: how many cars pass one green light",
        "ar": "ساعة الذروة: كم سيارة تعبر إشارة خضراء واحدة",
    },
    "demo.step": {"en": "--- Step {number}: {text}", "ar": "--- الخطوة {number}: {text}"},
    "demo.finished": {
        "en": "Demo finished. Back to the menu.",
        "ar": "انتهى العرض. العودة إلى القائمة.",
    },
    "demo1.s1": {
        "en": "Four vehicles start at the centre (1,1) and drive North, South, East and "
              "West. Each one waits at the light OPPOSITE to where it drives.",
        "ar": "أربع مركبات تبدأ من المركز (1,1) وتتجه شمالًا وجنوبًا وشرقًا وغربًا. "
              "كل مركبة تنتظر عند الإشارة المقابلة للجهة التي تتجه إليها.",
    },
    "demo1.s2": {
        "en": "Minute 1: North/South is green, so ToNorth and ToSouth drive. "
              "East/West is red, so ToEast and ToWest wait.",
        "ar": "الدقيقة 1: إشارة الشمال/الجنوب خضراء، فتتحرك ToNorth و ToSouth. "
              "إشارة الشرق/الغرب حمراء، فتنتظر ToEast و ToWest.",
    },
    "demo1.s3": {
        "en": "Minutes 2-4: North/South is green, then yellow. East/West stays red.",
        "ar": "الدقائق 2-4: الشمال/الجنوب أخضر ثم أصفر. الشرق/الغرب يبقى أحمر.",
    },
    "demo1.s4": {
        "en": "Minute 5: East/West turns green, so ToEast and ToWest drive at last.",
        "ar": "الدقيقة 5: يصبح الشرق/الغرب أخضر، فتتحرك ToEast و ToWest أخيرًا.",
    },
    "demo1.s5": {
        "en": "Run until everyone arrives and compare their waiting times.",
        "ar": "التشغيل حتى يصل الجميع ومقارنة أزمنة الانتظار.",
    },
    "demo2.s1": {
        "en": "Car1 drives from (0,0) to (2,2). An ambulance drives from (2,0) to (0,2).",
        "ar": "السيارة Car1 تسير من (0,0) إلى (2,2). وسيارة إسعاف تسير من (2,0) إلى (0,2).",
    },
    "demo2.s2": {
        "en": "Minute 1: East/West is red, but the ambulance has priority and passes.",
        "ar": "الدقيقة 1: إشارة الشرق/الغرب حمراء، لكن الإسعاف له أولوية فيعبر.",
    },
    "demo2.s3": {
        "en": "Roadworks close (0,1) <-> (0,2). Both vehicles get a new shortest route.",
        "ar": "أعمال طرق تغلق (0,1) <-> (0,2). تحصل المركبتان على أقصر مسار جديد.",
    },
    "demo2.s4": {
        "en": "Run until both arrive. The ambulance waits much less than the car.",
        "ar": "التشغيل حتى تصل المركبتان. ينتظر الإسعاف أقل بكثير من السيارة.",
    },
    "demo3.s1": {
        "en": "Ten cars F1-F10 wait at the North light of (0,0). Flow = 2 cars per "
              "green minute.",
        "ar": "عشر سيارات F1-F10 تنتظر عند إشارة الشمال في (0,0). التدفق = سيارتان في "
              "كل دقيقة خضراء.",
    },
    "demo3.s2": {
        "en": "After 4 minutes (3 green + 1 yellow): 2 + 2 + 2 + 1 = 7 cars have left; "
              "F8, F9 and F10 still wait.",
        "ar": "بعد 4 دقائق (3 خضراء + 1 صفراء): غادرت 2 + 2 + 2 + 1 = 7 سيارات؛ "
              "وما زالت F8 و F9 و F10 تنتظر.",
    },
    "demo3.s3": {
        "en": "Minutes 5-9: the light is red, so nobody leaves.",
        "ar": "الدقائق 5-9: الإشارة حمراء، فلا تغادر أي سيارة.",
    },
    "demo3.s4": {
        "en": "Minute 10: green again; F8 and F9 leave, F10 is next.",
        "ar": "الدقيقة 10: أخضر من جديد؛ تغادر F8 و F9، و F10 هي التالية.",
    },

    # ----- help -------------------------------------------------------------------------------
    "help.text": {
        "en": """HELP - HOW THE SIMULATION WORKS

The city is a grid of crossroads. (0,0) is the top-left corner; x grows to the
right (East) and y grows downwards (South). Neighbouring crossroads are joined by
two one-way streets. One step of the simulation is one minute.

Traffic lights
  - Every crossroad has 4 lights: North, East, South and West. A vehicle waits at
    the light on the side it ARRIVES from (driving East, it waits at the West light).
  - Each light shows Green 3 min -> Yellow 1 min -> Red 5 min.
  - North/South lights are green in minutes 1-3 (yellow in 4); East/West lights are
    green in minutes 5-7 (yellow in 8). Minute 9 is red for everyone; then it repeats.
  - Per minute a light lets out: green = flow (2), yellow = flow // 2 (1), red = 0.

Vehicles
  - Each vehicle follows the fastest route (Dijkstra's algorithm, street travel
    time is the weight). A queue is first in, first out.
  - Priority vehicles (ambulances) go to the front of the queue and may pass red
    lights, but they still wait if the next street is full.
  - Streets and light queues have a capacity; when full, vehicles wait.

Roadworks
  - Closing a road closes both directions. Every route is recomputed straight away.
    A vehicle with no open route waits until a road reopens.

How to use the menus
  1. Add one or more vehicles (main menu 3).
  2. Advance time (main menu 5) and watch the events.
  3. Look at the city (6) and the statistics (7). Try closing a road (4).
  Type the number of a choice and press Enter. Leave an answer empty to cancel.
  Experienced users can type commands in the advanced command mode (10).""",
        "ar": """مساعدة - كيف تعمل المحاكاة

المدينة شبكة من التقاطعات. التقاطع (0,0) في الزاوية العلوية اليسرى؛ وتزداد x نحو
اليمين (الشرق) وتزداد y نحو الأسفل (الجنوب). يربط بين كل تقاطعين متجاورين شارعان
باتجاه واحد. كل خطوة في المحاكاة تساوي دقيقة واحدة.

إشارات المرور
  - في كل تقاطع 4 إشارات: الشمال والشرق والجنوب والغرب. تنتظر المركبة عند إشارة
    الجهة التي تصل منها (إذا كانت تسير شرقًا فإنها تنتظر عند إشارة الغرب).
  - كل إشارة: أخضر 3 دقائق -> أصفر دقيقة واحدة -> أحمر 5 دقائق.
  - إشارات الشمال/الجنوب خضراء في الدقائق 1-3 (صفراء في 4)، وإشارات الشرق/الغرب
    خضراء في الدقائق 5-7 (صفراء في 8). الدقيقة 9 حمراء للجميع، ثم تتكرر الدورة.
  - في كل دقيقة تسمح الإشارة بمرور: الأخضر = التدفق (2)، الأصفر = نصف التدفق مقربًا
    للأسفل (1)، الأحمر = 0.

المركبات
  - تتبع كل مركبة أسرع مسار (خوارزمية دايكسترا، ووزن كل شارع هو زمن السير فيه).
    الطابور: من يصل أولًا يخرج أولًا.
  - المركبات ذات الأولوية (الإسعاف) تتقدم إلى أول الطابور ويمكنها تجاوز الإشارة
    الحمراء، لكنها تنتظر إذا كان الشارع التالي ممتلئًا.
  - للشوارع ولطوابير الإشارات سعة محددة؛ عندما تمتلئ تنتظر المركبات.

أعمال الطرق
  - إغلاق طريق يغلق الاتجاهين معًا، ويُعاد حساب كل المسارات فورًا. المركبة التي
    لا تجد طريقًا مفتوحًا تنتظر حتى يُعاد فتح طريق.

كيفية استخدام القوائم
  1. أضف مركبة أو أكثر (الخيار 3 في القائمة الرئيسية).
  2. قدّم الوقت (الخيار 5) وتابع الأحداث.
  3. اعرض المدينة (6) والإحصاءات (7). جرّب إغلاق طريق (4).
  اكتب رقم الخيار واضغط Enter. اترك الإجابة فارغة للإلغاء.
  يمكن للمستخدمين المتمرسين كتابة الأوامر في وضع الأوامر المتقدم (10).""",
    },
}
