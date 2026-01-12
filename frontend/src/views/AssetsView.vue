<template>
  <div class="assets-page">
    <div class="header-section">
      <div class="title-container">
        <h2 class="page-title">Biblioteka Zasobów</h2>
        <p class="page-subtitle">Wgraj obrazy raz i analizuj je wieloma modelami.</p>
      </div>
      <div class="actions">
        <Button 
          icon="pi pi-refresh" 
          @click="assetStore.fetchAssets()" 
          :loading="assetStore.loading" 
          severity="secondary" 
          outlined 
          class="refresh-btn"
        />
        <Button 
          label="Nowy Zasób" 
          icon="pi pi-plus" 
          @click="showUploadDialog = true" 
          severity="primary" 
        />
      </div>
    </div>

    <Divider />

    <DataTable 
      :value="assetStore.assets" 
      :loading="assetStore.loading" 
      responsiveLayout="scroll" 
      class="p-datatable-sm custom-table"
    >
      <template #empty> Nie znaleziono żadnych zasobów w bazie. </template>
      
      <Column field="display_name" header="Nazwa"></Column>
      
      <Column field="status" header="Status">
        <template #body="slotProps">
          <div class="status-cell">
            <Tag 
              :value="slotProps.data.status" 
              :severity="getStatusSeverity(slotProps.data.status)" 
            />
            <i v-if="slotProps.data.status === 'processing'" class="pi pi-spin pi-spinner status-spinner"></i>
          </div>
        </template>
      </Column>

      <Column field="files_count" header="Pliki"></Column>
      
      <Column field="created_at" header="Data dodania">
        <template #body="slotProps">
          {{ new Date(slotProps.data.created_at).toLocaleString() }}
        </template>
      </Column>

      <Column header="Akcje" class="actions-column">
        <template #body="slotProps">
          <Button icon="pi pi-trash" severity="danger" text rounded aria-label="Usuń" />
        </template>
      </Column>
    </DataTable>

    <Dialog 
      v-model:visible="showUploadDialog" 
      header="Dodaj Nowy Zasób" 
      :modal="true" 
      :style="{ width: '450px' }"
      class="custom-dialog"
    >
      <div class="dialog-form">
        <div class="field-group">
          <label for="assetName" class="field-label">Nazwa zasobu</label>
          <InputText 
            id="assetName" 
            v-model="newAssetName" 
            placeholder="np. Zestaw zdjęć GAN v1" 
            class="full-width" 
          />
        </div>

        <div class="field-group">
          <label class="field-label">Pliki (obrazy lub ZIP)</label>
          <FileUpload 
            mode="basic" 
            multiple 
            :auto="false" 
            @select="onFileSelect" 
            chooseLabel="Wybierz pliki z dysku" 
            class="full-width" 
          />
          <small v-if="selectedFiles.length" class="selection-count">
            Wybrano plików: {{ selectedFiles.length }}
          </small>
        </div>
      </div>

      <template #footer>
        <Button label="Anuluj" icon="pi pi-times" text @click="closeDialog" />
        <Button 
          label="Wgraj Zasób" 
          icon="pi pi-upload" 
          :loading="assetStore.loading" 
          @click="handleUpload" 
          :disabled="!newAssetName || selectedFiles.length === 0"
        />
      </template>
    </Dialog>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue';
import { useAssetStore } from '@/stores/AssetStore';

// Importy komponentów PrimeVue
import Button from 'primevue/button';
import Divider from 'primevue/divider';
import DataTable from 'primevue/datatable';
import Column from 'primevue/column';
import Tag from 'primevue/tag';
import Dialog from 'primevue/dialog';
import InputText from 'primevue/inputtext';
import FileUpload from 'primevue/fileupload';

const assetStore = useAssetStore();

// Zarządzanie stanem formularza
const showUploadDialog = ref(false);
const newAssetName = ref('');
const selectedFiles = ref([]);

// Pobranie listy przy wejściu na stronę
onMounted(() => {
  assetStore.fetchAssets();
});

// Obsługa wyboru plików w FileUpload
const onFileSelect = (event) => {
  selectedFiles.value = event.files;
};

// Logika wysyłania plików do backendu port 8001
const handleUpload = async () => {
  if (!newAssetName.value || selectedFiles.value.length === 0) return;
  
  await assetStore.uploadNewAsset(newAssetName.value, selectedFiles.value);
  closeDialog();
};

// Czyszczenie formularza
const closeDialog = () => {
  showUploadDialog.value = false;
  newAssetName.value = '';
  selectedFiles.value = [];
};

// Mapowanie statusów na kolory Tagów
const getStatusSeverity = (status) => {
  switch (status) {
    case 'ready': return 'success';
    case 'processing': return 'info';
    case 'error': return 'danger';
    default: return 'secondary';
  }
};
</script>

<style scoped>
/* Układ nagłówka */
.header-section {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.5rem;
}

.page-title {
  margin: 0;
  font-size: 1.75rem;
  font-weight: 700;
  color: var(--p-surface-900);
}

.page-subtitle {
  margin: 0.25rem 0 0 0;
  color: var(--p-surface-500);
}

.refresh-btn {
  margin-right: 0.75rem;
}

/* Tabela i statusy */
.custom-table {
  margin-top: 1rem;
}

.status-cell {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.status-spinner {
  font-size: 0.9rem;
  color: var(--p-primary-color);
}

/* Formularz w oknie Dialog */
.dialog-form {
  display: flex;
  flex-direction: column;
  gap: 1.5rem;
  padding-top: 1rem;
}

.field-group {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.field-label {
  font-weight: 600;
  font-size: 0.85rem;
  color: var(--p-surface-600);
  text-transform: uppercase;
  letter-spacing: 0.02rem;
}

.full-width {
  width: 100%;
}

.selection-count {
  margin-top: 0.25rem;
  color: var(--p-primary-color);
  font-weight: 600;
  font-size: 0.85rem;
}

.actions-column {
  width: 100px;
  text-align: center;
}
</style>