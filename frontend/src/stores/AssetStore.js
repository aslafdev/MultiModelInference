import { defineStore } from 'pinia';
import { AssetService } from '@/api/assets';

export const useAssetStore = defineStore('assets', {
  state: () => ({
    assets: [],
    loading: false,
  }),
  actions: {
    async fetchAssets() {
      this.loading = true;
      try {
        const response = await AssetService.listAssets();
        this.assets = response.data;
      } finally {
        this.loading = false;
      }
    },

    // NOWOŚĆ: Odświeżanie statusu pojedynczego zasobu
    async refreshAssetStatus(assetId) {
      try {
        const response = await AssetService.getAsset(assetId);
        const updatedAsset = response.data;
        
        // Znajdujemy stary zasób w tablicy i podmieniamy go na nowy
        const index = this.assets.findIndex(a => a.asset_id === assetId);
        if (index !== -1) {
          this.assets[index] = updatedAsset;
        } else {
          // Jeśli go nie było (np. po uploadzie), dodajemy na początek
          this.assets.unshift(updatedAsset);
        }
      } catch (error) {
        console.error('Błąd odświeżania zasobu:', error);
      }
    },

    async uploadNewAsset(name, files) {
      this.loading = true;
      try {
        const response = await AssetService.uploadAsset(name, files);
        // Po uploadzie od razu odpytujemy o ten nowy zasób (asset_id z odpowiedzi)
        if (response.data.asset_id) {
          await this.refreshAssetStatus(response.data.asset_id);
        }
      } finally {
        this.loading = false;
      }
    }
  }
});