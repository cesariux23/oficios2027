<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/services/api'
import { useNotificacionStore } from '@/stores/notificacion'
import BaseButton from '@/components/ui/BaseButton.vue'
import ContactoDirectorioInput from '@/components/ui/ContactoDirectorioInput.vue'
import { ArrowLeft, Save, Plus, AlertCircle } from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()
const notificacionStore = useNotificacionStore()

// Detecta automáticamente si estamos en modo edición
const turnoId = computed(() => route.params.id || null)
const esEdicion = computed(() => !!turnoId.value)

// Fecha y hora local actual en formato YYYY-MM-DDTHH:mm para input datetime-local
const obtenerFechaHoraActualLocal = () => {
  const ahora = new Date()
  ahora.setMinutes(ahora.getMinutes() - ahora.getTimezoneOffset())
  return ahora.toISOString().slice(0, 16)
}

const hoyISO = new Date().toISOString().split('T')[0]

const form = ref({
  // Datos operativos del Turno
  fecha_recepcion: obtenerFechaHoraActualLocal(),
  indicacion: 'TOME LA ACCIÓN ADECUADA',
  limite: '',
  urgente: false,

  // Datos del Documento recibido
  tipo_documento_id: '',
  numero_documento: '',
  fecha_documento: hoyISO,
  asunto: '',
  nombre_remitente: '',
  cargo_remitente: '',
  dependencia: '',
  descripcion_breve: '',

  // Lista dinámica de destinatarios turnados
  destinatarios: [
    { nombre: '', cargo: '', dependencia: '' }
  ]
})

const folioTurnoActual = ref('')
const tiposDocumento = ref([])
const cargando = ref(false)
const guardando = ref(false)
const error = ref(null)

// Cargar catálogos y, si es edición, los datos del turno existente
onMounted(async () => {
  cargando.value = true
  try {
    const { data: tipos } = await api.get('/tipos-documento/')
    tiposDocumento.value = tipos

    if (esEdicion.value) {
      const { data: turno } = await api.get(`/turnos/${turnoId.value}/`)
      const doc = turno.documento

      folioTurnoActual.value = turno.folio_turno
      form.value = {
        fecha_recepcion: turno.fecha_recepcion ? turno.fecha_recepcion.slice(0, 16) : obtenerFechaHoraActualLocal(),
        indicacion: turno.indicacion || 'TOME LA ACCIÓN ADECUADA',
        limite: turno.limite || '',
        urgente: !!turno.urgente,

        tipo_documento_id: doc.tipo_documento?.id || '',
        numero_documento: doc.numero_documento || '',
        fecha_documento: doc.fecha_documento || hoyISO,
        asunto: doc.asunto || '',
        nombre_remitente: doc.nombre_remitente || '',
        cargo_remitente: doc.cargo_remitente || '',
        dependencia: doc.dependencia || '',
        descripcion_breve: doc.descripcion_breve || '',

        destinatarios: doc.destinatarios?.length
        ? doc.destinatarios.map(d => ({
            nombre: d.nombre || '',
            cargo: d.cargo || '',
            dependencia: d.dependencia || ''
            }))
        : [{ nombre: '', cargo: '', dependencia: '' }]
      }
    }
  } catch (err) {
    console.error('Error al inicializar formulario de turno:', err)
    error.value = 'No se pudo cargar la información del turno.'
  } finally {
    cargando.value = false
  }
})

const agregarDestinatario = () => {
  form.value.destinatarios.push({ nombre: '', cargo: '', dependencia: '' })
}

const eliminarDestinatario = (index) => {
  if (form.value.destinatarios.length > 1) {
    form.value.destinatarios.splice(index, 1)
  }
}

