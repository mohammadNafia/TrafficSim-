"""A vehicle (car, bus, ambulance...) travelling through the city."""

from dataclasses import dataclass, field

from texts import t


def format_position(position):
    """Turn (2, 1) into the text "(2,1)"."""
    x, y = position
    return f"({x},{y})"


def format_route(positions):
    """Turn [(0, 0), (1, 0)] into the text "(0,0) -> (1,0)"."""
    return " -> ".join(format_position(p) for p in positions)


@dataclass
class Vehicle:
    name: str
    start: tuple
    destination: tuple
    priority: bool = False

    # Crossroads the vehicle has already visited, starting with its start point.
    route: list = field(default_factory=list)
    # Crossroads the vehicle still plans to visit (filled in by the shortest path).
    planned_path: list = field(default_factory=list)
    # Minutes spent in the city: total = driving + waiting.
    travel_time: int = 0
    driving_time: int = 0
    waiting_time: int = 0
    arrived: bool = False
    # The Street the vehicle is driving on, or None while it waits at a light.
    street: object = None
    # What the vehicle is doing right now, stored as a text key plus its values
    # (see texts.py), so it can be shown in the language that is active later on.
    status_key: str = "st.waiting"
    status_values: dict = field(default_factory=dict)

    def __post_init__(self):
        self.route.append(self.start)

    def set_status(self, key, **values):
        self.status_key = key
        self.status_values = values

    @property
    def status(self):
        """A short description of what the vehicle is doing, in the current language."""
        return t(self.status_key, **self.status_values)

    @property
    def current_position(self):
        """The last crossroad the vehicle reached."""
        return self.route[-1]

    def add_hop(self, position):
        """Record that the vehicle reached another crossroad."""
        self.route.append(position)

    def next_stop(self):
        """The next crossroad on the plan, or None if there is no plan."""
        if self.planned_path:
            return self.planned_path[0]
        return None

    def tick(self, driving):
        """One minute passes. Only vehicles still on their way count the time."""
        if self.arrived:
            return
        self.travel_time += 1
        if driving:
            self.driving_time += 1
        else:
            self.waiting_time += 1

    def kind(self):
        return t("kind.priority") if self.priority else t("kind.regular")

    def __str__(self):
        prefix = "[PRIORITY] " if self.priority else ""
        return f"{prefix}{self.name} -> {format_position(self.destination)}"
