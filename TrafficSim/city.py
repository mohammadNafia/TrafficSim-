"""City: a Manhattan-style grid of crossroads joined by streets. Runs the simulation."""

from crossroad import Crossroad
from shortest_path import find_shortest_path
from side import OPPOSITE, Side, direction_towards, step_from
from street import Street
from texts import t
from vehicle import Vehicle, format_position, format_route

# Default settings (taken from the original project).
DEFAULT_TRAVEL_TIME = 1        # minutes to drive along a street
DEFAULT_STREET_CAPACITY = 100  # vehicles a street can hold
DEFAULT_FLOW = 2               # vehicles a green light releases per minute
DEFAULT_QUEUE_CAPACITY = 50    # vehicles that can wait at one light


class City:
    def __init__(self, width, height, travel_time=DEFAULT_TRAVEL_TIME,
                 street_capacity=DEFAULT_STREET_CAPACITY, flow_per_minute=DEFAULT_FLOW,
                 queue_capacity=DEFAULT_QUEUE_CAPACITY):
        if width < 1 or height < 1:
            raise ValueError(t("err.city_size"))
        self.width = width
        self.height = height
        self.minute = 0
        self.crossroads = {}  # (x, y) -> Crossroad
        self.streets = {}     # (start, end) -> Street (one-way)
        self.vehicles = {}    # name -> Vehicle: the vehicle register
        self.events = []      # messages about what happened during the last tick

        # (0, 0) is the top-left corner. x grows to the East, y grows to the South.
        for y in range(height):
            for x in range(width):
                self.crossroads[(x, y)] = Crossroad((x, y), flow_per_minute, queue_capacity)

        # Every crossroad gets an outgoing street on each side that has a neighbour.
        for position, crossroad in self.crossroads.items():
            for side in Side:
                neighbour = step_from(position, side)
                if self.is_inside(neighbour):
                    street = Street(position, neighbour, travel_time, street_capacity)
                    crossroad.streets_out[side] = street
                    self.streets[(position, neighbour)] = street

    # ----- grid helpers -------------------------------------------------------

    def is_inside(self, position):
        x, y = position
        return 0 <= x < self.width and 0 <= y < self.height

    def neighbours(self, position):
        """Crossroads directly North, East, South and West (inside the grid)."""
        return [step_from(position, side) for side in Side
                if self.is_inside(step_from(position, side))]

    def get_crossroad(self, position):
        return self.crossroads[position]

    def get_street(self, start, end):
        """The one-way street from start to end, or None if they are not neighbours."""
        return self.streets.get((start, end))

    def streets_between(self, a, b):
        """Both one-way streets between a and b. Raises ValueError if not neighbours."""
        self.check_inside(a)
        self.check_inside(b)
        if (a, b) not in self.streets:
            raise ValueError(t("err.not_neighbours", a=format_position(a),
                               b=format_position(b)))
        return [self.streets[(a, b)], self.streets[(b, a)]]

    def check_inside(self, position):
        if not self.is_inside(position):
            raise ValueError(t("err.outside", pos=format_position(position),
                               max_x=self.width - 1, max_y=self.height - 1))

    # ----- changing the city --------------------------------------------------

    def set_roadworks(self, a, b, closed):
        """Close (closed=True) or reopen the road between a and b (both one-way streets).

        Returns messages about vehicles whose route changed.
        """
        for street in self.streets_between(a, b):
            street.closed = closed
        return self.replan_all_routes()

    def set_street(self, a, b, travel_time, capacity=None):
        """Change travel time (and optionally capacity) of the road between a and b.

        Returns messages about vehicles whose route changed.
        """
        streets = self.streets_between(a, b)
        if capacity is not None:
            for street in streets:
                if capacity < street.load:
                    raise ValueError(t("err.street_load", street=street.name(),
                                       load=street.load))
        for street in streets:
            street.travel_time = travel_time
            if capacity is not None:
                street.capacity = capacity
        return self.replan_all_routes()

    def set_light(self, position, side, flow_per_minute, queue_capacity=None):
        self.check_inside(position)
        light = self.crossroads[position].light(side)
        if queue_capacity is not None and queue_capacity < len(light.queue):
            raise ValueError(t("err.light_load", count=len(light.queue)))
        light.flow_per_minute = flow_per_minute
        if queue_capacity is not None:
            light.queue_capacity = queue_capacity

    # ----- vehicles -----------------------------------------------------------

    def add_vehicle(self, name, start, destination, priority=False):
        """Create a vehicle waiting at its start crossroad. Raises ValueError on bad input.

        The vehicle joins the light on the side OPPOSITE to its first move, as if it
        had just driven straight in: a vehicle that will drive East waits at the
        West light.
        """
        if not name:
            raise ValueError(t("err.no_name"))
        if name in self.vehicles:
            raise ValueError(t("err.name_exists", name=name))
        self.check_inside(start)
        self.check_inside(destination)

        vehicle = Vehicle(name, start, destination, priority)
        if start == destination:
            vehicle.arrived = True
            vehicle.set_status("st.arrived_at_start")
            self.vehicles[name] = vehicle
            return vehicle

        has_route = self.plan_route(vehicle, start)
        first_target = vehicle.next_stop() if has_route else destination
        entry_side = self.entry_side(start, first_target)

        if not self.crossroads[start].add_vehicle(entry_side, vehicle):
            raise ValueError(t("err.queue_full", side=entry_side,
                               pos=format_position(start)))
        if has_route:
            vehicle.set_status("st.waiting_at", pos=format_position(start), side=entry_side)
        else:
            vehicle.set_status("st.waiting_no_route", pos=format_position(start),
                               side=entry_side, dest=format_position(destination))
        self.vehicles[name] = vehicle
        return vehicle

    @staticmethod
    def entry_side(start, first_target):
        """The light a new vehicle waits at: opposite to its first move."""
        return OPPOSITE[direction_towards(start, first_target)]

    def plan_route(self, vehicle, position):
        """Plan the shortest route from position to the vehicle's destination.

        Returns True if a route was found, False if every route is blocked.
        """
        path, _minutes = find_shortest_path(self, position, vehicle.destination)
        if not path:
            vehicle.planned_path = []
            return False
        vehicle.planned_path = path[1:]  # the first item is where we are now
        return True

    def replan_all_routes(self):
        """Recompute the route of every vehicle on its way (after the roads changed).

        A vehicle at a light plans from that crossroad; a vehicle on a street plans
        from the end of that street. Returns messages about changed routes.
        """
        messages = []
        for vehicle in self.active_vehicles():
            if vehicle.street is not None:
                position = vehicle.street.end
            else:
                position = vehicle.current_position
            if position == vehicle.destination:
                continue  # already driving its last street

            old_plan = list(vehicle.planned_path)
            if self.plan_route(vehicle, position):
                if vehicle.planned_path != old_plan:
                    route = format_route([position] + vehicle.planned_path)
                    messages.append(t("msg.new_route", name=vehicle.name, route=route))
            elif old_plan:
                messages.append(t("msg.no_route", name=vehicle.name,
                                  pos=format_position(position)))
        return messages

    def active_vehicles(self):
        return [v for v in self.vehicles.values() if not v.arrived]

    def arrived_vehicles(self):
        return [v for v in self.vehicles.values() if v.arrived]

    # ----- simulation ---------------------------------------------------------

    def log(self, message):
        self.events.append(t("ev.minute", minute=self.minute, message=message))

    def tick(self):
        """Advance the simulation by one minute. Returns the list of events."""
        self.minute += 1
        self.events = []
        for vehicle in self.vehicles.values():
            vehicle.tick(driving=self._is_driving(vehicle))

        # 1. Update the traffic lights.
        for crossroad in self.crossroads.values():
            crossroad.tick()

        # 2. Advance vehicles already travelling on streets.
        for street in self.streets.values():
            self._advance_street(street)

        # 3. Move eligible vehicles through crossroads onto their next street.
        for crossroad in self.crossroads.values():
            crossroad.release_vehicles(self)

        return self.events

    def _is_driving(self, vehicle):
        """True if the vehicle moves along a street this minute (not stuck at its end)."""
        if vehicle.street is None:
            return False
        return vehicle.street.minutes_left_for(vehicle) > 0

    def _advance_street(self, street):
        """Move vehicles along a street; those at the end join the next crossroad.

        A vehicle that drove from A to B arrives at B's light on the side facing A
        (driving East, you arrive at the West light).
        """
        street.advance()
        end = self.crossroads[street.end]
        arrival_side = direction_towards(street.end, street.start)

        while street.first_finished_vehicle() is not None:
            vehicle = street.first_finished_vehicle()
            here = format_position(street.end)

            if vehicle.destination == street.end:
                street.remove_first()
                vehicle.street = None
                vehicle.add_hop(street.end)
                vehicle.arrived = True
                vehicle.set_status("st.arrived")
                self.log(t("ev.arrived", name=vehicle.name, pos=here,
                           minutes=vehicle.travel_time))
            elif end.add_vehicle(arrival_side, vehicle):
                street.remove_first()
                vehicle.street = None
                vehicle.add_hop(street.end)
                vehicle.set_status("st.waiting_at", pos=here, side=arrival_side)
            else:
                # The queue is full: the vehicle waits at the end of the street,
                # and the vehicles behind it cannot overtake.
                vehicle.set_status("st.queue_ahead_full", street=street.name(),
                                   side=arrival_side, pos=here)
                break
