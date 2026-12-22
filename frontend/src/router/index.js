import { createRouter, createWebHistory } from 'vue-router';
import { useAuthStore } from '@/stores/auth';
import MainLayout from '../layouts/MainLayout.vue';
import IndexEmision from '../views/Emision/Index.vue';

const routes = [
  {
    path: '/',
    component: MainLayout,
    redirect: '/emision',
    children: [
      {
        path: 'emision/',
        name: 'emision',
         meta: { requiresAuth: true },
        component: IndexEmision,
        props: true, // Pasa el parámetro de la URL (ej: 'documentos') como prop al componente
      },
      {
        path: 'emision/registrar',
        name: 'emisionRegistrar',
        component: () => import('@/views/Emision/Registrar.vue'),
      },
      {
        path: 'busqueda',
        name: 'Busqueda',
        meta: { requiresAuth: true },
        component: () => import('../views/BusquedaView.vue'),
      },
      // turnos
      {
        path: 'turnos',
        name: 'turnos',
        meta: { soloOficialia: true },
        component: () => import('@/views/Turnos/Index.vue')
      },
      {
        path: 'turnos/registrar',
        name: 'turnos-registrar',
        meta: { soloOficialia: true },
        component: () => import('@/views/Turnos/Form.vue')
      },
      {
        path: 'turnos/:id/editar',
        name: 'turnos-editar',
        meta: { soloOficialia: true },
        component: () => import('@/views/Turnos/Form.vue')
      },
      {
        path: 'turnos/:id/imprimir',
        name: 'turnos-imprimir',
        meta: { soloOficialia: true },
        component: () => import('@/views/Turnos/Imprimir.vue')
      }
    ],
  },
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/LoginView.vue'),
  },
];

const router = createRouter({
  history: createWebHistory(),
  routes,
});

router.beforeEach((to) => {
  const authStore = useAuthStore()

  // Si la ruta requiere sesión y no hay token -> ir a Login
  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    return { name: 'login' }
  }

  // Si ya está logueado e intenta entrar a /login -> ir a Emisión
  if (to.name === 'login' && authStore.isAuthenticated) {
    return { name: 'emision' }
  }
})


export default router;
