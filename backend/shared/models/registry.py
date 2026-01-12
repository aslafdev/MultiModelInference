import importlib
import inspect
import json
from pathlib import Path
from typing import Dict, List, Optional, Type
import logging

from shared.models.base import Analyzer
from shared.models.manifest import ModelManifest

class ModelRegistry:
    def __init__(self):
        # model_id -> Manifest (lekkie dane)
        self._manifests: Dict[str, ModelManifest] = {}
        
        # model_id -> Ścieżka importu (np. "shared.models.sg1.model")
        self._module_paths: Dict[str, str] = {}
        
        # model_id -> Instancja (zaimplementowane modele: lekkie i załadowane ciężkie)
        self._instances: Dict[str, Analyzer] = {}


    def discover(self, base_package: str = "shared.models"):
        """
        [BEZPIECZNE DLA BACKENDU] 
        Tylko skanuje foldery i ładuje pliki manifest.json. 
        Nie importuje żadnych klas ani bibliotek ML.
        """
        package_spec = importlib.util.find_spec(base_package)
        if not package_spec or not package_spec.submodule_search_locations:
            return

        base_path = Path(package_spec.submodule_search_locations[0])
        
        for item in base_path.iterdir():
            if item.is_dir() and not item.name.startswith("__"):
                manifest_file = item / "manifest.json"
                if not manifest_file.exists():
                    continue

                try:
                    # Ładujemy tylko metadane
                    with open(manifest_file, "r", encoding="utf-8") as f:
                        manifest = ModelManifest.model_validate_json(f.read())
                    
                    mid = manifest.model_id
                    self._manifests[mid] = manifest
                    self._module_paths[mid] = f"{base_package}.{item.name}.model"
                    
                except Exception as e:
                    print(f"⚠️ Błąd ładowania manifestu w {manifest_file}: {e}")
        

    # --- Metody dla Workera ---

    def load_utility_models(self):
        """
        [DLA WORKERA - STARTUP] 
        Inicjalizuje wszystkie modele, które nie wymagają ładowania zasobów (requires_load=False).
        """
        for mid, manifest in self._manifests.items():
            if not manifest.requires_load:
                self._init_instance(mid)
                print(f"⚡ Narzędzie (Utility) gotowe: {mid}")

    def load_heavy_model(self, model_id: str) -> Analyzer:
        """
        [DLA WORKERA - ON DEMAND] 
        Pełne ładowanie ciężkiego modelu (import klasy + load() wag).
        """
        if model_id in self._instances:
            return self._instances[model_id]

        manifest = self._manifests.get(model_id)
        if not manifest or not manifest.requires_load:
            raise ValueError(f"Model {model_id} nie jest modelem ciężkim.")

        instance = self._init_instance(model_id)
        instance.load()
        self._instances[model_id] = instance
        return instance

    def _init_instance(self, model_id: str) -> Analyzer:
        module_path = self._module_paths[model_id]
        manifest = self._manifests[model_id]
        
        module = importlib.import_module(module_path)
        analyzer_class = None
        for _, obj in inspect.getmembers(module, inspect.isclass):
            if issubclass(obj, Analyzer) and obj is not Analyzer:
                analyzer_class = obj
                break
        
        if not analyzer_class:
            raise ImportError(f"Brak klasy Analyzer w {module_path}")

        instance = analyzer_class(manifest=manifest)
        return instance

    # --- Interfejs operacyjny ---

    def get_analyzer(self, model_id: str) -> Optional[Analyzer]:
        return self._instances.get(model_id)

    def unload_heavy_model(self, model_id: str):
        """Usuwa model ciężki z pamięci i wywołuje unload()."""
        if model_id in self._instances:
            if self._manifests[model_id].requires_load:
                self._instances[model_id].unload()
                del self._instances[model_id]

    def get_loaded_heavy_model_ids(self) -> List[str]:
        """Lista ciężkich modeli aktualnie zajmujących RAM/GPU."""
        return [mid for mid in self._instances if self._manifests[mid].requires_load]

    def get_all_manifests(self) -> List[ModelManifest]:
        return list(self._manifests.values())
    
    def get_heavy_models_ids(self) -> List[str]:
        return [mid for mid, manifest in self._manifests.items() if manifest.requires_load]
    
    def get_utility_models_ids(self) -> List[str]:
        return [mid for mid, manifest in self._manifests.items() if not manifest.requires_load]
    
    def get_all_model_ids(self) -> List[str]:
        return list(self._manifests.keys())





