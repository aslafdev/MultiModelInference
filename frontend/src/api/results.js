// src/api/results.js
import { mainApi } from './client';

export const ResultService = {
  /**
   * Pobiera listę uproszczonych wyników (JobHistoryItem) dla danego modelu.
   * Wykorzystuje endpoint: GET /results?model_id=...
   */
  async getModelResults(modelId) {
    return mainApi.get('/results', { 
      params: { model_id: modelId } 
    });
  },

  /**
   * Pobiera pełny obiekt JobResult dla konkretnego zadania.
   * Wykorzystuje endpoint: GET /results/{job_id}
   */
  async getJobDetails(jobId) {
    return mainApi.get(`/results/${jobId}`);
  }
};