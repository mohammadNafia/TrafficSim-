"""Numbered menus for beginners: no commands to memorise, one short question at a time.

Every question is asked again until the answer is valid. Leaving an answer empty
cancels the current action (the Cancelled exception) and returns to the menu.
"""

import reports
from city import City
from commands import command_mode, read_line
from shortest_path import find_shortest_path
from side import Side, step_from
from texts import set_language, t
from vehicle import format_position, format_route

MAX_GRID_SIZE = 20
MAX_MINUTES_AT_ONCE = 1000
RUN_LIMIT = 100
MAX_TRAVEL_TIME = 60
MAX_CAPACITY = 1000
MAX_FLOW = 50

YES_WORDS = {"1", "y", "yes", "نعم", "ن"}
NO_WORDS = {"2", "n", "no", "لا", "ل"}


class Cancelled(Exception):
    """The user left an answer empty to cancel the current action."""


# ----- asking questions ----------------------------------------------------------------

def ask_text(prompt):
    """Ask for some text. An empty answer cancels."""
    answer = read_line(prompt).strip()
    if not answer:
        raise Cancelled()
    return answer


def ask_number(prompt, low, high):
    """Ask for a whole number from low to high (Arabic digits such as ٣ work too)."""
    while True:
        answer = ask_text(prompt)
        try:
            number = int(answer)
        except ValueError:
            print(t("ask.whole_number"))
            continue
        if low <= number <= high:
            return number
        print(t("ask.range", low=low, high=high))


def ask_yes_no():
    """Show 1. Yes / 2. No and return True for yes."""
    print(t("ask.yes_no"))
    while True:
        answer = ask_text(t("menu.choose")).lower()
        if answer.isdecimal():
            answer = str(int(answer))  # Arabic digits: "١" -> "1"
        if answer in YES_WORDS:
            return True
        if answer in NO_WORDS:
            return False
        print(t("ask.yes_no_invalid"))


def ask_position(city):
    """Ask for a crossroad: first the column x, then the row y."""
    x = ask_number(t("ask.column", max=city.width - 1), 0, city.width - 1)
    y = ask_number(t("ask.row", max=city.height - 1), 0, city.height - 1)
    return (x, y)


def choose(title, labels, back_label):
    """Show a numbered list and return the chosen index (1, 2, ...) or 0 for back/exit."""
    print()
    print(title)
    for number, label in enumerate(labels, start=1):
        print(f"  {number:>2}. {label}")
    print(f"   0. {back_label}")
    allowed = ", ".join(str(n) for n in range(len(labels) + 1))
    while True:
        answer = read_line(t("menu.choose")).strip()
        try:
            number = int(answer)
        except ValueError:
            number = -1
        if 0 <= number <= len(labels):
            return number
        print(t("menu.invalid_choice", options=allowed))


def pause():
    read_line(t("ask.press_enter"))


def choose_language():
    """Ask for the language (in both languages, because none is chosen yet)."""
    print()
    print("Choose a language / اختر اللغة:")
    print("  1. العربية")
    print("  2. English")
    while True:
        answer = read_line("Choose a number / اختر رقمًا: ").strip()
        if answer in ("1", "١"):
            set_language("ar")
            break
        if answer in ("2", "٢"):
            set_language("en")
            break
        print("Please type 1 or 2. / من فضلك اكتب 1 أو 2.")
    print(t("lang.changed"))


# ----- the menu program ---------------------------------------------------------------

