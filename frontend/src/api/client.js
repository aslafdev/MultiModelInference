import axios from 'axios';

// Klient dla głównego backendu (Modele, Listowanie Assetów, SSE)
export const mainApi = axios.create({
  baseURL: 'http://localhost:8000',
  headers: {
    'Content-Type': 'application/json',
  },
});

// Klient dla dedykowanego serwisu plików (Upload Assetów)
export const assetsApi = axios.create({
  baseURL: 'http://localhost:8001', 
  // Tutaj nie ustawiamy Content-Type, axios sam ustawi multipart/form-data przy FormData
});

// Wspólna obsługa błędów dla obu klientów
const errorInterceptor = (error) => {
  console.error('API Error:', error.response?.data || error.message);
  return Promise.reject(error);
};

mainApi.interceptors.response.use((r) => r, errorInterceptor);
assetsApi.interceptors.response.use((r) => r, errorInterceptor);