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
      },
      {
        path: 'paquetes',
        name: 'paquetes',
        meta: { soloOficialia: true },
        component: () => import('@/views/Paquetes/Index.vue')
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

  // 1. Verificar sesión iniciada
  if (to.meta.requiresAuth && !authStore.isAuthenticated) {
    return { name: 'login' }
  }

  // 2. Verificar permiso de Oficialía en rutas marcadas con meta: { soloOficialia: true }
  if (to.meta.soloOficialia) {
    const depto = authStore.user?.departamento
    const siglas = depto?.siglas?.toUpperCase() || ''
    const nombre = depto?.nombre?.toUpperCase() || ''
    const esOficialia = siglas === 'DACD' || siglas === 'ACD' || nombre.includes('ARCHIVO Y CONTROL DOCUMENTAL')

    if (!esOficialia) {
      return { name: 'emision' }
    }
  }
})


export default router;
