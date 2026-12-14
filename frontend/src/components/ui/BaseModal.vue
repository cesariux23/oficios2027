<script setup>
import { X } from 'lucide-vue-next'

defineProps({
  show: Boolean,
  title: String,
  maxWidth: {
    type: String,
    default: 'max-w-2xl'
  }
})

const emit = defineEmits(['close'])
</script>

<template>
  <Teleport to="body">
    <div 
      v-if="show" 
      @click.self="emit('close')"
      class="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-xs transition-opacity"
    >
      <div :class="['w-full bg-white rounded-xl shadow-lg border border-gray-200 overflow-hidden', maxWidth]">
        
        <!-- Cabecera del Modal -->
        <div class="flex items-center justify-between px-6 py-4 border-b border-gray-200 bg-gray-50">
          <h3 class="text-lg font-semibold text-gray-800">{{ title }}</h3>
          <button 
            type="button" 
            @click="emit('close')" 
            class="p-1.5 text-gray-400 hover:text-gray-600 hover:bg-gray-200/60 rounded-lg transition-colors cursor-pointer"
          >
            <X class="w-5 h-5" />
          </button>
        </div>

        <!-- Cuerpo -->
        <div class="p-6 max-h-[80vh] overflow-y-auto">
          <slot />
        </div>

        <!-- Pie opcional -->
        <div v-if="$slots.footer" class="px-6 py-3.5 bg-gray-50 border-t border-gray-200 flex justify-end gap-3">
          <slot name="footer" />
        </div>

      </div>
    </div>
  </Teleport>
</template>
