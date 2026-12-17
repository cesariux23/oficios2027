<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import api from '@/services/api'
import BaseButton from '@/components/ui/BaseButton.vue'
import BaseModal from '@/components/ui/BaseModal.vue'
import DocumentoForm from '@/components/documentos/DocumentoForm.vue'
import { ArrowLeft, Save } from 'lucide-vue-next'
import { useNotificacionStore } from '@/stores/notificacion'
const notificacionStore = useNotificacionStore()

const router = useRouter()
const authStore = useAuthStore()

// 1. Datos propios de la Emisión
const emision = ref({
  fecha_documento: new Date().toISOString().split('T')[0],
  serie_destino: null,
  tipo_documento_id: '',
  elaboro: authStore.user?.nombre_completo || authStore.user?.username || '',
  registro_multiple: false,
})


// 2. Datos propios del Documento (se pasan al componente hijo)
const documento = ref({
  asunto: '',
  descripcion_breve: '',
  ccp: '',
  destinatarios: [{ nombre: '', cargo: '' }]
})

// 1. Incluir 'responsable' en cada opción de opcionesEmision:
const opcionesEmision = computed(() => {
  const opciones = []
  const user = authStore.user
  if (!user) return opciones

  if (user.departamento) {
    opciones.push({
      label: user.departamento.nombre,
      serie_area_id: user.area.id,
      serie_departamento_id: user.departamento.id,
      responsable: user.departamento.responsable,
      es_propio: true
    })
  }
  if (user.area) {
    opciones.push({
      label: user.area.nombre,
      serie_area_id: user.area.id,
      serie_departamento_id: null,
      responsable: user.area.responsable,
      es_propio: !user.departamento
    })
  }
  if (user.direccion && user.area?.id !== user.direccion.id) {
    opciones.push({
      label: user.direccion.nombre,
      serie_area_id: user.direccion.id,
      serie_departamento_id: null,
      responsable: user.direccion.responsable,
      es_propio: false
    })
  }
  return opciones
})

// Al cargar opcionesEmision, selecciona la primera automáticamente
watch(opcionesEmision, (opciones) => {
  if (opciones.length > 0 && !emision.value.serie_destino) {
    emision.value.serie_destino = opciones[0]
  }
}, { immediate: true })

const tiposDocumento = ref([])
const guardando = ref(false)
const error = ref(null)

const adscripcion = computed(() => 
  authStore.user?.departamento?.nombre || authStore.user?.area?.nombre || ''
)

const elaboro = computed(() => 
  authStore.user?.nombre_completo || authStore.user?.username || ''
)

onMounted(async () => {
  try {
    const { data } = await api.get('/tipos-documento/')
    tiposDocumento.value = data
  } catch (e) {
    console.error(e)
  }
})


// 2. Autollenar remitente al seleccionar el área emisora
const remitenteOriginal = ref({ nombre: '', cargo: '' })
const mostrarModalResponsable = ref(false)

watch(() => emision.value.serie_destino, (destino) => {
  if (!destino) return
  const resp = destino.responsable
  const nombreCompleto = resp?.nombre?.trim().toUpperCase() || ''
  const cargo = resp?.cargo?.trim().toUpperCase() || ''

  documento.value.nombre_remitente = nombreCompleto
  documento.value.cargo_remitente = cargo
  remitenteOriginal.value = { nombre: nombreCompleto, cargo }
}, { immediate: true })


// 3. Validar cambio antes de enviar
const intentarGuardar = () => {
  const cambioNombre = documento.value.nombre_remitente.toUpperCase() !== remitenteOriginal.value.nombre
  const cambioCargo = documento.value.cargo_remitente.toUpperCase() !== remitenteOriginal.value.cargo

  // Solo pregunta si cambió el remitente y pertenece a su propia área/departamento
  if (emision.value.serie_destino?.es_propio && (cambioNombre || cambioCargo)) {
    mostrarModalResponsable.value = true
    return
  }

  ejecutarGuardado(false)
}

const ejecutarGuardado = async (actualizarResponsable = false) => {
  mostrarModalResponsable.value = false
  guardando.value = true
  error.value = null

  try {
    const { data } = await api.post('/emision/', {
      fecha_documento: emision.value.fecha_documento,
      tipo_documento_id: emision.value.tipo_documento_id,
      registro_multiple: emision.value.registro_multiple,
      serie_area_id: emision.value.serie_destino?.serie_area_id,
      serie_departamento_id: emision.value.serie_destino?.serie_departamento_id,
      area_id: authStore.user?.area?.id || null,
      departamento_id: authStore.user?.departamento?.id || null,
      actualizar_responsable: actualizarResponsable,
      ...documento.value,
      dependencia: 'IVEA',
      elaboro: emision.value.elaboro,
    })

    // Si actualizó el responsable, sincronizamos también el store local en Pinia
    if (actualizarResponsable) {
      // Y al actualizar el store local en ejecutarGuardado(true):
      const nuevoResp = {
        nombre: documento.value.nombre_remitente.toUpperCase(),
        cargo: documento.value.cargo_remitente.toUpperCase(),
        activo: true
      }
      if (authStore.user?.departamento) {
        authStore.user.departamento.responsable = nuevoResp
      } else if (authStore.user?.area) {
        authStore.user.area.responsable = nuevoResp
      }
      localStorage.setItem('user_data', JSON.stringify(authStore.user))
    }

    notificacionStore.mostrarRegistroExitoso(data)
    router.push('/emision')
  } catch (err) {
    error.value = err.response?.data?.error || 'Error al registrar la emisión.'
  } finally {
    guardando.value = false
  }
}

