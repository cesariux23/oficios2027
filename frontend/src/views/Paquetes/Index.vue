<script setup>
import { ref, computed, watch, onMounted, nextTick } from 'vue'
import api from '@/services/api'
import { useNotificacionStore } from '@/stores/notificacion'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import { Plus, Printer, Pencil, Trash2, Search, Check, AlertTriangle } from 'lucide-vue-next'

const notificacionStore = useNotificacionStore()

const hoyISO = new Date().toISOString().split('T')[0]
const obtenerFechaHoraActualLocal = () => {
  const ahora = new Date()
  ahora.setMinutes(ahora.getMinutes() - ahora.getTimezoneOffset())
  return ahora.toISOString().slice(0, 16)
}

// 1. Estado principal del día
const fechaSeleccionada = ref(hoyISO)
const paquetes = ref([])
const estructura = ref([]) // Áreas y departamentos desde /api/estructura-organizacional/
const cargando = ref(false)

// Filtros rápidos y selección
const busqueda = ref('')
const filtroArea = ref('')
const filtroImpreso = ref('todos') // 'todos' | 'pendientes'
const seleccionados = ref([]) // Array de IDs seleccionados

const cargarPaquetes = async () => {
  cargando.value = true
  seleccionados.value = []
  try {
    const { data } = await api.get('/paquetes/', {
      params: { fecha: fechaSeleccionada.value }
    })
    paquetes.value = data
  } catch (err) {
    console.error('Error al cargar paquetes:', err)
  } finally {
    cargando.value = false
  }
}

const cargarEstructura = async () => {
  try {
    const { data } = await api.get('/estructura-organizacional/')
    estructura.value = data
  } catch (err) {
    console.error('Error al cargar estructura:', err)
  }
}

watch(fechaSeleccionada, cargarPaquetes)
onMounted(() => {
  cargarEstructura()
  cargarPaquetes()
})

// Áreas únicas para el combo de áreas en el modal
const areasUnicas = computed(() => {
  const mapa = new Map()
  estructura.value.forEach(item => {
    if (item.departamento_id === null && !mapa.has(item.area_id)) {
      mapa.set(item.area_id, item.nombre)
    }
  })
  return Array.from(mapa, ([id, nombre]) => ({ id, nombre }))
})

// Lista filtrada en tabla
const paquetesFiltrados = computed(() => {
  return paquetes.value.filter(p => {
    if (filtroArea.value && p.area_destino !== filtroArea.value) return false
    if (filtroImpreso.value === 'pendientes' && p.impreso) return false

    const q = busqueda.value.trim().toLowerCase()
    if (!q) return true

    return (
      String(p.id).includes(q) ||
      p.remitente?.toLowerCase().includes(q) ||
      p.observaciones?.toLowerCase().includes(q) ||
      p.area_nombre?.toLowerCase().includes(q) ||
      p.departamento_nombre?.toLowerCase().includes(q)
    )
  })
})

// Checkbox seleccionar todos los visibles
const todosSeleccionados = computed({
  get: () => paquetesFiltrados.value.length > 0 && paquetesFiltrados.value.every(p => seleccionados.value.includes(p.id)),
  set: (val) => {
    seleccionados.value = val ? paquetesFiltrados.value.map(p => p.id) : []
  }
})

// 2. Modal de Registro / Edición
const mostrarModalForm = ref(false)
const editandoId = ref(null)
const guardando = ref(false)

const form = ref({
  fecha_recepcion: obtenerFechaHoraActualLocal(),
  area_destino: '',
  departamento_destino: null,
  remitente: '',
  tipo_paquete: 'SOBRE CERRADO',
  observaciones: '',
  guia_referencia: '',
  fecha_documento: ''
})

// Departamentos hijos del área seleccionada en el modal
const departamentosDelArea = computed(() => {
  if (!form.value.area_destino) return []
  return estructura.value.filter(
    item => item.area_id === form.value.area_destino && item.departamento_id !== null
  )
})

const abrirModalNuevo = () => {
  editandoId.value = null
  form.value = {
    fecha_recepcion: obtenerFechaHoraActualLocal(),
    area_destino: areasUnicas.value[0]?.id || '',
    departamento_destino: null,
    remitente: '',
    tipo_paquete: 'SOBRE CERRADO',
    observaciones: '',
    guia_referencia: '',
    fecha_documento: ''
  }
  mostrarModalForm.value = true
}

