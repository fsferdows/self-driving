# Implementation Plan - Self-Driving Car Software

This plan outlines the steps to build the autonomous driving software stack.

## Phase 1: Foundation & Infrastructure (Current)
- [x] Initialize project structure.
- [ ] Set up Python environment and requirements.
- [ ] Create base classes for module interfaces.

## Phase 2: Perception & Data Ingestion
- [ ] **Data Collection Module**: Implement synchronized sensor data reading (Camera, LiDAR, GPS, IMU).
- [ ] **Object Detection**: Integrate pre-trained models (e.g., YOLOv5/8 interface) for camera frames.
- [ ] **LiDAR Processing**: Basic point cloud filtering and clustering.

## Phase 3: Sensor Fusion & State Estimation
- [ ] **State Estimator**: Implement EKF for GPS + IMU fusion to get accurate vehicle pose.
- [ ] **Object Fusion**: Match camera detections with LiDAR clusters.

## Phase 4: Planning & Decision Making
- [ ] **Global Planner**: Implement A* algorithm on a grid/graph map.
- [ ] **Local Planner**: Implement a basic trajectory planner (e.g., pure pursuit or simple obstacle avoidance).
- [ ] **Behavior Planner**: Finite State Machine (Stop, Go, Yield, Emergency Stop).

## Phase 5: Control
- [ ] **Lateral Control**: PID controller for steering.
- [ ] **Longitudinal Control**: PID controller for throttle/brake.
- [ ] **Vehicle Interface**: Abstract class for sending CAN bus commands.

## Phase 6: Simulation Integration
- [ ] **CARLA Client**: Bridge to receive sensor data from CARLA and send controls.

## Phase 7: UI & Cloud
- [ ] **Dashboard**: Simple visualization of state and camera feed.
- [ ] **Data Logging**: Local logging system.

## Phase 8: Refinement & Safety
- [ ] Implement Redundancy checks.
- [ ] Emergency braking overrides.
