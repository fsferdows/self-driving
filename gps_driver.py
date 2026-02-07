from src.drivers.sensor_interface import Sensor
from src.utils.types import GPSData

class GPSDriver(Sensor):
    def __init__(self, name="gps", fps=5):
        super().__init__(name, fps)
        
    def read_data(self) -> GPSData:
        # Mock GPS data (e.g., San Francisco)
        lat = 37.7749
        lon = -122.4194
        alt = 10.0
        
        return GPSData(latitude=lat, longitude=lon, altitude=alt)
