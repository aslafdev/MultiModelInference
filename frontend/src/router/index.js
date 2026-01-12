import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
// ModelView zaimportujemy dynamicznie (lazy loading), co jest lepszą praktyką
const ModelView = () => import('../views/ModelView.vue')

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
    routes: [
      {
        path: '/',
        name: 'home',
        component: HomeView
      },
      {
        path: '/assets',
        name: 'assets',
        component: () => import('../views/AssetsView.vue') // Nowy widok
      },
      {
        path: '/model/:id',
        name: 'model-details',
        component: ModelView,
        props: true 
      }
    ]
})

export default router