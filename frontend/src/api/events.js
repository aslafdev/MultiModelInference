// events.js
import { useModelStore } from '@/stores/ModelStore';
import { useJobStore } from '@/stores/JobStore';

class SSEManager {
  constructor() {
    this.source = null;
    this.url = 'http://localhost:8000/models/events';
  }

  connect(toast) {
    if (this.source) return;

    this.source = new EventSource(this.url);
    const modelStore = useModelStore();
    const jobStore = useJobStore(); // <--- DODANO TĘ LINIĘ

    this.source.addEventListener('model', (e) => {
      try {
        const data = JSON.parse(e.data);
        modelStore.handleModelUpdate(data);

        if (data.event === 'LOADED') {
          toast.add({
            severity: 'success',
            summary: 'Model Gotowy',
            detail: `Model ${data.model_id} został pomyślnie załadowany do GPU.`,
            life: 3000
          });
        } 
        else if (data.event === 'ERROR') {
          toast.add({
            severity: 'error',
            summary: 'Błąd Modelu',
            detail: `Nie udało się załadować modelu ${data.model_id}: ${data.error_message || 'Nieznany błąd'}`,
            life: 5000
          });
        }
      } catch (err) {
        console.error("Błąd powiadomienia SSE (model):", err);
      }
    });

    this.source.addEventListener('job', (e) => {
      try {
        const data = JSON.parse(e.data);
        
        // Teraz jobStore jest już poprawnie zdefiniowany
        jobStore.handleJobUpdate(data);

        // Powiadomienia końcowe dla zadań
        if (data.event === 'FINISHED') {
          toast.add({ severity: 'success', summary: 'Sukces', detail: `Zadanie ${data.job_id} zakończone`, life: 3000 });
        } else if (data.event === 'FAILED') {
          toast.add({ severity: 'error', summary: 'Błąd zadania', detail: data.error_message, life: 5000 });
        }
      } catch (err) {
        console.error("Błąd przetwarzania JobEvent:", err);
      }
    });

    this.source.onerror = () => {
      this.disconnect();
      setTimeout(() => this.connect(toast), 5000);
    };
  }

  disconnect() {
    if (this.source) {
      this.source.close();
      this.source = null;
    }
  }
}

export const sseManager = new SSEManager();