const abrirModalEditar = (p) => {
  editandoId.value = p.id
  form.value = {
    fecha_recepcion: p.fecha_recepcion ? p.fecha_recepcion.slice(0, 16) : obtenerFechaHoraActualLocal(),
    area_destino: p.area_destino,
    departamento_destino: p.departamento_destino || null,
    remitente: p.remitente,
    tipo_paquete: p.tipo_paquete,
    observaciones: p.observaciones,
    guia_referencia: p.guia_referencia === 'SIN GUÍA' ? '' : p.guia_referencia,
    fecha_documento: p.fecha_documento || ''
  }
  mostrarModalForm.value = true
}

const guardarPaquete = async () => {
  guardando.value = true
  try {
    if (editandoId.value) {
      const { data } = await api.patch(`/paquetes/${editandoId.value}/`, form.value)
      const idx = paquetes.value.findIndex(p => p.id === data.id)
      if (idx !== -1) paquetes.value[idx] = data
      notificacionStore.toast(`Paquete #${data.id} actualizado.`)
    } else {
      const { data } = await api.post('/paquetes/', form.value)
      // Si corresponde a la fecha visible, lo agregamos arriba al instante
      if (data.fecha_recepcion.startsWith(fechaSeleccionada.value)) {
        paquetes.value.unshift(data)
      }
      notificacionStore.toast(`Paquete #${data.id} registrado.`)
    }
    mostrarModalForm.value = false
  } catch (err) {
    notificacionStore.toast(err.response?.data?.error || 'Error al guardar paquete.', 'error')
  } finally {
    guardando.value = false
  }
}

// 3. Eliminar paquete
const paqueteAEliminar = ref(null)
const eliminando = ref(false)

const confirmarEliminar = async () => {
  if (!paqueteAEliminar.value) return
  eliminando.value = true
  try {
    await api.delete(`/paquetes/${paqueteAEliminar.value.id}/`)
    paquetes.value = paquetes.value.filter(p => p.id !== paqueteAEliminar.value.id)
    seleccionados.value = seleccionados.value.filter(id => id !== paqueteAEliminar.value.id)
    notificacionStore.toast('Paquete eliminado.', 'info')
    paqueteAEliminar.value = null
  } catch (err) {
    notificacionStore.toast('No se pudo eliminar el paquete.', 'error')
  } finally {
    eliminando.value = false
  }
}

// 4. Agrupación por Área/Departamento para Impresión Directa
const gruposParaImprimir = computed(() => {
  const elegidos = paquetes.value.filter(p => seleccionados.value.includes(p.id))
  const grupos = new Map()

  elegidos.forEach(p => {
    const clave = `${p.area_destino}-${p.departamento_destino || 0}`
    if (!grupos.has(clave)) {
      grupos.set(clave, {
        clave,
        area_nombre: p.area_nombre,
        departamento_nombre: p.departamento_nombre,
        items: []
      })
    }
    grupos.get(clave).items.push(p)
  })

  return Array.from(grupos.values())
})

const imprimirRecibos = async () => {
  if (seleccionados.value.length === 0) return

  // Esperamos a que Vue renderice el bloque oculto de impresión
  await nextTick()
  window.print()

  // Marcar como impresos en el backend y actualizar localmente
  try {
    await api.post('/paquetes/marcar-impresos/', { ids: seleccionados.value })
    paquetes.value.forEach(p => {
      if (seleccionados.value.includes(p.id)) p.impreso = true
    })
  } catch (err) {
    console.error('Error al marcar paquetes como impresos:', err)
  }
}

const formatearHora = (iso) => {
  if (!iso) return ''
  return new Date(iso).toLocaleTimeString('es-MX', { hour: '2-digit', minute: '2-digit', hour12: false }) + ' hrs.'
}

