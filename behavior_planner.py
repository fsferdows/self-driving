from enum import Enum, auto
from src.utils.types import VehicleState, DetectedObject

class State(Enum):
    IDLE = auto()
    DRIVE = auto()
    STOP = auto()
    EMERGENCY = auto()
    FAILSAFE = auto() # Low speed mode

class BehaviorPlanner:
    def __init__(self):
        self.current_state = State.IDLE
        
    def transition(self, vehicle_state: VehicleState, obstacles: list, system_status_ok: bool = True, v2x_messages: list = None) -> State:
        if not system_status_ok:
             self.current_state = State.FAILSAFE
             return self.current_state
        # Check for emergency using Time To Collision (TTC)
        closest_obs_dist = float('inf')
        min_ttc = float('inf')
        
        for obs in obstacles:
            ox, oy, _ = obs.position_3d
            vx, vy, _ = vehicle_state.position
            
            # Relative position vector
            rx, ry = ox - vx, oy - vy
            dist = (rx**2 + ry**2)**0.5
            
            # Relative velocity
            # Vehicle velocity vector
            vvx = vehicle_state.speed * (1 if vehicle_state.speed > 0 else 0) # Simplified direction
            # For accurate TTC we need vector math. Assuming obs is static or we have velocity.
            # Let's use simple closing speed for frontal collision assumption
            closing_speed = vehicle_state.speed # Assuming static obstacle for now or slow moving
             
            if dist < closest_obs_dist:
                closest_obs_dist = dist
            
            if closing_speed > 0.1:
                ttc = dist / closing_speed
                if ttc < min_ttc:
                    min_ttc = ttc
        
        # Emergency Braking Rule: TTC < 1.5s OR Distance < 3m
        if (min_ttc < 1.5) or (closest_obs_dist < 3.0 and vehicle_state.speed > 0.5):
            print(f"!!! COLLISION WARNING !!! TTC: {min_ttc:.2f}s | Dist: {closest_obs_dist:.2f}m")
            self.current_state = State.EMERGENCY
            return self.current_state
            
        if self.current_state == State.FAILSAFE:
            # Stay in failsafe unless manually reset (or we could auto recover)
            return self.current_state
            
        if self.current_state == State.IDLE:
            # Transition to Drive if we are ready
            self.current_state = State.DRIVE
            
        elif self.current_state == State.DRIVE:
            # check V2X first
            if v2x_messages:
                for msg in v2x_messages:
                    if msg.type == "TRAFFIC_LIGHT" and msg.status == "RED":
                        # Check if light is ahead (simplified check)
                        # Assume if we see it, it applies to us for this mock
                        print("Traffic Light RED detected! Stopping.")
                        self.current_state = State.STOP
                        return self.current_state

            if closest_obs_dist < 10.0:
                self.current_state = State.STOP
        
        elif self.current_state == State.STOP:
            # Check if any blocking condition persists
            blocks = False
            
            # V2X
            if v2x_messages:
                for msg in v2x_messages:
                    if msg.type == "TRAFFIC_LIGHT" and msg.status == "RED":
                         blocks = True
            
            # Obstacles
            if closest_obs_dist < 15.0:
                blocks = True
                
            if not blocks:
                self.current_state = State.DRIVE
                
        elif self.current_state == State.EMERGENCY:
             if closest_obs_dist > 10.0:
                 self.current_state = State.STOP # Go to stop first, then Drive
                 
        return self.current_state
