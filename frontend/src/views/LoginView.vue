<script setup>
import { ref } from 'vue'
import { useAuthStore } from '@/stores/auth'

const authStore = useAuthStore()

// Ajusta los nombres de los campos según lo que espere tu endpoint de Django (ej. username o email)
const form = ref({
  username: '',
  password: ''
})

const mostrarPassword = ref(false)
const cargando = ref(false)
const error = ref(null)

const handleLogin = async () => {
  error.value = null
  cargando.value = true

  try {
    await authStore.login(form.value)
  } catch (err) {
    if (err.response?.status === 401) {
      error.value = 'Usuario o contraseña incorrectos. Verifica tus credenciales.'
    } else {
      error.value = 'No se pudo conectar con el servidor. Intenta nuevamente.'
    }
  } finally {
    cargando.value = false
  }
}
</script>

<template>
  <div class="min-h-screen flex flex-col text-gray-800 bg-gray-50">
    
    <main class="flex-1 flex flex-col items-center justify-center gap-2">
        <header class="mx-auto px-6">
            <img 
            src="@/assets/ivea.png" 
            alt="Gobierno de Veracruz - SEV - IVEA" 
            class="h-18 mx-auto mb-5 object-contain mix-blend-multiply" 
            />
            <div class="py-6 text-center uppercase">
                <h1 class="text-2xl font-semibold">Registro de documentación</h1>
                <h3 class="">Instituto Veracruzano de Educación para los Adultos</h3>
            </div>
        </header>
        
        
      <div class="w-full max-w-md bg-white border border-gray-200 border-t-4 border-t-rose-900 rounded-xl shadow-sm">
        <form @submit.prevent="handleLogin" class="p-8 space-y-5">
          <!-- Alerta de error -->
          <div 
            v-if="error" 
            class="p-3.5 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700 font-medium"
          >
            {{ error }}
          </div>

          <!-- Campo Usuario -->
          <div>
            <label for="username" class="block text-sm font-medium text-gray-700 mb-1.5">
              Usuario
            </label>
            <input 
              id="username"
              v-model.trim="form.username"
              type="text"
              required
              autocomplete="username"
              placeholder="Ingresa tu usuario"
              class="w-full px-3.5 py-2.5 text-sm bg-white border border-gray-300 rounded-lg text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-rose-900/30 focus:border-rose-900 transition-colors"
            />
          </div>

          <!-- Campo Contraseña -->
          <div>
            <label for="password" class="block text-sm font-medium text-gray-700 mb-1.5">
              Contraseña
            </label>
            <div class="relative">
              <input 
                id="password"
                v-model="form.password"
                :type="mostrarPassword ? 'text' : 'password'"
                required
                autocomplete="current-password"
                placeholder="Password"
                class="w-full px-3.5 py-2.5 pr-10 text-sm bg-white border border-gray-300 rounded-lg text-gray-900 placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-rose-900/30 focus:border-rose-900 transition-colors"
              />
              <!-- Botón para alternar visibilidad de contraseña -->
              <button 
                type="button"
                @click="mostrarPassword = !mostrarPassword"
                class="absolute inset-y-0 right-0 px-3 flex items-center text-gray-400 hover:text-gray-600 cursor-pointer"
                title="Mostrar u ocultar contraseña"
              >
                <svg v-if="!mostrarPassword" class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                  <path stroke-linecap="round" stroke-linejoin="round" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                </svg>
                <svg v-else class="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" stroke-width="2">
                  <path stroke-linecap="round" stroke-linejoin="round" d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l3.59 3.59m0 0A9.953 9.953 0 0112 5c4.478 0 8.268 2.943 9.543 7a10.025 10.025 0 01-4.132 5.411m0 0L21 21" />
                </svg>
              </button>
            </div>
          </div>

          <!-- Botón de envío -->
          <button 
            type="submit"
            :disabled="cargando"
            class="w-full py-2.5 px-4 bg-rose-900 hover:bg-rose-800 disabled:opacity-60 text-white text-sm font-semibold rounded-lg shadow-xs transition-colors cursor-pointer"
          >
            {{ cargando ? 'Verificando acceso...' : 'Iniciar sesión' }}
          </button>

        </form>
      </div>
    </main>
    
  <p class="text-xs text-gray-400 mt-6 text-center py-4">
    <b>Developed by</b>: IVEA • Tecnologías de la Información
  </p>
  </div>
</template>
