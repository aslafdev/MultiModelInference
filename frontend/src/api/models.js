// Zmieniamy import na nazwany, pasujący do nowej wersji client.js
import { mainApi } from './client';

export const ModelService = {
  // GET /models/ - Lista modeli
  listModels() {
    return mainApi.get('/models/'); // Zmienione z apiClient na mainApi
  },
  // GET /models/statuses - Statusy modeli
  getStatuses() {
    return mainApi.get('/models/status');
  },

  // POST /models/{model_id}/load - Ładowanie modelu
  loadModel(modelId) {
    return mainApi.post(`/models/${modelId}/load`);
  },

  // POST /models/{model_id}/analyze - Analiza plików
  analyze(modelId, args, files) {
    const formData = new FormData();
    
    // Konwersja obiektu parametrów na string JSON
    formData.append('args', JSON.stringify(args));
    
    // Dodawanie plików do formularza
    files.forEach((file) => {
      formData.append('files', file);
    });

    return mainApi.post(`/models/${modelId}/analyze`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },


  analyzeAsset(modelId, assetId, args) {
  // Budujemy body ręcznie, dokładnie tak jak zrobił to curl w -d 'args=...'
  const payload = `args=${encodeURIComponent(JSON.stringify(args))}`;
  
  return mainApi.post(
    `/models/${modelId}/analyze_asset/${assetId}`, 
    payload,
    {
      headers: {
        // To jest kluczowe, by FastAPI wiedziało, że to dane z formularza, a nie JSON
        'Content-Type': 'application/x-www-form-urlencoded',
        'accept': 'application/json'
      }
    })
  }
}

  