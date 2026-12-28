<script setup>
import { ref } from 'vue'
import api from '@/services/api'
import { X, Trash2 } from 'lucide-vue-next'

const props = defineProps({
  nombre: { type: String, default: '' },
  cargo: { type: String, default: '' },
  dependencia: { type: String, default: '' },
  placeholderNombre: { type: String, default: 'Nombre completo *' },
  placeholderCargo: { type: String, default: 'Cargo o puesto' },
  placeholderDependencia: { type: String, default: 'Departamento o Dependencia (opcional)' },
  required: { type: Boolean, default: true },
  mostrarEliminarFila: { type: Boolean, default: false },
  ocultarDependencia: { type: Boolean, default: false }, // <-- Bandera para ocultar el input
  dependenciaDefault: { type: String, default: '' }    // <-- Valor automático (ej. 'IVEA')
})

const emit = defineEmits([
  'update:nombre',
  'update:cargo',
  'update:dependencia',
  'seleccionar',
  'eliminarFila'
])

const sugerencias = ref([])
const mostrarDropdown = ref(false)
const indiceActivo = ref(-1)
let timerDebounce = null

// Consulta al backend con debounce (solo desde Nombre)
const buscarEnDirectorio = (texto) => {
  clearTimeout(timerDebounce)
  const q = texto?.trim() || ''

  if (q.length < 2) {
    sugerencias.value = []
    mostrarDropdown.value = false
    return
  }

  timerDebounce = setTimeout(async () => {
    try {
      const { data } = await api.get('/directorio/', { params: { q } })
      sugerencias.value = data
      mostrarDropdown.value = data.length > 0
      indiceActivo.value = -1
    } catch (err) {
      console.error('Error buscando en directorio:', err)
    }
  }, 250)
}

const onInputNombre = (e) => {
  const val = e.target.value
  emit('update:nombre', val)
  if (props.dependenciaDefault && !props.dependencia) {
    emit('update:dependencia', props.dependenciaDefault)
  }
  buscarEnDirectorio(val)
}

const onInputCargo = (e) => {
  emit('update:cargo', e.target.value)
}

const onInputDependencia = (e) => {
  emit('update:dependencia', e.target.value)
}

// Rellena los 3 campos al elegir una sugerencia
const seleccionarItem = (item) => {
  emit('update:nombre', item.nombre)
  emit('update:cargo', item.cargo || '')
  // Si hay dependenciaDefault (como 'IVEA'), la prioriza; si no, usa la del directorio
  emit('update:dependencia', props.dependenciaDefault || item.dependencia || '')
  emit('seleccionar', item)
  cerrarDropdown()
}

// Elimina contacto libre del directorio
const eliminarDelDirectorio = async (item) => {
  try {
    await api.delete(`/directorio/${item.id}/`)
    sugerencias.value = sugerencias.value.filter(s => s.id !== item.id)
    if (sugerencias.value.length === 0) {
      mostrarDropdown.value = false
    }
  } catch (err) {
    console.error('No se pudo eliminar del directorio:', err)
  }
}

const cerrarDropdown = () => {
  mostrarDropdown.value = false
  indiceActivo.value = -1
}

const onBlur = () => {
  setTimeout(cerrarDropdown, 180)
}

// Navegación con teclado
const onKeydown = (e) => {
  if (!mostrarDropdown.value) return

  if (e.key === 'ArrowDown') {
    e.preventDefault()
    indiceActivo.value = (indiceActivo.value + 1) % sugerencias.value.length
  } else if (e.key === 'ArrowUp') {
    e.preventDefault()
    indiceActivo.value = (indiceActivo.value - 1 + sugerencias.value.length) % sugerencias.value.length
  } else if (e.key === 'Enter' && indiceActivo.value >= 0) {
    e.preventDefault()
    seleccionarItem(sugerencias.value[indiceActivo.value])
  } else if (e.key === 'Escape') {
    cerrarDropdown()
  }
}
</script>

<template>
  <div class="relative">
    <div class="flex flex-col md:flex-row items-stretch md:items-center gap-2.5">
      <input
        :value="nombre"
        @input="onInputNombre"
        @keydown="onKeydown"
        @blur="onBlur"
        type="text"
        :required="required"
        autocomplete="off"
        :placeholder="placeholderNombre"
        class="input flex-[1.3] uppercase placeholder:normal-case"
      />

      <input
        :value="cargo"
        @input="onInputCargo"
        type="text"
        autocomplete="off"
        :placeholder="placeholderCargo"
        class="input flex-1 uppercase placeholder:normal-case"
      />

      <!-- Se oculta cuando ocultarDependencia es true -->
      <input
        v-if="!ocultarDependencia"
        :value="dependencia"
        @input="onInputDependencia"
        type="text"
        autocomplete="off"
        :placeholder="placeholderDependencia"
        class="input flex-1 uppercase placeholder:normal-case"
      />

      <button
        v-if="mostrarEliminarFila"
        type="button"
        @click="emit('eliminarFila')"
        title="Quitar fila"
        class="p-2 text-gray-400 hover:text-red-700 hover:bg-red-50 rounded-lg transition-colors cursor-pointer shrink-0 self-end md:self-auto"
      >
        <Trash2 class="w-4 h-4" />
      </button>
    </div>

    <!-- Lista flotante de coincidencias -->
    <ul
      v-if="mostrarDropdown"
      class="absolute left-0 right-0 z-30 mt-1 bg-white border border-gray-200 rounded-xl shadow-lg max-h-60 overflow-y-auto divide-y divide-gray-100"
    >
      <li
        v-for="(item, idx) in sugerencias"
        :key="item.id"
        @mousedown.prevent="seleccionarItem(item)"
        :class="[
          'px-3.5 py-2.5 flex items-center justify-between gap-3 cursor-pointer transition-colors',
          idx === indiceActivo ? 'bg-rose-50' : 'hover:bg-gray-50'
        ]"
      >
        <div class="min-w-0">
          <div class="text-sm font-medium text-gray-800 uppercase truncate">
            {{ item.nombre }}
          </div>
          <div v-if="item.cargo || item.dependencia" class="text-xs text-gray-500 uppercase truncate">
            <span>{{ item.cargo }}</span>
            <span v-if="item.cargo && item.dependencia"> • </span>
            <span v-if="item.dependencia" class="text-rose-900/75 font-medium">{{ item.dependencia }}</span>
          </div>
        </div>

        <div class="shrink-0 flex items-center">
          <span
            v-if="item.es_responsable"
            class="px-2 py-0.5 text-[10px] font-semibold uppercase rounded bg-gray-100 text-gray-500 border border-gray-200"
          >
            Titular
          </span>

          <button
            v-else
            type="button"
            @mousedown.stop.prevent="eliminarDelDirectorio(item)"
            title="Eliminar sugerencia del directorio"
            class="p-1 text-gray-400 hover:text-red-600 hover:bg-red-50 rounded-md transition-colors cursor-pointer"
          >
            <X class="w-3.5 h-3.5" />
          </button>
        </div>
      </li>
    </ul>
  </div>
</template>
