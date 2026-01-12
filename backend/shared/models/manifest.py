from typing import List, Optional, Any, Literal, Union, Annotated
from pydantic import BaseModel, Field, model_validator #

# =====================================================
# Parametry wejściowe (Konfiguracja UI dla suwaków itp.)
# =====================================================

class ParameterUI(BaseModel):
    widget: Literal["slider", "checkbox"] #
    label: Optional[str] = None #
    step: Optional[float] = None  # Skok dla slidera


class ModelParameter(BaseModel):
    name: str #
    type: Literal["int", "float", "bool"] #
    default: Union[int, float, bool] #
    description: Optional[str] = None #

    # Zakres wymagany dla liczb (sliderów)
    min: Optional[float] = None #
    max: Optional[float] = None #
    
    ui: ParameterUI #

    @model_validator(mode="after")
    def validate_logic(self) -> "ModelParameter":
        """Sprawdza spójność widgetu z typem danych."""
        if self.type == "bool":
            if self.ui.widget != "checkbox":
                raise ValueError(f"Parametr '{self.name}' (bool) wymaga widgetu 'checkbox'.")
        else:
            if self.ui.widget != "slider":
                raise ValueError(f"Parametr '{self.name}' (liczbowy) wymaga widgetu 'slider'.")
            if self.min is None or self.max is None:
                raise ValueError(f"Slider '{self.name}' musi mieć określone 'min' i 'max'.")
            if self.min >= self.max:
                raise ValueError(f"W parametrze '{self.name}' min musi być mniejsze od max.")
        return self


# =====================================================
# Definicja pól wyjściowych (Struktura tabeli)
# =====================================================

class OutputField(BaseModel):
    name: str #
    type: Literal["int", "float", "bool", "string"] #
    description: Optional[str] = None #


# =====================================================
# Główny Manifest Modelu
# =====================================================

class ModelManifest(BaseModel):
    model_id: str
    name: str
    description: Optional[str] = None
    requires_load: bool = False  # Czy model wymaga załadowania ciężkiego zasobu
    
    
    key_value_title: str = Field("Details", description="Tytuł sekcji Key-Value")
    artifacts_title: str = Field("Images", description="Tytuł sekcji artefaktów")

    table_columns: List[OutputField] = Field(..., description="Kolumny w głównej tabeli")
    
    parameters: List[ModelParameter] = Field(default_factory=list)


    @model_validator(mode="after")
    def add_mandatory_file_column(self) -> "ModelManifest":
        """Dodaje kolumnę FILE na początek."""
        file_col = OutputField(name="FILE", type="string", description="Plik")
        if not any(col.name == "FILE" for col in self.table_columns):
            self.table_columns.insert(0, file_col)
        return self