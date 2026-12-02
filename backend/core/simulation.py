import datetime
import random
import itertools

class DroneSimulator:
    def __init__(self):
        self.gate_location = {"lat": 18.5204, "lng": 73.8567}  # illustrative coordinates
        self._frame_counter = itertools.count(1)

    def generate_telemetry(self):
        return {"timestamp": datetime.datetime.now().astimezone().isoformat(),
                "altitude": round(random.uniform(10.0, 50.0), 2),
                "position": self.gate_location, "battery": random.randint(60, 95)}

    def generate_frame_description(self):
        scenarios = ["Clear sky, no activity at main gate.",
                    "Blue Ford F150 truck approaching the entrance.",
                    "Person in a hoodie loitering near the perimeter fence.",
                    "Delivery van dropping off a package at the front desk.",
                    "Unknown individual attempting to open the side gate."]
        return {"frame_id": f"frame-{next(self._frame_counter):06d}",
                "description": random.choice(scenarios),
                "timestamp": datetime.datetime.now().astimezone().isoformat()}
