<script setup>
import { ref, computed, onMounted, watch } from 'vue';
import api from '../services/api';
import ModalRegistrarDoc from '../components/ModalRegistrarDoc.vue';

// Estado de navegación mensual (inicia en el mes y año actual)
const hoy = new Date();
const mesActual = ref(hoy.getMonth() + 1); // 1 - 12
const anioActual = ref(hoy.getFullYear());

const documentos = ref([]);
const cargando = ref(false);
const modalAbierto = ref(false);

// Catálogos para el formulario de registro
const tiposDocumento = ref([]);
const areas = ref([]);
const departamentos = ref([]);

const nombresMeses = [
  'Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio',
  'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre'
];

const tituloMesAnio = computed(() => {
  return `${nombresMeses[mesActual.value - 1]} ${anioActual.value}`;
});

// Navegar al mes anterior
const mesAnterior = () => {
  if (mesActual.value === 1) {
    mesActual.value = 12;
    anioActual.value--;
  } else {
    mesActual.value--;
  }
};

// Navegar al mes siguiente
const mesSiguiente = () => {
  if (mesActual.value === 12) {
    mesActual.value = 1;
    anioActual.value++;
  } else {
    mesActual.value++;
  }
};

// Formatear fecha YYYY-MM-DD a "30/noviembre/2026" como en la interfaz original
const formatearFecha = (fechaStr) => {
  if (!fechaStr) return '';
  const [anio, mes, dia] = fechaStr.split('-');
  const nombreMes = nombresMeses[parseInt(mes, 10) - 1].toLowerCase();
  return `${dia}/${nombreMes}/${anio}`;
};

// Consultar documentos del mes y año seleccionados
const cargarDocumentos = async () => {
  cargando.value = true;
  try {
    const res = await api.get('/documentos/', {
      params: { mes: mesActual.value, anio: anioActual.value }
    });
    documentos.value = res.data;
  } catch (error) {
    console.error('Error al cargar documentos:', error);
  } finally {
    cargando.value = false;
  }
};

// Cargar catálogos una sola vez al abrir la página
const cargarCatalogos = async () => {
  try {
    const [resTipos, resAreas, resDeptos] = await Promise.all([
      api.get('/tipos-documento/'),
      api.get('/areas/'),
      api.get('/departamentos/'),
    ]);
    tiposDocumento.value = resTipos.data;
    areas.value = resAreas.data;
    departamentos.value = resDeptos.data;
  } catch (error) {
    console.error('Error al cargar catálogos:', error);
  }
};

// Recargar tabla automáticamente cada vez que cambie el mes o el año
watch([mesActual, anioActual], cargarDocumentos);

onMounted(() => {
  cargarDocumentos();
  cargarCatalogos();
});
</script>

<template>
  <div class="contenedor-principal">
    <!-- Encabezado Institucional -->
    <header class="header-institucional">
      <div class="titulos-dependencia">
        <span class="titulo-doc">DOCUMENTACIÓN</span>
        <span class="subtitulo-area">SUBDIRECCIÓN ADMINISTRATIVA</span>
        <span class="subtitulo-depto">Tecnologías de la Información</span>
      </div>
    </header>

    <!-- Barra de control mensual y botón + Registrar -->
    <section class="barra-superior">
      <div class="selector-mes">
        <button @click="mesAnterior" class="btn-nav" title="Mes anterior">&lsaquo;</button>
        <span class="mes-texto">{{ tituloMesAnio }}</span>
        <button @click="mesSiguiente" class="btn-nav" title="Mes siguiente">&rsaquo;</button>
      </div>

      <h1 class="titulo-pagina">Documentos emitidos</h1>

      <div>
        <button @click="modalAbierto = true" class="btn-registrar">
          + Registrar
        </button>
      </div>
    </section>

    <!-- Tabla de Documentos -->
    <div class="tabla-responsive">
      <table class="tabla-documentos">
        <thead>
          <tr>
            <th style="width: 20%;">Número de Documento</th>
            <th style="width: 34%;">Asunto</th>
            <th style="width: 26%;">Destinatario</th>
            <th style="width: 12%;">Fecha</th>
            <th style="width: 8%; text-align: center;">Acciones</th>
          </tr>
        </thead>
        <tbody>
          <tr v-if="cargando">
            <td colspan="5" class="texto-centro">Cargando documentos del mes...</td>
          </tr>
          <tr v-else-if="documentos.length === 0">
            <td colspan="5" class="texto-centro">No hay documentos emitidos en {{ tituloMesAnio }}.</td>
          </tr>
          <tr v-else v-for="doc in documentos" :key="doc.id">
            <!-- Columna Número de Documento + Tipo + Estado -->
            <td>
              <div class="folio-numero">{{ doc.numero_documento }}</div>
              <div class="folio-tipo">{{ doc.tipo_documento_nombre }}</div>
              <span v-if="doc.estado === 'Cancelado'" class="badge badge-cancelado">CANCELADO</span>
              <span v-else-if="doc.estado === 'Editado'" class="badge badge-editado">EDITADO</span>
            </td>

            <!-- Columna Asunto -->
            <td class="texto-mayusculas">{{ doc.asunto }}</td>

            <!-- Columna Destinatario + Cargo -->
            <td>
              <div class="destinatario-nombre">&#128100; {{ doc.nombre_destinatario }}</div>
              <div v-if="doc.cargo_destinatario" class="destinatario-cargo">
                {{ doc.cargo_destinatario }}
              </div>
            </td>

            <!-- Columna Fecha -->
            <td class="fecha-texto">{{ formatearFecha(doc.fecha_documento) }}</td>

            <!-- Columna Acciones -->
            <td class="texto-centro">
              <button class="btn-accion" title="Ver detalle / Editar">&#128196;</button>
            </td>
          </tr>
        </tbody>
      </table>
    </div>

    <!-- Modal de registro -->
    <ModalRegistrarDoc
      :abierto="modalAbierto"
      :tipos-documento="tiposDocumento"
      :areas="areas"
      :departamentos="departamentos"
      @cerrar="modalAbierto = false"
      @guardado="cargarDocumentos"
    />
  </div>
