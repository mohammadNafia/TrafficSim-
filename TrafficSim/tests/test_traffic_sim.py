"""Automated tests for the traffic simulation.

Run from the TrafficSim folder:  python -m unittest
"""

import contextlib
import io
import os
import string
import unittest
from unittest import mock

import texts
from arabic_display import ArabicConsole, shape, visual_line
from city import City
from commands import run_command
from crossroad import Crossroad
from main import parse_program_arguments, pick_arabic_display
from menu import (MenuApp, choose_language, demo_ambulance, demo_directions, demo_rush_hour,
                  run_demo)
from shortest_path import find_shortest_path
from side import Side, parse_side
from traffic_light import LightState, TrafficLight
from vehicle import Vehicle

G, Y, R = LightState.GREEN, LightState.YELLOW, LightState.RED


def run_until_arrived(city, vehicle, max_minutes=100):
    for _ in range(max_minutes):
        if vehicle.arrived:
            return
        city.tick()


def queue_names(city, position, side):
    return [v.name for v in city.get_crossroad(position).light(side).queue]


class TrafficLightTests(unittest.TestCase):
    def test_light_cycles_green_3_yellow_1_red_5(self):
        light = TrafficLight(G)
        states = []
        for _ in range(10):
            light.tick()
            states.append(light.state)
        self.assertEqual(states, [G, G, G, Y, R, R, R, R, R, G])

    def test_green_and_yellow_flow(self):
        # flow = 2: three green minutes (2 each) + one yellow minute (2 // 2 = 1) = 7
        light = TrafficLight(G, flow_per_minute=2)
        limits = []
        for _ in range(4):
            light.tick()
            limits.append(light.release_limit())
        self.assertEqual(limits, [2, 2, 2, 1])
        self.assertEqual(sum(limits), 7)

    def test_yellow_rounds_down_and_red_releases_nothing(self):
        self.assertEqual(TrafficLight(Y, flow_per_minute=3).release_limit(), 1)
        self.assertEqual(TrafficLight(Y, flow_per_minute=1).release_limit(), 0)
        self.assertEqual(TrafficLight(R, flow_per_minute=3).release_limit(), 0)

    def test_priority_vehicle_jumps_to_front_of_queue(self):
        light = TrafficLight()
        light.add_to_queue(Vehicle("Car", (0, 0), (1, 0)))
        light.add_to_queue(Vehicle("Ambulance", (0, 0), (1, 0), priority=True))
        self.assertEqual([v.name for v in light.queue], ["Ambulance", "Car"])

    def test_queue_capacity(self):
        light = TrafficLight(queue_capacity=1)
        self.assertTrue(light.add_to_queue(Vehicle("A", (0, 0), (1, 0))))
        self.assertFalse(light.add_to_queue(Vehicle("B", (0, 0), (1, 0))))


class CrossroadLightsTests(unittest.TestCase):
    def test_every_crossroad_has_four_separate_lights(self):
        crossroad = Crossroad((1, 1))
        self.assertEqual(set(crossroad.lights), set(Side))
        lights = list(crossroad.lights.values())
        self.assertEqual(len({id(light) for light in lights}), 4)  # four different objects

    def test_lights_alternate_per_axis(self):
        crossroad = Crossroad((0, 0))
        north_south, east_west = [], []
        for _ in range(14):
            crossroad.tick()
            self.assertEqual(crossroad.light(Side.NORTH).state, crossroad.light(Side.SOUTH).state)
            self.assertEqual(crossroad.light(Side.EAST).state, crossroad.light(Side.WEST).state)
            north_south.append(crossroad.light(Side.NORTH).state)
            east_west.append(crossroad.light(Side.EAST).state)

        # minute:      1  2  3  4  5  6  7  8  9  10 11 12 13 14
        self.assertEqual(north_south, [G, G, G, Y, R, R, R, R, R, G, G, G, Y, R])
        self.assertEqual(east_west, [R, R, R, R, G, G, G, Y, R, R, R, R, R, G])
        # The two axes are never allowed to drive at the same time.
        for ns, ew in zip(north_south, east_west):
            self.assertTrue(ns == R or ew == R)

    def test_streets_out_only_where_a_neighbour_exists(self):
        city = City(3, 3)
        corner = city.get_crossroad((0, 0))
        self.assertEqual(set(corner.streets_out), {Side.EAST, Side.SOUTH})
        self.assertEqual(len(city.get_crossroad((1, 1)).streets_out), 4)
        self.assertEqual(corner.street_out(Side.EAST).end, (1, 0))


