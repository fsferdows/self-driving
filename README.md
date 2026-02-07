# Self-Driving Car Software System

## Project Overview
This project aims to convert a standard vehicle into an autonomous vehicle by implementing a comprehensive software stack. The system covers sensor data processing, perception, sensor fusion, path planning, decision-making, and vehicle control.

## System Architecture

### 1. Data Collection & Sensor Integration
- **Sensors**: Camera, LiDAR, Radar, IMU, GPS.
- **Goal**: Synchronized data ingestion.

### 2. Perception
- **Vision**: Object detection (YOLO/Faster R-CNN), Lane detection (DeepLabV3).
- **LiDAR**: Point cloud processing (PointNet/VoxelNet).
- **Output**: Classified objects and environment map.

### 3. Sensor Fusion
- **Algorithm**: Extended Kalman Filter (EKF) / Multi-modal Neural Networks.
- **Goal**: Unified state estimation.

### 4. Path Planning & Navigation
- **Global**: A* / Dijkstra.
- **Local**: RRT / MPC.
- **Goal**: Collision-free trajectory generation.

### 5. Decision Making
- **Logic**: Finite State Machine (FSM) / Reinforcement Learning (RL).
- **Goal**: Handling traffic rules, intersections, and emergency scenarios.

### 6. Control
- **Actuation**: Steering, Throttle, Brake.
- **Algorithms**: PID, MPC.

### 7. Simulation & Testing
- **Platform**: CARLA Simulator client integration.

## Getting Started

1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Run the System**:
    ```bash
    ./run.sh
    ```
    This script will automatically check/install dependencies and start the system.

3.  **Run Tests**:
    (Tests to be added in `tests/`)

