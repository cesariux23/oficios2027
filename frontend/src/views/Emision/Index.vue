<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import api from '@/services/api'
import DetalleEmisionModal from '@/components/emision/DetalleEmisionModal.vue'
import { Search, User, FileText, Plus, Building2 } from 'lucide-vue-next'
import { onUnmounted } from 'vue'
import { useNotificacionStore } from '@/stores/notificacion'
import { CheckCircle2, X } from 'lucide-vue-next'

const authStore = useAuthStore()
const emisionSeleccionada = ref(null)
const mostrarModalDetalle = ref(false)
const notificacionStore = useNotificacionStore()

// Limpia la notificación si el usuario cambia de módulo
onUnmounted(() => {
  notificacionStore.limpiar()
})

// 1. Subtítulo dinámico de adscripción (Departamento o Área)
const adscripcionNombre = computed(() => {
  return authStore.user?.departamento?.nombre 
      || authStore.user?.area?.nombre 
      || 'Sin adscripción'
})

// 2. Configuración de Meses y Años (2025 -> Año actual)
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
  for (let y = 2025; y <= anioActual; y++) {
    lista.push(y)
  }
  return lista
})

const nombreMesActual = computed(() => {
  return meses.find(m => m.value === mesSeleccionado.value)?.label || ''
})

// 3. Consulta al endpoint /api/emisiones/
const emisiones = ref([])
const cargando = ref(false)
const error = ref(null)

const cargarEmisiones = async () => {
  cargando.value = true
  error.value = null

  try {
    // Extraemos los IDs desde el perfil guardado en Pinia
    const params = {
      mes: mesSeleccionado.value,
      anio: anioSeleccionado.value,
      area_id: authStore.user?.area?.id || null,
      departamento_id: authStore.user?.departamento?.id || null,
    }

    const { data } = await api.get('/emision/', { params })
    emisiones.value = data
  } catch (err) {
    console.error('Error al cargar emisiones:', err)
    error.value = 'No se pudo obtener el listado de documentos.'
  } finally {
    cargando.value = false
  }
}

watch([mesSeleccionado, anioSeleccionado], cargarEmisiones)
onMounted(cargarEmisiones)

// Formato de fecha (YYYY-MM-DD -> 04/diciembre/2026)
const formatearFecha = (fechaStr) => {
  if (!fechaStr) return ''
  const [anio, mes, dia] = fechaStr.split('-')
  const nombreMes = meses[parseInt(mes, 10) - 1]?.label.toLowerCase()
  return `${dia}/${nombreMes}/${anio}`
}

const abrirDetalle = (item) => {
  emisionSeleccionada.value = item
  mostrarModalDetalle.value = true
}

const onEmisionActualizada = (emisionActualizada) => {
  // Actualiza la fila en la tabla sin tener que recargar toda la API
  const idx = emisiones.value.findIndex(e => e.id === emisionActualizada.id)
  if (idx !== -1) {
    emisiones.value[idx] = emisionActualizada
  }
  emisionSeleccionada.value = emisionActualizada
}

 //busquedas
 // 1. Estados para filtro por tipo y búsqueda rápida
const busqueda = ref('')
const filtroTipoDoc = ref('')
const filtroEstado = ref('vigentes') // 'vigentes' | 'cancelados' | 'todos'

// Extrae dinámicamente los tipos de documento presentes en los resultados del mes
const tiposDisponibles = computed(() => {
  const mapa = new Map()
  emisiones.value.forEach(item => {
    const tipo = item.documento?.tipo_documento
    if (tipo && !mapa.has(tipo.id)) {
      mapa.set(tipo.id, tipo.tipo)
    }
  })
  return Array.from(mapa, ([id, nombre]) => ({ id, nombre }))
})

// Lista final filtrada en tiempo real
const emisionesFiltradas = computed(() => {
  return emisiones.value.filter(item => {
    const doc = item.documento
    if (!doc) return false

    // Filtro por tipo de documento
    if (filtroTipoDoc.value && doc.tipo_documento?.id !== filtroTipoDoc.value) {
      return false
    }

    // 1. Filtro por Estado (Por defecto: != 'Cancelado')
    if (filtroEstado.value === 'vigentes' && doc.estado === 'Cancelado') {
      return false
    }
    if (filtroEstado.value === 'cancelados' && doc.estado !== 'Cancelado') {
      return false
    }

    // Búsqueda rápida (folio, asunto, destinatario o área que emite)
    const q = busqueda.value.trim().toLowerCase()
    if (!q) return true

    return (
      doc.numero_documento?.toLowerCase().includes(q) ||
      doc.asunto?.toLowerCase().includes(q) ||
      item.emisor_nombre?.toLowerCase().includes(q) ||
      doc.destinatarios?.some(
        d => d.nombre?.toLowerCase().includes(q) || d.cargo?.toLowerCase().includes(q)
      )
    )
  })
})

