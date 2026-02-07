import random
from src.drivers.sensor_interface import Sensor
from src.utils.types import IMUData

class IMUDriver(Sensor):
    def __init__(self, name="imu", fps=100):
        super().__init__(name, fps)
        
    def read_data(self) -> IMUData:
        # Mock IMU data
        accel = (0.0, 0.0, 9.81) # Gravity
        gyro = (0.0, 0.0, 0.0)
        start_orientation = (0.0, 0.0, 0.0, 1.0) # Identity quaternion
        
        return IMUData(acceleration=accel, angular_velocity=gyro, orientation=start_orientation)