class DirectionTests(unittest.TestCase):
    def test_new_vehicle_waits_at_light_opposite_its_first_move(self):
        city = City(3, 3)
        city.add_vehicle("GoesEast", (1, 1), (2, 1))
        city.add_vehicle("GoesSouth", (1, 1), (1, 2))
        city.add_vehicle("GoesNorth", (1, 1), (1, 0))
        city.add_vehicle("GoesWest", (1, 1), (0, 1))
        self.assertEqual(queue_names(city, (1, 1), Side.WEST), ["GoesEast"])
        self.assertEqual(queue_names(city, (1, 1), Side.NORTH), ["GoesSouth"])
        self.assertEqual(queue_names(city, (1, 1), Side.SOUTH), ["GoesNorth"])
        self.assertEqual(queue_names(city, (1, 1), Side.EAST), ["GoesWest"])

    def test_north_south_moves_while_east_west_waits_for_its_green(self):
        city = City(3, 3)
        south = city.add_vehicle("South", (1, 1), (1, 2))  # North light: green at minute 1
        east = city.add_vehicle("East", (1, 1), (2, 1))    # West light: red until minute 5

        city.tick()
        self.assertEqual(south.street, city.get_street((1, 1), (1, 2)))
        self.assertEqual(queue_names(city, (1, 1), Side.WEST), ["East"])

        for _ in range(3):  # minutes 2-4: East/West still red
            city.tick()
        self.assertEqual(queue_names(city, (1, 1), Side.WEST), ["East"])

        city.tick()  # minute 5: East/West turns green
        self.assertEqual(east.street, city.get_street((1, 1), (2, 1)))

    def test_vehicle_arrives_at_light_facing_where_it_came_from(self):
        city = City(3, 1)
        city.set_street((0, 0), (1, 0), travel_time=4)
        car = city.add_vehicle("Car", (0, 0), (2, 0))  # drives East
        for _ in range(9):
            city.tick()
        # left (0,0) at minute 5 (first East/West green), reached (1,0) at minute 9,
        # when East/West is red again, so it waits in the West queue of (1,0)
        self.assertEqual(car.route, [(0, 0), (1, 0)])
        self.assertEqual(queue_names(city, (1, 0), Side.WEST), ["Car"])
        self.assertEqual(queue_names(city, (1, 0), Side.EAST), [])

    def test_queues_on_different_sides_do_not_block_each_other(self):
        city = City(3, 3)
        city.set_light((1, 1), Side.WEST, flow_per_minute=1)
        city.add_vehicle("EastA", (1, 1), (2, 1))
        city.add_vehicle("EastB", (1, 1), (2, 1))
        south = city.add_vehicle("South", (1, 1), (1, 2))
        city.tick()  # North/South green: South leaves although the West queue is waiting
        self.assertIsNotNone(south.street)
        self.assertEqual(queue_names(city, (1, 1), Side.WEST), ["EastA", "EastB"])


class FlowInCityTests(unittest.TestCase):
    def test_green_then_yellow_releases_seven_vehicles(self):
        city = City(1, 2)  # vehicles drive South, so they wait at the North light
        for number in range(10):
            city.add_vehicle(f"Car{number}", (0, 0), (0, 1))
        queue = city.get_crossroad((0, 0)).light(Side.NORTH).queue
        self.assertEqual(len(queue), 10)

        for _ in range(4):  # 3 minutes green + 1 minute yellow
            city.tick()
        self.assertEqual(len(queue), 3)  # 10 - 7 released

        for _ in range(5):  # 5 minutes red: no regular vehicle leaves
            city.tick()
        self.assertEqual(len(queue), 3)

        city.tick()  # green again
        self.assertEqual(len(queue), 1)


