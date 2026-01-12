<template>
  <div v-if="model" :key="id" class="model-view">
    
    <div class="model-header">
      <div class="title-section">
        <i class="pi pi-microchip model-icon"></i>
        <div>
          <h2 class="model-name">{{ model.name }}</h2>
          <p class="model-id">ID: {{ id }}</p>
        </div>
      </div>
      
      <div class="status-actions">
        <Button 
          v-if="model.requires_load"
          :label="loadButtonLabel" 
          :icon="isModelLoading ? 'pi pi-spin pi-spinner' : 'pi pi-cloud-download'" 
          :disabled="isModelReady || isModelLoading"
          :loading="isModelLoading"
          severity="secondary" 
          size="small"
          class="load-btn"
          @click="handleLoadModel"
        />
        <Badge :value="statusLabel" :severity="statusSeverity" />
      </div>
    </div>

    <Divider />

    <Tabs v-model:value="activeTab">
      <TabList>
        <Tab value="analyze"><i class="pi pi-cog mr-2"></i>Analiza</Tab>
        <Tab value="results"><i class="pi pi-history mr-2"></i>Wyniki</Tab>
      </TabList>

      <TabPanels>
        <TabPanel value="analyze">
          <div class="main-grid mt-4">
            <div class="config-panel">
              <div class="panel-header">
                <h3 class="panel-title"><i class="pi pi-sliders-h"></i> Parametry</h3>
              </div>

              <div v-if="model.parameters.length === 0" class="empty-params">
                <i class="pi pi-info-circle"></i>
                <span>Brak parametrów dla tego modelu.</span>
              </div>

              <div v-else class="params-container">
                <div v-for="param in model.parameters" :key="param.name" class="param-card">
                  <div class="param-info">
                    <label :for="param.name" class="param-label">{{ param.ui.label || param.name }}</label>
                    <small v-if="param.description" class="param-desc">{{ param.description }}</small>
                  </div>

                  <div v-if="param.ui.widget === 'slider'" class="slider-wrapper">
                    <div class="slider-header">
                      <InputNumber 
                        v-model="formArgs[param.name]" 
                        :min="param.min" 
                        :max="param.max" 
                        :step="param.ui.step || (param.type === 'float' ? 0.1 : 1)"
                        :minFractionDigits="param.type === 'float' ? 1 : 0"
                        size="small"
                        showButtons
                        class="compact-input"
                      />
                      <span class="range-hint">{{ param.min }} – {{ param.max }}</span>
                    </div>
                    <Slider 
                      v-model="formArgs[param.name]" 
                      :min="param.min" 
                      :max="param.max" 
                      :step="param.ui.step || (param.type === 'float' ? 0.1 : 1)" 
                    />
                  </div>

                  <div v-else-if="param.ui.widget === 'checkbox'" class="checkbox-wrapper">
                    <ToggleSwitch v-model="formArgs[param.name]" size="small" />
                    <span class="status-text">{{ formArgs[param.name] ? 'Włączone' : 'Wyłączone' }}</span>
                  </div>
                </div>
              </div>
            </div>

            <div class="action-panel">
              <h3 class="panel-title"><i class="pi pi-images"></i> Źródło danych</h3>
              
              <Tabs v-model:value="sourceType" class="compact-tabs">
                <TabList>
                  <Tab value="upload">Upload</Tab>
                  <Tab value="library">Biblioteka</Tab>
                </TabList>

                <TabPanels>
                  <TabPanel value="upload">
                    <div class="drop-zone">
                      <FileUpload 
                        ref="fileUploadRef"
                        mode="basic" 
                        name="files" 
                        multiple 
                        :auto="false" 
                        @select="onFileSelect" 
                        chooseLabel="Wybierz zdjęcia" 
                        class="p-button-sm full-width"
                      />
                      <div v-if="uploadedFiles.length > 0" class="file-feedback">
                        <i class="pi pi-check-circle"></i> 
                        <span>Wybrano: <strong>{{ uploadedFiles.length }}</strong> plików</span>
                      </div>
                      <p v-else class="hint-text">JPG, PNG, ZIP</p>
                    </div>
                  </TabPanel>

                  <TabPanel value="library">
                    <div class="drop-zone">
                      <Select 
                        v-model="selectedAsset" 
                        :options="assetStore.assets" 
                        optionLabel="display_name" 
                        placeholder="Wybierz zasób z bazy..." 
                        class="full-width p-inputtext-sm"
                        :loading="assetStore.loading"
                      >
                        <template #option="slotProps">
                          <div class="asset-option">
                            <span>{{ slotProps.option.display_name }}</span>
                            <Badge :value="slotProps.option.files_count" severity="secondary" />
                          </div>
                        </template>
                      </Select>
                      <div v-if="selectedAsset" class="asset-feedback">
                        <small>ID: {{ selectedAsset.asset_id }} | Status: {{ selectedAsset.status }}</small>
                      </div>
                    </div>
                  </TabPanel>
                </TabPanels>
              </Tabs>

              <div class="footer-actions">
                <Button 
                  label="Uruchom analizę" 
                  icon="pi pi-play" 
                  class="run-button"
                  severity="primary"
                  size="large"
                  :disabled="!hasInputs"
                  @click="attemptAnalysis"
                />
              </div>

              <div v-if="activeModelJobs.length > 0" class="jobs-monitor">
                <Divider />
                <h3 class="panel-title"><i class="pi pi-spin pi-spinner"></i> Aktywne analizy</h3>
                
                <div v-for="job in activeModelJobs" :key="job.job_id" class="job-progress-card">
                  <div class="job-progress-header">
                    <span class="job-phase">{{ job.phase || 'Oczekiwanie...' }}</span>
                    <span class="job-percent">{{ job.progress }}%</span>
                  </div>
                  
                  <ProgressBar :value="job.progress" :showValue="false" class="compact-progress" />
                  
                  <div class="job-progress-footer">
                    <small class="job-id-text">ID: {{ job.job_id }}</small>
                    <Badge :value="job.status" :severity="getJobStatusSeverity(job.status)" size="small" />
                  </div>
                </div>
              </div>
            </div>
          </div>
        </TabPanel>

        <TabPanel value="results">
          <Card class="mt-4">
            <template #content>
              <DataTable 
                :value="jobStore.sortedHistory" 
                :loading="jobStore.loading"
                paginator :rows="10"
                responsiveLayout="scroll"
                class="p-datatable-sm"
              >
                <template #empty>
                  <div class="text-center p-4">Nie znaleziono żadnych wyników dla tego modelu.</div>
                </template>

                <Column field="job_id" header="ID Zadania" headerClass="table-header-center" bodyClass="table-body-center">
                  <template #body="{ data }">
                    <span class="font-mono text-xs">{{ data.job_id }}</span>
                  </template>
                </Column>
                
                <Column field="finished_at" header="Data zakończenia" sortable headerClass="table-header-center" bodyClass="table-body-center">
                  <template #body="{ data }">
                    {{ new Date(data.finished_at).toLocaleString() }}
                  </template>
                </Column>

                <Column header="Status" headerClass="table-header-center" bodyClass="table-body-center">
                  <template #body>
                    <Tag value="Zakończono" severity="success" size="small" />
                  </template>
                </Column>
                
                <Column header="Akcja" style="width: 100px" headerClass="table-header-center" bodyClass="table-body-center">
                  <template #body="{ data }">
                    <Button 
                      icon="pi pi-search" 
                      label="Pokaż" 
                      class="p-button-text p-button-sm" 
                      @click="handleShowDetails(data.job_id)"
                    />
                  </template>
                </Column>
              </DataTable>
            </template>
          </Card>
        </TabPanel>
      </TabPanels>
    </Tabs>

    <Dialog 
      v-model:visible="showResultDetails" 
      header="Szczegółowy Raport Analizy" 
      :modal="true" 
      :style="{ width: '95vw' }" 
      maximizable
      class="results-dialog"
    >
      <div v-if="jobStore.selectedJobResult" class="results-viewer-container">
        <DataTable 
          :value="jobStore.selectedJobResult.table" 
          @row-click="onRowClick"
          showGridlines 
          stripedRows 
          rowHover
          responsiveLayout="scroll"
          class="custom-results-table"
        >
          <Column 
            v-for="col in model.table_columns" 
            :key="col.name" 
            :field="col.name" 
            :header="col.description || col.name"
            sortable
            headerClass="table-header-center"
            bodyClass="table-body-center"
          >
            <template #body="{ data }" v-if="col.name === 'FILE'">
              <div class="file-cell-container">
                <div class="file-name-wrapper">
                  <i class="pi pi-image mr-1 text-primary"></i>
                  <span class="file-name">{{ data[col.name] }}</span>
                </div>
                <div v-if="getFileThumbnail(data[col.name])" class="thumbnail-wrapper">
                  <img 
                    :src="getFileThumbnail(data[col.name])" 
                    class="table-row-thumb" 
                    alt="Podgląd" 
                  />
                </div>
              </div>
            </template>

            <template #body="{ data }" v-else-if="col.type === 'float'">
              <span class="font-mono font-bold text-primary">
                {{ data[col.name]?.toFixed(4) }}
              </span>
            </template>

            <template #body="{ data }">
              <span :class="{'font-semibold': typeof data[col.name] === 'number'}">
                {{ data[col.name] }}
              </span>
            </template>
          </Column>
        </DataTable>
      </div>
      
      <div v-else-if="jobStore.loading" class="loading-overlay">
        <ProgressSpinner strokeWidth="4" />
        <p class="mt-4">Pobieranie danych z bazy...</p>
      </div>
    </Dialog>

    <Dialog 
      v-model:visible="showFileDetails" 
      :header="'Szczegóły: ' + selectedFileName" 
      :modal="true" 
      :style="{ width: '60vw' }"
      maximizable
      class="file-details-dialog"
    >
      <div v-if="selectedFileDetails" class="details-layout">
        
        <div class="details-section main-image-section">
          <h3 class="section-title-small">Oryginalne Zdjęcie</h3>
          <div class="main-image-wrapper">
            <img 
              :src="'http://localhost:8000' + selectedFileDetails.input.static_path" 
              class="main-result-img" 
              alt="Oryginał"
            />
          </div>
        </div>

        <Divider />

        <div class="details-section">
          <h3 class="section-title-small">{{ model.key_value_title }}</h3>
          <div class="kv-grid">
            <div v-for="(value, key) in selectedFileDetails.kv" :key="key" class="kv-item">
              <span class="kv-key">{{ key }}:</span>
              <span class="kv-value">{{ value }}</span>
            </div>
          </div>
        </div>

        <Divider v-if="selectedFileDetails.artifacts.length > 0" />

        <div v-if="selectedFileDetails.artifacts.length > 0" class="details-section">
          <h3 class="section-title-small">{{ model.artifacts_title }}</h3>
          <div class="artifacts-grid">
            <div v-for="art in selectedFileDetails.artifacts" :key="art.static_path" class="artifact-card">
              <img :src="'http://localhost:8000' + art.static_path" :alt="art.name" class="artifact-img" />
              <p class="artifact-label">{{ art.name }}</p>
            </div>
          </div>
        </div>

      </div>
    </Dialog>

    <Dialog v-model:visible="showWarningDialog" header="Model nie jest gotowy" :modal="true" :style="{ width: '400px' }">
      <div class="warning-content">
        <i class="pi pi-exclamation-triangle warning-icon"></i>
        <p>Wybrany model ma obecnie status <strong>{{ statusLabel }}</strong>. Uruchomienie analizy teraz wymusi automatyczne ładowanie, co może potrwać dłużej.</p>
      </div>
      <template #footer>
        <Button label="Anuluj" icon="pi pi-times" text @click="showWarningDialog = false" />
        <Button label="Wyślij mimo to" icon="pi pi-bolt" severity="warning" @click="confirmAndRun" />
      </template>
    </Dialog>
  </div>

  <div v-else-if="!modelStore.loading" class="not-found-state">
    <Message severity="warn">Model o identyfikatorze <strong>{{ id }}</strong> nie został odnaleziony.</Message>
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue';
import { useModelStore } from '@/stores/ModelStore';
import { useAssetStore } from '@/stores/AssetStore';
import { useJobStore } from '@/stores/JobStore';
import { ModelService } from '@/api/models';

