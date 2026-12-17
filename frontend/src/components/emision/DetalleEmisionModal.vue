<script setup>
import { ref, watch } from 'vue'
import api from '@/services/api'
import { useNotificacionStore } from '@/stores/notificacion'
import BaseModal from '@/components/ui/BaseModal.vue'
import BaseButton from '@/components/ui/BaseButton.vue'
import { Pencil, Ban, Save, X, AlertTriangle, Check, Plus, Trash2 } from 'lucide-vue-next'

const props = defineProps({
  show: Boolean,
  emision: { type: Object, default: null }
})

const emit = defineEmits(['close', 'actualizado'])
const notificacionStore = useNotificacionStore()

const modo = ref('ver')
const procesando = ref(false)
const error = ref(null)

const formEdit = ref({
  fecha_documento: '',
  asunto: '',
  destinatarios: [],
  descripcion_breve: ''
})

watch(() => props.emision, (nueva) => {
  if (nueva?.documento) {
    modo.value = 'ver'
    error.value = null
    formEdit.value = {
      fecha_documento: nueva.documento.fecha_documento,
      asunto: nueva.documento.asunto,
      // Clonamos el arreglo para no mutar la tabla antes de guardar
      destinatarios: JSON.parse(JSON.stringify(nueva.documento.destinatarios || [])),
      descripcion_breve: nueva.documento.descripcion_breve,
    }
  }
}, { immediate: true })

const agregarDestinatarioEdit = () => {
  formEdit.value.destinatarios.push({ nombre: '', cargo: '' })
}

const eliminarDestinatarioEdit = (idx) => {
  if (formEdit.value.destinatarios.length > 1) {
    formEdit.value.destinatarios.splice(idx, 1)
  }
}

const guardarEdicion = async () => {
  procesando.value = true
  error.value = null
  try {
    const { data } = await api.patch(`/emision/${props.emision.id}/`, formEdit.value)
    emit('actualizado', data)
    modo.value = 'ver'
    notificacionStore.toast(`Oficio ${data.documento.numero_documento} actualizado correctamente.`)
  } catch (err) {
    error.value = err.response?.data?.error || 'No se pudieron guardar los cambios.'
  } finally {
    procesando.value = false
  }
}

const confirmarCancelacion = async () => {
  procesando.value = true
  error.value = null
  try {
    const { data } = await api.post(`/emision/${props.emision.id}/cancelar/`)
    notificacionStore.limpiar()
    notificacionStore.toast(`Oficio ${data.documento.numero_documento} cancelado y folio liberado.`, 'info')
    emit('actualizado', data)
    emit('close')
  } catch (err) {
    error.value = err.response?.data?.error || 'No se pudo cancelar el documento.'
  } finally {
    procesando.value = false
  }
}
</script>


