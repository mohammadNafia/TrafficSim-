"""Input checks that mirror the limits of the original menus (menu.py / commands.py).

Messages exist in English and Arabic. Engine errors (outside the city, queue full,
not neighbours...) are not checked here: they come from the engine itself.
"""

from __future__ import annotations

from .engine import LIMITS

WEB_TEXTS = {
    "range": {
        "en": "{field} must be a whole number from {low} to {high}.",
        "ar": "يجب أن تكون قيمة {field} عددًا صحيحًا من {low} إلى {high}.",
    },
    "name_empty": {"en": "A vehicle needs a name.", "ar": "يجب أن يكون للمركبة اسم."},
    "name_long": {
        "en": "A vehicle name can have at most {max} characters.",
        "ar": "يمكن أن يحتوي اسم المركبة على {max} حرفًا كحد أقصى.",
    },
    "session_missing": {
        "en": "This simulation session no longer exists. A new one will be created.",
        "ar": "جلسة المحاكاة هذه لم تعد موجودة. سيتم إنشاء جلسة جديدة.",
    },
    "scenario_missing": {
        "en": "This demo run no longer exists. Start the demo again.",
        "ar": "هذا العرض لم يعد موجودًا. ابدأ العرض من جديد.",
    },
    "invalid_request": {
        "en": "The request is not valid: {detail}",
        "ar": "الطلب غير صالح: {detail}",
    },
    "single_crossroad": {
        "en": "This city has only one crossroad, so there are no roads.",
        "ar": "هذه المدينة فيها تقاطع واحد فقط، لذلك لا توجد طرق.",
    },
}

FIELD_NAMES = {
    "width": {"en": "Width", "ar": "العرض"},
    "height": {"en": "Height", "ar": "الارتفاع"},
    "travelTime": {"en": "Travel time", "ar": "زمن السير"},
    "streetCapacity": {"en": "Street capacity", "ar": "سعة الشارع"},
    "capacity": {"en": "Street capacity", "ar": "سعة الشارع"},
    "flow": {"en": "Flow", "ar": "التدفق"},
    "queueCapacity": {"en": "Queue capacity", "ar": "سعة الطابور"},
    "minutes": {"en": "Minutes", "ar": "الدقائق"},
    "limit": {"en": "Run limit", "ar": "حد التشغيل"},
}

MAX_NAME_LENGTH = 40


class InputError(ValueError):
    def __init__(self, key, lang, **values):
        super().__init__(WEB_TEXTS[key][lang].format(**values))


def check_range(value, field, low, high, lang):
    if value is None:
        return
    if not (low <= value <= high):
        raise InputError("range", lang, field=FIELD_NAMES[field][lang], low=low, high=high)


def check_city(body, lang):
    check_range(body.width, "width", 1, LIMITS["grid_max"], lang)
    check_range(body.height, "height", 1, LIMITS["grid_max"], lang)
    check_range(body.travelTime, "travelTime", 1, LIMITS["travel_time_max"], lang)
    check_range(body.streetCapacity, "streetCapacity", 1, LIMITS["capacity_max"], lang)
    check_range(body.flow, "flow", 1, LIMITS["flow_max"], lang)
    check_range(body.queueCapacity, "queueCapacity", 1, LIMITS["queue_capacity_max"], lang)


def clean_name(name, lang):
    name = name.strip()
    if not name:
        raise InputError("name_empty", lang)
    if len(name) > MAX_NAME_LENGTH:
        raise InputError("name_long", lang, max=MAX_NAME_LENGTH)
    return name