// Importy PrimeVue
import Divider from 'primevue/divider';
import Badge from 'primevue/badge';
import Message from 'primevue/message';
import InputNumber from 'primevue/inputnumber';
import Slider from 'primevue/slider';
import ToggleSwitch from 'primevue/toggleswitch';
import Tabs from 'primevue/tabs';
import TabList from 'primevue/tablist';
import Tab from 'primevue/tab';
import TabPanels from 'primevue/tabpanels';
import TabPanel from 'primevue/tabpanel';
import FileUpload from 'primevue/fileupload';
import Select from 'primevue/select';
import Button from 'primevue/button';
import Dialog from 'primevue/dialog';
import ProgressBar from 'primevue/progressbar';
import DataTable from 'primevue/datatable';
import Column from 'primevue/column';
import Tag from 'primevue/tag';
import Card from 'primevue/card';
import ProgressSpinner from 'primevue/progressspinner';

const props = defineProps({
  id: { type: String, required: true }
});

const modelStore = useModelStore();
const assetStore = useAssetStore();
const jobStore = useJobStore();

// --- STAN LOKALNY ---
const fileUploadRef = ref(null);
const formArgs = ref({});
const sourceType = ref('upload');
const selectedAsset = ref(null);
const uploadedFiles = ref([]);
const showWarningDialog = ref(false);
const activeTab = ref('analyze'); 
const showResultDetails = ref(false); 

