<script setup>
import { useNotificacionStore } from '@/stores/notificacion'
import { CheckCircle2, AlertCircle, Info, X } from 'lucide-vue-next'

const store = useNotificacionStore()

const estilos = {
  success: 'bg-emerald-50 text-emerald-950 border-emerald-300',
  error: 'bg-red-50 text-red-950 border-red-300',
  info: 'bg-slate-100 text-slate-900 border-slate-300'
}
</script>

<template>
  <Teleport to="body">
    <div class="fixed bottom-5 right-5 z-50 flex flex-col gap-2.5 max-w-sm w-full pointer-events-none">
      <div
        v-for="t in store.toasts"
        :key="t.id"
        :class="[
          'pointer-events-auto flex items-center justify-between gap-3 px-4 py-3 rounded-xl border shadow-md text-sm transition-all',
          estilos[t.tipo] || estilos.info
        ]"
      >
        <div class="flex items-center gap-2.5">
          <CheckCircle2 v-if="t.tipo === 'success'" class="w-4 h-4 text-emerald-600 shrink-0" />
          <AlertCircle v-else-if="t.tipo === 'error'" class="w-4 h-4 text-red-600 shrink-0" />
          <Info v-else class="w-4 h-4 text-slate-600 shrink-0" />
          <span class="font-medium leading-snug">{{ t.texto }}</span>
        </div>

        <button
          type="button"
          @click="store.removerToast(t.id)"
          class="opacity-60 hover:opacity-100 cursor-pointer shrink-0"
        >
          <X class="w-4 h-4" />
        </button>
      </div>
    </div>
  </Teleport>
</template>
