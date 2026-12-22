<script setup>
import { computed, ref } from 'vue'
import { RouterLink, RouterView } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

import ToastContainer from '@/components/ui/ToastContainer.vue'

// datos de la sesión
const authStore = useAuthStore()

const user = computed(() => {
  return authStore.user ?? null
})

// Estructura de ejemplo para tus opciones dinámicas por rol
const menuItems = ref([
  { label: 'Emisión', to: '/emision' },
  { label: 'Seguimiento', to: '/seguimiento' },
  { label: 'Turnos', to: '/turno' },
  { label: 'Paquetería', to: '/paqueteria' },
  { label: 'Búsqueda', to: '/busqueda' },
])
</script>

<template>
  <div class="min-h-screen flex flex-col bg-gray-50 text-gray-800 print:min-h-0 print:block">
    
    <!-- Barra Superior Única (Logo + Título + Navegación + Usuario) -->
    <header class="bg-rose-900 text-white px-6 sticky top-0 z-10 h-14 print:hidden">
      <div class="max-w-7xl mx-auto flex justify-between items-center h-full">
        
        <!-- Izquierda: Identidad compacta + Menú -->
        <div class="flex items-center gap-8">
          <!-- Logo compacto + Título -->
          <div class="flex items-center gap-3">
            <img src="../assets/ivea_header.png" alt="IVEA" class="h-9 object-contain" />
            <div class="border-l border-gray-300 pl-3 leading-tight">
              <span class="font-bold tracking-wide text-sm block">DOCUMENTACIÓN</span>
            </div>
          </div>

          <!-- Opciones de Navegación -->
          <nav class="flex items-center gap-2 h-full text-sm">
            <RouterLink 
              v-for="item in menuItems" 
              :key="item.to"
              :to="item.to"
              class="py-4 px-2 border-b-4 border-transparent text-white/80 hover:text-white hover:border-amber-300/60 transition-colors"
              active-class="!border-amber-300 !text-white font-semibold !bg-rose-800"
            >
            {{ item.label }}
            </RouterLink>
          </nav>
        </div>

        <!-- Derecha: Usuario + Acciones -->
        <div class="flex items-center gap-5 text-sm">
          <span class="font-semibold uppercase text-xs hover:bg-gray-100 px-2.5 py-1 hover:rounded hover:text-gray-600">
            {{ user.nombre }}
          </span>
          <button type="button" class="font-medium cursor-pointer" @click="authStore.logout()">
            Salir
          </button>
        </div>

      </div>
    </header>

    <!-- Área de Trabajo (Gana mucho más espacio vertical) -->
    <main class="flex-1 px-6 py-6 print:bg-white print:p-0">
      <div class="max-w-7xl mx-auto">
        <RouterView />
      </div>
    </main>

    <!-- Footer minimalista en una sola línea -->
    <footer class="bg-gray-100 border-t border-gray-200 px-6 py-2 text-xs text-gray-400 print:hidden">
      <div class="max-w-7xl mx-auto flex flex-col sm:flex-row justify-between items-center gap-2">
        <p><b>Developed by:</b> IVEA • Tecnologías de la Información</p>
        <p>@cesariux23 • v2027.01</p>
      </div>
    </footer>
  </div>

  <ToastContainer />
</template>
