<script setup>
import { useNotificacionStore } from '@/stores/notificacion'
import { CheckCircle2, AlertCircle, Info, X } from 'lucide-vue-next'

const store = useNotificacionStore()

const estilos = {
  success: 'bg-emerald-950 text-white border-emerald-800',
  error: 'bg-red-950 text-white border-red-800',
  info: 'bg-gray-900 text-white border-gray-700'
}
</script>

<template>
  <Teleport to="body">
    <div class="fixed bottom-5 right-5 z-50 flex flex-col gap-2.5 max-w-sm w-full pointer-events-none">
      <div
        v-for="t in store.toasts"
        :key="t.id"
        :class="[
          'pointer-events-auto flex items-center justify-between gap-3 px-4 py-3 rounded-xl border shadow-lg text-sm transition-all',
          estilos[t.tipo] || estilos.info
        ]"
      >
        <div class="flex items-center gap-2.5">
          <CheckCircle2 v-if="t.tipo === 'success'" class="w-4 h-4 text-emerald-400 shrink-0" />
          <AlertCircle v-else-if="t.tipo === 'error'" class="w-4 h-4 text-red-400 shrink-0" />
          <Info v-else class="w-4 h-4 text-sky-400 shrink-0" />
          <span class="leading-snug">{{ t.texto }}</span>
        </div>

        <button
          type="button"
          @click="store.removerToast(t.id)"
          class="text-white/60 hover:text-white cursor-pointer shrink-0"
        >
          <X class="w-4 h-4" />
        </button>
      </div>
    </div>
  </Teleport>
</template>