<template>
  <BaseModal 
    :show="show" 
    :title="emision ? `Folio: ${emision.documento.numero_documento}` : 'Detalle'" 
    @close="emit('close')"
  >
    <div v-if="emision" class="space-y-5 text-sm">
      
      <!-- Alerta de error -->
      <div v-if="error" class="p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700 font-medium">
        {{ error }}
      </div>

      <!-- MODO 1: VER DETALLE -->
      <div v-if="modo === 'ver'" class="space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-gray-100">
          <div>
            <span class="text-xs text-gray-400 uppercase block">Tipo de documento</span>
            <span class="font-semibold text-gray-800 uppercase">
              {{ emision.documento.tipo_documento?.tipo }}
            </span>
          </div>

          <div class="text-right">
            <span class="text-xs text-gray-400 uppercase block">Estado</span>
            <span 
              :class="[
                'inline-block px-2.5 py-0.5 text-xs font-semibold rounded-md uppercase',
                emision.documento.estado === 'Cancelado' ? 'bg-red-50 text-red-700 border border-red-200' :
                emision.documento.estado === 'Editado' ? 'bg-amber-50 text-amber-700 border border-amber-200' :
                'bg-emerald-50 text-emerald-700 border border-emerald-200'
              ]"
            >
              {{ emision.documento.estado }}
            </span>
          </div>
        </div>

        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <span class="text-xs text-gray-400 uppercase block">Fecha de emisión</span>
            <span class="font-medium text-gray-800">{{ emision.documento.fecha_documento }}</span>
          </div>
          <div>
            <span class="text-xs text-gray-400 uppercase block">Área emisora</span>
            <span class="font-medium text-gray-800 uppercase">{{ emision.emisor_nombre }}</span>
          </div>
        </div>

        <div>
          <span class="text-xs text-gray-400 uppercase block">Asunto</span>
          <p class="font-medium text-gray-800 uppercase mt-0.5">{{ emision.documento.asunto }}</p>
        </div>

        <!-- EN MODO VER: Destinatarios y Remitente -->
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div class="bg-gray-50 p-3.5 rounded-lg border border-gray-100 space-y-2.5">
            <span class="text-xs text-gray-400 uppercase block">
              {{ emision.documento.destinatarios?.length > 1 ? 'Destinatarios' : 'Destinatario' }}
            </span>
            <div v-for="(dest, idx) in emision.documento.destinatarios" :key="idx">
              <p class="font-semibold text-gray-800 uppercase leading-snug">{{ dest.nombre }}</p>
              <p class="text-xs text-gray-500 uppercase">{{ dest.cargo }}</p>
            </div>
          </div>

          <div class="bg-gray-50 p-3.5 rounded-lg border border-gray-100">
            <span class="text-xs text-gray-400 uppercase block">Remitente</span>
            <p class="font-semibold text-gray-800 uppercase mt-0.5">{{ emision.documento.nombre_remitente }}</p>
            <p class="text-xs text-gray-500 uppercase">{{ emision.documento.cargo_remitente }}</p>
          </div>
        </div>

        <div>
          <span class="text-xs text-gray-400 uppercase block">Descripción / Notas</span>
          <p class="text-gray-700 whitespace-pre-line mt-0.5">{{ emision.documento.descripcion_breve }}</p>
        </div>

        <div class="pt-2 border-t border-gray-100 flex justify-between text-xs text-gray-400">
          <span>Elaboró: <strong class="text-gray-600 uppercase">{{ emision.documento.nombre_remitente }}</strong></span>
          <span v-if="emision.fecha_cancelacion" class="text-red-600">
            Cancelado el: {{ emision.fecha_cancelacion }}
          </span>
        </div>
      </div>

      <!-- MODO 2: EDITAR DOCUMENTO -->
      <form v-else-if="modo === 'editar'" id="form-editar-emision" @submit.prevent="guardarEdicion" class="space-y-4">
        <div>
          <label class="block text-xs font-semibold text-gray-600 uppercase mb-1">Fecha de emisión</label>
          <input v-model="formEdit.fecha_documento" type="date" required class="input" />
        </div>

        <div>
          <label class="block text-xs font-semibold text-gray-600 uppercase mb-1">Asunto</label>
          <input v-model.trim="formEdit.asunto" type="text" required class="input uppercase" />
        </div>

        <!-- EN MODO EDITAR: Lista dinámica de destinatarios -->
        <div class="space-y-2">
          <div class="flex items-center justify-between">
            <label class="text-xs font-semibold text-gray-600 uppercase">Destinatarios</label>
            <button
              type="button"
              @click="agregarDestinatarioEdit"
              class="inline-flex items-center gap-1 text-xs font-semibold text-rose-900 hover:text-rose-950 cursor-pointer"
            >
              <Plus class="w-3.5 h-3.5" /> Agregar
            </button>
          </div>

          <div 
            v-for="(dest, idx) in formEdit.destinatarios" 
            :key="idx"
            class="flex flex-col sm:flex-row items-stretch sm:items-center gap-2"
          >
            <input v-model.trim="dest.nombre" type="text" required placeholder="Nombre" class="input flex-1 uppercase" />
            <input v-model.trim="dest.cargo" type="text" required placeholder="Cargo" class="input flex-1 uppercase" />
            <button
              v-if="formEdit.destinatarios.length > 1"
              type="button"
              @click="eliminarDestinatarioEdit(idx)"
              class="p-2 text-gray-400 hover:text-red-700 rounded-lg cursor-pointer shrink-0"
            >
              <Trash2 class="w-4 h-4" />
            </button>
          </div>
        </div>

        <div>
          <label class="block text-xs font-semibold text-gray-600 uppercase mb-1">Descripción breve</label>
          <textarea v-model.trim="formEdit.descripcion_breve" rows="3" required class="input"></textarea>
        </div>
      </form>

      <!-- MODO 3: CONFIRMACIÓN DE CANCELACIÓN -->
      <div v-else-if="modo === 'confirmar_cancelacion'" class="p-4 rounded-xl bg-red-50 border border-red-200 space-y-3">
        <div class="flex items-start gap-3">
          <AlertTriangle class="w-5 h-5 text-red-700 shrink-0 mt-0.5" />
          <div>
            <h4 class="font-semibold text-red-900">¿Cancelar este documento?</h4>
            <p class="text-xs text-red-800 mt-1 leading-relaxed">
              El oficio <strong>{{ emision.documento.numero_documento }}</strong> quedará marcado como <strong>Cancelado</strong> en el historial, pero su número de folio volverá a estar <strong>disponible</strong> para ser asignado automáticamente al siguiente registro.
            </p>
          </div>
        </div>
      </div>

    </div>

    <!-- Pie de botones dinámico según el modo -->
    <template #footer>
      <!-- Botones en Modo Ver -->
      <template v-if="modo === 'ver'">
        <BaseButton variant="secondary" @click="emit('close')">Cerrar</BaseButton>
        
        <!-- Solo permitir editar o cancelar si NO está cancelado -->
        <template v-if="emision?.documento?.estado !== 'Cancelado'">
          <BaseButton variant="secondary" @click="modo = 'editar'">
            <Pencil class="w-4 h-4" /> Editar
          </BaseButton>
          <BaseButton variant="danger" @click="modo = 'confirmar_cancelacion'">
            <Ban class="w-4 h-4" /> Cancelar oficio
          </BaseButton>
        </template>
      </template>

      <!-- Botones en Modo Editar -->
      <template v-else-if="modo === 'editar'">
        <BaseButton variant="secondary" @click="modo = 'ver'" :disabled="procesando">
          <X class="w-4 h-4" /> Descartar
        </BaseButton>
        <BaseButton type="submit" form="form-editar-emision" variant="primary" :loading="procesando">
          <Save class="w-4 h-4" /> Guardar cambios
        </BaseButton>
      </template>

      <!-- Botones en Modo Confirmar Cancelación -->
      <template v-else-if="modo === 'confirmar_cancelacion'">
        <BaseButton variant="secondary" @click="modo = 'ver'" :disabled="procesando">
          No, mantener
        </BaseButton>
        <BaseButton variant="danger" @click="confirmarCancelacion" :loading="procesando">
          <Check class="w-4 h-4" /> Sí, cancelar y liberar folio
        </BaseButton>
      </template>
    </template>
  </BaseModal>
</template>
