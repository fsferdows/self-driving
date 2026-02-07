import time
import numpy as np
import threading
from src.drivers.camera_driver import CameraDriver
from src.drivers.lidar_driver import LidarDriver
from src.drivers.gps_driver import GPSDriver
from src.drivers.imu_driver import IMUDriver
from src.perception.object_detector import ObjectDetector
from src.fusion.fusion_engine import FusionEngine
from src.planning.global_planner import GlobalPlanner
from src.planning.local_planner import LocalPlanner
from src.decision.behavior_planner import BehaviorPlanner, State
from src.control.controller import Controller
from src.utils.map_utils import create_dummy_map
from src.utils.types import VehicleState
from src.ui.dashboard import Dashboard
from src.safety.health_monitor import HealthMonitor, SystemStatus
from src.cloud.ota_client import OTAClient
from src.v2x.v2x_client import V2XClient
from src.data.logger import DataLogger
import threading

def get_user_choice(prompt, options):
    print(f"\n{prompt}")
    for i, opt in enumerate(options):
        print(f"[{i+1}] {opt.capitalize()}")
    while True:
        try:
            choice = int(input(f"Select option (1-{len(options)}): "))
            if 1 <= choice <= len(options):
                return options[choice-1].lower()
        except ValueError:
            pass
        print("Invalid input. Please enter a number.")