// STAN WIDOKU SZCZEGÓŁÓW PLIKU
const showFileDetails = ref(false);
const selectedFileDetails = ref(null);
const selectedFileName = ref('');

// Reactive Model Data
const model = computed(() => modelStore.selectedModelFull);
const activeModelJobs = computed(() => jobStore.getJobsByModel(props.id));

// Status Helpers
const currentStatus = computed(() => model.value?.currentStatus || 'OFFLINE');
const isModelReady = computed(() => currentStatus.value === 'LOADED');
const isModelLoading = computed(() => ['QUEUED', 'LOADING'].includes(currentStatus.value));

const hasInputs = computed(() => {
  if (sourceType.value === 'upload') return uploadedFiles.value.length > 0;
  return selectedAsset.value?.status === 'ready';
});

// UI Mappings
const statusLabel = computed(() => {
  const map = { 'LOADED': 'Gotowy', 'LOADING': 'Ładowanie', 'QUEUED': 'W kolejce', 'ERROR': 'Błąd', 'OFFLINE': 'Niezaładowany' };
  return map[currentStatus.value] || currentStatus.value;
});

const statusSeverity = computed(() => {
  const map = { 'LOADED': 'success', 'LOADING': 'info', 'QUEUED': 'warn', 'ERROR': 'danger', 'OFFLINE': 'secondary' };
  return map[currentStatus.value] || 'secondary';
});

