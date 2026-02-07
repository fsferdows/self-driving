import numpy as np
from src.drivers.sensor_interface import Sensor
from src.utils.types import ImageFrame

class CameraDriver(Sensor):
    def __init__(self, name="front_camera", width=640, height=480, fps=30):
        super().__init__(name, fps)
        self.width = width
        self.height = height
        self.weather_condition = "CLEAR" # CLEAR, RAIN, FOG
        
    def set_weather(self, condition: str):
        self.weather_condition = condition
        print(f"[Camera] Weather changed to {condition}")
        
    def read_data(self) -> ImageFrame:
        # Simulate accessing a camera feed
        # In a real scenario, this would use cv2.VideoCapture(0).read()
        
        # Generating a dummy noise image for now
        dummy_image = np.random.randint(0, 255, (self.height, self.width, 3), dtype=np.uint8)
        
        # Simulating weather effects
        if self.weather_condition == "RAIN":
            # Add salt-and-pepper noise
            noise = np.random.randint(0, 50, (self.height, self.width, 3), dtype=np.uint8)
            dummy_image = np.clip(dummy_image + noise, 0, 255)
        elif self.weather_condition == "FOG":
             # Reduce contrast
             dummy_image = (dummy_image * 0.5).astype(np.uint8)
        
        return ImageFrame(data=dummy_image, encoding='rgb8')
