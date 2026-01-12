import { defineStore } from 'pinia';
import { ResultService } from '@/api/results';

export const useJobStore = defineStore('jobs', {
  state: () => ({
    activeJobs: {},       // Słownik aktywnych zadań (Twoje)
    history: [],          // Lista zakończonych (Twoje + dane z MongoDB)
    selectedJobResult: null, // NOWE: Dane do wyrenderowania tabeli wyników
    loading: false
  }),
  
  actions: {
    // --- TWOJA METODA 1 ---
    registerJob(job) {
      this.activeJobs[job.job_id] = {
        ...job,
        progress: 0,
        phase: 'Oczekiwanie w kolejce...'
      };
    },

    // --- TWOJA METODA 2 (z poprawką na format historii) ---
    handleJobUpdate(eventData) {
      const { job_id, event, current, total, phase, error_message } = eventData;
      
      if (!this.activeJobs[job_id]) {
        this.activeJobs[job_id] = {
          job_id: job_id,
          model_id: eventData.model_id,
          status: 'RUNNING',
          progress: 0
        };
      }

      const job = this.activeJobs[job_id];

      if (event === 'STARTED' || event === 'PROGRESS') {
        job.status = 'RUNNING';
        job.current = current;
        job.total = total;
        job.phase = phase;
        job.progress = total > 0 ? Math.round((current / total) * 100) : 0;
      } 
      else if (event === 'FINISHED' || event === 'FAILED') {
        job.status = event;
        job.error_message = error_message;
        job.progress = event === 'FINISHED' ? 100 : job.progress;
        
        // Standaryzacja wpisu do historii (żeby pasował do bazy MongoDB)
        this.history.unshift({ 
            job_id: job.job_id, 
            model_id: job.model_id, 
            finished_at: new Date().toISOString() 
        });
        
        delete this.activeJobs[job_id];
      }
    },

    // --- NOWE METODY DO OBSŁUGI ZAKŁADKI RESULTS ---

    async fetchModelHistory(modelId) {
      this.loading = true;
      try {
        const response = await ResultService.getModelResults(modelId);
        this.history = response.data;
      } catch (error) {
        console.error('Błąd pobierania historii:', error);
      } finally {
        this.loading = false;
      }
    },

    async fetchJobDetails(jobId) {
      this.loading = true;
      this.selectedJobResult = null;
      try {
        const response = await ResultService.getJobDetails(jobId);
        this.selectedJobResult = response.data;
        return response.data;
      } catch (error) {
        console.error('Błąd pobierania szczegółów:', error);
      } finally {
        this.loading = false;
      }
    },

    clearSelectedResult() {
      this.selectedJobResult = null;
    }
  },
  
  getters: {
    // TWOJE GETTERY
    getJobsByModel: (state) => (modelId) => {
      return Object.values(state.activeJobs).filter(j => j.model_id === modelId);
    },
    // NOWE: Sortowanie historii od najnowszych
    sortedHistory: (state) => {
      return [...state.history].sort((a, b) => 
        new Date(b.finished_at) - new Date(a.finished_at)
      );
    }
  }
});