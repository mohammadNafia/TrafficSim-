"""Traffic light: a small state machine (Green -> Yellow -> Red) with a waiting queue."""

from enum import Enum

from texts import t


class LightState(Enum):
    GREEN = "Green"
    YELLOW = "Yellow"
    RED = "Red"


# The order in which the light changes colour.
NEXT_STATE = {
    LightState.GREEN: LightState.YELLOW,
    LightState.YELLOW: LightState.RED,
    LightState.RED: LightState.GREEN,
}

# Original timing: Green 3 min, Yellow 1 min, Red 5 min.
GREEN_MINUTES = 3
YELLOW_MINUTES = 1
RED_MINUTES = 5


class TrafficLight:
    def __init__(self, start_state=LightState.RED, flow_per_minute=2, queue_capacity=50,
                 minutes_already_in_state=0):
        self.state = start_state
        self.flow_per_minute = flow_per_minute   # vehicles released per minute on green
        self.queue_capacity = queue_capacity     # how many vehicles can wait at this light
        self.durations = {
            LightState.GREEN: GREEN_MINUTES,
            LightState.YELLOW: YELLOW_MINUTES,
            LightState.RED: RED_MINUTES,
        }
        # How many minutes the light has already shown its current colour.
        self.minutes_in_state = minutes_already_in_state
        self.queue = []  # vehicles waiting at this light, front of the queue first

    def tick(self):
        """Move the light on by one minute, changing colour when the time is up."""
        self.minutes_in_state += 1
        if self.minutes_in_state > self.durations[self.state]:
            self.state = NEXT_STATE[self.state]
            self.minutes_in_state = 1

    def release_limit(self):
        """How many regular vehicles may pass during this minute."""
        if self.state == LightState.GREEN:
            return self.flow_per_minute
        if self.state == LightState.YELLOW:
            return self.flow_per_minute // 2  # half the green flow, rounded down
        return 0  # red

    def is_queue_full(self):
        return len(self.queue) >= self.queue_capacity

    def add_to_queue(self, vehicle):
        """Put a vehicle in the queue. Returns False if the queue is full.

        Priority vehicles jump to the very front of the queue; regular vehicles
        join at the back (first in, first out).
        """
        if self.is_queue_full():
            return False
        if vehicle.priority:
            self.queue.insert(0, vehicle)
        else:
            self.queue.append(vehicle)
        return True

    def describe(self):
        """For example "Green, minute 2 of 3" (in the current language)."""
        if self.minutes_in_state == 0:
            return t("light.not_started", state=self.state)
        return t("light.minute_of", state=self.state, minute=self.minutes_in_state,
                 total=self.durations[self.state])
