<template>
  <div class="home-container">
    <Card class="welcome-card">
      <template #title>
        Witaj w Synthetic Image Detector
      </template>
      <template #content>
        <p class="description">
          To narzędzie pozwala na analizę obrazów pod kątem ich autentyczności 
          przy użyciu zaawansowanych modeli AI. 
        </p>
        <div class="instructions">
          <i class="pi pi-arrow-left"></i>
          <span>Wybierz model z menu bocznego, aby rozpocząć analizę.</span>
        </div>
      </template>
    </Card>
  </div>
</template>

<script setup>
import Card from 'primevue/card';
</script>

<style scoped>
.home-container {
  display: flex;
  justify-content: center;
  align-items: center;
  padding-top: 5rem;
}

.welcome-card {
  max-width: 500px;
  text-align: center;
}

.description {
  color: var(--p-surface-600);
  line-height: 1.6;
  margin-bottom: 2rem;
}

.instructions {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  color: var(--p-primary-color);
  font-weight: 600;
}
</style>