class MenuApp:
    def __init__(self, city):
        self.city = city

    def run(self):
        """Show the main menu until the user chooses Exit."""
        actions = [
            ("main.demo", self.demo_menu),
            ("main.configure", self.configure_menu),
            ("main.add_vehicle", self.add_vehicle),
            ("main.roadworks", self.roadworks),
            ("main.time", self.time_menu),
            ("main.status", self.show_status),
            ("main.stats", self.stats_menu),
            ("main.help", self.show_help),
            ("main.language", self.change_language),
            ("main.advanced", self.advanced_mode),
        ]
        while True:
            print()
            print(reports.status_header(self.city))
            labels = [t(key) for key, _action in actions]
            choice = choose(t("main.title"), labels, t("main.exit"))
            if choice == 0:
                return
            try:
                result = actions[choice - 1][1]()
            except Cancelled:
                print(t("ask.cancelled"))
                continue
            if result == "exit":  # "exit" typed in the advanced command mode
                return

    # ----- 1. demos ---------------------------------------------------------------

    def demo_menu(self):
        demos = [("demo.directions", demo_directions), ("demo.ambulance", demo_ambulance),
                 ("demo.rush_hour", demo_rush_hour)]
        print()
        print(t("demo.note"))
        choice = choose(t("demo.title"), [t(key) for key, _demo in demos], t("menu.back"))
        if choice == 0:
            return
        run_demo(demos[choice - 1][1])

    # ----- 2. configure -----------------------------------------------------------

    def configure_menu(self):
        actions = [("cfg.new_city", self.new_city), ("cfg.street", self.change_street),
                   ("cfg.light", self.change_light)]
        choice = choose(t("cfg.title"), [t(key) for key, _a in actions], t("menu.back"))
        if choice == 0:
            return
        print(t("ask.cancel_hint"))
        actions[choice - 1][1]()

    def new_city(self):
        width = ask_number(t("cfg.width", max=MAX_GRID_SIZE), 1, MAX_GRID_SIZE)
        height = ask_number(t("cfg.height", max=MAX_GRID_SIZE), 1, MAX_GRID_SIZE)
        if self.city.vehicles:
            print(t("cfg.replace_confirm", count=len(self.city.vehicles)))
            if not ask_yes_no():
                raise Cancelled()
        self.city = City(width, height)
        print(t("cfg.city_ready", width=width, height=height))

    def change_street(self):
        a, b = self.ask_road()
        street = self.city.get_street(a, b)
        minutes = ask_number(t("cfg.travel_time", max=MAX_TRAVEL_TIME, now=street.travel_time),
                             1, MAX_TRAVEL_TIME)
        capacity = ask_number(t("cfg.street_capacity", max=MAX_CAPACITY, now=street.capacity),
                              1, MAX_CAPACITY)
        try:
            messages = self.city.set_street(a, b, minutes, capacity)
        except ValueError as error:
            print(t("cmd.error", message=error))
            return
        reports.print_street_settings(self.city, a, b, messages)

    def change_light(self):
        reports.print_coordinate_grid(self.city)
        position = ask_position(self.city)
        sides = list(Side)
        labels = [t("cfg.side_option", side=side) for side in sides]
        choice = choose(t("cfg.choose_side"), labels, t("menu.back"))
        if choice == 0:
            raise Cancelled()
        side = sides[choice - 1]
        light = self.city.get_crossroad(position).light(side)
        flow = ask_number(t("cfg.flow", max=MAX_FLOW, now=light.flow_per_minute), 1, MAX_FLOW)
        capacity = ask_number(t("cfg.queue_capacity", max=MAX_CAPACITY,
                                now=light.queue_capacity), 1, MAX_CAPACITY)
        try:
            self.city.set_light(position, side, flow, capacity)
        except ValueError as error:
            print(t("cmd.error", message=error))
            return
        reports.print_light_settings(self.city, position, side)

    # ----- 3. add a vehicle ------------------------------------------------------------

    def add_vehicle(self):
        city = self.city
        print()
        print(t("add.title"))
        print(t("ask.cancel_hint"))
        reports.print_coordinate_grid(city)
        print()

        while True:
            name = ask_text(t("add.name"))
            if name not in city.vehicles:
                break
            print(t("cmd.error", message=t("err.name_exists", name=name)))

        print(t("add.start"))
        start = ask_position(city)
        print(t("add.destination"))
        destination = ask_position(city)
        print(t("add.priority_question"))
        priority = ask_yes_no()

        # Show the plan before adding anything.
        kind = t("kind.priority") if priority else t("kind.regular")
        print()
        print(t("add.summary"))
        print(t("add.summary_name", name=name, kind=kind))
        print(t("add.summary_trip", start=format_position(start),
                dest=format_position(destination)))
        path, minutes = find_shortest_path(city, start, destination)
        if start == destination:
            print(t("add.summary_same"))
        elif path:
            print(t("add.summary_route", route=format_route(path)))
            print(t("add.summary_minutes", minutes=minutes))
            print(t("add.summary_light", side=city.entry_side(start, path[1]),
                    pos=format_position(start)))
        else:
            print(t("add.summary_no_route", pos=format_position(start)))

        print(t("add.confirm"))
        if not ask_yes_no():
            raise Cancelled()
        try:
            vehicle = city.add_vehicle(name, start, destination, priority)
        except ValueError as error:  # for example: the light's queue is full
            print(t("cmd.error", message=error))
            return
        print()
        reports.print_added_vehicle(vehicle)
        print(t("add.next_hint"))

    # ----- 4. roadworks ------------------------------------------------------------------

    def roadworks(self):
        print()
        print(t("road.title"))
        closed = [reports.road_name(s.start, s.end) for s in self.city.streets.values()
                  if s.closed and s.start < s.end]
        if closed:
            print(t("road.closed_now", roads=", ".join(closed)))
        else:
            print(t("road.none_closed"))
        print(t("ask.cancel_hint"))

        a, b = self.ask_road()
        road = reports.road_name(a, b)
        close_it = not self.city.get_street(a, b).closed
        print(t("road.confirm_close" if close_it else "road.confirm_open", road=road))
        if not ask_yes_no():
            raise Cancelled()
        messages = self.city.set_roadworks(a, b, closed=close_it)
        reports.print_roadworks_result(a, b, close_it, messages)

    def ask_road(self):
        """Ask for a crossroad, then for one of its roads. Returns (a, b)."""
        city = self.city
        if city.width * city.height == 1:
            print(t("road.single_crossroad"))
            raise Cancelled()
        reports.print_coordinate_grid(city)
        print(t("road.first"))
        a = ask_position(city)

        neighbours = []
        labels = []
        for side in Side:
            b = step_from(a, side)
            if city.is_inside(b):
                state = t("word.closed") if city.get_street(a, b).closed else t("word.open")
                neighbours.append(b)
                labels.append(t("road.option", side=side, road=reports.road_name(a, b),
                                state=state))
        choice = choose(t("road.which", pos=format_position(a)), labels, t("menu.back"))
        if choice == 0:
            raise Cancelled()
        return a, neighbours[choice - 1]

    # ----- 5. time -------------------------------------------------------------------------

    def time_menu(self):
        labels = [t("time.one"), t("time.several"), t("time.until_done")]
        choice = choose(t("time.title"), labels, t("menu.back"))
        if choice == 0:
            return
        if choice == 3:
            if not self.city.active_vehicles():
                print(t("time.no_vehicles"))
                return
            reports.run_until_arrived(self.city, RUN_LIMIT)
            return
        minutes = 1
        if choice == 2:
            minutes = ask_number(t("time.how_many", max=MAX_MINUTES_AT_ONCE), 1,
                                 MAX_MINUTES_AT_ONCE)
        reports.run_minutes(self.city, minutes, quiet_minutes_note=True)
        print(t("rep.now_at_minute", minute=self.city.minute))

    # ----- 6, 7, 8: looking at things -----------------------------------------------------

    def show_status(self):
        print()
        reports.print_status(self.city)

    def stats_menu(self):
        labels = [t("stats.vehicles"), t("stats.path")]
        choice = choose(t("stats.title"), labels, t("menu.back"))
        if choice == 1:
            reports.print_stats(self.city)
        elif choice == 2:
            print(t("ask.cancel_hint"))
            reports.print_coordinate_grid(self.city)
            print(t("stats.from"))
            start = ask_position(self.city)
            print(t("stats.to"))
            goal = ask_position(self.city)
            reports.print_shortest_path(self.city, start, goal)

    def show_help(self):
        print()
        print(t("help.text"))

    # ----- 9, 10 ----------------------------------------------------------------------------

    def change_language(self):
        choose_language()

    def advanced_mode(self):
        return command_mode(self.city)  # "menu" or "exit"


