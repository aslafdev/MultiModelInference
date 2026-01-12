from typing import Dict, List, Type, Any
from pydantic import BaseModel, Field, create_model
from shared.models.manifest import ModelManifest
from shared.models.registry import ModelRegistry

class RegistryService:
    def __init__(self):
       
        self.registry = ModelRegistry()
        self._validators: Dict[str, Type[BaseModel]] = {}
    

    def load(self): 
        self.registry.discover()
        self.build_validators()

    def build_validators(self):
        type_map = {
            "int": int,
            "float": float,
            "bool": bool
        }

        for manifest in self.registry.get_all_manifests():
            fields = {}
            
            for p in manifest.parameters:
                # Pobieramy typ bazowy (domyślnie float, jeśli coś pójdzie nie tak)
                py_type = type_map.get(p.type, float)
                
                # Definiujemy tylko parametry wpływające na walidację
                validation_args = {}
                
                if p.type in ["int", "float"]:
                    if p.min is not None:
                        validation_args["ge"] = p.min
                    if p.max is not None:
                        validation_args["le"] = p.max

                # Wszystkie pola z manifestu są wymagane (...)
                fields[p.name] = (py_type, Field(..., **validation_args))

            # Tworzymy klasę walidatora dla danego modelu
            self._validators[manifest.model_id] = create_model(
                f"Validator_{manifest.model_id}",
                **fields
            )
    
    def get_validator(self, model_id: str) -> Type[BaseModel]:
      
        validator = self._validators.get(model_id)
        if not validator:
            raise ValueError(f"Brak modelu o ID: {model_id} w rejestrze.")
        return validator

    def validate_request(self, model_id: str, data: dict) -> dict:
        """
        Główna metoda walidująca. 
        Zwraca przemapowany słownik lub rzuca ValidationError.
        """
        validator = self._validators.get(model_id)
        if not validator:
            raise ValueError(f"Brak modelu o ID: {model_id} w rejestrze.")
            
        return validator(**data).model_dump()
    
    def getManifests(self) -> List[ModelManifest]:
        return self.registry.get_all_manifests()
    



registry = RegistryService()