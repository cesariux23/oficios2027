<script setup>
import { Plus, Trash2 } from 'lucide-vue-next'

// En Vue 3.4+, defineModel conecta directamente con el objeto del padre
const doc = defineModel({ required: true })

defineProps({
  elaboro: { type: String, default: '' }
})

const agregarDestinatario = () => {
  doc.value.destinatarios.push({ nombre: '', cargo: '' })
}

const eliminarDestinatario = (index) => {
  if (doc.value.destinatarios.length > 1) {
    doc.value.destinatarios.splice(index, 1)
  }
}
</script>

<template>
  <div class="space-y-5">
    
    <!-- Asunto -->
    <div>
      <label class="block text-sm font-medium text-gray-700 mb-1">
        Asunto <span class="text-rose-700">*</span>
      </label>
      <input
        v-model.trim="doc.asunto"
        type="text"
        required
        maxlength="250"
        placeholder="Ej. SOLICITUD DE VIÁTICOS..."
        class="input uppercase placeholder:normal-case"
      />
    </div>

    <!-- Remitente (Titular del área que firma) -->
    <div class="space-y-2.5 pt-2 border-t border-gray-100">
      <label class="block text-sm font-medium text-gray-700">
        Remitente (Titular que firma) <span class="text-rose-700">*</span>
      </label>

      <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
        <input
          v-model.trim="doc.nombre_remitente"
          type="text"
          required
          placeholder="Título y nombre completo"
          class="input uppercase placeholder:normal-case"
        />

        <input
          v-model.trim="doc.cargo_remitente"
          type="text"
          required
          placeholder="Cargo del remitente"
          class="input uppercase placeholder:normal-case"
        />
      </div>
    </div>

    <!-- Destinatarios (sin bordes ni banners pesados) -->
    <div class="space-y-2.5 pt-2 border-t border-gray-100">
      <div class="flex items-center justify-between">
        <label class="text-sm font-medium text-gray-700">
          Destinatarios <span class="text-rose-700">*</span>
        </label>
        <button
          type="button"
          @click="agregarDestinatario"
          class="inline-flex items-center gap-1 text-xs font-semibold text-rose-900 hover:text-rose-950 cursor-pointer"
        >
          <Plus class="w-3.5 h-3.5" /> Agregar destinatario
        </button>
      </div>

      <div 
        v-for="(dest, index) in doc.destinatarios" 
        :key="index"
        class="flex flex-col md:flex-row items-stretch md:items-center gap-3"
      >
        <span class="text-sm" v-if="doc.destinatarios.length > 1">
          <span class="font-semibold text-rose-900">{{ index+1 }}</span> )
        </span>
        <input
          v-model.trim="dest.nombre"
          type="text"
          required
          placeholder="Nombre completo"
          class="input flex-1 uppercase placeholder:normal-case"
        />

        <input
          v-model.trim="dest.cargo"
          type="text"
          required
          placeholder="Cargo o puesto"
          class="input flex-1 uppercase placeholder:normal-case"
        />

        <!-- Solo aparece en el DOM cuando hay más de 1 fila; mientras tanto los 2 inputs ocupan el 100% -->
        <button
          v-if="doc.destinatarios.length > 1"
          type="button"
          @click="eliminarDestinatario(index)"
          title="Quitar destinatario"
          class="p-2 text-gray-400 hover:text-red-700 hover:bg-red-50 rounded-lg transition-colors cursor-pointer shrink-0 self-end md:self-auto"
        >
          <Trash2 class="w-4 h-4" />
        </button>
      </div>
    </div>

    <!-- Descripción y C.c.p. -->
    <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
      <div>
        <label class="block text-sm font-medium text-gray-700 mb-1">
          Descripción breve <span class="text-rose-700">*</span>
        </label>
        <textarea
          v-model.trim="doc.descripcion_breve"
          rows="3"
          required
          class="input"
        ></textarea>
      </div>

      <div>
        <label class="block text-sm font-medium text-gray-700 mb-1">
          Con copia para
        </label>
        <textarea
          v-model.trim="doc.ccp"
          rows="3"
          class="input"
        ></textarea>
      </div>
    </div>

    <!-- Elaboró -->
    <div class="flex items-center gap-3 pt-1 text-xs text-gray-500">
      <span>Elaboró:</span>
      <span class="font-semibold text-gray-700 uppercase">{{ elaboro }}</span>
    </div>

  </div>
</template>