const loadButtonLabel = computed(() => isModelLoading.value ? 'Wysyłanie...' : 'Załaduj do GPU');

// --- AKCJE ---

// Lookup miniatury w pobranych detalach JobResult
const getFileThumbnail = (fileName) => {
  const detail = jobStore.selectedJobResult?.details?.[fileName];
  if (detail?.input?.static_path) {
    return `http://localhost:8000${detail.input.static_path}`;
  }
  return null;
};

// Obsługa kliknięcia wiersza w tabeli raportu
const onRowClick = (event) => {
  const rowData = event.data;
  const fileName = rowData.FILE;
  
  // Pobieramy FileResultDetail z pobranych już danych
  const detailsMap = jobStore.selectedJobResult?.details;
  
  if (detailsMap && detailsMap[fileName]) {
    selectedFileName.value = fileName;
    selectedFileDetails.value = detailsMap[fileName];
    showFileDetails.value = true;
  }
};

const loadHistory = async () => {
  if (props.id) {
    await jobStore.fetchModelHistory(props.id);
  }
};

const handleShowDetails = async (jobId) => {
  showResultDetails.value = true;
  await jobStore.fetchJobDetails(jobId);
};

const handleLoadModel = async () => {
  try {
    await modelStore.requestModelLoad(props.id);
  } catch (err) {
    console.error("Błąd ładowania modelu:", err);
  }
};