</template>

<style scoped>
.contenedor-principal {
  max-width: 1200px;
  margin: 0 auto;
  padding: 1.5rem;
  font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
  color: #333;
}
.header-institucional {
  display: flex;
  justify-content: flex-end;
  border-bottom: 2px solid #e5e7eb;
  padding-bottom: 1rem;
  margin-bottom: 1.5rem;
}
.titulos-dependencia {
  display: flex;
  flex-direction: column;
  text-align: right;
}
.titulo-doc { font-size: 1.2rem; font-weight: 700; color: #4b5563; }
.subtitulo-area { font-size: 0.85rem; font-weight: 600; color: #6b7280; }
.subtitulo-depto { font-size: 0.8rem; color: #9ca3af; }

.barra-superior {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1.25rem;
}
.selector-mes {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}
.mes-texto {
  font-size: 1.25rem;
  font-weight: 600;
  color: #337ab7;
  min-width: 155px;
  text-align: center;
}
.btn-nav {
  background: none;
  border: none;
  font-size: 1.8rem;
  line-height: 1;
  color: #337ab7;
  cursor: pointer;
  padding: 0 0.25rem;
}
.btn-nav:hover { color: #23527c; }
.titulo-pagina {
  font-size: 1.5rem;
  font-weight: 500;
  margin: 0;
  color: #222;
}
.btn-registrar {
  background-color: #337ab7;
  color: white;
  border: none;
  padding: 0.5rem 1rem;
  border-radius: 4px;
  font-size: 0.9rem;
  font-weight: 600;
  cursor: pointer;
}
.btn-registrar:hover { background-color: #286090; }

.tabla-responsive { overflow-x: auto; }
.tabla-documentos {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.85rem;
  border: 1px solid #dee2e6;
}
.tabla-documentos th {
  background-color: #f8f9fa;
  text-align: left;
  padding: 0.75rem;
  border-bottom: 2px solid #dee2e6;
  border-right: 1px solid #dee2e6;
  color: #333;
}
.tabla-documentos td {
  padding: 0.75rem;
  border-bottom: 1px solid #dee2e6;
  border-right: 1px solid #dee2e6;
  vertical-align: top;
}
.tabla-documentos tbody tr:hover { background-color: #f9fafb; }

.folio-numero { font-weight: 700; color: #111; margin-bottom: 2px; }
.folio-tipo { font-size: 0.75rem; color: #6b7280; text-transform: uppercase; }
.badge {
  display: inline-block;
  margin-top: 4px;
  padding: 2px 6px;
  font-size: 0.68rem;
  font-weight: 700;
  color: #fff;
  border-radius: 3px;
}
.badge-cancelado { background-color: #d9534f; }
.badge-editado { background-color: #f0ad4e; }

.texto-mayusculas { text-transform: uppercase; }
.destinatario-nombre { font-weight: 600; color: #222; margin-bottom: 2px; }
.destinatario-cargo { font-size: 0.75rem; color: #6b7280; text-transform: uppercase; }
.fecha-texto { color: #555; white-space: nowrap; }
.texto-centro { text-align: center; }
.btn-accion {
  background: #fff;
  border: 1px solid #ccc;
  border-radius: 4px;
  padding: 4px 8px;
  cursor: pointer;
}
.btn-accion:hover { background: #f0f0f0; }
</style>
