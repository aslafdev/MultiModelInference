from abc import ABC, abstractmethod
from typing import Dict, Union
from PIL import Image   

from shared.models.manifest import ModelManifest
from shared.models.anal_output import AnalyzerOutput

PayloadValue = Union[int, float, bool]
AnalyzerArgs = Dict[str, PayloadValue]

class Analyzer(ABC):
    def __init__(self, manifest: ModelManifest):
        self.manifest = manifest
        self.model_id = manifest.model_id

    def load(self) -> None:
        """Domyślnie brak operacji (modele stateless)."""
        return None

    def unload(self) -> None:
        return None

    @abstractmethod
    def analyze(
        self,
        image: Image.Image,
        args: AnalyzerArgs,
    ) -> AnalyzerOutput:
        """Metoda wykonująca analizę."""
        raise NotImplementedError