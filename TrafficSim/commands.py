"""Advanced command mode: type commands such as "add-vehicle Car1 0 0 2 2".

The command words stay in English (so the same scripts work in both languages);
everything the program prints follows the chosen language.
"""

import sys

import reports
from side import parse_side
from texts import t

MAX_MINUTES_AT_ONCE = 1000
DEFAULT_RUN_LIMIT = 100


class EndOfInput(Exception):
    """The input has ended (Ctrl+Z / Ctrl+D, or the end of a piped file)."""


def read_line(prompt):
    """Read one line from the user. Raises EndOfInput when there is nothing more to read.

    When the input comes from a file (python main.py < commands.txt) the line is
    printed after the prompt, so the output reads like a real session.
    """
    try:
        line = input(prompt)
    except (EOFError, KeyboardInterrupt):
        print()
        raise EndOfInput() from None
    if not sys.stdin.isatty():
        print(line)
    return line


# ----- input helpers -----------------------------------------------------------

def parse_int(text, what):
    try:
        return int(text)
    except ValueError:
        raise ValueError(t("err.whole_number", what=what, text=text)) from None


def parse_positive_int(text, what):
    number = parse_int(text, what)
    if number < 1:
        raise ValueError(t("err.at_least_one", what=what, number=number))
    return number


def parse_position(city, x_text, y_text):
    position = (parse_int(x_text, "x"), parse_int(y_text, "y"))
    city.check_inside(position)
    return position


def check_argument_count(args, minimum, maximum, usage):
    if not minimum <= len(args) <= maximum:
        raise ValueError(t("err.usage", usage=usage))


def check_minutes_limit(minutes):
    if minutes > MAX_MINUTES_AT_ONCE:
        raise ValueError(t("err.too_many_minutes", max=MAX_MINUTES_AT_ONCE))


# ----- commands ----------------------------------------------------------------

def command_add_vehicle(city, args):
    usage = "add-vehicle <name> <sx> <sy> <dx> <dy> [priority]"
    check_argument_count(args, 5, 6, usage)
    name = args[0]
    start = parse_position(city, args[1], args[2])
    destination = parse_position(city, args[3], args[4])
    priority = False
    if len(args) == 6:
        if args[5].lower() != "priority":
            raise ValueError(t("err.last_word_priority", usage=usage))
        priority = True
    vehicle = city.add_vehicle(name, start, destination, priority)
    reports.print_added_vehicle(vehicle)


def command_tick(city, args):
    check_argument_count(args, 0, 1, "tick [n]")
    minutes = parse_positive_int(args[0], "n") if args else 1
    check_minutes_limit(minutes)
    reports.run_minutes(city, minutes)
    print(t("rep.now_at_minute", minute=city.minute))


def command_run(city, args):
    check_argument_count(args, 0, 1, "run [max_minutes]")
    limit = parse_positive_int(args[0], "max_minutes") if args else DEFAULT_RUN_LIMIT
    check_minutes_limit(limit)
    reports.run_until_arrived(city, limit)


def command_status(city, args):
    check_argument_count(args, 0, 0, "status")
    reports.print_status(city)


def command_roadworks(city, args):
    usage = "roadworks <x1> <y1> <x2> <y2> on|off"
    check_argument_count(args, 5, 5, usage)
    a = parse_position(city, args[0], args[1])
    b = parse_position(city, args[2], args[3])
    switch = args[4].lower()
    if switch not in ("on", "off"):
        raise ValueError(t("err.on_off", usage=usage))
    closed = switch == "on"
    messages = city.set_roadworks(a, b, closed)
    reports.print_roadworks_result(a, b, closed, messages)


def command_set_street(city, args):
    check_argument_count(args, 5, 6, "set-street <x1> <y1> <x2> <y2> <minutes> [capacity]")
    a = parse_position(city, args[0], args[1])
    b = parse_position(city, args[2], args[3])
    minutes = parse_positive_int(args[4], "minutes")
    capacity = parse_positive_int(args[5], "capacity") if len(args) == 6 else None
    messages = city.set_street(a, b, minutes, capacity)
    reports.print_street_settings(city, a, b, messages)


def command_set_light(city, args):
    check_argument_count(args, 4, 5, "set-light <x> <y> <side> <flow> [queue_capacity]")
    position = parse_position(city, args[0], args[1])
    side = parse_side(args[2])
    flow = parse_positive_int(args[3], "flow")
    capacity = parse_positive_int(args[4], "queue_capacity") if len(args) == 5 else None
    city.set_light(position, side, flow, capacity)
    reports.print_light_settings(city, position, side)


def command_path(city, args):
    check_argument_count(args, 4, 4, "path <x1> <y1> <x2> <y2>")
    start = parse_position(city, args[0], args[1])
    goal = parse_position(city, args[2], args[3])
    reports.print_shortest_path(city, start, goal)


def command_stats(city, args):
    check_argument_count(args, 0, 0, "stats")
    reports.print_stats(city)


def command_help(city, args):
    print(t("cmd.help"))


COMMANDS = {
    "add-vehicle": command_add_vehicle,
    "tick": command_tick,
    "run": command_run,
    "status": command_status,
    "roadworks": command_roadworks,
    "set-street": command_set_street,
    "set-light": command_set_light,
    "path": command_path,
    "stats": command_stats,
    "help": command_help,
}


def run_command(city, line):
    """Run one line of input. Returns False when the user wants to exit."""
    words = line.split()
    if not words or words[0].startswith("#"):
        return True  # empty line or comment
    name, args = words[0].lower(), words[1:]

    if name in ("exit", "quit"):
        return False
    if name not in COMMANDS:
        print(t("cmd.unknown", name=name))
        return True

    try:
        COMMANDS[name](city, args)
    except ValueError as error:
        print(t("cmd.error", message=error))
    return True


def command_mode(city):
    """Read and run commands until "exit" (returns "exit") or "menu" (returns "menu")."""
    print(t("cmd.intro"))
    while True:
        try:
            line = read_line("> ")
        except EndOfInput:
            return "exit"
        if line.strip().lower() == "menu":
            return "menu"
        if not run_command(city, line):
            return "exit"