const attemptAnalysis = () => {
  if (!isModelReady.value) {
    showWarningDialog.value = true;
  } else {
    runAnalysis();
  }
};

const confirmAndRun = () => {
  showWarningDialog.value = false;
  runAnalysis();
};

const runAnalysis = async () => {
  try {
    let response;
    if (sourceType.value === 'upload') {
      response = await ModelService.analyze(props.id, formArgs.value, uploadedFiles.value);
    } else {
      response = await ModelService.analyzeAsset(props.id, selectedAsset.value.asset_id, formArgs.value);
    }
    const newJob = response.data;
    jobStore.registerJob(newJob);
  } catch (err) {
    console.error("Błąd podczas uruchamiania analizy:", err);
  }
};

const getJobStatusSeverity = (status) => {
  const map = { 'QUEUED': 'warn', 'RUNNING': 'info', 'FINISHED': 'success', 'FAILED': 'danger' };
  return map[status] || 'secondary';
};

const onFileSelect = (event) => {
  uploadedFiles.value = event.files;
};

const initForm = () => {
  if (!model.value) return;
  const defaults = {};
  model.value.parameters.forEach(p => { defaults[p.name] = p.default; });
  formArgs.value = defaults;
};

watch(() => props.id, (newId) => {
  modelStore.selectModel(newId);
  initForm();
  loadHistory();
  uploadedFiles.value = [];
  selectedAsset.value = null;
  if (fileUploadRef.value) fileUploadRef.value.clear();
}, { immediate: true });

onMounted(() => {
  assetStore.fetchAssets();
  loadHistory();
});
</script>

<style scoped>
/* STYLIZACJA TABELI I WIERZY */
.custom-results-table {
  cursor: pointer;
}

.file-cell-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.5rem;
  padding: 0.4rem 0;
}

.file-name-wrapper {
  display: flex;
  align-items: center;
  font-family: monospace;
  font-size: 0.85rem;
  color: var(--p-surface-600);
}

.thumbnail-wrapper {
  width: 100px;
  height: 60px;
  overflow: hidden;
  border-radius: 4px;
  border: 1px solid var(--p-surface-200);
  background: var(--p-surface-100);
}