class CapacityTests(unittest.TestCase):
    def test_vehicles_wait_when_street_is_full(self):
        city = City(1, 2, travel_time=3, street_capacity=1)
        for name in ("A", "B", "C"):
            city.add_vehicle(name, (0, 0), (0, 1))
        city.tick()  # green allows 2, but the street only has room for 1
        self.assertEqual(city.get_street((0, 0), (0, 1)).load, 1)
        self.assertEqual(queue_names(city, (0, 0), Side.NORTH), ["B", "C"])

    def test_full_street_blocks_the_rest_of_the_same_queue(self):
        city = City(2, 2, street_capacity=1)
        city.get_street((0, 0), (0, 1)).capacity = 0  # nobody can drive South from (0,0)
        city.add_vehicle("Blocked", (0, 0), (0, 1))     # waits at the North light
        city.tick()
        self.assertEqual(queue_names(city, (0, 0), Side.NORTH), ["Blocked"])
        self.assertIn("full", city.vehicles["Blocked"].status)

    def test_cannot_add_vehicle_when_queue_is_full(self):
        city = City(1, 2, queue_capacity=2)
        city.add_vehicle("A", (0, 0), (0, 1))
        city.add_vehicle("B", (0, 0), (0, 1))
        with self.assertRaises(ValueError):
            city.add_vehicle("C", (0, 0), (0, 1))

    def test_vehicle_waits_on_street_when_next_queue_is_full(self):
        city = City(1, 3)
        city.set_light((0, 1), Side.NORTH, flow_per_minute=2, queue_capacity=1)
        first = city.add_vehicle("First", (0, 0), (0, 2))
        second = city.add_vehicle("Second", (0, 0), (0, 2))

        city.tick()  # both drive onto (0,0) -> (0,1)
        city.tick()  # both reach the end; only one fits in the North queue of (0,1)
        self.assertEqual(first.route, [(0, 0), (0, 1)])
        self.assertEqual(second.route, [(0, 0)])
        self.assertEqual(city.get_street((0, 0), (0, 1)).load, 1)
        self.assertIn("full", second.status)


class PriorityTests(unittest.TestCase):
    def test_priority_vehicle_passes_red_light_but_regular_waits(self):
        city = City(2, 1)  # both wait at the East light of (1,0): East/West is red
        regular = city.add_vehicle("Car", (1, 0), (0, 0))
        ambulance = city.add_vehicle("Ambulance", (1, 0), (0, 0), priority=True)

        city.tick()
        self.assertEqual(city.get_crossroad((1, 0)).light(Side.EAST).state, R)
        self.assertEqual(queue_names(city, (1, 0), Side.EAST), ["Car"])
        self.assertIs(ambulance.street, city.get_street((1, 0), (0, 0)))
        self.assertIsNone(regular.street)

    def test_priority_vehicle_still_respects_street_capacity(self):
        city = City(2, 1, street_capacity=1)
        city.add_vehicle("Ambulance1", (1, 0), (0, 0), priority=True)
        city.add_vehicle("Ambulance2", (1, 0), (0, 0), priority=True)

        city.tick()
        self.assertEqual(city.get_street((1, 0), (0, 0)).load, 1)
        self.assertEqual(len(city.get_crossroad((1, 0)).light(Side.EAST).queue), 1)


