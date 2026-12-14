<script setup>
import { ref } from 'vue';
import api from '../services/api';

const props = defineProps({
  abierto: Boolean,
  tiposDocumento: { type: Array, default: () => [] },
  areas: { type: Array, default: () => [] },
  departamentos: { type: Array, default: () => [] },
});

const emit = defineEmits(['cerrar', 'guardado']);

const enviando = ref(false);
const error = ref('');

const form = ref({
  tipo_documento_id: '',
  area_id: '',
  departamento_id: '',
  asunto: '',
  nombre_destinatario: '',
  cargo_destinatario: '',
  descripcion_breve: '',
  nombre_remitente: '',
  cargo_remitente: '',
});

const guardarDocumento = async () => {
  enviando.value = true;
  error.value = '';
  try {
    // Apunta al endpoint transaccional que genera el folio y guarda el documento
    await api.post('/documentos/emitir/', {
      ...form.value,
      departamento_id: form.value.departamento_id || null,
    });
    
    // Limpiar formulario y avisar al padre que recargue la tabla
    form.value = {
      tipo_documento_id: '',
      area_id: '',
      departamento_id: '',
      asunto: '',
      nombre_destinatario: '',
      cargo_destinatario: '',
      descripcion_breve: '',
      nombre_remitente: '',
      cargo_remitente: '',
    };
    emit('guardado');
    emit('cerrar');
  } catch (err) {
    error.value = err.response?.data?.detail || 'Ocurrió un error al generar el folio y guardar.';
  } finally {
    enviando.value = false;
  }
};
</script>

<template>
  <div v-if="abierto" class="modal-backdrop">
    <div class="modal-card">
      <div class="modal-header">
        <h3>Registrar Nuevo Documento</h3>
        <button type="button" class="btn-close" @click="emit('cerrar')">&times;</button>
      </div>

      <form @submit.prevent="guardarDocumento" class="modal-body">
        <p v-if="error" class="alerta-error">{{ error }}</p>

        <div class="grid-2">
          <div class="campo">
            <label>Tipo de Documento *</label>
            <select v-model="form.tipo_documento_id" required>
              <option value="" disabled>Seleccione...</option>
              <option v-for="t in tiposDocumento" :key="t.id" :value="t.id">
                {{ t.tipo_documento }}
              </option>
            </select>
          </div>

          <div class="campo">
            <label>Área Emisora *</label>
            <select v-model="form.area_id" required>
              <option value="" disabled>Seleccione...</option>
              <option v-for="a in areas" :key="a.id" :value="a.id">
                {{ a.siglas }} - {{ a.nombre }}
              </option>
            </select>
          </div>
        </div>

        <div class="campo">
          <label>Departamento (Opcional si aplica solo a Área)</label>
          <select v-model="form.departamento_id">
            <option value="">-- Nivel Área (Sin departamento) --</option>
            <option v-for="d in departamentos" :key="d.id" :value="d.id">
              {{ d.siglas }} - {{ d.nombre }}
            </option>
          </select>
        </div>

        <div class="campo">
          <label>Asunto *</label>
          <input v-model="form.asunto" type="text" placeholder="Ej: ENTREGA DE IMPRESORA..." required />
        </div>

        <div class="grid-2">
          <div class="campo">
            <label>Nombre del Destinatario *</label>
            <input v-model="form.nombre_destinatario" type="text" placeholder="Ej: LIC. DANIEL JIMENEZ MEDINA" required />
          </div>
          <div class="campo">
            <label>Cargo del Destinatario</label>
            <input v-model="form.cargo_destinatario" type="text" placeholder="Ej: JEFE DEL DEPARTAMENTO DE..." />
          </div>
        </div>

        <div class="grid-2">
          <div class="campo">
            <label>Nombre del Remitente *</label>
            <input v-model="form.nombre_remitente" type="text" required />
          </div>
          <div class="campo">
            <label>Cargo del Remitente</label>
            <input v-model="form.cargo_remitente" type="text" />
          </div>
        </div>

        <div class="campo">
          <label>Descripción Breve *</label>
          <textarea v-model="form.descripcion_breve" rows="3" required></textarea>
        </div>

        <div class="modal-footer">
          <button type="button" class="btn-secundario" @click="emit('cerrar')">Cancelar</button>
          <button type="submit" class="btn-primario" :disabled="enviando">
            {{ enviando ? 'Generando folio...' : 'Guardar y Generar Folio' }}
          </button>
        </div>
      </form>
    </div>
  </div>
</template>

<style scoped>
.modal-backdrop {
  position: fixed; inset: 0; background: rgba(0, 0, 0, 0.5);
  display: flex; align-items: center; justify-content: center; z-index: 1000;
}
.modal-card {
  background: #fff; width: 95%; max-width: 680px; border-radius: 6px;
  box-shadow: 0 10px 25px rgba(0,0,0,0.2); overflow: hidden;
}
.modal-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 1rem 1.5rem; background: #f8f9fa; border-bottom: 1px solid #dee2e6;
}
.modal-header h3 { margin: 0; font-size: 1.15rem; color: #333; }
.btn-close { background: none; border: none; font-size: 1.5rem; cursor: pointer; color: #666; }
.modal-body { padding: 1.5rem; max-height: 80vh; overflow-y: auto; }
.grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
.campo { margin-bottom: 1rem; display: flex; flex-direction: column; }
.campo label { font-size: 0.85rem; font-weight: 600; margin-bottom: 0.35rem; color: #444; }
.campo input, .campo select, .campo textarea {
  padding: 0.5rem; border: 1px solid #ccc; border-radius: 4px; font-size: 0.9rem;
}
.modal-footer {
  display: flex; justify-content: flex-end; gap: 0.75rem; margin-top: 1rem;
  padding-top: 1rem; border-top: 1px solid #eee;
}
.btn-primario {
  background: #337ab7; color: #fff; border: none; padding: 0.55rem 1.1rem;
  border-radius: 4px; cursor: pointer; font-weight: 600;
}
.btn-primario:disabled { opacity: 0.6; cursor: not-allowed; }
.btn-secundario {
  background: #e9ecef; color: #333; border: 1px solid #ced4da;
  padding: 0.55rem 1.1rem; border-radius: 4px; cursor: pointer;
}
.alerta-error {
  background: #f8d7da; color: #842029; padding: 0.75rem; border-radius: 4px; margin-bottom: 1rem;
}
</style>