.table-row-thumb {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

/* WIDOK SZCZEGÓŁÓW (DETAILS LAYOUT) */
.details-layout {
  display: flex;
  flex-direction: column;
  gap: 2rem;
  padding: 1rem;
  align-items: center; /* Centruje sekcje w osi Y */
}

.details-section {
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center; /* Centruje zawartość sekcji (np. nagłówek i siatkę) */
}

.main-image-wrapper {
  display: flex;
  justify-content: center;
  background: var(--p-surface-100);
  border-radius: 12px;
  overflow: hidden;
  border: 1px solid var(--p-surface-200);
  width: fit-content;
  max-width: 100%;
}

.main-result-img {
  max-width: 100%;
  max-height: 500px;
  object-fit: contain;
}

.section-title-small {
  margin: 0 0 1.5rem 0;
  font-size: 0.8rem;
  font-weight: 800;
  text-transform: uppercase;
  color: var(--p-surface-400);
  letter-spacing: 0.1rem;
  text-align: center;
}

.kv-grid {
  display: grid;
  /* auto-fit sprawia, że elementy nie rozciągają się niepotrzebnie przy małej ilości */
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 1rem;
  width: 100%;
  max-width: 900px; /* Ograniczenie szerokości dla czytelności */
  justify-content: center;
}

.kv-item {
  display: flex;
  justify-content: space-between;
  padding: 0.75rem;
  background: var(--p-surface-50);
  border: 1px solid var(--p-surface-100);
  border-radius: 8px;
}

.kv-key { font-weight: 600; color: var(--p-surface-700); }
.kv-value { color: var(--p-primary-color); font-family: monospace; font-weight: 700; }

.artifacts-grid {
  display: grid;
  /* Zmieniono na auto-fit + justify-content: center */
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 1.5rem;
  width: 100%;
  max-width: 1100px;
  justify-content: center; /* Kluczowe dla centrowania */
}

.artifact-card {
  border: 1px solid var(--p-surface-200);
  border-radius: 12px;
  overflow: hidden;
  background: white;
  box-shadow: 0 2px 4px rgba(0,0,0,0.05);
  display: flex;
  flex-direction: column;
  align-items: center;
  max-width: 400px; /* Zapobiega zbyt dużym kartom na szerokich ekranach */
  margin: 0 auto;   /* Centrowanie wewnątrz komórki grid */
  width: 100%;
}

.artifact-img {
  width: 100%;
  height: auto;
  display: block;
}

.artifact-label {
  width: 100%;
  padding: 0.75rem;
  margin: 0;
  text-align: center;
  font-weight: 600;
  font-size: 0.85rem;
  background: var(--p-surface-50);
  color: var(--p-surface-700);
}

/* GLOBALNE STYLE TABELI WYNIKÓW */
:deep(.p-datatable.p-datatable-gridlines .p-datatable-thead > tr > th) {
  text-align: center !important;
  justify-content: center !important;
  background-color: var(--p-surface-50) !important;
  color: var(--p-surface-900) !important;
  font-weight: 800 !important;
  text-transform: uppercase;
  font-size: 0.75rem;
  letter-spacing: 1px;
}

:deep(.p-datatable.p-datatable-gridlines .p-datatable-tbody > tr > td) {
  text-align: center !important;
  justify-content: center !important;
  padding: 0.75rem !important;
  font-size: 0.95rem !important;
}

/* PODSTAWOWE STYLE WIDOKU */
.model-view {
  max-width: 1200px;
  margin: 0 auto;
  animation: fadeIn 0.2s ease-out;
}

@keyframes fadeIn {
  from { opacity: 0; } to { opacity: 1; }
}

.main-grid {
  display: grid;
  grid-template-columns: 380px 1fr;
  gap: 2rem;
}

.status-actions {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.params-container {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  padding: 1rem;
  background: var(--p-surface-50);
  border: 1px solid var(--p-surface-200);
  border-radius: 12px;
}

.param-label { font-weight: 700; font-size: 0.85rem; }
.param-desc { font-size: 0.75rem; color: var(--p-surface-500); }

.action-panel {
  background: white;
  border: 1px solid var(--p-surface-200);
  border-radius: 12px;
  padding: 1.5rem;
}

.run-button { width: 100%; font-weight: 800; letter-spacing: 0.5px; }

.model-header { display: flex; justify-content: space-between; align-items: center; }
.title-section { display: flex; align-items: center; gap: 1rem; }
.model-icon { 
  font-size: 1.5rem; color: var(--p-primary-color); background: var(--p-primary-50);
  padding: 0.75rem; border-radius: 10px;
}
.model-name { margin: 0; font-size: 1.5rem; font-weight: 700; }

.font-mono { font-family: monospace; }
.font-bold { font-weight: bold; }
.text-primary { color: var(--p-primary-color); }
</style>