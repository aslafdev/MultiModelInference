import { mainApi, assetsApi } from './client';

export const AssetService = {
  listAssets(status = null) {
    const params = status ? { status } : {};
    return mainApi.get('/assets/', { params });
  },

  // NOWOŚĆ: Pobieranie jednego zasobu
  getAsset(assetId) {
    return mainApi.get(`/assets/${assetId}`);
  },

  uploadAsset(name, files) {
    const formData = new FormData();
    formData.append('asset_name', name);
    files.forEach((file) => {
      formData.append('files', file);
    });
    return assetsApi.post('/assets/upload', formData);
  }
};