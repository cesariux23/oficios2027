import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/services/api'
import router from '@/router'

export const useAuthStore = defineStore('auth', () => {
  const token = ref(localStorage.getItem('access_token') || null)
  const user = ref(JSON.parse(localStorage.getItem('user_data')) || null)

  const isAuthenticated = computed(() => !!token.value)

  async function login(credenciales) {
    // 1. Petición al endpoint de Django (ej. /api/auth/login/ o /api/token/)
    const { data } = await api.post('/auth/login/', credenciales)

    // 2. Guardar token y perfil (nombre, subdireccion, departamento, rol)
    token.value = data.access
    user.value = data.user

    localStorage.setItem('access_token', data.access)
    localStorage.setItem('refresh_token', data.refresh)
    localStorage.setItem('user_data', JSON.stringify(data.user))

    // 3. Redirigir al área de trabajo
    router.push('/emision')
  }

  function logout() {
    token.value = null
    user.value = null
    localStorage.removeItem('access_token')
    localStorage.removeItem('refresh_token')
    localStorage.removeItem('user_data')
    router.push('/login')
  }

  return { token, user, isAuthenticated, login, logout }
})
