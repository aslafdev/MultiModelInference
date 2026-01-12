<template>
  <div class="app-container">
    <Toast />
    <header class="top-bar">
      <div class="header-section">
        <Button 
          icon="pi pi-bars" 
          @click="sidebarVisible = true" 
          class="menu-trigger"
          aria-label="Otwórz menu"
        />
        <h1 class="logo-text">Synthetic Image Detector</h1>
      </div>
    </header>

    <AppSidebar v-model:visible="sidebarVisible" />

    <main class="main-content">
      <div class="view-container">
        <RouterView />
      </div>
    </main>
  </div>
</template>

<script setup>
import { ref, onMounted, onUnmounted } from 'vue';
import { RouterView } from 'vue-router';
import Button from 'primevue/button';
import Toast from 'primevue/toast';
import AppSidebar from './components/AppSidebar.vue';
import { useModelStore } from './stores/ModelStore';
import { sseManager } from '@/api/events';
import { useToast } from 'primevue/usetoast';


// Inicjalizacja sklepu i stanu widoczności menu
const modelStore = useModelStore();
const sidebarVisible = ref(false);
const toast = useToast(); // Inicjalizacja usługi

// Pobranie manifestów modeli z backendu przy starcie aplikacji
onMounted(async () => {
  // 1. Najpierw pobierz dane początkowe
  await modelStore.fetchInitialState();
  // 2. Potem otwórz strumień zmian
  sseManager.connect(toast);
});

onUnmounted(() => {
  sseManager.disconnect();
});
</script>

<style>
/* Globalne style i reset */
body {
  margin: 0;
  padding: 0;
  font-family: var(--p-font-family);
  background-color: var(--p-surface-50);
  color: var(--p-surface-900);
}

.app-container {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
}

/* Stylizacja paska górnego (Header) */
.top-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 1.5rem;
  height: 4rem;
  background-color: var(--p-surface-0);
  border-bottom: 1px solid var(--p-surface-200);
  position: sticky;
  top: 0;
  z-index: 100;
}

.header-section {
  display: flex;
  align-items: center;
  gap: 1rem;
}

.menu-trigger.p-button {
  background: transparent;
  border: none;
  color: var(--p-surface-600);
  width: 2.5rem;
  height: 2.5rem;
}

.logo-text {
  margin: 0;
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--p-primary-color);
  letter-spacing: -0.02rem;
}

/* Stylizacja głównego obszaru treści */
.main-content {
  flex: 1;
  padding: 2rem;
}

.view-container {
  max-width: 1200px; /* Nieco szerszy kontener dla wygody pracy */
  margin: 0 auto;
}
</style>