const guardarTurno = async () => {
  error.value = null

  const destinatariosValidos = form.value.destinatarios.filter(
    d => d.nombre.trim() !== ''
  )

  if (destinatariosValidos.length === 0) {
    error.value = 'Debes indicar al menos un destinatario a quien se turna el documento.'
    return
  }

  guardando.value = true

  try {
    const payload = {
      ...form.value,
      destinatarios: destinatariosValidos
    }

    if (esEdicion.value) {
      const { data } = await api.patch(`/turnos/${turnoId.value}/`, payload)
      notificacionStore.toast(`Turno ${data.folio_turno} actualizado correctamente.`)
      router.push(`/turnos/${data.id}/imprimir`)
    } else {
      const { data } = await api.post('/turnos/', payload)
      notificacionStore.toast(`Turno registrado con el folio ${data.folio_turno}.`)
      router.push(`/turnos/${data.id}/imprimir`)
    }
  } catch (err) {
    console.error('Error al guardar turno:', err)
    error.value = err.response?.data?.error || 'Ocurrió un error al guardar el turno.'
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <div class="max-w-5xl mx-auto space-y-5">
    
    <!-- Encabezado -->
    <div class="flex items-center justify-between">
      <div>
        <h2 class="text-xl font-semibold text-gray-800">
          {{ esEdicion ? `Editar turno ${folioTurnoActual}` : 'Registrar nuevo turno' }}
        </h2>
        <p class="text-xs font-medium text-gray-500 uppercase">
          Departamento de Archivo y Control Documental
        </p>
      </div>

      <BaseButton variant="secondary" @click="router.push('/turnos')">
        <ArrowLeft class="w-4 h-4" /> Volver al listado
      </BaseButton>
    </div>

    <!-- Estado de carga inicial en edición -->
    <div v-if="cargando" class="bg-white border border-gray-200 rounded-xl p-10 text-center text-sm text-gray-500">
      Cargando información...
    </div>

    <!-- Formulario -->
    <form v-else @submit.prevent="guardarTurno" class="bg-white border border-gray-200 rounded-xl shadow-xs divide-y divide-gray-200">
      
      <!-- SECCIÓN A: Control de Oficialía (Recepción y Turnado) -->
      <div class="p-6 bg-gray-50/70 space-y-4">
        <div v-if="error" class="p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700 font-medium">
          {{ error }}
        </div>

        <div class="grid grid-cols-1 md:grid-cols-12 gap-4 items-end">
          <div class="md:col-span-4">
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Fecha y hora de recepción <span class="text-rose-700">*</span>
            </label>
            <input v-model="form.fecha_recepcion" type="datetime-local" required class="input" />
          </div>

          <div class="md:col-span-5">
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Indicación <span class="text-rose-700">*</span>
            </label>
            <input 
              v-model.trim="form.indicacion" 
              type="text" 
              required 
              class="input uppercase" 
            />
          </div>

          <div class="md:col-span-3">
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Límite de trámite
            </label>
            <input v-model="form.limite" type="date" class="input" />
          </div>
        </div>

        <!-- Checkbox Urgente -->
        <label class="inline-flex items-center gap-2 text-xs text-gray-700 cursor-pointer pt-1 select-none">
          <input 
            v-model="form.urgente" 
            type="checkbox" 
            class="rounded border-gray-300 text-rose-900 focus:ring-rose-900 cursor-pointer" 
          />
          <span class="inline-flex items-center gap-1.5 font-semibold text-red-700">
            <AlertCircle class="w-3.5 h-3.5" /> Marcar como trámite URGENTE
          </span>
        </label>
      </div>

      <!-- SECCIÓN B: Datos del Documento Recibido -->
      <div class="p-6 space-y-5">
        <h3 class="text-xs font-semibold text-gray-400 uppercase tracking-wider">
          Datos del documento recibido
        </h3>

        <!-- Tipo, Número de oficio externo y Fecha del documento -->
        <div class="grid grid-cols-1 md:grid-cols-12 gap-4">
          <div class="md:col-span-3">
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Tipo de documento <span class="text-rose-700">*</span>
            </label>
            <select v-model="form.tipo_documento_id" required class="input cursor-pointer">
              <option value="" disabled>Seleccione...</option>
              <option v-for="t in tiposDocumento" :key="t.id" :value="t.id">
                {{ t.tipo }}
              </option>
            </select>
          </div>

          <div class="md:col-span-6">
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Número de documento recibido <span class="text-rose-700">*</span>
            </label>
            <input
              v-model.trim="form.numero_documento"
              type="text"
              required
              placeholder="Ej. SEV/SEMSyS/0412/2026"
              class="input uppercase placeholder:normal-case"
            />
          </div>

          <div class="md:col-span-3">
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Fecha del documento <span class="text-rose-700">*</span>
            </label>
            <input v-model="form.fecha_documento" type="date" required class="input" />
          </div>
        </div>

        <!-- Asunto -->
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-1">
            Asunto <span class="text-rose-700">*</span>
          </label>
          <input
            v-model.trim="form.asunto"
            type="text"
            required
            maxlength="250"
            placeholder="Extracto o asunto principal del oficio..."
            class="input uppercase placeholder:normal-case"
          />
        </div>

        <!-- Remitente (Quien envía) usando ContactoDirectorioInput -->
        <div class="space-y-1.5">
          <label class="block text-sm font-medium text-gray-700">
            Remitente (Quien envía) <span class="text-rose-700">*</span>
          </label>
          <ContactoDirectorioInput
            v-model:nombre="form.nombre_remitente"
            v-model:cargo="form.cargo_remitente"
            v-model:dependencia="form.dependencia"
            placeholder-nombre="Nombre del remitente *"
            placeholder-cargo="Cargo del remitente"
            placeholder-dependencia="Dependencia de procedencia"
          />
        </div>

        <!-- Turnado a (Destinatarios) usando ContactoDirectorioInput -->
        <div class="space-y-2.5 pt-2 border-t border-gray-100">
          <div class="flex items-center justify-between">
            <label class="text-sm font-medium text-gray-700">
              Turnado a (Destinatarios) <span class="text-rose-700">*</span>
            </label>
            <button
              type="button"
              @click="agregarDestinatario"
              class="inline-flex items-center gap-1 text-xs font-semibold text-rose-900 hover:text-rose-950 cursor-pointer"
            >
              <Plus class="w-3.5 h-3.5" /> Agregar destinatario
            </button>
          </div>

          <ContactoDirectorioInput
            v-for="(dest, index) in form.destinatarios"
            :key="index"
            v-model:nombre="dest.nombre"
            v-model:cargo="dest.cargo"
            v-model:dependencia="dest.dependencia"
            ocultar-dependencia
            dependencia-default="IVEA"
            :mostrar-eliminar-fila="form.destinatarios.length > 1"
            @eliminar-fila="eliminarDestinatario(index)"
            />

        </div>

        <!-- Descripción breve / Observaciones -->
        <div>
          <label class="block text-sm font-medium text-gray-700 mb-1">
            Descripción breve / Observaciones <span class="text-rose-700">*</span>
          </label>
          <textarea
            v-model.trim="form.descripcion_breve"
            rows="3"
            required
            placeholder="Detalles adicionales, anexos recibidos o notas..."
            class="input"
          ></textarea>
        </div>
      </div>

      <!-- Pie de acciones -->
      <div class="px-6 py-4 bg-gray-50 flex items-center justify-between">
        <span class="text-xs text-gray-400">* Campos obligatorios</span>
        <div class="flex gap-3">
          <BaseButton variant="secondary" @click="router.push('/turnos')" :disabled="guardando">
            Cancelar
          </BaseButton>
          <BaseButton type="submit" :loading="guardando">
            <Save class="w-4 h-4" />
            <span>{{ esEdicion ? 'Guardar cambios' : 'Registrar y ver carátula' }}</span>
          </BaseButton>
        </div>
      </div>

    </form>
  </div>
</template>

