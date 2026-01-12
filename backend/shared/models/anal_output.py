# shared/models/anal_output.py
from typing import Dict, Optional, Union
from PIL import Image

# Definicja typów danych akceptowanych przez tabelę i KV
Scalar = Union[int, float, str, bool]

class AnalyzerOutput:
    """
    Wynik analizy JEDNEGO obrazu zwracany przez metodę analyze().
    """

    def __init__(
        self,
        table_row: Optional[Dict[str, Scalar]] = None,
        
        kv: Optional[Dict[str, Scalar]] = None,
        
        artifacts: Dict[str, Image.Image] = None,
    ):
        self.table_row = table_row 
        self.kv = kv or {}
        self.artifacts = artifacts or {}