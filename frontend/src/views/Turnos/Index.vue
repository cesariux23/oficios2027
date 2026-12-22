<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import api from '@/services/api'
import { useNotificacionStore } from '@/stores/notificacion'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import { Search, Plus, Printer, Pencil, Ban, User, AlertCircle, AlertTriangle, Check } from 'lucide-vue-next'

const router = useRouter()
const notificacionStore = useNotificacionStore()

// 1. Periodo (Mes y Año 2025 -> Actual)
const hoy = new Date()
const anioActual = hoy.getFullYear()
const mesActual = hoy.getMonth() + 1

const mesSeleccionado = ref(mesActual)
const anioSeleccionado = ref(anioActual)

const meses = [
  { value: 1, label: 'Enero' },
  { value: 2, label: 'Febrero' },
  { value: 3, label: 'Marzo' },
  { value: 4, label: 'Abril' },
  { value: 5, label: 'Mayo' },
  { value: 6, label: 'Junio' },
  { value: 7, label: 'Julio' },
  { value: 8, label: 'Agosto' },
  { value: 9, label: 'Septiembre' },
  { value: 10, label: 'Octubre' },
  { value: 11, label: 'Noviembre' },
  { value: 12, label: 'Diciembre' }
]

const anios = computed(() => {
  const lista = []
  for (let y = 2025; y <= anioActual; y++) lista.push(y)
  return lista
})

const nombreMesActual = computed(() => {
  return meses.find(m => m.value === mesSeleccionado.value)?.label || ''
})

// 2. Estado y filtros locales
const turnos = ref([])
const cargando = ref(false)
const error = ref(null)

const busqueda = ref('')
const filtroEstado = ref('vigentes') // 'vigentes' | 'urgentes' | 'cancelados' | 'todos'

const cargarTurnos = async () => {
  cargando.value = true
  error.value = null
  try {
    const { data } = await api.get('/turnos/', {
      params: { mes: mesSeleccionado.value, anio: anioSeleccionado.value }
    })
    turnos.value = data
  } catch (err) {
    console.error('Error al cargar turnos:', err)
    error.value = 'No se pudo obtener el listado de turnos.'
  } finally {
    cargando.value = false
  }
}

watch([mesSeleccionado, anioSeleccionado], cargarTurnos)
onMounted(cargarTurnos)

const turnosFiltrados = computed(() => {
  return turnos.value.filter(t => {
    const doc = t.documento
    if (!doc) return false

    // Filtro por estado / prioridad
    if (filtroEstado.value === 'vigentes' && !t.activo) return false
    if (filtroEstado.value === 'urgentes' && (!t.activo || !t.urgente)) return false
    if (filtroEstado.value === 'cancelados' && t.activo) return false

    // Búsqueda rápida
    const q = busqueda.value.trim().toLowerCase()
    if (!q) return true

    return (
      t.folio_turno?.toLowerCase().includes(q) ||
      doc.numero_documento?.toLowerCase().includes(q) ||
      doc.asunto?.toLowerCase().includes(q) ||
      doc.nombre_remitente?.toLowerCase().includes(q) ||
      doc.dependencia?.toLowerCase().includes(q) ||
      doc.destinatarios?.some(d => d.nombre?.toLowerCase().includes(q))
    )
  })
})

// 3. Modal de Cancelación
const turnoACancelar = ref(null)
const cancelando = ref(false)

const abrirConfirmacionCancelar = (turno) => {
  turnoACancelar.value = turno
}

const confirmarCancelacion = async () => {
  if (!turnoACancelar.value) return
  cancelando.value = true
  try {
    const { data } = await api.post(`/turnos/${turnoACancelar.value.id}/cancelar/`)
    const idx = turnos.value.findIndex(t => t.id === data.id)
    if (idx !== -1) turnos.value[idx] = data

    notificacionStore.toast(`Turno ${data.folio_turno} cancelado y folio liberado.`, 'info')
    turnoACancelar.value = null
  } catch (err) {
    notificacionStore.toast(err.response?.data?.error || 'No se pudo cancelar el turno.', 'error')
  } finally {
    cancelando.value = false
  }
}

// Formatear fecha/hora ISO (2026-12-17T10:30:00 -> 17/dic/2026 10:30)
const formatearFechaHora = (isoStr) => {
  if (!isoStr) return ''
  const fecha = new Date(isoStr)
  return fecha.toLocaleString('es-MX', {
    day: '2-digit',
    month: 'short',
    year: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false
  })
}
</script>

