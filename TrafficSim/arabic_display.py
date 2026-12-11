"""Show Arabic correctly in terminals that cannot do it themselves.

Windows Terminal and the old Windows console print every character left-to-right in
the order it was typed, and they do not join Arabic letters. Arabic then appears
backwards and in loose letters. This module fixes the text just before it is printed:

1. shape():       replace each letter by its joined form (start, middle, end of a word),
                  for example "ب" + "ب" -> "ﺑﺐ", and "ل" + "ا" -> "ﻻ".
2. visual_line(): put the characters in the order the eye reads them, so Arabic runs
                  right-to-left while numbers and English words stay left-to-right
                  (a simplified version of the Unicode bidirectional algorithm).
3. ArabicConsole: wraps sys.stdout, fixes every printed line and right-aligns Arabic lines.

It is only switched on for a real Windows console (see main.py), so piped output,
scripts and the tests still contain the normal text.
"""

import shutil
import unicodedata

from texts import get_language

# Letter -> (first presentation form, number of forms).
#   4 forms: isolated, final, initial, medial  (letters that join on both sides)
#   2 forms: isolated, final                   (letters that only join to the letter before)
#   1 form:  isolated                          (hamza never joins)
LETTER_FORMS = {
    "ء": (0xFE80, 1), "آ": (0xFE81, 2), "أ": (0xFE83, 2), "ؤ": (0xFE85, 2),
    "إ": (0xFE87, 2), "ئ": (0xFE89, 4), "ا": (0xFE8D, 2), "ب": (0xFE8F, 4),
    "ة": (0xFE93, 2), "ت": (0xFE95, 4), "ث": (0xFE99, 4), "ج": (0xFE9D, 4),
    "ح": (0xFEA1, 4), "خ": (0xFEA5, 4), "د": (0xFEA9, 2), "ذ": (0xFEAB, 2),
    "ر": (0xFEAD, 2), "ز": (0xFEAF, 2), "س": (0xFEB1, 4), "ش": (0xFEB5, 4),
    "ص": (0xFEB9, 4), "ض": (0xFEBD, 4), "ط": (0xFEC1, 4), "ظ": (0xFEC5, 4),
    "ع": (0xFEC9, 4), "غ": (0xFECD, 4), "ف": (0xFED1, 4), "ق": (0xFED5, 4),
    "ك": (0xFED9, 4), "ل": (0xFEDD, 4), "م": (0xFEE1, 4), "ن": (0xFEE5, 4),
    "ه": (0xFEE9, 4), "و": (0xFEED, 2), "ى": (0xFEEF, 2), "ي": (0xFEF1, 4),
}
TATWEEL = "ـ"  # the joining stroke; it connects on both sides

# Lam followed by an alef becomes one letter: (isolated, final).
LAM_ALEF = {"آ": (0xFEF5, 0xFEF6), "أ": (0xFEF7, 0xFEF8),
            "إ": (0xFEF9, 0xFEFA), "ا": (0xFEFB, 0xFEFC)}

# Short vowel marks (fatha, tanween, shadda, ...). Consoles draw them badly, so they are left out.
VOWEL_MARKS = {chr(code) for code in range(0x064B, 0x0653)} | {"ٰ"}

# Brackets and arrows point the other way inside right-to-left text.
MIRRORED = {"(": ")", ")": "(", "[": "]", "]": "[", "{": "}", "}": "{",
            "<": ">", ">": "<", "«": "»", "»": "«"}


def has_arabic(text):
    """True if text has Arabic letters, normal or already joined (presentation forms)."""
    return any("؀" <= char <= "ۿ" or "ﭐ" <= char <= "﻿"
               for char in text)


# ----- 1. joining the letters -----------------------------------------------------

def joins_to_next(char):
    """True if char can connect to the letter after it."""
    return char == TATWEEL or LETTER_FORMS.get(char, (0, 1))[1] == 4


def joins_to_previous(char):
    """True if char can connect to the letter before it."""
    return char == TATWEEL or LETTER_FORMS.get(char, (0, 1))[1] >= 2


def shape(text):
    """Return text with every Arabic letter in its joined (presentation) form."""
    letters = [char for char in text if char not in VOWEL_MARKS]
    result = []
    i = 0
    while i < len(letters):
        char = letters[i]
        before = letters[i - 1] if i > 0 else ""
        after = letters[i + 1] if i + 1 < len(letters) else ""
        joined_before = joins_to_next(before) and joins_to_previous(char)

        if char == "ل" and after in LAM_ALEF:
            isolated, final = LAM_ALEF[after]
            result.append(chr(final if joined_before else isolated))
            i += 2
            continue

        if char in LETTER_FORMS:
            first, count = LETTER_FORMS[char]
            joined_after = count == 4 and joins_to_previous(after)
            if joined_before and joined_after:
                form = 3   # medial
            elif joined_after:
                form = 2   # initial
            elif joined_before:
                form = 1   # final
            else:
                form = 0   # isolated
            result.append(chr(first + form))
        else:
            result.append(char)
        i += 1
    return "".join(result)


# ----- 2. reading order --------------------------------------------------------------

def strong_type(char):
    """'L' (left-to-right letter), 'R' (Arabic), 'N' (number) or '' (neutral)."""
    kind = unicodedata.bidirectional(char)
    if kind == "L":
        return "L"
    if kind in ("R", "AL"):
        return "R"
    if kind in ("EN", "AN"):
        return "N"
    return ""


def is_right_to_left(text):
    """Arabic lines are written right-to-left when Arabic is the chosen language.

    In English mode (or before a language is chosen) a line such as
    "Choose a language / اختر اللغة:" stays left-to-right, and only its Arabic part is turned.
    """
    return get_language() == "ar" and has_arabic(text)