const formatearFechaLarga = (fechaStr) => {
  if (!fechaStr) return ''
  const [anio, mes, dia] = fechaStr.split('-')
  const meses = ['enero', 'febrero', 'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 'septiembre', 'octubre', 'noviembre', 'diciembre']
  return `${parseInt(dia, 10)} de ${meses[parseInt(mes, 10) - 1]} de ${anio}`
}
</script>
<template>
  <div>
    <!-- =================================================================== -->
    <!-- 1. INTERFAZ NORMAL EN PANTALLA (Se oculta completa al imprimir)      -->
    <!-- =================================================================== -->
    <div class="space-y-6 print:hidden">
      
      <!-- Encabezado con Selector de Día y Botón Registrar -->
      <div class="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h2 class="text-2xl font-semibold text-gray-800">Paquetes de correspondencia</h2>
          <p class="text-xs font-semibold text-gray-500 uppercase tracking-wide mt-0.5">
            Departamento de Archivo y Control Documental
          </p>
        </div>

        <div class="flex flex-wrap items-center gap-3">
          <input v-model="fechaSeleccionada" type="date" aria-label="Fecha de recepción" class="input !w-auto" />

          <BaseButton variant="primary" @click="abrirModalNuevo">
            <Plus class="w-4 h-4" />
            <span>Registrar paquete</span>
          </BaseButton>
        </div>
      </div>

      <!-- Barra de Acción Flotante / Contextual cuando hay paquetes seleccionados -->
      <div 
        v-if="seleccionados.length > 0" 
        class="p-3.5 rounded-xl bg-slate-100 border border-slate-300 flex flex-wrap items-center justify-between gap-3"
        >
        <div class="text-sm text-slate-800">
            <strong>{{ seleccionados.length }}</strong> 
            {{ seleccionados.length === 1 ? 'paquete seleccionado' : 'paquetes seleccionados' }}
            <span class="text-xs text-slate-500 ml-1">
            ({{ gruposParaImprimir.length }} {{ gruposParaImprimir.length === 1 ? 'recibo por área' : 'recibos por área' }})
            </span>
        </div>

        <div class="flex items-center gap-2">
          <BaseButton variant="secondary" @click="seleccionados = []">Limpiar selección</BaseButton>
          <BaseButton variant="primary" @click="imprimirRecibos">
            <Printer class="w-4 h-4" />
            <span>Imprimir {{ gruposParaImprimir.length > 1 ? 'recibos' : 'recibo' }}</span>
          </BaseButton>
        </div>
      </div>

      <!-- Tarjeta Principal de la Tabla -->
      <div class="bg-white border border-gray-200 rounded-xl shadow-xs overflow-hidden">
        
        <!-- Filtros rápidos -->
        <div class="p-3.5 bg-gray-50/70 border-b border-gray-200 flex flex-col lg:flex-row items-stretch lg:items-center justify-between gap-3">
          <div class="relative flex-1 max-w-md">
            <Search class="w-4 h-4 text-gray-400 absolute left-3 top-1/2 -translate-y-1/2" />
            <input
              v-model="busqueda"
              type="text"
              placeholder="Buscar por folio, remitente, área o contenido..."
              class="input !pl-9 !py-1.5"
            />
          </div>

          <div class="flex flex-wrap items-center gap-3">
            <select v-model="filtroArea" class="input !w-auto !py-1.5 cursor-pointer">
              <option value="">Todas las áreas destino</option>
              <option v-for="a in areasUnicas" :key="a.id" :value="a.id">{{ a.nombre }}</option>
            </select>

            <select v-model="filtroImpreso" class="input !w-auto !py-1.5 cursor-pointer">
              <option value="todos">Todos los paquetes</option>
              <option value="pendientes">Pendientes de recibo</option>
            </select>
          </div>
        </div>

        <!-- Tabla -->
        <div class="overflow-x-auto">
          <table class="w-full min-w-[900px] table-fixed text-left border-collapse">
            <thead>
              <tr class="bg-gray-50 border-b border-gray-200 text-xs font-semibold text-gray-500 uppercase tracking-wider">
                <th class="py-3.5 px-4 w-28">
                  <label class="inline-flex items-center gap-2 cursor-pointer">
                    <input type="checkbox" v-model="todosSeleccionados" class="rounded border-gray-300 text-rose-900 focus:ring-rose-900 accent-rose-900" />
                    <span>Folio</span>
                  </label>
                </th>
                <th class="py-3.5 px-4 w-72">Área Destino</th>
                <th class="py-3.5 px-4 w-56">Remitente</th>
                <th class="py-3.5 px-4">Detalles del Paquete</th>
                <th class="py-3.5 px-4 w-28 text-center">Acciones</th>
              </tr>
            </thead>

            <tbody class="divide-y divide-gray-100 text-sm">
              <tr v-if="cargando">
                <td colspan="5" class="py-10 text-center text-gray-500">Cargando paquetes...</td>
              </tr>

              <tr v-else-if="paquetesFiltrados.length === 0">
                <td colspan="5" class="py-12 text-center text-gray-500">
                  No hay paquetes registrados para esta fecha.
                </td>
              </tr>

              <tr 
                v-else
                v-for="p in paquetesFiltrados" 
                :key="p.id" 
                :class="[
                  'transition-colors',
                  seleccionados.includes(p.id) ? 'bg-slate-100/80' : 'hover:bg-gray-50/80'
                ]"
              >
                <!-- Folio + Checkbox -->
                <td class="py-3 px-4 align-top">
                  <label class="inline-flex items-center gap-2 font-semibold text-gray-900 cursor-pointer">
                    <input 
                      type="checkbox" 
                      :value="p.id" 
                      v-model="seleccionados" 
                      class="rounded border-gray-300 text-rose-900 focus:ring-rose-900 accent-rose-900" 
                    />
                    <span>{{ p.id }}</span>
                  </label>
                  <div v-if="p.impreso" class="mt-1">
                    <span class="px-1.5 py-0.2 text-[10px] font-medium rounded bg-emerald-50 text-emerald-700 border border-emerald-200">
                      IMPRESO
                    </span>
                  </div>
                </td>

                <!-- Área / Departamento Destino -->
                <td class="py-3 px-4 align-top">
                  <div class="font-semibold text-gray-800 uppercase leading-snug">
                    {{ p.departamento_nombre || p.area_nombre }}
                  </div>
                  <div v-if="p.departamento_nombre" class="text-xs text-gray-500 uppercase">
                    {{ p.area_nombre }}
                  </div>
                  <div class="text-[11px] text-gray-400 mt-0.5">
                    {{ formatearHora(p.fecha_recepcion) }}
                  </div>
                </td>

                <!-- Remitente -->
                <td class="py-3 px-4 align-top font-medium text-gray-700 uppercase">
                  {{ p.remitente }}
                </td>

                <!-- Detalles -->
                <td class="py-3 px-4 align-top break-words">
                  <div class="text-xs font-semibold text-gray-800 uppercase">
                    {{ p.guia_referencia }} • <span class="text-rose-900/80">{{ p.tipo_paquete }}</span>
                  </div>
                  <div class="text-xs text-gray-600 uppercase mt-0.5">
                    {{ p.observaciones }}
                  </div>
                </td>

                <!-- Acciones -->
                <td class="py-3 px-4 align-top">
                  <div class="flex items-center justify-center gap-1">
                    <button 
                      type="button" 
                      @click="abrirModalEditar(p)" 
                      title="Editar paquete"
                      class="p-1.5 text-gray-500 hover:text-amber-700 hover:bg-amber-50 rounded-lg cursor-pointer"
                    >
                      <Pencil class="w-4 h-4" />
                    </button>
                    <button 
                      type="button" 
                      @click="paqueteAEliminar = p" 
                      title="Eliminar paquete"
                      class="p-1.5 text-gray-500 hover:text-red-700 hover:bg-red-50 rounded-lg cursor-pointer"
                    >
                      <Trash2 class="w-4 h-4" />
                    </button>
                  </div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- MODAL DE REGISTRO / EDICIÓN DE PAQUETE -->
      <BaseModal
        :show="mostrarModalForm"
        :title="editandoId ? `Editar paquete #${editandoId}` : 'Registrar paquete recibido'"
        maxWidth="max-w-2xl"
        @close="mostrarModalForm = false"
      >
        <form id="form-paquete" @submit.prevent="guardarPaquete" class="space-y-4">
          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Fecha y hora de recepción <span class="text-rose-700">*</span></label>
              <input v-model="form.fecha_recepcion" type="datetime-local" required class="input" />
            </div>

            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Tipo de paquete <span class="text-rose-700">*</span></label>
              <select v-model="form.tipo_paquete" required class="input cursor-pointer">
                <option value="SOBRE CERRADO">SOBRE CERRADO</option>
                <option value="PAQUETE / CAJA">PAQUETE / CAJA</option>
                <option value="VALIJA">VALIJA</option>
                <option value="RECIBO DE SERVICIOS">RECIBO DE SERVICIOS</option>
                <option value="OTRO">OTRO</option>
              </select>
            </div>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Área destino <span class="text-rose-700">*</span></label>
              <select 
              <select
                v-model="form.area_destino"
                @change="form.departamento_destino = null"
                required
                class="input cursor-pointer"
              >
                <option value="" disabled>Seleccione área...</option>
                <option v-for="a in areasUnicas" :key="a.id" :value="a.id">{{ a.nombre }}</option>
              </select>
            </div>

            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">
                Departamento destino
              </label>
              <select v-model="form.departamento_destino" class="input cursor-pointer">
                <option :value="null">DIRECTO AL ÁREA / SUBDIRECCIÓN</option>
                <option v-for="d in departamentosDelArea" :key="d.departamento_id" :value="d.departamento_id">
                  {{ d.nombre }}
                </option>
              </select>
            </div>
          </div>

          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Remitente / Procedencia <span class="text-rose-700">*</span>
            </label>
            <input
              v-model.trim="form.remitente"
              type="text"
              required
              placeholder="Ej. C.Z. BOCA DEL RÍO, CFE, TELMEX..."
              class="input uppercase placeholder:normal-case"
            />
          </div>

          <div>
            <label class="block text-sm font-medium text-gray-700 mb-1">
              Observaciones / Contenido <span class="text-rose-700">*</span>
            </label>
            <input
              v-model.trim="form.observaciones"
              type="text"
              required
              placeholder="Atención a, contenido, descripción del sobre..."
              class="input uppercase placeholder:normal-case"
            />
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Guía / Referencia</label>
              <input
                v-model.trim="form.guia_referencia"
                type="text"
                placeholder="Opcional (por defecto: SIN GUÍA)"
                class="input uppercase placeholder:normal-case"
              />
            </div>

            <div>
              <label class="block text-sm font-medium text-gray-700 mb-1">Fecha del documento / paquete</label>
              <input v-model="form.fecha_documento" type="date" class="input" />
            </div>
          </div>
        </form>

        <template #footer>
          <BaseButton variant="secondary" @click="mostrarModalForm = false" :disabled="guardando">
            Cancelar
          </BaseButton>
          <BaseButton type="submit" form="form-paquete" variant="primary" :loading="guardando">
            <Check class="w-4 h-4" />
            <span>{{ editandoId ? 'Guardar cambios' : 'Registrar paquete' }}</span>
          </BaseButton>
        </template>
      </BaseModal>

      <!-- MODAL DE CONFIRMACIÓN DE ELIMINACIÓN -->
      <BaseModal
        :show="!!paqueteAEliminar"
        :title="`Eliminar paquete #${paqueteAEliminar?.id || ''}`"
        maxWidth="max-w-md"
        @close="paqueteAEliminar = null"
      >
        <div class="p-4 rounded-xl bg-red-50 border border-red-200 flex items-start gap-3">
          <AlertTriangle class="w-5 h-5 text-red-700 shrink-0 mt-0.5" />
          <p class="text-xs text-red-800 leading-relaxed">
            ¿Estás seguro de eliminar el paquete <strong>#{{ paqueteAEliminar?.id }}</strong> procedente de <strong>{{ paqueteAEliminar?.remitente }}</strong>?
          </p>
        </div>

        <template #footer>
          <BaseButton variant="secondary" @click="paqueteAEliminar = null" :disabled="eliminando">
            Cancelar
          </BaseButton>
          <BaseButton variant="danger" @click="confirmarEliminar" :loading="eliminando">
            Sí, eliminar
          </BaseButton>
        </template>
      </BaseModal>

    </div>

        <!-- =================================================================== -->
    <!-- 2. RECIBOS AGRUPADOS POR ÁREA (Homologado con Cédula de Turnos)     -->
    <!-- =================================================================== -->
    <div class="hidden print:block text-gray-900">
      <div
        v-for="(grupo, index) in gruposParaImprimir"
        :key="grupo.clave"
        :class="[
          'p-4',
          index < gruposParaImprimir.length - 1 ? 'print:break-after-page' : ''
        ]"
      >
        <!-- 1. Encabezado horizontal con logos a la izquierda y área a la derecha -->
        <div class="flex items-center justify-between border-b-2 border-gray-800 pb-3">
          <img
            src="@/assets/ivea.png"
            alt="Veracruz SEV IVEA"
            class="h-14 object-contain"
          />
          <div class="text-right leading-tight">
            <p class="text-xs font-bold uppercase tracking-wider text-gray-800">
              Dirección General
            </p>
            <p class="text-[11px] font-semibold uppercase text-gray-600">
              Departamento de Archivo y Control Documental
            </p>
            <p class="text-[11px] text-gray-500 mt-0.5">
              Relación de Entrega de Paquetería y Correspondencia
            </p>
          </div>
        </div>

        <!-- 2. Banda de Área Destino y Fecha (estilo caja Turnos) -->
        <div class="mt-4 grid grid-cols-12 border border-gray-800 text-xs">
          <div class="col-span-8 p-3 border-r border-gray-800 bg-gray-100">
            <span class="block text-[10px] font-semibold text-gray-500 uppercase">Área / Departamento Destino</span>
            <p class="text-sm font-bold uppercase text-gray-900 mt-0.5 leading-snug">
              {{ grupo.departamento_nombre || grupo.area_nombre }}
            </p>
            <p v-if="grupo.departamento_nombre" class="text-[11px] font-semibold uppercase text-gray-600">
              {{ grupo.area_nombre }}
            </p>
          </div>

          <div class="col-span-4 p-3 flex flex-col justify-center">
            <span class="block text-[10px] font-semibold text-gray-500 uppercase">Fecha de Entrega</span>
            <p class="font-bold uppercase text-gray-800 mt-0.5">
              {{ formatearFechaLarga(fechaSeleccionada) }}
            </p>
            <p class="text-[11px] text-gray-600 mt-0.5">
              Total: <strong>{{ grupo.items.length }}</strong> {{ grupo.items.length === 1 ? 'paquete' : 'paquetes' }}
            </p>
          </div>
        </div>

        <!-- 3. Tabla de paquetes con cabecera estilo Turnos -->
        <div class="mt-4 border border-gray-800">
          <div class="bg-gray-100 px-3.5 py-1 border-b border-gray-800 text-[11px] font-bold uppercase tracking-wider">
            Detalle de Paquetes Entregados
          </div>

          <table class="w-full border-collapse text-xs">
            <thead>
              <tr class="border-b border-gray-800 bg-gray-50 text-left text-[10px] font-bold uppercase text-gray-600">
                <th class="py-2 px-3 border-r border-gray-800 w-20">Folio</th>
                <th class="py-2 px-3 border-r border-gray-800 w-48">Remitente</th>
                <th class="py-2 px-3">Contenido / Referencia</th>
              </tr>
            </thead>
            <tbody class="divide-y divide-gray-300">
              <tr v-for="item in grupo.items" :key="item.id">
                <td class="py-2.5 px-3 border-r border-gray-800 font-bold align-top">
                  {{ item.id }}
                </td>
                <td class="py-2.5 px-3 border-r border-gray-800 font-semibold uppercase align-top">
                  {{ item.remitente }}
                </td>
                <td class="py-2.5 px-3 uppercase align-top leading-snug">
                  <div class="font-bold text-gray-900">
                    {{ item.guia_referencia }} • {{ item.tipo_paquete }}
                  </div>
                  <div class="text-gray-700 mt-0.5">{{ item.observaciones }}</div>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- 4. Recuadro de Acuse de Recibo idéntico al de Turnos -->
        <div class="mt-4 border border-gray-800">
          <div class="bg-gray-100 px-3.5 py-1 border-b border-gray-800 text-[11px] font-bold uppercase tracking-wider">
            Acuse de Recibo
          </div>

          <div class="p-3 grid grid-cols-12 gap-6 items-end min-h-32 text-xs">
            <div class="col-span-6 h-full flex items-end justify-center">
              <span class="text-[10px] text-gray-400 uppercase tracking-wider">
                [ Espacio para sello oficial ]
              </span>
            </div>

            <div class="col-span-6 text-center">
              <div class="border-t border-gray-800 pt-1.5 font-semibold uppercase text-gray-800">
                Firma y Nombre de Quien Recibe
              </div>
              <p class="text-[10px] text-gray-500 mt-0.5">Fecha y hora de recepción</p>
            </div>
          </div>
        </div>

      </div>
    </div>


  </div>
</template>
