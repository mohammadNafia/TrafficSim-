"""The four sides of a crossroad (and the four driving directions)."""

from enum import Enum

from texts import TEXTS, t


class Side(Enum):
    NORTH = "North"  # up:    y gets smaller
    EAST = "East"    # right: x gets bigger
    SOUTH = "South"  # down:  y gets bigger
    WEST = "West"    # left:  x gets smaller


# How (x, y) changes when you drive one street towards each side.
STEPS = {
    Side.NORTH: (0, -1),
    Side.EAST: (1, 0),
    Side.SOUTH: (0, 1),
    Side.WEST: (-1, 0),
}

OPPOSITE = {
    Side.NORTH: Side.SOUTH,
    Side.SOUTH: Side.NORTH,
    Side.EAST: Side.WEST,
    Side.WEST: Side.EAST,
}


def is_north_south(side):
    """North and South lights belong to the same axis (and always show the same colour)."""
    return side in (Side.NORTH, Side.SOUTH)


def step_from(position, side):
    """The position one street away from position, towards side."""
    dx, dy = STEPS[side]
    return (position[0] + dx, position[1] + dy)


def direction_towards(start, target):
    """The side to drive towards to get closer to target (x first, then y)."""
    if target[0] > start[0]:
        return Side.EAST
    if target[0] < start[0]:
        return Side.WEST
    if target[1] > start[1]:
        return Side.SOUTH
    return Side.NORTH


def side_aliases(side):
    """Words that mean this side: "north", "n", "الشمال", "شمال"."""
    arabic = TEXTS["enum." + side.value]["ar"]      # for example "الشمال"
    return {side.value.lower(), side.value[0].lower(), arabic, arabic.removeprefix("ال")}


def parse_side(text):
    """Turn "north", "N", "East", "شمال"... into a Side. Raises ValueError for bad input."""
    for side in Side:
        if text.strip().lower() in side_aliases(side):
            return side
    raise ValueError(t("err.bad_side", text=text))