</script>

<template>
  <div class="max-w-7xl mx-auto space-y-5">
    
    <!-- Encabezado simple -->
    <div class="flex items-center justify-between">
      <div>
        <h2 class="text-2xl font-semibold text-gray-800">Registrar documento</h2>
        <p class="text-xs font-medium text-gray-500 uppercase">{{ adscripcion }}</p>
      </div>

      <BaseButton variant="secondary" @click="router.push('/emision')">
        <ArrowLeft class="w-4 h-4" /> Volver
      </BaseButton>
    </div>

    <form @submit.prevent="intentarGuardar" class="bg-white border border-gray-200 rounded-xl shadow-xs divide-y divide-gray-200">
      
      <!-- Sección A: Configuración de la Emisión -->
      <div class="p-6 bg-gray-50/70 space-y-4">
        <div v-if="error" class="p-3 rounded-lg bg-red-50 text-xs text-red-700 font-medium">
          {{ error }}
        </div>

        <div class="grid grid-cols-1 md:grid-cols-12 gap-4">
            <div class="md:col-span-3">
                <label class="block text-sm font-medium text-gray-700 mb-1">Fecha <span class="text-rose-700">*</span></label>
                <input v-model="emision.fecha_documento" type="date" required class="input" />
            </div>

            <div class="md:col-span-6">
                <label class="block text-sm font-medium text-gray-700 mb-1">Área que emite <span class="text-rose-700">*</span></label>
                <select v-model="emision.serie_destino" required class="input cursor-pointer">
                    <option value="" disabled>Seleccione...</option>
                    <option v-for="(op, idx) in opcionesEmision" :key="idx" :value="op">
                        {{ op.label }}
                    </option>
                </select>
            </div>

            <div class="md:col-span-3">
                <label class="block text-sm font-medium text-gray-700 mb-1">Tipo de documento <span class="text-rose-700">*</span></label>
                <select v-model="emision.tipo_documento_id" required class="input cursor-pointer">
                <option value="" disabled>Seleccione...</option>
                <option v-for="t in tiposDocumento" :key="t.id" :value="t.id">{{ t.tipo }}</option>
                </select>
            </div>
        </div>

        <!-- Checkbox compacto con explicación en una línea -->
        <label class="inline-flex items-center gap-2 text-xs text-gray-600 cursor-pointer pt-1">
          <input v-model="emision.registro_multiple" type="checkbox" class="rounded border-gray-300 text-rose-900 focus:ring-rose-900" />
          <span>
            <strong>Habilitar registro múltiple</strong>
            <span class="text-gray-400 ml-1">
              ({{ emision.registro_multiple ? 'Se registrará un documento por cada destinatario' : 'Se registrará un solo documento' }})
            </span>
          </span>
        </label>
      </div>

      <!-- Sección B: Componente Reutilizable de Documento -->
      <div class="p-6 space-y-5">
        <DocumentoForm v-model="documento" />

        <!-- Elaboró -->
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-1">
            Elaborado por
          </label>
          <input
            v-model.trim="emision.elaboro"
            type="text"
            maxlength="250"
            placeholder="Iniciales o nombre de la persona que elaboró el documento"
            class="input uppercase placeholder:normal-case"
          />
        </div>
      </div>

      <!-- Pie de acciones -->
      <div class="px-6 py-4 bg-gray-50 flex items-center justify-between">
        <span class="text-xs text-gray-400">* Campos obligatorios</span>
        <div class="flex gap-3">
          <BaseButton variant="secondary" @click="router.push('/emision')">Cancelar</BaseButton>
          <BaseButton type="submit" :loading="guardando">
            <Save class="w-4 h-4" /> Guardar
          </BaseButton>
        </div>
      </div>

    </form>
  </div>

  <BaseModal
    :show="mostrarModalResponsable"
    title="Cambio de titular detectado"
    maxWidth="max-w-md"
    @close="mostrarModalResponsable = false"
  >
    <p class="text-sm text-gray-600 leading-relaxed">
      Modificaste los datos del remitente a <strong class="text-gray-800 uppercase">{{ documento.nombre_remitente }}</strong>. 
      ¿Deseas actualizar también al responsable predeterminado de tu área para futuros documentos?
    </p>

    <template #footer>
      <BaseButton variant="secondary" @click="ejecutarGuardado(false)">
        Solo en este oficio
      </BaseButton>
      <BaseButton variant="primary" @click="ejecutarGuardado(true)">
        Sí, actualizar titular
      </BaseButton>
    </template>
  </BaseModal>
</template>
