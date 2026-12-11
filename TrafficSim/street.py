"""Street: a one-way road between two neighbouring crossroads."""

from dataclasses import dataclass

from vehicle import format_position


@dataclass
class VehicleOnStreet:
    vehicle: object
    minutes_left: int  # minutes until the vehicle reaches the end of the street


class Street:
    def __init__(self, start, end, travel_time=1, capacity=100):
        self.start = start               # crossroad position where the street begins
        self.end = end                   # crossroad position where the street ends
        self.travel_time = travel_time   # minutes needed to drive along the street
        self.capacity = capacity         # maximum number of vehicles on the street
        self.closed = False              # True while there are roadworks
        self.vehicles = []               # VehicleOnStreet items, first one entered first

    @property
    def load(self):
        return len(self.vehicles)

    def is_full(self):
        return self.load >= self.capacity

    def can_enter(self):
        return not self.closed and not self.is_full()

    def enter(self, vehicle):
        """Let a vehicle drive onto the street. Returns False if it cannot."""
        if not self.can_enter():
            return False
        self.vehicles.append(VehicleOnStreet(vehicle, self.travel_time))
        return True

    def advance(self):
        """One minute passes: every vehicle gets one minute closer to the end."""
        for item in self.vehicles:
            if item.minutes_left > 0:
                item.minutes_left -= 1

    def first_finished_vehicle(self):
        """The vehicle at the front if it has reached the end, otherwise None.

        Vehicles cannot overtake, so only the front vehicle can leave.
        """
        if self.vehicles and self.vehicles[0].minutes_left == 0:
            return self.vehicles[0].vehicle
        return None

    def remove_first(self):
        return self.vehicles.pop(0).vehicle

    def minutes_left_for(self, vehicle):
        for item in self.vehicles:
            if item.vehicle is vehicle:
                return item.minutes_left
        return None

    def name(self):
        return f"{format_position(self.start)} -> {format_position(self.end)}"
