<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import ToastContainer from '@/components/ui/ToastContainer.vue'
import { Send, GitPullRequestArrow, Inbox, Package, Search, UserCircle2, LogOut, Code } from 'lucide-vue-next'
import { ref } from 'vue'

import PerfilModal from '@/components/ui/PerfilModal.vue'
const mostrarModalPerfil = ref(false)

const router = useRouter()
const authStore = useAuthStore()

// Verifica si el usuario pertenece a Oficialía (Departamento de Archivo y Control Documental)
const esOficialia = computed(() => {
  const depto = authStore.user?.departamento
  if (!depto) return false

  const siglas = depto.siglas?.toUpperCase() || ''
  const nombre = depto.nombre?.toUpperCase() || ''

  return siglas === 'DACD' || siglas === 'ACD' || nombre.includes('ARCHIVO Y CONTROL DOCUMENTAL')
})

// Lista dinámica de opciones visibles en el menú
const menuItems = computed(() => {
  const items = [
    { label: 'Emisión', to: '/emision', icon: Send },
    //{ label: 'Seguimiento', to: '/seguimiento', icon: GitPullRequestArrow },
  ]

  if (esOficialia.value) {
    items.push(
      { label: 'Turnos', to: '/turnos', icon: Inbox },
      { label: 'Paquetería', to: '/paquetes', icon: Package }
    )
  }

  //items.push({ label: 'Búsqueda', to: '/busqueda', icon: Search })
  return items
})

const cerrarSesion = () => {
  authStore.logout()
  router.push('/login')
}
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
          <nav class="flex items-center gap-1 h-full text-sm">
            <RouterLink
              v-for="item in menuItems"
              :key="item.to"
              :to="item.to"
              :class="[
                'inline-flex items-center gap-2 py-4 px-3.5 border-b-4 transition-colors',
                $route.path.startsWith(item.to)
                  ? 'border-amber-300 text-white font-semibold bg-rose-800'
                  : 'border-transparent text-white/80 hover:text-white hover:border-amber-300/60 hover:bg-rose-950/30'
              ]"
            >
              <component :is="item.icon" class="w-4 h-4 opacity-90" />
              <span>{{ item.label }}</span>
            </RouterLink>
          </nav>
        </div>

        <!-- Derecha: Usuario + Acciones -->
        <div class="flex items-center gap-3 text-sm">
          <button
            type="button"
            @click="mostrarModalPerfil = true"
            title="Editar mi perfil y contraseña"
            class="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-rose-950/50 hover:bg-rose-800 border border-rose-800/60 text-white/95 transition-colors cursor-pointer"
          >
            <UserCircle2 class="w-4 h-4 text-amber-300 shrink-0" />
            <span class="font-medium text-xs uppercase tracking-wide">
              {{ authStore.user?.first_name || authStore.user?.nombre_completo || authStore.user?.username }}
            </span>
          </button>

          <button
            type="button"
            @click="cerrarSesion"
            title="Cerrar sesión"
            class="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium text-white/85 hover:text-white hover:bg-rose-800 transition-colors cursor-pointer"
          >
            <LogOut class="w-4 h-4" />
            <span>Salir</span>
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
        <p><a href="https://github.com/cesariux23/" target="_blank"><Code class="inline h-4 text-amber-600"></Code> @cesariux23</a> • v2027.01</p>
      </div>
    </footer>
  </div>

  <ToastContainer />
  <PerfilModal :show="mostrarModalPerfil" @close="mostrarModalPerfil = false" />
</template>
