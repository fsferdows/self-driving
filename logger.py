import csv
import time
import os
import json
from src.utils.types import VehicleState, ControlCommand

class DataLogger:
    def __init__(self, log_dir="logs"):
        self.log_dir = log_dir
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
            
        self.session_id = int(time.time())
        self.csv_file = os.path.join(log_dir, f"session_{self.session_id}.csv")
        
        # Initialize CSV with headers
        with open(self.csv_file, 'w', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                "timestamp", "x", "y", "yaw", "speed", 
                "throttle", "brake", "steering", "behavior_state",
                "obstacle_count", "nearest_obs_dist"
            ])
            
        print(f"[Logger] Recording session to {self.csv_file}")

    def log_step(self, timestamp: float, 
                 state: VehicleState, 
                 control: ControlCommand, 
                 behavior_state: str,
                 obstacles: list):
        
        nearest_dist = -1.0
        if obstacles:
            nearest_dist = min([((state.position[0]-o.position_3d[0])**2 + (state.position[1]-o.position_3d[1])**2)**0.5 for o in obstacles])

        with open(self.csv_file, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                f"{timestamp:.3f}",
                f"{state.position[0]:.2f}",
                f"{state.position[1]:.2f}",
                f"{state.orientation[2]:.3f}",
                f"{state.speed:.2f}",
                f"{control.throttle:.2f}",
                f"{control.brake:.2f}",
                f"{control.steering:.3f}",
                behavior_state,
                len(obstacles),
                f"{nearest_dist:.2f}"
            ])
