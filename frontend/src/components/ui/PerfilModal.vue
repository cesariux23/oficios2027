<script setup>
import { ref, watch } from 'vue'
import api from '@/services/api'
import { useAuthStore } from '@/stores/auth'
import { useNotificacionStore } from '@/stores/notificacion'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import { Save, Lock } from 'lucide-vue-next'

const props = defineProps({ show: Boolean })
const emit = defineEmits(['close'])

const authStore = useAuthStore()
const notificacionStore = useNotificacionStore()

const form = ref({
  first_name: '',
  last_name: '',
  password_actual: '',
  password_nueva: '',
  password_confirmar: ''
})

const guardando = ref(false)
const error = ref(null)

watch(() => props.show, (abierto) => {
  if (abierto && authStore.user) {
    error.value = null
    form.value = {
      first_name: authStore.user.first_name || '',
      last_name: authStore.user.last_name || '',
      password_actual: '',
      password_nueva: '',
      password_confirmar: ''
    }
  }
})

const guardarPerfil = async () => {
  error.value = null

  // Validar coincidencia si desea cambiar contraseña
  if (form.value.password_nueva || form.value.password_actual) {
    if (!form.value.password_actual) {
      error.value = 'Debes ingresar tu contraseña actual para cambiarla.'
      return
    }
    if (form.value.password_nueva !== form.value.password_confirmar) {
      error.value = 'La nueva contraseña y su confirmación no coinciden.'
      return
    }
  }

  guardando.value = true
  try {
    const { data } = await api.patch('/auth/perfil/', {
      first_name: form.value.first_name,
      last_name: form.value.last_name,
      password_actual: form.value.password_actual,
      password_nueva: form.value.password_nueva,
    })

    // Actualizar datos del usuario en Pinia y localStorage
    authStore.user.first_name = data.first_name
    authStore.user.last_name = data.last_name
    authStore.user.nombre_completo = data.nombre_completo
    localStorage.setItem('user_data', JSON.stringify(authStore.user))

    notificacionStore.toast('Perfil actualizado correctamente.')
    emit('close')
  } catch (err) {
    error.value = err.response?.data?.error || 'No se pudo actualizar el perfil.'
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <BaseModal :show="show" title="Mi perfil de usuario" maxWidth="max-w-lg" @close="emit('close')">
    <form id="form-perfil" @submit.prevent="guardarPerfil" class="space-y-4 text-sm">
      <div v-if="error" class="p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700 font-medium">
        {{ error }}
      </div>

      <!-- Datos Personales -->
      <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <div>
          <label class="block text-xs font-semibold text-gray-600 uppercase mb-1">Nombre(s) <span class="text-rose-700">*</span></label>
          <input v-model.trim="form.first_name" type="text" required class="input uppercase" />
        </div>
        <div>
          <label class="block text-xs font-semibold text-gray-600 uppercase mb-1">Apellidos <span class="text-rose-700">*</span></label>
          <input v-model.trim="form.last_name" type="text" required class="input uppercase" />
        </div>
      </div>

      <!-- Cambio opcional de contraseña -->
      <div class="pt-3 border-t border-gray-100 space-y-3">
        <div class="flex items-center gap-1.5 text-xs font-semibold text-gray-500 uppercase">
          <Lock class="w-3.5 h-3.5" />
          <span>Cambiar contraseña (opcional)</span>
        </div>

        <div>
          <label class="block text-xs font-medium text-gray-600 mb-1">Contraseña actual</label>
          <input v-model="form.password_actual" type="password" autocomplete="current-password" class="input" />
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-medium text-gray-600 mb-1">Nueva contraseña</label>
            <input v-model="form.password_nueva" type="password" autocomplete="new-password" class="input" />
          </div>
          <div>
            <label class="block text-xs font-medium text-gray-600 mb-1">Confirmar nueva</label>
            <input v-model="form.password_confirmar" type="password" autocomplete="new-password" class="input" />
          </div>
        </div>
      </div>
    </form>

    <template #footer>
      <BaseButton variant="secondary" @click="emit('close')" :disabled="guardando">Cancelar</BaseButton>
      <BaseButton type="submit" form="form-perfil" variant="primary" :loading="guardando">
        <Save class="w-4 h-4" /> Guardar cambios
      </BaseButton>
    </template>
  </BaseModal>
</template>