class RoadworksTests(unittest.TestCase):
    def test_roadworks_close_and_reopen_both_directions(self):
        city = City(2, 1)
        city.set_roadworks((0, 0), (1, 0), closed=True)
        self.assertTrue(city.get_street((0, 0), (1, 0)).closed)
        self.assertTrue(city.get_street((1, 0), (0, 0)).closed)
        city.set_roadworks((0, 0), (1, 0), closed=False)
        self.assertFalse(city.get_street((0, 0), (1, 0)).closed)

    def test_closed_road_is_avoided_by_shortest_path(self):
        city = City(2, 2)
        city.set_roadworks((0, 0), (1, 0), closed=True)
        path, minutes = find_shortest_path(city, (0, 0), (1, 0))
        self.assertEqual(path, [(0, 0), (0, 1), (1, 1), (1, 0)])
        self.assertEqual(minutes, 3)

    def test_routes_are_recomputed_when_a_road_closes(self):
        city = City(2, 2)
        car = city.add_vehicle("Car", (0, 0), (1, 0))
        self.assertEqual(car.planned_path, [(1, 0)])

        messages = city.set_roadworks((0, 0), (1, 0), closed=True)
        self.assertEqual(car.planned_path, [(0, 1), (1, 1), (1, 0)])
        self.assertEqual(len(messages), 1)

        run_until_arrived(city, car)
        self.assertTrue(car.arrived)
        self.assertEqual(car.route, [(0, 0), (0, 1), (1, 1), (1, 0)])

    def test_vehicle_on_a_street_replans_from_the_street_end(self):
        city = City(3, 2)
        car = city.add_vehicle("Car", (0, 1), (2, 1))  # drives East along row 1
        for _ in range(5):  # minute 5: leaves (0,1) towards (1,1)
            city.tick()
        self.assertIs(car.street, city.get_street((0, 1), (1, 1)))

        city.set_roadworks((1, 1), (2, 1), closed=True)
        self.assertEqual(car.planned_path, [(1, 0), (2, 0), (2, 1)])
        run_until_arrived(city, car)
        self.assertEqual(car.route, [(0, 1), (1, 1), (1, 0), (2, 0), (2, 1)])

    def test_vehicle_waits_when_no_route_then_continues_after_reopening(self):
        city = City(2, 2)
        city.set_roadworks((0, 0), (1, 0), closed=True)
        city.set_roadworks((0, 0), (0, 1), closed=True)
        self.assertEqual(find_shortest_path(city, (0, 0), (1, 1)), ([], None))

        car = city.add_vehicle("Car", (0, 0), (1, 1))
        for _ in range(12):
            city.tick()
        self.assertFalse(car.arrived)
        self.assertIn("no open route", car.status)

        city.set_roadworks((0, 0), (1, 0), closed=False)
        self.assertEqual(car.planned_path, [(1, 0), (1, 1)])
        run_until_arrived(city, car)
        self.assertTrue(car.arrived)
        self.assertEqual(car.route, [(0, 0), (1, 0), (1, 1)])


class ShortestPathTests(unittest.TestCase):
    def test_two_by_two_grid_uses_two_streets(self):
        path, minutes = find_shortest_path(City(2, 2), (0, 0), (1, 1))
        self.assertEqual(len(path) - 1, 2)
        self.assertEqual(minutes, 2)

    def test_corner_to_corner_is_manhattan_distance(self):
        path, minutes = find_shortest_path(City(5, 5), (0, 0), (4, 4))
        self.assertEqual(minutes, 8)
        self.assertEqual(path[0], (0, 0))
        self.assertEqual(path[-1], (4, 4))
        for a, b in zip(path, path[1:]):  # every step goes to a neighbour
            self.assertEqual(abs(a[0] - b[0]) + abs(a[1] - b[1]), 1)

    def test_same_start_and_goal(self):
        self.assertEqual(find_shortest_path(City(3, 3), (1, 1), (1, 1)), ([(1, 1)], 0))

    def test_uses_travel_time_as_weight(self):
        city = City(2, 2)
        city.set_street((0, 0), (1, 0), travel_time=10)
        path, minutes = find_shortest_path(city, (0, 0), (1, 0))
        self.assertEqual(path, [(0, 0), (0, 1), (1, 1), (1, 0)])  # 3 min instead of 10
        self.assertEqual(minutes, 3)


class StatisticsTests(unittest.TestCase):
    def test_route_and_travel_time_include_waiting_at_red(self):
        city = City(3, 1)
        car = city.add_vehicle("Car", (0, 0), (2, 0))  # drives East: waits for East/West green
        run_until_arrived(city, car)
        # waits minutes 1-5 at (0,0) and leaves in minute 5, drives (0,0)->(1,0) in
        # minute 6, crosses (1,0) on green and drives (1,0)->(2,0) in minute 7
        self.assertEqual(car.route, [(0, 0), (1, 0), (2, 0)])
        self.assertEqual(car.travel_time, 7)
        self.assertEqual(car.driving_time, 2)
        self.assertEqual(car.waiting_time, 5)

    def test_vehicle_already_at_destination(self):
        car = City(2, 2).add_vehicle("Car", (1, 1), (1, 1))
        self.assertTrue(car.arrived)
        self.assertEqual(car.travel_time, 0)

    def test_vehicle_register_finds_vehicles_by_name(self):
        city = City(2, 2)
        car = city.add_vehicle("Car", (0, 0), (1, 1))
        self.assertIs(city.vehicles["Car"], car)
        with self.assertRaises(ValueError):
            city.add_vehicle("Car", (0, 0), (1, 0))


