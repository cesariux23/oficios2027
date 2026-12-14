import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useNotificacionStore = defineStore('notificacion', () => {
  // 1. Banner persistente para folios recién registrados
  const mensaje = ref(null)
  const folios = ref([])

  // 2. Cola de notificaciones flotantes (Toasts)
  const toasts = ref([])

  function mostrarRegistroExitoso(listaEmisiones) {
    folios.value = listaEmisiones.map(e => e.documento.numero_documento)
    mensaje.value = folios.value.length === 1
      ? 'Documento registrado correctamente con el folio:'
      : `Se registraron ${folios.value.length} documentos con los folios:`
  }

  function limpiar() {
    mensaje.value = null
    folios.value = []
  }

  function toast(texto, tipo = 'success', duracion = 4000) {
    const id = Date.now() + Math.random()
    toasts.value.push({ id, texto, tipo })

    if (duracion > 0) {
      setTimeout(() => removerToast(id), duracion)
    }
  }

  function removerToast(id) {
    toasts.value = toasts.value.filter(t => t.id !== id)
  }

  return {
    mensaje,
    folios,
    toasts,
    mostrarRegistroExitoso,
    limpiar,
    toast,
    removerToast
  }
})
