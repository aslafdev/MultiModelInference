import torch
import timm
import numpy as np
from torchvision import transforms
from PIL import Image
from typing import List

# Importy dla Grad-CAM
from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.image import show_cam_on_image

from shared.models.base import Analyzer, AnalyzerArgs
from shared.models.manifest import ModelManifest
from shared.models.anal_output import AnalyzerOutput
from shared.models.sg1.model_impl import ConvNeXtBinaryClassifier
from shared.config import WEIGHTS_DIR

class StyleGAN1Analyzer(Analyzer):
    def __init__(self, manifest: ModelManifest):
        super().__init__(manifest)
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.weight_path = WEIGHTS_DIR / "weights.pth"
        
        self.transform = transforms.Compose([
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(
                mean=[0.485, 0.456, 0.406],
                std=[0.229, 0.224, 0.225]
            ),
        ])
        self.model = None
        self.cam = None

    def load(self) -> None:
        """Ładuje model i inicjalizuje obiekt Grad-CAM."""
        backbone = timm.create_model(
            "convnext_tiny",
            pretrained=False,
            num_classes=0,
            global_pool="avg"
        )
        self.model = ConvNeXtBinaryClassifier(backbone)
        state = torch.load(self.weight_path, map_location=self.device, weights_only=True)
        self.model.load_state_dict(state)
        self.model.to(self.device)
        self.model.eval()

        # Inicjalizacja Grad-CAM dla ostatniego bloku Stage 3
        target_layers = [self.model.backbone.stages[-1].blocks[-1]]
        self.cam = GradCAM(model=self.model, target_layers=target_layers)

    def analyze(
        self, 
        image: Image.Image, 
        args: AnalyzerArgs, 
    ) -> AnalyzerOutput:
        # 1. Przygotowanie wejścia
        input_tensor = self.transform(image).unsqueeze(0).to(self.device)
        
        # 2. Inferencja (klasyfikacja)
        with torch.inference_mode():
            output = self.model(input_tensor).view(-1)
            prob = torch.sigmoid(output).item()

        # 3. Generowanie mapy Grad-CAM
        # CAM wymaga włączonych gradientów dla aktywacji, ale nie dla wag modelu
        artifacts = {}
        if args["generate_visualizations"]:
            grayscale_cam = self.cam(input_tensor=input_tensor, targets=None)[0, :]
            
            # Przygotowanie obrazu tła (RGB, zakres 0-1)
            # Używamy oryginalnego obrazu, ale skalujemy go do rozmiaru wejściowego modelu
            rgb_img_resized = image.resize((224, 224))
            rgb_img_np = np.float32(rgb_img_resized) / 255
            
            # Nałożenie mapy ciepła
            visualization = show_cam_on_image(rgb_img_np, grayscale_cam, use_rgb=True)
            
            # Konwersja numpy -> PIL Image
            gradcam_image = Image.fromarray(visualization)
            artifacts["gradcam"] = gradcam_image

        result = {
            "decision": "real" if prob >= 0.5 else "fake",
            "score": round(prob, 4)
        }

        # Zwracamy wynik wraz z wygenerowaną mapą
        return AnalyzerOutput(
            table_row=result,
            artifacts=artifacts,
        )