class CommandLineTests(unittest.TestCase):
    def run_lines(self, city, lines):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            for line in lines:
                run_command(city, line)
        return output.getvalue()

    def test_all_commands_run_without_crashing(self):
        city = City(3, 3)
        output = self.run_lines(city, [
            "help",
            "add-vehicle Car1 0 0 2 2",
            "add-vehicle Amb 2 0 0 2 priority",
            "status",
            "tick 3",
            "roadworks 1 1 2 1 on",
            "set-street 0 0 1 0 4 3",
            "set-light 1 1 north 3 5",
            "path 0 0 2 2",
            "run",
            "stats",
            "roadworks 1 1 2 1 off",
        ])
        self.assertIn("All vehicles have arrived", output)
        self.assertIn("Vehicle statistics", output)
        self.assertNotIn("Error", output)

    def test_bad_input_gives_friendly_errors(self):
        city = City(3, 3)
        output = self.run_lines(city, [
            "add-vehicle Car1 0 0 9 9",
            "tick abc",
            "roadworks 0 0 2 2 on",
            "set-light 1 1 up 2",
            "dance",
        ])
        self.assertIn("outside the city", output)
        self.assertIn("whole number", output)
        self.assertIn("not neighbours", output)
        self.assertIn("is not a side", output)
        self.assertIn("Unknown command", output)

    def test_exit_stops_the_program(self):
        self.assertFalse(run_command(City(1, 1), "exit"))


def use_language(test, code):
    """Switch the language for one test and switch back to English afterwards."""
    texts.set_language(code)
    test.addCleanup(texts.set_language, "en")


def run_with_input(function, answers):
    """Call function() while input() returns the given answers. Returns the printed text."""
    output = io.StringIO()
    with mock.patch("builtins.input", side_effect=answers), \
            contextlib.redirect_stdout(output):
        function()
    return output.getvalue()


def placeholders(text):
    return {name for _literal, name, _spec, _conv in string.Formatter().parse(text) if name}


class TranslationTests(unittest.TestCase):
    def test_every_text_exists_in_english_and_arabic(self):
        for key, entry in texts.TEXTS.items():
            self.assertTrue(entry.get("en"), key)
            self.assertTrue(entry.get("ar"), key)
            # Arabic may leave out English-only grammar ({plural}) but never needs more.
            self.assertLessEqual(placeholders(entry["ar"]), placeholders(entry["en"]), key)

    def test_command_errors_are_translated(self):
        use_language(self, "ar")
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            run_command(City(3, 3), "add-vehicle Car1 0 0 9 9")
            run_command(City(3, 3), "dance")
        self.assertIn("خطأ", output.getvalue())
        self.assertIn("خارج المدينة", output.getvalue())
        self.assertIn("أمر غير معروف", output.getvalue())

    def test_vehicle_status_follows_the_current_language(self):
        city = City(3, 3)
        car = city.add_vehicle("Car", (0, 0), (0, 1))
        self.assertEqual(car.status, "waiting at (0,0) North light")
        use_language(self, "ar")
        self.assertEqual(car.status, "تنتظر عند إشارة الشمال في (0,0)")

    def test_events_are_translated(self):
        use_language(self, "ar")
        city = City(3, 3)
        city.add_vehicle("Amb", (1, 0), (0, 0), priority=True)
        events = city.tick()
        self.assertIn("الدقيقة 1", events[0])
        self.assertIn("الحمراء", events[0])  # passed the RED light

    def test_sides_can_be_typed_in_arabic(self):
        self.assertEqual(parse_side("شمال"), Side.NORTH)
        self.assertEqual(parse_side("الغرب"), Side.WEST)
        self.assertEqual(parse_side("E"), Side.EAST)