# ----- ready-made demos ----------------------------------------------------------------------
# Each demo is a list of steps: (explanation text key, function that does the step).
# The demos use their own city, so the user's simulation stays as it was.

def run_demo(make_steps):
    city = City(3, 3)
    steps = make_steps(city)
    for number, (text_key, action) in enumerate(steps, start=1):
        print()
        print(t("demo.step", number=number, text=t(text_key)))
        action()
        if number < len(steps):
            pause()
    print()
    print(t("demo.finished"))


def add_and_show(city, name, start, destination, priority=False):
    reports.print_added_vehicle(city.add_vehicle(name, start, destination, priority))


def tick_and_show(city, minutes):
    reports.run_minutes(city, minutes, quiet_minutes_note=True)
    print(t("rep.now_at_minute", minute=city.minute))


def demo_directions(city):
    def add_four():
        add_and_show(city, "ToNorth", (1, 1), (1, 0))
        add_and_show(city, "ToSouth", (1, 1), (1, 2))
        add_and_show(city, "ToEast", (1, 1), (2, 1))
        add_and_show(city, "ToWest", (1, 1), (0, 1))

    def tick_and_status(minutes):
        tick_and_show(city, minutes)
        reports.print_status(city)

    return [
        ("demo1.s1", add_four),
        ("demo1.s2", lambda: tick_and_status(1)),
        ("demo1.s3", lambda: tick_and_status(3)),
        ("demo1.s4", lambda: tick_and_status(1)),
        ("demo1.s5", lambda: reports.run_until_arrived(city, RUN_LIMIT)),
    ]


def demo_ambulance(city):
    def add_two():
        add_and_show(city, "Car1", (0, 0), (2, 2))
        add_and_show(city, "Ambulance", (2, 0), (0, 2), priority=True)

    def close_road():
        messages = city.set_roadworks((0, 1), (0, 2), closed=True)
        reports.print_roadworks_result((0, 1), (0, 2), True, messages)

    return [
        ("demo2.s1", add_two),
        ("demo2.s2", lambda: tick_and_show(city, 1)),
        ("demo2.s3", close_road),
        ("demo2.s4", lambda: reports.run_until_arrived(city, RUN_LIMIT)),
    ]


def demo_rush_hour(city):
    def show_queue():
        light = city.get_crossroad((0, 0)).light(Side.NORTH)
        print(t("rep.queue_line", pos=format_position((0, 0)), side=Side.NORTH,
                state=light.state, count=len(light.queue), capacity=light.queue_capacity,
                names=", ".join(v.name for v in light.queue) or "-"))

    def add_ten():
        for number in range(1, 11):
            city.add_vehicle(f"F{number}", (0, 0), (0, 1))
        show_queue()

    def tick_and_queue(minutes):
        tick_and_show(city, minutes)
        show_queue()

    return [
        ("demo3.s1", add_ten),
        ("demo3.s2", lambda: tick_and_queue(4)),
        ("demo3.s3", lambda: tick_and_queue(5)),
        ("demo3.s4", lambda: tick_and_queue(1)),
    ]
