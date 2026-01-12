<template>
  <Drawer v-model:visible="visible" header="Synthetic Detector" class="custom-drawer">
    <div class="sidebar-wrapper">
      
      <h3 class="section-title">Biblioteka</h3>
      <nav class="assets-nav">
        <div class="model-item" @click="goToAssets">
          <i class="pi pi-images"></i>
          <div class="model-text">
            <span class="name">Zasoby (Assets)</span>
            <span class="desc">Zbiory obrazów i paczki ZIP</span>
          </div>
        </div>
      </nav>

      <Divider />

      <h3 class="section-title">Modele Analizy</h3>
      <nav class="models-nav">
        <div v-if="modelStore.loading" class="loading-info">
          <i class="pi pi-spin pi-spinner"></i> Pobieranie...
        </div>

        <div 
          v-for="model in modelStore.manifests" 
          :key="model.model_id"
          class="model-item"
          :class="{ 'active-model': modelStore.selectedModelId === model.model_id }"
          @click="handleModelClick(model.model_id)"
        >
          <i class="pi pi-microchip"></i>
          <div class="model-text">
            <span class="name">{{ model.name }}</span>
            <span class="desc">{{ model.description }}</span>
          </div>
        </div>
      </nav>

    </div>

    <template #footer>
      <div class="sidebar-footer">
        <Badge value="v1.0" severity="secondary" />
        <span class="footer-note">Interface V0</span>
      </div>
    </template>
  </Drawer>
</template>

<script setup>
import { useRouter } from 'vue-router';
import Drawer from 'primevue/drawer';
import Badge from 'primevue/badge';
import Divider from 'primevue/divider';
import { useModelStore } from '@/stores/ModelStore';

const visible = defineModel('visible');
const modelStore = useModelStore();
const router = useRouter();

const handleModelClick = (modelId) => {
  router.push(`/model/${modelId}`);
  visible.value = false;
};

const goToAssets = () => {
  router.push('/assets');
  visible.value = false;
};
</script>

<style scoped>
.sidebar-wrapper {
  display: flex;
  flex-direction: column;
  padding: 0.5rem 0;
}

.section-title {
  font-size: 0.75rem;
  font-weight: 700;
  color: var(--p-surface-400);
  text-transform: uppercase;
  letter-spacing: 0.05rem;
  padding: 0 1rem 0.5rem 1rem;
  margin: 0;
}

.assets-nav, .models-nav {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.model-item {
  display: flex;
  align-items: center;
  gap: 1rem;
  padding: 0.75rem 1rem;
  cursor: pointer;
  border-radius: var(--p-content-border-radius);
  transition: all 0.2s ease;
}

.model-item i {
  font-size: 1.2rem;
  color: var(--p-surface-400);
}

.model-item:hover {
  background-color: var(--p-surface-100);
}

.model-item:hover i, .active-model i {
  color: var(--p-primary-color);
}

.active-model {
  background-color: var(--p-surface-200);
}

.model-text {
  display: flex;
  flex-direction: column;
}

.name {
  font-size: 0.95rem;
  font-weight: 600;
  color: var(--p-surface-800);
}

.desc {
  font-size: 0.8rem;
  color: var(--p-surface-500);
}

.sidebar-footer {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem;
  border-top: 1px solid var(--p-surface-border);
}

:deep(.p-drawer-header) {
  padding: 1.5rem 1rem 0.5rem 1rem;
}
</style>