class StartupTests(unittest.TestCase):
    def test_choose_language_asks_again_after_a_wrong_answer(self):
        self.addCleanup(texts.set_language, "en")
        output = run_with_input(choose_language, ["5", "1"])
        self.assertIn("Please type 1 or 2", output)
        self.assertEqual(texts.get_language(), "ar")
        self.assertIn("اللغة: العربية", output)

    def test_program_arguments(self):
        self.addCleanup(texts.set_language, "en")
        self.assertEqual(parse_program_arguments([]), (None, False, 3, 3))
        self.assertEqual(parse_program_arguments(["--lang", "ar", "--commands", "5", "4"]),
                         ("ar", True, 5, 4))
        with self.assertRaises(ValueError):
            parse_program_arguments(["--lang", "fr"])
        with self.assertRaises(ValueError):
            parse_program_arguments(["5"])


class MenuTests(unittest.TestCase):
    # Main menu numbers: 1 demo, 2 configure, 3 add vehicle, 4 roadworks, 5 time,
    # 6 status, 7 statistics, 8 help, 9 language, 10 advanced mode, 0 exit.

    def test_add_vehicle_step_by_step_with_confirmation(self):
        app = MenuApp(City(3, 3))
        output = run_with_input(app.run, [
            "3", "Car1", "0", "0", "2", "2", "2",   # name, start, destination, not priority
            "1",                                     # yes, add it
            "0",
        ])
        car = app.city.vehicles["Car1"]
        self.assertFalse(car.priority)
        self.assertEqual(car.planned_path, [(0, 1), (0, 2), (1, 2), (2, 2)])
        self.assertIn("Planned route: (0,0) -> (0,1) -> (0,2) -> (1,2) -> (2,2)", output)
        self.assertIn("It will first wait at: the North light of (0,0)", output)

    def test_saying_no_at_the_confirmation_adds_nothing(self):
        app = MenuApp(City(3, 3))
        output = run_with_input(app.run, ["3", "Car1", "0", "0", "2", "2", "1", "2", "0"])
        self.assertEqual(app.city.vehicles, {})
        self.assertIn("Cancelled", output)

    def test_wrong_answers_are_asked_again(self):
        app = MenuApp(City(3, 3))
        output = run_with_input(app.run, [
            "42", "3", "Car1",
            "abc", "7", "0", "0",          # column: not a number, out of range, then OK
            "1", "1", "maybe", "1", "1",   # priority: wrong word, then yes
            "0",
        ])
        self.assertIn("Please type one of the numbers shown", output)
        self.assertIn("Please type a whole number", output)
        self.assertIn("Please type a number from 0 to 2", output)
        self.assertIn("Please type 1 for yes or 2 for no", output)
        self.assertTrue(app.city.vehicles["Car1"].priority)

    def test_an_empty_answer_cancels(self):
        app = MenuApp(City(3, 3))
        output = run_with_input(app.run, ["3", "Car1", "", "0"])
        self.assertIn("Cancelled", output)
        self.assertEqual(app.city.vehicles, {})

    def test_duplicate_name_is_refused(self):
        app = MenuApp(City(3, 3))
        app.city.add_vehicle("Car1", (0, 0), (1, 0))
        output = run_with_input(app.run, ["3", "Car1", "", "0"])
        self.assertIn("A vehicle called 'Car1' already exists.", output)

    def test_roadworks_menu_closes_both_directions_and_reroutes(self):
        app = MenuApp(City(3, 3))
        app.city.add_vehicle("Car", (0, 0), (1, 0))
        output = run_with_input(app.run, [
            "4", "0", "0",   # crossroad (0,0)
            "1",             # its first road: East to (1,0)
            "1",             # yes, close it
            "0",
        ])
        self.assertTrue(app.city.get_street((0, 0), (1, 0)).closed)
        self.assertTrue(app.city.get_street((1, 0), (0, 0)).closed)
        self.assertIn("Car has a new route", output)

    def test_time_menu_runs_until_everyone_arrived(self):
        app = MenuApp(City(3, 3))
        app.city.add_vehicle("Car", (0, 0), (0, 2))
        output = run_with_input(app.run, ["5", "3", "0"])
        self.assertTrue(app.city.vehicles["Car"].arrived)
        self.assertIn("All vehicles have arrived", output)
        self.assertIn("Vehicle statistics", output)

    def test_configure_light_and_new_city(self):
        app = MenuApp(City(3, 3))
        output = run_with_input(app.run, [
            "2", "3", "2", "2", "3", "4", "1",   # South light of (2,2): flow 4, queue 1
            "2", "1", "5", "4",                  # new city 5 x 4
            "0",
        ])
        self.assertIn("South light at (2,2): flow 4/min on green (2 on yellow), "
                      "queue capacity 1.", output)
        self.assertEqual((app.city.width, app.city.height), (5, 4))

    def test_shortest_path_from_the_statistics_menu(self):
        app = MenuApp(City(3, 3))
        output = run_with_input(app.run, ["7", "2", "0", "0", "2", "2", "0"])
        self.assertIn("Total travel time: 4 min (4 streets)", output)

    def test_arabic_menus_and_errors(self):
        use_language(self, "ar")
        app = MenuApp(City(3, 3))
        output = run_with_input(app.run, ["3", "سيارة", "٣", "٠", "٠", "٢", "٢", "٢", "١", "0"])
        self.assertIn("القائمة الرئيسية", output)
        self.assertIn("من فضلك اكتب رقمًا من 0 إلى 2", output)
        self.assertIn("هل تريد إضافة هذه المركبة؟", output)
        self.assertIn("سيارة", app.city.vehicles)

    def test_change_language_from_the_menu(self):
        self.addCleanup(texts.set_language, "en")
        app = MenuApp(City(3, 3))
        output = run_with_input(app.run, ["9", "1", "0"])
        self.assertEqual(texts.get_language(), "ar")
        self.assertIn("خروج", output)

    def test_advanced_mode_and_back_to_the_menu(self):
        app = MenuApp(City(3, 3))
        output = run_with_input(app.run, ["10", "add-vehicle Car 0 0 1 0", "menu", "0"])
        self.assertIn("Car", app.city.vehicles)
        self.assertIn("MAIN MENU", output)
        # "exit" in the advanced mode ends the whole program
        run_with_input(app.run, ["10", "exit"])

    def test_demos_run_from_start_to_end(self):
        for demo in (demo_directions, demo_ambulance, demo_rush_hour):
            output = run_with_input(lambda: run_demo(demo), [""] * 10)
            self.assertIn("Demo finished", output)
            self.assertNotIn("Error", output)


