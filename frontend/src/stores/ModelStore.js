import { defineStore } from 'pinia';
import { ModelService } from '@/api/models';

export const useModelStore = defineStore('models', {
  state: () => ({
    manifests: [],
    activeStatuses: {}, // Słownik { model_id: ModelStatus }
    loading: false,
    selectedModelId: null
  }),
  actions: {
    async fetchInitialState() {
      this.loading = true;
      try {
        // 1. Pobieramy manifesty
        const manifestsResp = await ModelService.listModels();
        this.manifests = manifestsResp.data;

        // 2. Pobieramy aktualne stany modeli zarządzanych przez state_manager
        const statusesResp = await ModelService.getStatuses();
        statusesResp.data.forEach(s => {
          this.activeStatuses[s.model_id] = s;
        });
      } catch (error) {
        console.error('Błąd inicjalizacji ModelStore:', error);
      } finally {
        this.loading = false;
      }
    },

    async requestModelLoad(modelId) {
      try {
        // Wywołanie endpointu POST /models/{id}/load
        const response = await ModelService.loadModel(modelId);
        
        // Natychmiastowa aktualizacja stanu lokalnego (zwykle na 'QUEUED')
        // Dzięki temu UI zareaguje zanim nadejdzie pierwsze zdarzenie z SSE
        this.activeStatuses[modelId] = response.data;
        
        return response.data;
      } catch (error) {
        console.error(`Błąd podczas żądania ładowania modelu ${modelId}:`, error);
        throw error; // Przekazujemy błąd dalej, by komponent mógł go np. wyświetlić
      }
    },

    // Akcja wywoływana przez SSEManager przy nadejściu eventu 'model'
    handleModelUpdate(eventData) {
      if (eventData.event === 'UNASSIGNED') {
        // Model przestał być zarządzany - usuwamy z aktywnych
        delete this.activeStatuses[eventData.model_id];
      } else {
        // Aktualizujemy stan (LOADING, LOADED, ERROR) na podstawie ModelEvent
        this.activeStatuses[eventData.model_id] = {
          model_id: eventData.model_id,
          status: eventData.event,
          updated_at: eventData.ts,
          error: eventData.error_message
        };
      }
    },

    selectModel(modelId) {
      this.selectedModelId = modelId;
    }
  },
  getters: {
    // Getter łączący dane statyczne (manifest) z dynamicznym statusem
    getModelStatus: (state) => (modelId) => {
      const manifest = state.manifests.find(m => m.model_id === modelId);
      if (!manifest) return 'UNKNOWN';

      // Modele oznaczone w manifeście jako niewymagające ładowania są zawsze LOADED
      if (manifest.requires_load === false) return 'LOADED';

      // Dla reszty sprawdzamy activeStatuses, domyślnie przyjmując OFFLINE
      return state.activeStatuses[modelId]?.status || 'OFFLINE';
    },

    // Pełny obiekt modelu dla aktualnie wybranego widoku
    selectedModelFull: (state) => {
      const manifest = state.manifests.find(m => m.model_id === state.selectedModelId);
      if (!manifest) return null;
      return {
        ...manifest,
        currentStatus: state.getModelStatus(state.selectedModelId)
      };
    }
  }
});