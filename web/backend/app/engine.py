"""Integration layer around the original TrafficSim engine.

The original console project lives in ``<repo>/TrafficSim`` and uses flat imports
(``from crossroad import Crossroad``), so its folder is put on ``sys.path`` here.
Nothing in that folder is copied, changed or re-implemented: every rule (lights,
queues, capacities, priority, roadworks, Dijkstra) runs in the original code.

Two small, behaviour-preserving adapters make the engine usable from a web server:

1. Localisable messages. The engine formats events and errors immediately with
   ``texts.t`` in the *current* global language. The web app needs every message in
   both languages, at any time, for many users. ``tracked_t`` below is installed as
   the ``t`` of the ``city`` and ``crossroad`` modules. It calls the original ``t``
   and returns a ``Msg``: a ``str`` subclass with exactly the same text, which also
   remembers the text key and its values. Code that prints or compares the text sees
   no difference; the web layer can render the same message again in Arabic or
   English with ``render``.

2. One global lock. ``texts`` keeps the active language in a module global and the
   advanced command mode prints to stdout, so every call into the engine is made
   while holding ``ENGINE_LOCK``.
"""

from __future__ import annotations

import sys
import threading
from enum import Enum
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parents[3] / "TrafficSim"
if not (ENGINE_DIR / "city.py").exists():  # pragma: no cover - installation error
    raise RuntimeError(f"Original TrafficSim engine not found at {ENGINE_DIR}")
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

# Original engine modules (imported, never modified).
import city as city_module  # noqa: E402
import commands as commands_module  # noqa: E402
import crossroad as crossroad_module  # noqa: E402
import menu as menu_module  # noqa: E402
import reports as reports_module  # noqa: E402
import shortest_path as shortest_path_module  # noqa: E402
import texts as texts_module  # noqa: E402
from city import City  # noqa: E402
from shortest_path import find_shortest_path  # noqa: E402
from side import OPPOSITE, Side, direction_towards, step_from  # noqa: E402
import traffic_light as traffic_light_module  # noqa: E402
from traffic_light import LightState  # noqa: E402
from vehicle import format_position, format_route  # noqa: E402

ENGINE_LOCK = threading.RLock()

LANGS = ("en", "ar")

# Limits used by the original menus and command mode (single source of truth).
LIMITS = {
    "grid_max": menu_module.MAX_GRID_SIZE,
    "minutes_max": menu_module.MAX_MINUTES_AT_ONCE,
    "run_limit_default": menu_module.RUN_LIMIT,
    "run_limit_max": commands_module.MAX_MINUTES_AT_ONCE,
    "travel_time_max": menu_module.MAX_TRAVEL_TIME,
    "capacity_max": menu_module.MAX_CAPACITY,
    "flow_max": menu_module.MAX_FLOW,
    "queue_capacity_max": menu_module.MAX_CAPACITY,
}

DEFAULTS = {
    "travel_time": city_module.DEFAULT_TRAVEL_TIME,
    "street_capacity": city_module.DEFAULT_STREET_CAPACITY,
    "flow": city_module.DEFAULT_FLOW,
    "queue_capacity": city_module.DEFAULT_QUEUE_CAPACITY,
}


class Msg(str):
    """A text from texts.py that still knows its key and values (see module docstring)."""

    key: str
    values: dict

    def __new__(cls, text: str, key: str, values: dict):
        obj = super().__new__(cls, text)
        obj.key = key
        obj.values = values
        return obj


_original_t = texts_module.t


def tracked_t(key, **values):
    return Msg(_original_t(key, **values), key, dict(values))


# Install the tracking wrapper only where engine messages are created.
# (vehicle.status is embedded in "ev.vehicle_status" events, so it is tracked too.)
import vehicle as vehicle_module  # noqa: E402

city_module.t = tracked_t
crossroad_module.t = tracked_t
vehicle_module.t = tracked_t


def msg(key: str, **values) -> Msg:
    """Create a localisable message for the web layer from an original text key."""
    return tracked_t(key, **values)


def render_value(value, lang: str):
    if isinstance(value, Msg):
        return render(value, lang)
    if isinstance(value, Enum):
        return texts_module.TEXTS["enum." + value.value][lang]
    return value


def render_key(key: str, values: dict, lang: str) -> str:
    template = texts_module.TEXTS[key][lang]
    if not values:
        return template
    return template.format(**{k: render_value(v, lang) for k, v in values.items()})


def render(message, lang: str) -> str:
    """Render a Msg (or plain text) in the given language."""
    if isinstance(message, Msg):
        return render_key(message.key, message.values, lang)
    return str(message)


def error_text(error: Exception, lang: str) -> str:
    """The message of an engine ValueError in the requested language."""
    if error.args and isinstance(error.args[0], Msg):
        return render(error.args[0], lang)
    return str(error)


__all__ = [
    "City", "ENGINE_DIR", "ENGINE_LOCK", "LANGS", "LIMITS", "DEFAULTS", "LightState",
    "Msg", "OPPOSITE", "Side", "commands_module", "direction_towards", "error_text",
    "find_shortest_path", "format_position", "format_route", "menu_module", "msg",
    "render", "render_key", "reports_module", "step_from", "texts_module",
]