def turned(arabic):
    """How a piece of pure Arabic text looks on screen: joined letters, right-to-left."""
    return shape(arabic)[::-1]


class ArabicDisplayTests(unittest.TestCase):
    """The terminal fix: joined letters, right-to-left order, numbers stay left-to-right."""

    def test_letters_are_joined(self):
        self.assertEqual(shape("بب"), "ﺑﺐ")              # beh initial + beh final
        self.assertEqual(shape("لا"), "ﻻ")                    # lam + alef = one letter
        self.assertEqual(shape("سلام"), "ﺳﻼﻡ")      # seen, lam-alef, meem
        self.assertEqual(shape("رقمًا"), shape("رقما"))            # vowel marks are left out

    def test_arabic_is_reversed_but_numbers_and_english_are_not(self):
        use_language(self, "ar")
        self.assertEqual(visual_line("اب 12"), "12 " + turned("اب"))
        self.assertEqual(visual_line("من (0,0) إلى (2,2)"),
                         "(2,2) " + turned("إلى") + " (0,0) " + turned("من"))
        self.assertEqual(visual_line("(0,0) -> (0,1)"), "(0,0) -> (0,1)")  # no Arabic: unchanged

    def test_english_lines_keep_left_to_right(self):
        self.assertEqual(visual_line("Choose a language / اختر اللغة:"),
                         "Choose a language / " + turned("اختر اللغة") + ":")

    def test_console_right_aligns_arabic_lines_but_not_prompts(self):
        use_language(self, "ar")
        output = io.StringIO()
        console = ArabicConsole(output)
        with mock.patch("shutil.get_terminal_size", return_value=os.terminal_size((21, 5))):
            console.write("نعم\nCar1\nاختر رقمًا: ")
            console.flush()
        self.assertEqual(output.getvalue(),
                         " " * 17 + turned("نعم") + "\nCar1\n" + turned("اختر رقما") + ": ")

    def test_display_options(self):
        self.assertEqual(pick_arabic_display(["--fix-arabic", "5", "5"]), (True, ["5", "5"]))
        self.assertEqual(pick_arabic_display(["--plain-arabic", "--lang", "ar"]),
                         (False, ["--lang", "ar"]))


if __name__ == "__main__":
    unittest.main()
