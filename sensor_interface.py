from abc import ABC, abstractmethod
from typing import Any
import threading

class Sensor(ABC):
    def __init__(self, name: str, frame_rate: float):
        self.name = name
        self.frame_rate = frame_rate
        self.running = False
        self.thread = None
        self.data_callback = None
        self._inject_failure = False # Test hook
        
    def inject_failure(self):
        """Simulate hardware failure."""
        print(f"DEBUG: Injecting failure into {self.name}")
        self._inject_failure = True
        
    def restart(self):
        """Attempts to restart the sensor driver."""
        print(f"Restarting sensor {self.name}...")
        self.stop()
        self._inject_failure = False
        import time
        time.sleep(0.5) # Simulate hardware reset time
        self.start()
        
    def register_callback(self, callback):
        """Registers a function to be called when new data is available."""
        self.data_callback = callback
        
    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._run_loop, daemon=True)
        self.thread.start()
        print(f"Sensor {self.name} started.")

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join()
        print(f"Sensor {self.name} stopped.")

    def _run_loop(self):
        import time
        interval = 1.0 / self.frame_rate
        while self.running:
            start_time = time.time()
            
            if self._inject_failure:
                # Simulate hang or no data
                time.sleep(1.0)
                continue
                
            data = self.read_data()
            if data is not None and self.data_callback:
                self.data_callback(data)
            
            elapsed = time.time() - start_time
            sleep_time = max(0, interval - elapsed)
            time.sleep(sleep_time)

    @abstractmethod
    def read_data(self) -> Any:
        """Reads a single frame/unit of data from the hardware/simulation."""
        pass
