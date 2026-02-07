import numpy as np
from src.utils.types import VehicleState, ControlCommand

class PIDController:
    def __init__(self, kp, ki, kd):
        self.kp = kp
        self.ki = ki
        self.kd = kd
        self.prev_error = 0
        self.integral = 0
        
    def step(self, error, dt):
        self.integral += error * dt
        derivative = (error - self.prev_error) / dt if dt > 0 else 0
        output = self.kp * error + self.ki * self.integral + self.kd * derivative
        self.prev_error = error
        return output

class Controller:
    def __init__(self):
        # Longitudinal Controller
        self.throttle_pid = PIDController(1.0, 0.0, 0.1)
        
        # Lateral Controller (Pure Pursuit simplified to PID on heading error)
        self.steering_pid = PIDController(0.8, 0.0, 0.1)
        
    def compute_control(self, current_state: VehicleState, target_speed: float, target_waypoint: tuple, dt: float, emergency_brake: bool = False) -> ControlCommand:
        cmd = ControlCommand()
        
        if emergency_brake:
            cmd.throttle = 0.0
            cmd.brake = 1.0 # MAX braking
            cmd.steering = 0.0 # Maintain lane/straight
            return cmd
        
        # Longitudinal
        speed_error = target_speed - current_state.speed
        accel_cmd = self.throttle_pid.step(speed_error, dt)
        
        if accel_cmd > 0:
            cmd.throttle = np.clip(accel_cmd, 0.0, 1.0)
            cmd.brake = 0.0
        else:
            cmd.throttle = 0.0
            cmd.brake = np.clip(-accel_cmd, 0.0, 1.0)
            
        # Lateral
        # Calc heading error
        tx, ty = target_waypoint
        cx, cy, _ = current_state.position
        
        desired_heading = np.arctan2(ty - cy, tx - cx)
        current_heading = current_state.orientation[2] # Yaw
        
        heading_error = desired_heading - current_heading
        # Normalize angle to [-pi, pi]
        heading_error = (heading_error + np.pi) % (2 * np.pi) - np.pi
        
        steer_cmd = self.steering_pid.step(heading_error, dt)
        cmd.steering = np.clip(steer_cmd, -1.0, 1.0)
        
        return cmd