<template>
  <div class="space-y-6">
    
    <!-- Encabezado y controles de periodo -->
    <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
      <div>
        <h2 class="text-2xl font-semibold text-gray-800">Turnos de correspondencia</h2>
        <p class="text-xs font-semibold text-gray-500 uppercase tracking-wide mt-0.5">
          Departamento de Archivo y Control Documental
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-3">
        <select v-model="mesSeleccionado" aria-label="Seleccionar mes" class="input !w-auto cursor-pointer">
          <option v-for="mes in meses" :key="mes.value" :value="mes.value">
            {{ mes.label }}
          </option>
        </select>

        <select v-model="anioSeleccionado" aria-label="Seleccionar año" class="input !w-auto cursor-pointer">
          <option v-for="anio in anios" :key="anio" :value="anio">
            {{ anio }}
          </option>
        </select>

        <RouterLink 
          to="/turnos/registrar"
          class="inline-flex items-center gap-1.5 bg-rose-900 hover:bg-rose-950 text-white text-sm font-medium px-4 py-2 rounded-lg shadow-xs transition-colors"
        >
          <Plus class="w-4 h-4" />
          <span>Registrar turno</span>
        </RouterLink>
      </div>
    </div>

    <!-- Tarjeta contenedora -->
    <div class="bg-white border border-gray-200 rounded-xl shadow-xs overflow-hidden">
      
      <!-- Barra de búsqueda y filtro -->
      <div class="p-3.5 bg-gray-50/70 border-b border-gray-200 flex flex-col lg:flex-row items-stretch lg:items-center justify-between gap-3">
        <div class="relative flex-1 max-w-md">
          <Search class="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            v-model="busqueda"
            type="text"
            placeholder="Buscar por folio, oficio recibido, asunto, remitente o destinatario..."
            class="input !pl-9 !py-1.5"
          />
        </div>

        <div class="flex items-center gap-3">
          <select v-model="filtroEstado" aria-label="Filtrar estado" class="input !w-auto !py-1.5 cursor-pointer">
            <option value="vigentes">Vigentes</option>
            <option value="urgentes">Solo urgentes</option>
            <option value="cancelados">Cancelados</option>
            <option value="todos">Todos</option>
          </select>

          <span class="text-xs text-gray-500 whitespace-nowrap">
            <strong>{{ turnosFiltrados.length }}</strong> de {{ turnos.length }}
          </span>
        </div>
      </div>

      <!-- Tabla -->
      <div class="overflow-x-auto">
        <table class="w-full min-w-[980px] table-fixed text-left border-collapse">
          <thead>
            <tr class="bg-gray-50 border-b border-gray-200 text-xs font-semibold text-gray-500 uppercase tracking-wider">
              <th class="py-3.5 px-4 w-56">Folio / Oficio recibido</th>
              <th class="py-3.5 px-4">Asunto / Remitente</th>
              <th class="py-3.5 px-4 w-72">Turnado a</th>
              <th class="py-3.5 px-4 w-44">Recepción</th>
              <th class="py-3.5 px-4 w-32 text-center">Acciones</th>
            </tr>
          </thead>

          <tbody class="divide-y divide-gray-100 text-sm">
            <tr v-if="cargando">
              <td colspan="5" class="py-10 text-center text-gray-500">
                Cargando turnos de {{ nombreMesActual }} {{ anioSeleccionado }}...
              </td>
            </tr>

            <tr v-else-if="error">
              <td colspan="5" class="py-10 text-center text-red-600">{{ error }}</td>
            </tr>

            <tr v-else-if="turnosFiltrados.length === 0">
              <td colspan="5" class="py-12 text-center text-gray-500">
                No hay turnos registrados con los filtros actuales.
              </td>
            </tr>

            <tr 
              v-else
              v-for="t in turnosFiltrados" 
              :key="t.id" 
              class="hover:bg-gray-50/80 transition-colors"
            >
              <!-- Columna 1: Folio Turno + Badges + Número de oficio recibido -->
              <td class="py-3 px-4 align-top">
                <div class="font-semibold text-gray-900">{{ t.folio_turno }}</div>
                
                <div class="flex flex-wrap items-center gap-1.5 mt-1">
                  <span 
                    v-if="t.urgente && t.activo" 
                    class="inline-flex items-center gap-0.5 px-1.5 py-0.2 text-[10px] font-bold rounded bg-red-600 text-white"
                  >
                    <AlertCircle class="w-2.5 h-2.5" /> URGENTE
                  </span>
                  <span 
                    v-if="!t.activo" 
                    class="px-1.5 py-0.2 text-[10px] font-semibold rounded bg-red-50 text-red-700 border border-red-200"
                  >
                    CANCELADO
                  </span>
                  <span 
                    v-else-if="t.documento.estado === 'Editado'" 
                    class="px-1.5 py-0.2 text-[10px] font-semibold rounded bg-amber-50 text-amber-700 border border-amber-200"
                  >
                    EDITADO
                  </span>
                </div>

                <div class="text-xs text-gray-500 uppercase mt-1.5 break-words">
                  <span class="text-gray-400">Ref:</span> {{ t.documento.numero_documento }}
                </div>
              </td>

              <!-- Columna 2: Asunto + Remitente -->
              <td class="py-3 px-4 align-top break-words">
                <div class="text-gray-800 font-medium uppercase leading-snug">
                  {{ t.documento.asunto }}
                </div>
                <div class="text-xs text-gray-500 uppercase mt-1">
                  De: <span class="font-medium text-gray-700">{{ t.documento.nombre_remitente }}</span>
                  <span v-if="t.documento.dependencia" class="text-rose-900/80 font-medium">
                    ({{ t.documento.dependencia }})
                  </span>
                </div>
              </td>

              <!-- Columna 3: Turnado a (Destinatarios) -->
              <td class="py-3 px-4 align-top">
                <div class="space-y-1.5">
                  <div 
                    v-for="(dest, idx) in t.documento.destinatarios" 
                    :key="idx"
                    class="flex items-start gap-1.5"
                  >
                    <User class="w-3.5 h-3.5 text-gray-400 mt-0.5 shrink-0" />
                    <div class="min-w-0">
                      <div class="font-medium text-gray-800 uppercase text-xs leading-snug">{{ dest.nombre }}</div>
                      <div v-if="dest.cargo" class="text-[11px] text-gray-500 uppercase leading-tight">{{ dest.cargo }}</div>
                    </div>
                  </div>
                </div>
              </td>

              <!-- Columna 4: Fecha recepción y límite -->
              <td class="py-3 px-4 align-top text-xs text-gray-600">
                <div>{{ formatearFechaHora(t.fecha_recepcion) }}</div>
                <div v-if="t.limite" class="mt-1 inline-block px-1.5 py-0.5 rounded bg-amber-50 text-amber-800 border border-amber-200 font-medium">
                  Límite: {{ t.limite }}
                </div>
              </td>

              <!-- Columna 5: Acciones (Imprimir, Editar, Cancelar) -->
              <td class="py-3 px-4 align-top">
                <div class="flex items-center justify-center gap-1">
                  <button 
                    type="button"
                    @click="router.push(`/turnos/${t.id}/imprimir`)"
                    title="Ver carátula / Imprimir"
                    class="p-1.5 text-gray-500 hover:text-rose-900 hover:bg-rose-50 rounded-lg transition-colors cursor-pointer"
                  >
                    <Printer class="w-4 h-4" />
                  </button>

                  <template v-if="t.activo">
                    <button 
                      type="button"
                      @click="router.push(`/turnos/${t.id}/editar`)"
                      title="Editar turno"
                      class="p-1.5 text-gray-500 hover:text-amber-700 hover:bg-amber-50 rounded-lg transition-colors cursor-pointer"
                    >
                      <Pencil class="w-4 h-4" />
                    </button>

                    <button 
                      type="button"
                      @click="abrirConfirmacionCancelar(t)"
                      title="Cancelar turno"
                      class="p-1.5 text-gray-500 hover:text-red-700 hover:bg-red-50 rounded-lg transition-colors cursor-pointer"
                    >
                      <Ban class="w-4 h-4" />
                    </button>
                  </template>
                </div>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Modal de confirmación de cancelación -->
    <BaseModal
      :show="!!turnoACancelar"
      :title="`Cancelar turno ${turnoACancelar?.folio_turno || ''}`"
      maxWidth="max-w-md"
      @close="turnoACancelar = null"
    >
      <div class="p-4 rounded-xl bg-red-50 border border-red-200 flex items-start gap-3">
        <AlertTriangle class="w-5 h-5 text-red-700 shrink-0 mt-0.5" />
        <p class="text-xs text-red-800 leading-relaxed">
          El turno <strong>{{ turnoACancelar?.folio_turno }}</strong> quedará marcado como <strong>Cancelado</strong> en el historial y su folio interno quedará <strong>disponible</strong> para el siguiente registro.
        </p>
      </div>

      <template #footer>
        <BaseButton variant="secondary" @click="turnoACancelar = null" :disabled="cancelando">
          No, mantener
        </BaseButton>
        <BaseButton variant="danger" @click="confirmarCancelacion" :loading="cancelando">
          <Check class="w-4 h-4" />
          <span>Sí, cancelar turno</span>
        </BaseButton>
      </template>
    </BaseModal>

  </div>
</template>


