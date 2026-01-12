import time
from PIL import Image
from shared.models.base import Analyzer, AnalyzerArgs
from shared.models.manifest import ModelManifest
from shared.models.anal_output import AnalyzerOutput

class DummyAnalyzer(Analyzer):
    def __init__(self, manifest: ModelManifest):
        # Wywołanie konstruktora bazy przypisuje manifest i model_id
        super().__init__(manifest)
        self.is_loaded = False

    def load(self) -> None:
        time.sleep(10)  # Symulacja I/O
        self.is_loaded = True
        time.sleep(30)

    def analyze(
        self, 
        image: Image.Image, 
        payload: AnalyzerArgs, 
    ) -> AnalyzerOutput:
        """Symuluje proces predykcji."""
        
        sleep_duration = payload.get("sleep_time")
        
        time.sleep(sleep_duration)

        result_data = {
            "status": "success" if self.is_loaded else "error_not_loaded",
            "is_test": True
        }

        return AnalyzerOutput(table_row=result_data)