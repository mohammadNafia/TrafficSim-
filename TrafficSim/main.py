"""Manhattan Traffic Simulation - start of the program.

    python main.py                  choose a language, then use the numbered menus
    python main.py 5 4              the same with a 5 x 4 city
    python main.py --lang ar        skip the language question (ar = Arabic, en = English)
    python main.py --lang en --commands < data/test-cases.txt
                                    advanced command mode, e.g. to run a script of commands
    python main.py --plain-arabic   do not turn Arabic text (for terminals that already can)
"""

import atexit
import os
import sys

from arabic_display import ArabicConsole
from city import City
from commands import EndOfInput, command_mode, parse_positive_int
from menu import MAX_GRID_SIZE, MenuApp, choose_language
from texts import LANGUAGES, both_languages, set_language, t

# Kept here so older code and the tests can still do "from main import run_command".
from commands import run_command  # noqa: F401


def use_utf8_console():
    """Make sure Arabic text can be printed and read, also when input/output is a file."""
    for stream in (sys.stdin, sys.stdout):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass  # not a normal text stream (for example inside some IDEs)


def pick_arabic_display(arguments):
    """Decide whether this program turns Arabic text itself (see arabic_display.py).

    Default: yes in a real Windows console, which cannot show Arabic right-to-left.
    --fix-arabic forces it on (e.g. a Linux terminal without right-to-left support),
    --plain-arabic forces it off (a terminal that already shows Arabic correctly).
    Returns (use_fix, the remaining arguments).
    """
    use_fix = os.name == "nt" and sys.stdout.isatty()
    remaining = []
    for word in arguments:
        if word == "--fix-arabic":
            use_fix = True
        elif word == "--plain-arabic":
            use_fix = False
        else:
            remaining.append(word)
    return use_fix, remaining


def parse_program_arguments(arguments):
    """Read [--lang en|ar] [--commands] [width height]. Raises ValueError on bad input.

    Returns (language or None, command_mode, width, height).
    """
    language = None
    use_commands = False
    numbers = []
    words = list(arguments)
    while words:
        word = words.pop(0)
        if word == "--lang":
            if not words or words[0] not in LANGUAGES:
                raise ValueError(both_languages("err.program_usage"))
            language = words.pop(0)
        elif word == "--commands":
            use_commands = True
        else:
            numbers.append(word)

    if language:
        set_language(language)
    if not numbers:
        return language, use_commands, 3, 3
    if len(numbers) != 2:
        raise ValueError(both_languages("err.program_usage"))
    width = parse_positive_int(numbers[0], "width")
    height = parse_positive_int(numbers[1], "height")
    if width > MAX_GRID_SIZE or height > MAX_GRID_SIZE:
        raise ValueError(t("err.grid_max", max=MAX_GRID_SIZE))
    return language, use_commands, width, height


def main():
    use_utf8_console()
    use_fix, arguments = pick_arabic_display(sys.argv[1:])
    if use_fix:
        sys.stdout = ArabicConsole(sys.stdout)
        atexit.register(sys.stdout.flush)
    try:
        language, use_commands, width, height = parse_program_arguments(arguments)
    except ValueError as error:
        print(t("cmd.error", message=error))
        sys.exit(1)

    city = City(width, height)
    try:
        if language is None:
            choose_language()
        print()
        print(t("app.title"))
        print(t("app.city_info", width=width, height=height))

        if use_commands:
            if command_mode(city) == "menu":
                MenuApp(city).run()
        else:
            MenuApp(city).run()
    except EndOfInput:
        pass  # the input ended (Ctrl+Z / Ctrl+D or the end of a file)
    print(t("goodbye"))


if __name__ == "__main__":
    main()