def run_simulation_loop(camera, lidar, gps, imu, detector, fusion, global_path, local_planner, behavior, controller, dashboard, health_monitor, ota_client, goal_pos, v2x_client, logger):
    # Data buffers
    latest_cam_frame = None
    latest_lidar_pc = None
    latest_gps = None
    
    # Register Safety Heartbeats
    health_monitor.register_module("control_loop")
    health_monitor.register_module("sensors")
    
    # Define recovery callbacks
    recovery_lock = threading.Lock()
    
    def restart_sensors():
        if recovery_lock.locked(): return
        with recovery_lock:
            print("ACTION: Restarting Sensors...")
            for s in [camera, lidar, gps]: 
                # Only restart if actually stopped or stuck? 
                # For now, brute force restart is safer for mock.
                try:
                    s.restart()
                except Exception as e:
                    print(f"Failed to restart {s.name}: {e}")
            
    health_monitor.register_recovery_callback("sensors", restart_sensors)
    
    def cam_cb(data): 
        nonlocal latest_cam_frame; latest_cam_frame = data
        health_monitor.update_heartbeat("sensors")

    def lidar_cb(data): 
        nonlocal latest_lidar_pc; latest_lidar_pc = data
        health_monitor.update_heartbeat("sensors")
        
    def gps_cb(data): 
        nonlocal latest_gps; latest_gps = data
    
    camera.register_callback(cam_cb)
    lidar.register_callback(lidar_cb)
    gps.register_callback(gps_cb)
    
    sensors = [camera, lidar, gps, imu]
    
    current_state = VehicleState()
    # Set initial position from global path
    start_pos = global_path[0]
    current_state.position = (float(start_pos[0]), float(start_pos[1]), 0.0)
    
    # Determine initial orientation based on start position relative to next waypoint
    if len(global_path) > 1:
        next_wp = global_path[1]
        yaw = np.arctan2(next_wp[1] - start_pos[1], next_wp[0] - start_pos[0])
    else:
        yaw = 0.0
        
    current_state.orientation = (0.0, 0.0, yaw) 
    
    hz = 10
    dt = 1.0 / hz
    
    start_time_ref = time.time()
    print("Starting Control Loop...")
    try:
        while True:
            if not dashboard.is_running: break
            
            # --- SAFETY CHECK ---
            # --- SAFETY CHECK ---
            sys_status = health_monitor.check_health()
            
            # If critical, allow 1 last chance for recovery to work if it just started
            if sys_status == SystemStatus.CRITICAL:
                 # In a real system we might hold Emergency Stop until manual reset.
                 # Here we trigger it and break.
                 health_monitor.trigger_emergency_stop()
                 break 
            
            system_ok = (sys_status == SystemStatus.OK)
            
            health_monitor.update_heartbeat("control_loop")
            
            cycle_start = time.time()
            
            # --- CLOUD TELEMETRY ---
            if int(cycle_start) % 5 == 0: # Log every 5 seconds
                ota_client.log_telemetry(current_state)
            
            # --- WEATHER SIMULATION ---
            # Cycle weather every 20 seconds
            sim_time = time.time() - start_time_ref
            weather_cycle = int(sim_time) % 60
            if weather_cycle < 20:
                camera.set_weather("CLEAR")
            elif weather_cycle < 40:
                camera.set_weather("RAIN")
            else:
                camera.set_weather("FOG")

            # --- V2X MESSAGES ---
            v2x_msgs = v2x_client.get_relevant_messages(current_state.position)
            
            # --- INFO UPDATE ---
            # In a real system we would update from GPS/IMU here
            
            # --- MOCK DYNAMIC OBSTACLE GENERATION ---
            fused_objects = []
            
            # Scenario: Jaywalker crossing from left to right
            # Time-based simulation so it moves even if car stops
            sim_time = time.time() - start_time_ref
            
            # Pedestrian appears at t=5s, crosses until t=12s
            if 5.0 < sim_time < 15.0:
                 # Linear movement from (60, 65) to (60, 50)
                 # Crosses the path (which is around y=60 at x=60)
                 progress = (sim_time - 5.0) / 10.0 # 0 to 1
                 walker_y = 65.0 - (progress * 15.0)
                 jaywalker_x = 60.0
                 
                 from src.utils.types import DetectedObject
                 obj = DetectedObject(id=101, label="pedestrian", 
                                      position_3d=(jaywalker_x, walker_y, 0.0), 
                                      dimensions_3d=(0.6,0.6,1.7))
                 fused_objects.append(obj)

            # --- PLANNING ---
            # Default waypoint is current position to avoid crashes if no path is found/active
            target_waypoint = (current_state.position[0], current_state.position[1])

            # Check if reached goal
            dist_to_goal = np.hypot(goal_pos[0] - current_state.position[0], 
                                    goal_pos[1] - current_state.position[1])
            if dist_to_goal < 2.0:
                print("SUCCESS: Goal Reached!")
                target_speed = 0.0
                behavior_state = State.STOP
                # Give a few cycles to stop then exit
                if current_state.speed < 0.1:
                    print("Car stopped at goal. Exiting.")
                    break
            else:
                # --- LOCAL PLANNING (OBSTACLE AVOIDANCE) ---
                # Nudge around obstacles if needed
                local_path = local_planner.plan_trajectory(global_path, current_state.position, fused_objects)
             
                # Update target waypoint from LOCAL path
                if local_path:
                    # Finding lookahead on local path
                    l_min_dist = float('inf')
                    l_target_idx = 0
                    for i, wp in enumerate(local_path):
                        dist = np.hypot(wp[0] - current_state.position[0], wp[1] - current_state.position[1])
                        if dist < l_min_dist:
                            l_min_dist = dist
                            l_target_idx = i
                    
                    l_lookahead_idx = min(l_target_idx + 4, len(local_path)-1)
                    target_waypoint = local_path[l_lookahead_idx]
            
            # --- DECISION ---
            if dist_to_goal >= 2.0:
                behavior_state = behavior.transition(current_state, fused_objects, system_status_ok=system_ok, v2x_messages=v2x_msgs)
             
            target_speed = 0.0
            if behavior_state == State.DRIVE:
                target_speed = 30.0 / 3.6 
            elif behavior_state == State.FAILSAFE:
                target_speed = 10.0 / 3.6 # Limp home mode
            elif behavior_state == State.STOP:
                target_speed = 0.0
            elif behavior_state == State.EMERGENCY:
                 target_speed = 0.0
                 
            # --- CONTROL ---
            target_wp_float = (float(target_waypoint[0]), float(target_waypoint[1]))
            is_emergency = (behavior_state == State.EMERGENCY)
            
            # Calculate DT more accurately for physics
            now = time.time()
            dt = now - cycle_start if now - cycle_start > 0 else 0.01 
            # (In simulation we often enforce fixed dt, but for real-time we measure it)
            
            control_cmd = controller.compute_control(current_state, target_speed, target_wp_float, dt, emergency_brake=is_emergency)
            
            # --- PHYSICS MOCK ---
            accel = 1.5 * control_cmd.throttle - 4.0 * control_cmd.brake
            current_state.speed += accel * dt
            if current_state.speed < 0: current_state.speed = 0
            
            vx = current_state.speed * np.cos(current_state.orientation[2])
            vy = current_state.speed * np.sin(current_state.orientation[2])
            
            new_x = current_state.position[0] + vx * dt
            new_y = current_state.position[1] + vy * dt
            
            L = 2.5
            yaw_rate = (current_state.speed / L) * np.tan(control_cmd.steering)
            new_yaw = current_state.orientation[2] + yaw_rate * dt
            
            current_state.position = (new_x, new_y, 0)
            current_state.orientation = (0, 0, new_yaw)

            print(f"State: {behavior_state.name} | Spd: {current_state.speed:.1f} | Str: {control_cmd.steering:.2f} | Pos: {int(new_x)},{int(new_y)}")
            
            # --- DATA LOGGING ---
            logger.log_step(cycle_start, current_state, control_cmd, behavior_state.name, fused_objects)
             
            dashboard.update_state(
                position=(current_state.position[0], current_state.position[1]), 
                path=local_path if local_path else global_path, 
                local_obstacles=fused_objects
            )
            
            elapsed = time.time() - cycle_start
            time.sleep(max(0, dt - elapsed))

    except Exception as e:
        print(f"Error in control loop: {e}")
    finally:
        for s in sensors: s.stop()
        print("Simulation loop ended.")