def runs(values, belongs):
    """Yield (start, end) of every longest stretch of values for which belongs(value) is True."""
    i = 0
    while i < len(values):
        if not belongs(values[i]):
            i += 1
            continue
        end = i
        while end < len(values) and belongs(values[end]):
            end += 1
        yield i, end
        i = end


def join_number_separators(text, types):
    """ "1,5" "2.0" "1/50" "10:30": a separator between two numbers belongs to the number."""
    for i in range(1, len(text) - 1):
        if types[i] == "" and text[i] in ",.:/-+" and types[i - 1] == types[i + 1] == "N":
            types[i] = "N"


def numbers_after_latin(types, base):
    """A number after a left-to-right word is simply part of left-to-right text."""
    last_strong = base
    for i, kind in enumerate(types):
        if kind in ("L", "R"):
            last_strong = kind
        elif kind == "N" and last_strong == "L":
            types[i] = "L"


def as_direction(kind):
    """Numbers count as right-to-left when deciding the direction of neutral characters."""
    return "R" if kind == "N" else kind


def resolve_brackets(text, types, base):
    """Both brackets of a pair get one direction, so "(x,y)" inside Arabic stays together.

    If the inside has text in the line's direction, the brackets take that direction; if it
    only has text in the other direction, they follow the text just before the "(".
    """
    open_positions = []
    for i, char in enumerate(text):
        if char in "([":
            open_positions.append(i)
        elif char in ")]" and open_positions:
            start = open_positions.pop()
            inside = {as_direction(kind) for kind in types[start + 1:i]} - {""}
            if not inside:
                continue
            if base in inside:
                direction = base
            else:
                before = [as_direction(kind) for kind in types[:start] if kind]
                direction = before[-1] if before else base
            types[start] = types[i] = direction


def resolve_neutrals(types, base):
    """Spaces and punctuation take the direction of their neighbours when both sides agree,
    otherwise the direction of the line."""
    for start, end in list(runs(types, lambda kind: kind == "")):
        left = as_direction(types[start - 1]) if start > 0 else base
        right = as_direction(types[end]) if end < len(types) else base
        direction = left if left == right else base
        types[start:end] = [direction] * (end - start)


def character_levels(text, right_to_left):
    """Give every character a level: even = shown left-to-right, odd = right-to-left."""
    base = "R" if right_to_left else "L"
    types = [strong_type(char) for char in text]
    join_number_separators(text, types)
    numbers_after_latin(types, base)
    resolve_brackets(text, types, base)
    resolve_neutrals(types, base)
    if right_to_left:
        level_of = {"L": 2, "R": 1, "N": 2}
    else:
        level_of = {"L": 0, "R": 1, "N": 2}
    return [level_of[kind] for kind in types]


def visual_line(text, right_to_left=None):
    """Return the joined letters of one line in the order they appear on screen."""
    text = shape(text)
    if right_to_left is None:
        right_to_left = is_right_to_left(text)
    if not right_to_left and not any(strong_type(char) == "R" for char in text):
        return text

    levels = character_levels(text, right_to_left)
    chars = [MIRRORED.get(char, char) if level % 2 else char
             for char, level in zip(text, levels)]

    # Reverse every stretch at this level or higher, from the highest level down to 1.
    for level in range(max(levels, default=0), 0, -1):
        for start, end in list(runs(levels, lambda value: value >= level)):
            chars[start:end] = chars[start:end][::-1]
            levels[start:end] = levels[start:end][::-1]
    return "".join(chars)


# ----- 3. the console wrapper ---------------------------------------------------------

def split_to_width(line, width):
    """Break a long line at spaces so each part fits; keep the indentation."""
    indent = line[:len(line) - len(line.lstrip(" "))]
    rows = []
    current = ""
    for word in line.strip(" ").split(" "):
        candidate = word if not current else current + " " + word
        if current and len(indent) + len(shape(candidate)) > width:
            rows.append(indent + current)
            current = word
        else:
            current = candidate
    rows.append(indent + current)
    return rows


def display_lines(line, width):
    """The screen rows for one printed line. Right-to-left lines are right-aligned."""
    if not has_arabic(line):
        return [line]
    if not is_right_to_left(line):
        return [visual_line(line, right_to_left=False)]
    rows = []
    for part in split_to_width(line.rstrip(" "), width):
        shown = visual_line(part, right_to_left=True)
        rows.append(" " * max(0, width - len(shown)) + shown)
    return rows


def display_prompt(prompt):
    """A prompt such as "اختر رقمًا: ": the text is turned, but ": " stays at the end
    so the cursor (where the user types) comes right after it."""
    if not has_arabic(prompt):
        return prompt
    text = prompt.rstrip(" :")
    ending = prompt[len(text):]
    return visual_line(text) + ending


class ArabicConsole:
    """Stands in for sys.stdout and prints Arabic in reading order.

    Whole lines are fixed and right-aligned. Text without a line end yet is a prompt
    from input(); it is written when input() flushes, without right-aligning.
    """

    def __init__(self, stream):
        self.stream = stream
        self.pending = ""

    @property
    def encoding(self):
        return self.stream.encoding

    def write(self, text):
        self.pending += text
        *lines, self.pending = self.pending.split("\n")
        width = shutil.get_terminal_size((80, 24)).columns - 1
        for line in lines:
            for row in display_lines(line, width):
                self.stream.write(row + "\n")
        return len(text)

    def flush(self):
        if self.pending:
            self.stream.write(display_prompt(self.pending))
            self.pending = ""
        self.stream.flush()

    def isatty(self):
        return self.stream.isatty()

    # No fileno() on purpose: input() then writes its prompt through write()/flush() above.