// Limpia el filtro de tipo al cambiar de mes o año
watch([mesSeleccionado, anioSeleccionado], () => {
  filtroTipoDoc.value = ''
  cargarEmisiones()
})
</script>

<template>
  <div class="space-y-6">
    <!-- Banner de confirmación de folio recién asignado -->
    <div 
      v-if="notificacionStore.mensaje" 
      class="p-4 rounded-xl bg-emerald-50 border border-emerald-200 flex items-center justify-between gap-4 shadow-xs"
    >
      <div class="flex items-center gap-3 text-emerald-900">
        <CheckCircle2 class="w-5 h-5 text-emerald-600 shrink-0" />
        <div class="text-sm">
          <span>{{ notificacionStore.mensaje }}</span>
          <span 
            v-for="folio in notificacionStore.folios" 
            :key="folio"
            class="ml-2 inline-block px-2.5 py-0.5 bg-white border border-emerald-300 rounded-md font-bold text-emerald-950 tracking-wide"
          >
            {{ folio }}
          </span>
        </div>
      </div>

      <button 
        type="button" 
        @click="notificacionStore.limpiar()" 
        class="p-1 text-emerald-600 hover:text-emerald-900 rounded-lg cursor-pointer"
      >
        <X class="w-4 h-4" />
      </button>
    </div>
    
    <!-- Encabezado + Filtros -->
    <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
      <div>
        <h2 class="text-2xl font-semibold text-gray-800">Documentos emitidos</h2>
        <p class="text-xs font-semibold text-gray-500 uppercase tracking-wide mt-0.5">
          {{ adscripcionNombre }}
        </p>
      </div>

      <div class="flex flex-wrap items-center gap-3">
        <select 
          v-model="mesSeleccionado"
          aria-label="Seleccionar mes"
          class="bg-white border border-gray-300 text-gray-700 text-sm rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-rose-900/30 focus:border-rose-900 cursor-pointer"
        >
          <option v-for="mes in meses" :key="mes.value" :value="mes.value">
            {{ mes.label }}
          </option>
        </select>

        <select 
          v-model="anioSeleccionado"
          aria-label="Seleccionar año"
          class="bg-white border border-gray-300 text-gray-700 text-sm rounded-lg px-3 py-2 focus:outline-none focus:ring-2 focus:ring-rose-900/30 focus:border-rose-900 cursor-pointer"
        >
          <option v-for="anio in anios" :key="anio" :value="anio">
            {{ anio }}
          </option>
        </select>

        <RouterLink 
          to="/emision/registrar"
          class="inline-flex items-center gap-1.5 bg-rose-900 hover:bg-rose-950 text-white text-sm font-medium px-4 py-2 rounded-lg shadow-xs transition-colors"
        >
          <Plus class="w-4 h-4" />
          <span>Registrar</span>
        </RouterLink>
      </div>
    </div>

    <!-- Tabla de resultados -->
    <div class="bg-white border border-gray-200 rounded-xl shadow-xs overflow-hidden">
      <div class="p-3.5 bg-gray-50/70 border-b border-gray-200 flex flex-col lg:flex-row items-stretch lg:items-center justify-between gap-3">
        <!-- Búsqueda rápida -->
        <div class="relative flex-1 max-w-md">
          <Search class="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            v-model="busqueda"
            type="text"
            placeholder="Buscar por folio, asunto, destinatario o área..."
            class="input !pl-9 !py-1.5"
          />
        </div>

        <!-- Controles de filtro a la derecha -->
        <div class="flex flex-wrap items-center gap-3">
          <!-- Combo Estado -->
          <select v-model="filtroEstado" aria-label="Filtrar por estado" class="input !w-auto !py-1.5 cursor-pointer">
            <option value="vigentes">Vigentes</option>
            <option value="cancelados">Cancelados</option>
            <option value="todos">Todos los estados</option>
          </select>

          <!-- Combo Tipo de documento -->
          <select v-model="filtroTipoDoc" aria-label="Filtrar por tipo" class="input !w-auto !py-1.5 cursor-pointer">
            <option value="">Todos los tipos</option>
            <option v-for="t in tiposDisponibles" :key="t.id" :value="t.id">
              {{ t.nombre }}
            </option>
          </select>

          <!-- Contador -->
          <span class="text-xs text-gray-500 whitespace-nowrap">
            <strong>{{ emisionesFiltradas.length }}</strong> de {{ emisiones.length }}
          </span>
        </div>
      </div>


      <div class="overflow-x-auto">
        <table class="w-full table-fixed text-left border-collapse">
          <thead>
            <tr class="bg-gray-50 border-b border-gray-200 text-xs font-semibold text-gray-500 uppercase tracking-wider">
              <th class="py-3.5 px-5 w-56">Número de Documento</th>
              <th class="py-3.5 px-5">Asunto</th>
              <th class="py-3.5 px-5 w-72">Destinatario</th>
              <th class="py-3.5 px-5 w-40">Fecha</th>
              <th class="py-3.5 px-5 w-24 text-center">Acciones</th>
            </tr>
          </thead>

          <tbody class="divide-y divide-gray-100 text-sm">
            <tr v-if="cargando">
              <td colspan="5" class="py-10 text-center text-gray-500">
                Cargando documentos de {{ nombreMesActual }} {{ anioSeleccionado }}...
              </td>
            </tr>

            <tr v-else-if="error">
              <td colspan="5" class="py-10 text-center text-red-600">
                {{ error }}
              </td>
            </tr>

            <tr v-else-if="emisiones.length === 0">
              <td colspan="5" class="py-12 text-center text-gray-500">
                No hay documentos emitidos en <span class="font-medium text-gray-700">{{ nombreMesActual }} {{ anioSeleccionado }}</span>.
              </td>
            </tr>

            <tr 
              v-for="item in emisionesFiltradas"
              class="hover:bg-gray-50/80 transition-colors"
              :key="item.id" 
            >
              <!-- Columna 1: Número de oficio + Tipo + Estado + Área que emite -->
              <td 
                :class="[
                  'py-3 px-4 align-top border-l-4 transition-colors',
                  item.activo && notificacionStore.folios.includes(item.documento.numero_documento)
                    ? 'border-l-emerald-600'
                    : 'border-l-transparent'
                ]"
              >
                <div class="font-semibold text-gray-900">{{ item.documento.numero_documento }}</div>
                
                <div class="flex flex-wrap items-center gap-1.5 mt-0.5">
                  <span class="text-xs text-gray-500 uppercase">
                    {{ item.documento.tipo_documento?.tipo }}
                  </span>
                  <span
                    v-if="item.documento.estado != 'Registrado'"
                    :class="[
                      'inline-block px-2.5 py-0.5 text-[11px] font-semibold rounded-md uppercase',
                      item.documento.estado === 'Cancelado' ? 'bg-red-50 text-red-700 border border-red-200' :
                      item.documento.estado === 'Editado' ? 'bg-amber-50 text-amber-700 border border-amber-200' :
                      'bg-emerald-50 text-emerald-700 border border-emerald-200'
                    ]"
                  >
                    {{ item.documento.estado }}
                  </span>
                </div>

                <!-- Área / Departamento que emite -->
                <div
                  v-if="!authStore.user?.departamento && item.departamento_id"
                  class="flex items-start gap-1 text-[11px] font-medium text-rose-900/80 uppercase mt-1.5 leading-tight"
                >
                  <Building2 class="w-3.5 h-3.5 shrink-0 mt-0.2 opacity-75" />
                  <span>{{ item.emisor_nombre }}</span>
                </div>
              </td>

              <td class="py-4 px-5 align-top text-gray-700 uppercase leading-relaxed">
                {{ item.documento.asunto }}
              </td>

              <td class="py-3 px-4 align-top">
                <div class="space-y-2">
                  <div 
                    v-for="(dest, idx) in item.documento.destinatarios" 
                    :key="idx"
                    class="flex items-start gap-2"
                  >
                    <User class="w-4 h-4 text-gray-400 mt-0.5 shrink-0" />
                    <div>
                      <div class="font-medium text-gray-800 uppercase leading-snug">{{ dest.nombre }}</div>
                      <div class="text-xs text-gray-500 uppercase mt-0.5 leading-snug">{{ dest.cargo }} <span v-if="dest.dependencia">• {{ dest.dependencia }}</span></div>
                    </div>
                  </div>
                </div>
              </td>

              <td class="py-4 px-5 align-top text-gray-600 whitespace-nowrap">
                {{ formatearFecha(item.documento.fecha_documento) }}
              </td>

              <td class="py-4 px-5 align-top text-center">
                <button 
                  type="button"
                  @click="abrirDetalle(item)"
                  title="Ver detalles"
                  class="p-2 text-gray-500 hover:text-rose-900 hover:bg-rose-50 rounded-lg transition-colors cursor-pointer"
                >
                  <FileText class="w-5 h-5 mx-auto" />
                </button> 
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>

  <DetalleEmisionModal
    :show="mostrarModalDetalle"
    :emision="emisionSeleccionada"
    @close="mostrarModalDetalle = false"
    @actualizado="onEmisionActualizada"
  /> 
</template>