def main_setup():
    print("Initializing Self-Driving Car System...")
    
    # 1. Initialize Sensors
    camera = CameraDriver(name="front_cam", fps=30)
    lidar = LidarDriver(name="top_lidar", fps=10)
    gps = GPSDriver(name="gps", fps=5)
    imu = IMUDriver(name="imu", fps=100)
    
    for s in [camera, lidar, gps, imu]:
        s.start()
        
    # 2. Init Modules
    detector = ObjectDetector()
    fusion = FusionEngine()
    map_grid = create_dummy_map()
    global_planner = GlobalPlanner(map_grid)
    local_planner = LocalPlanner()
    behavior = BehaviorPlanner()
    controller = Controller()
    
    # 3. User Selection
    sides = ["bottom", "top", "left", "right"]
    start_side = get_user_choice("Where should the car START?", sides)
    goal_side = get_user_choice("Where should the car GO?", sides)
    
    side_coords = {
        "bottom": (50, 5),
        "top": (50, 95),
        "left": (5, 50),
        "right": (95, 50)
    }
    
    start_pos = side_coords[start_side]
    goal_pos = side_coords[goal_side]
    
    print(f"\nPlanning path from {start_side.upper()} {start_pos} to {goal_side.upper()} {goal_pos}...")
    global_path = global_planner.plan_path(start_pos, goal_pos)
    
    if not global_path:
        print("No path found! The selected points might be inaccessible.")
        for s in [camera, lidar, gps, imu]: s.stop()
        return
    
    # 4. Init Dashboard
    dashboard = Dashboard(map_grid)
    
    # 5. Init Safety & Cloud
    health_monitor = HealthMonitor()
    ota_client = OTAClient()
    ota_client.check_for_updates()
    v2x_client = V2XClient()
    v2x_client.start()
    logger = DataLogger()
    
    # 6. Run Layout
    # Matplotlib needs to be on the main thread. So we run simulation in a background thread.
    sim_thread = threading.Thread(
        target=run_simulation_loop,
        args=(camera, lidar, gps, imu, detector, fusion, global_path, local_planner, behavior, controller, dashboard, health_monitor, ota_client, goal_pos, v2x_client, logger)
    )
    sim_thread.daemon = True
    sim_thread.start()
    
    try:
        dashboard.start() # Blocks main thread until window closed
    except KeyboardInterrupt:
        pass
        
    dashboard.is_running = False
    sim_thread.join(timeout=1.0)

if __name__ == "__main__":
    main_setup()
