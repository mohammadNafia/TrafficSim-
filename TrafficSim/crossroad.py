"""Crossroad: an intersection with four traffic lights and up to four outgoing streets.

Each side (North, East, South, West) has:
- a traffic light with a queue for vehicles ARRIVING from that side, and
- an outgoing street leading to the neighbouring crossroad on that side
  (missing at the edge of the city).

The lights alternate per axis: North + South show one colour, East + West another.
"""

from side import Side, direction_towards, is_north_south
from texts import t
from traffic_light import LightState, TrafficLight
from vehicle import format_position


class Crossroad:
    def __init__(self, position, flow_per_minute=2, queue_capacity=50):
        self.position = position
        self.lights = {}        # Side -> TrafficLight
        self.streets_out = {}   # Side -> Street (only sides that have a neighbour)

        for side in Side:
            if is_north_south(side):
                light = TrafficLight(LightState.GREEN, flow_per_minute, queue_capacity)
            else:
                # East/West start red, one minute into their 5 red minutes. So they
                # turn green at minute 5, right after North/South (green 3 + yellow 1).
                light = TrafficLight(LightState.RED, flow_per_minute, queue_capacity,
                                     minutes_already_in_state=1)
            self.lights[side] = light

    def light(self, side):
        return self.lights[side]

    def street_out(self, side):
        return self.streets_out.get(side)

    def add_vehicle(self, side, vehicle):
        """Put a vehicle in the queue of the light on the given side."""
        return self.lights[side].add_to_queue(vehicle)

    def tick(self):
        """Step 1 of a tick: every light moves on by one minute."""
        for light in self.lights.values():
            light.tick()

    def waiting_count(self):
        return sum(len(light.queue) for light in self.lights.values())

    def release_vehicles(self, city):
        """Step 3 of a tick: each light lets vehicles from the FRONT of its queue leave.

        Rules for one light:
        - The light gives a number of free slots (Green = flow, Yellow = flow // 2, Red = 0).
        - A regular vehicle needs a free slot.
        - A priority vehicle may also pass without a slot (for example on red).
        - If the front vehicle's next street is full, it waits, and the vehicles
          behind it in the same queue wait too (a queue is first in, first out).
        """
        for side, light in self.lights.items():
            self._release_from_light(side, light, city)

    def _release_from_light(self, side, light, city):
        free_slots = light.release_limit()
        here = format_position(self.position)

        while light.queue:
            vehicle = light.queue[0]
            if free_slots == 0 and not vehicle.priority:
                break  # the light stops regular vehicles

            street = self._choose_street(vehicle, city)
            if street is None:
                break  # no open route: the vehicle (and the queue behind it) waits

            if street.is_full():
                vehicle.set_status("st.street_full", pos=here, side=side,
                                   street=street.name())
                break

            light.queue.pop(0)
            street.enter(vehicle)
            vehicle.street = street
            vehicle.planned_path.pop(0)
            vehicle.set_status("st.driving", street=street.name())
            if free_slots > 0:
                free_slots -= 1
            else:
                city.log(t("ev.priority_passed", name=vehicle.name,
                           colour=t("colour." + light.state.value), pos=here, side=side))

    def _choose_street(self, vehicle, city):
        """The open street towards the vehicle's next stop, or None if there is no route."""
        next_stop = vehicle.next_stop()
        if next_stop is not None:
            street = self.streets_out[direction_towards(self.position, next_stop)]
            if not street.closed:
                return street

        # No plan, or the planned street is closed: try to plan a new route.
        if city.plan_route(vehicle, self.position):
            return self.streets_out[direction_towards(self.position, vehicle.next_stop())]

        values = {"pos": format_position(self.position),
                  "dest": format_position(vehicle.destination)}
        already_told = (vehicle.status_key == "st.no_route" and vehicle.status_values == values)
        if not already_told:  # tell the user only once, not every minute
            vehicle.set_status("st.no_route", **values)
            city.log(t("ev.vehicle_status", name=vehicle.name, status=vehicle.status))
        return None
