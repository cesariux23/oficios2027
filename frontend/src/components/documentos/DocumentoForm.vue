<script setup>
import { Plus } from 'lucide-vue-next'
import ContactoDirectorioInput from '@/components/ui/ContactoDirectorioInput.vue'

const doc = defineModel({ required: true })

const agregarDestinatario = () => {
  doc.value.destinatarios.push({ nombre: '', cargo: '', dependencia: '' })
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

      <ContactoDirectorioInput
        v-for="(dest, index) in doc.destinatarios"
        :key="index"
        v-model:nombre="dest.nombre"
        v-model:cargo="dest.cargo"
        v-model:dependencia="dest.dependencia"
        :mostrar-eliminar-fila="doc.destinatarios.length > 1"
        @eliminar-fila="eliminarDestinatario(index)"
      />
    </div>

    <!-- Descripción -->
    <div class="w-full">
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
    </div>
  </div>
</template>
