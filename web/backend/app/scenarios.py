"""The ready-made demos of the console menu, run step by step for the web UI.

The step lists come straight from ``menu.demo_directions``, ``menu.demo_ambulance`` and
``menu.demo_rush_hour``; each step's action is the original function. Like the console
(``menu.run_demo``), every demo gets its own 3 x 3 city, so the user's simulation is
never touched.

The demos print their report with ``print``. To offer that transcript in both
languages, the demo runs twice side by side (the engine is deterministic): once with
English output and once with Arabic output. The English copy is the one shown on the
map; a test checks that both copies end in the same state.
"""

from __future__ import annotations

import contextlib
import io
import uuid

from . import engine, presets
from .simulation import Simulation

SCENARIOS = {
    "directions": {"factory": engine.menu_module.demo_directions, "title": "demo.directions"},
    "ambulance": {"factory": engine.menu_module.demo_ambulance, "title": "demo.ambulance"},
    "rush_hour": {"factory": engine.menu_module.demo_rush_hour, "title": "demo.rush_hour"},
}


ALL_NAMES = list(SCENARIOS) + list(presets.WEB_SCENARIOS)


class ScenarioRun:
    def __init__(self, name: str):
        self.id = uuid.uuid4().hex
        self.name = name
        self.web = name in presets.WEB_SCENARIOS
        if self.web:
            # Web scenarios: steps call the Simulation's public actions (see presets.py).
            spec = presets.WEB_SCENARIOS[name]
            self.sims = {lang: Simulation(*spec["size"]) for lang in engine.LANGS}
            self.steps = {lang: spec["steps"](sim) for lang, sim in self.sims.items()}
        else:
            spec = SCENARIOS[name]
            self.sims = {lang: Simulation(3, 3) for lang in engine.LANGS}
            self.steps = {lang: spec["factory"](sim.city) for lang, sim in self.sims.items()}
        self.title_key = spec["title"]
        self.size = tuple(spec.get("size", (3, 3)))
        self.done = 0  # steps already executed
        self.transcript = {lang: [] for lang in engine.LANGS}

    @property
    def total(self):
        return len(self.steps["en"])

    @property
    def sim(self) -> Simulation:
        return self.sims["en"]

    def next_step(self):
        if self.done >= self.total:
            return False
        previous = engine.texts_module.get_language()
        try:
            for lang in engine.LANGS:
                engine.texts_module.set_language(lang)
                buffer = io.StringIO()
                with contextlib.redirect_stdout(buffer):
                    _key, action = self.steps[lang][self.done]
                    lines = action()
                if self.web:
                    output = "\n".join(presets.render_line(line, lang) for line in lines or [])
                else:
                    output = buffer.getvalue().rstrip("\n")
                self.transcript[lang].append(output)
                self.sims[lang].changed()
        finally:
            engine.texts_module.set_language(previous)
        self.done += 1
        return True

    def json(self, lang: str):
        return {
            "id": self.id,
            "name": self.name,
            "title": presets.text(self.title_key, lang),
            "web": self.web,
            "total": self.total,
            "done": self.done,
            "finished": self.done >= self.total,
            "steps": [
                {"number": i + 1, "text": presets.text(key, lang),
                 "output": self.transcript[lang][i] if i < self.done else None}
                for i, (key, _action) in enumerate(self.steps["en"])
            ],
            "note": (presets.text("web.note", lang, w=self.size[0], h=self.size[1]) if self.web
                     else engine.render_key("demo.note", {}, lang)),
        }


def catalog(lang: str):
    items = [
        {"name": name, "title": engine.render_key(spec["title"], {}, lang), "web": False,
         "size": [3, 3],
         "steps": [engine.render_key(key, {}, lang)
                   for key, _a in spec["factory"](engine.City(3, 3))]}
        for name, spec in SCENARIOS.items()
    ]
    items += [
        {"name": name, "title": presets.text(spec["title"], lang), "web": True,
         "size": list(spec["size"]),
         # The step factories only build closures; nothing runs until a step is executed.
         "steps": [presets.text(key, lang) for key, _a in spec["steps"](None)]}
        for name, spec in presets.WEB_SCENARIOS.items()
    ]
    return items
