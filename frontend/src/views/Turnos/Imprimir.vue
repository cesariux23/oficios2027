<script setup>
import { ref, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import api from '@/services/api'
import BaseButton from '@/components/ui/BaseButton.vue'
import { Printer, Pencil, ArrowLeft, AlertCircle } from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()

const turno = ref(null)
const cargando = ref(true)
const error = ref(null)

onMounted(async () => {
  try {
    const { data } = await api.get(`/turnos/${route.params.id}/`)
    turno.value = data
  } catch (err) {
    console.error('Error al cargar carátula de turno:', err)
    error.value = 'No se pudo cargar la información del turno solicitado.'
  } finally {
    cargando.value = false
  }
})

const imprimirCaratula = () => {
  window.print()
}

const formatearFechaLarga = (fechaStr) => {
  if (!fechaStr) return ''
  const [anio, mes, dia] = fechaStr.split('T')[0].split('-')
  const meses = [
    'ENERO', 'FEBRERO', 'MARZO', 'ABRIL', 'MAYO', 'JUNIO',
    'JULIO', 'AGOSTO', 'SEPTIEMBRE', 'OCTUBRE', 'NOVIEMBRE', 'DICIEMBRE'
  ]
  return `${dia} DE ${meses[parseInt(mes, 10) - 1]} DE ${anio}`
}

const formatearHora = (isoStr) => {
  if (!isoStr) return ''
  const fecha = new Date(isoStr)
  return fecha.toLocaleTimeString('es-MX', {
    hour: '2-digit',
    minute: '2-digit',
    hour12: false
  }) + ' HRS.'
}
</script>
<template>
  <div class="max-w-4xl mx-auto space-y-5 print:max-w-none print:space-y-0">
    
    <!-- Barra de acciones en pantalla (se oculta al imprimir con print:hidden) -->
    <div class="flex flex-wrap items-center justify-between gap-3 print:hidden">
      <BaseButton variant="secondary" @click="router.push('/turnos')">
        <ArrowLeft class="w-4 h-4" /> Volver al listado
      </BaseButton>

      <div v-if="turno" class="flex items-center gap-3">
        <BaseButton v-if="turno.activo" variant="secondary" @click="router.push(`/turnos/${turno.id}/editar`)">
          <Pencil class="w-4 h-4" /> Editar turno
        </BaseButton>

        <BaseButton variant="primary" @click="imprimirCaratula">
          <Printer class="w-4 h-4" /> Imprimir carátula
        </BaseButton>
      </div>
    </div>

    <!-- Estados de carga / error -->
    <div v-if="cargando" class="bg-white border border-gray-200 rounded-xl p-12 text-center text-sm text-gray-500">
      Generando vista previa de impresión...
    </div>

    <div v-else-if="error" class="bg-red-50 border border-red-200 rounded-xl p-6 text-center text-sm text-red-700 font-medium">
      {{ error }}
    </div>

    <!-- HOJA DE CARÁTULA INSTITUCIONAL -->
    <div 
      v-else-if="turno" 
      class="bg-white border border-gray-300 rounded-xl shadow-sm p-8 sm:p-10 text-gray-900 print:border-none print:shadow-none print:p-4"
    >
      <!-- Encabezado con Logos Institucionales -->
      <div class="flex items-center justify-between border-b-2 border-gray-800 pb-4">
        <img 
          src="@/assets/ivea.png" 
          alt="Veracruz SEV IVEA" 
          class="h-14 object-contain" 
        />
        <div class="text-right leading-tight">
          <p class="text-xs font-bold uppercase tracking-wider text-gray-800">
            Direción General
          </p>
          <p class="text-[11px] font-semibold uppercase text-gray-600">
            Departamento de Archivo y Control Documental
          </p>
          <p class="text-[11px] text-gray-500 mt-0.5">
            Cédula de Control y Turno de Correspondencia
          </p>
        </div>
      </div>

      <!-- Banda de Folio, Recepción y Urgencia -->
      <div class="mt-5 print:mt-3 grid grid-cols-12 border border-gray-800 text-xs">
        <div class="col-span-5 p-3 border-r border-gray-800 bg-gray-50 print:bg-gray-100">
          <span class="block text-[10px] font-semibold text-gray-500 uppercase">Número de Turno</span>
          <span class="text-base font-bold tracking-wide text-gray-900">{{ turno.folio_turno }}</span>
        </div>

        <div class="col-span-4 p-3 border-r border-gray-800">
          <span class="block text-[10px] font-semibold text-gray-500 uppercase">Fecha y Hora de Recepción</span>
          <span class="font-semibold text-gray-800 block mt-0.5">
            {{ formatearFechaLarga(turno.fecha_recepcion) }}
          </span>
          <span class="text-[11px] text-gray-600">{{ formatearHora(turno.fecha_recepcion) }}</span>
        </div>

        <div class="col-span-3 p-3 flex flex-col justify-center items-center text-center">
          <template v-if="!turno.activo">
            <span class="px-2 py-1 border-2 border-red-700 text-red-700 font-bold uppercase text-xs">
              CANCELADO
            </span>
          </template>
          <template v-else-if="turno.urgente">
            <span class="text-xs font-extrabold uppercase tracking-wider text-rose-900 print:text-gray-900 underline decoration-2 underline-offset-4">
                Trámite Urgente
            </span>
        </template>
          <template v-else>
            <span class="text-[10px] font-semibold text-gray-400 uppercase">Trámite Ordinario</span>
          </template>
        </div>
      </div>

      <!-- Bloque: Turnado a (Destinatarios) en 2 columnas -->
    <div class="mt-5 print:mt-3 border border-gray-800">
        <div class="bg-gray-100 px-3.5 py-1 border-b border-gray-800 text-[11px] font-bold uppercase tracking-wider">
            Turnado a:
        </div>
        
        <!-- Cuadrícula de 2 columnas cuando hay más de 1 destinatario -->
        <div 
            :class="[
            'p-3 print:p-2.5 gap-x-6 gap-y-2',
            turno.documento.destinatarios?.length > 1 ? 'grid grid-cols-1 sm:grid-cols-2 print:grid-cols-2' : 'space-y-1'
            ]"
        >
            <div v-for="(dest, idx) in turno.documento.destinatarios" :key="idx" class="leading-tight">
            <p class="text-xs font-bold uppercase text-gray-900">{{ dest.nombre }}</p>
            <p v-if="dest.cargo" class="text-[11px] uppercase text-gray-700">{{ dest.cargo }}</p>
            </div>
        </div>
    </div>


      <!-- Bloque: Datos del Documento Recibido -->
      <div class="mt-5 print:mt-3 border border-gray-800 text-xs">
        <div class="bg-gray-100 px-3.5 py-1.5 border-b border-gray-800 text-[11px] font-bold uppercase tracking-wider">
          Datos del Documento Recibido
        </div>

        <div class="grid grid-cols-12 border-b border-gray-300">
          <div class="col-span-4 p-3 border-r border-gray-300">
            <span class="block text-[10px] font-semibold text-gray-500 uppercase">Tipo de Documento</span>
            <span class="font-bold uppercase">{{ turno.documento.tipo_documento?.tipo }}</span>
          </div>
          <div class="col-span-4 p-3 border-r border-gray-300">
            <span class="block text-[10px] font-semibold text-gray-500 uppercase">Número de Oficio / Ref.</span>
            <span class="font-bold uppercase">{{ turno.documento.numero_documento }}</span>
          </div>
          <div class="col-span-4 p-3">
            <span class="block text-[10px] font-semibold text-gray-500 uppercase">Fecha del Documento</span>
            <span class="font-semibold uppercase">{{ formatearFechaLarga(turno.documento.fecha_documento) }}</span>
          </div>
        </div>

        <div class="p-3 border-b border-gray-300">
          <span class="block text-[10px] font-semibold text-gray-500 uppercase">Remitente / Procedencia</span>
          <p class="font-bold uppercase text-gray-900 mt-0.5">{{ turno.documento.nombre_remitente }}</p>
          <p v-if="turno.documento.cargo_remitente" class="uppercase text-gray-700">{{ turno.documento.cargo_remitente }}</p>
          <p v-if="turno.documento.dependencia" class="font-semibold uppercase text-gray-600">{{ turno.documento.dependencia }}</p>
        </div>

        <div class="p-3 border-b border-gray-300">
          <span class="block text-[10px] font-semibold text-gray-500 uppercase">Asunto</span>
          <p class="font-bold uppercase text-gray-900 mt-0.5 leading-relaxed">{{ turno.documento.asunto }}</p>
        </div>

        <div class="p-3 print:p-2">
            <span class="block text-[10px] font-semibold text-gray-500 uppercase">Extracto / Observaciones</span>
            <p class="text-gray-800 whitespace-pre-line mt-0.5 leading-snug line-clamp-5 print:line-clamp-5">
                {{ turno.documento.descripcion_breve }}
            </p>
        </div>
      </div>

      <!-- Bloque: Indicación y Límite de Trámite -->
      <div class="mt-5 print:mt-3 grid grid-cols-12 border border-gray-800 text-xs">
        <div :class="[turno.limite ? 'col-span-8 border-r border-gray-800' : 'col-span-12', 'p-3.5']">
          <span class="block text-[10px] font-semibold text-gray-500 uppercase">Indicación</span>
          <p class="text-sm font-bold uppercase text-gray-900 mt-1">{{ turno.indicacion }}</p>
        </div>

        <div v-if="turno.limite" class="col-span-4 p-3.5 bg-gray-50 print:bg-gray-100 flex flex-col justify-center">
          <span class="block text-[10px] font-semibold text-gray-500 uppercase">Fecha Límite de Atención</span>
          <p class="text-sm font-bold uppercase text-gray-900 mt-1">{{ formatearFechaLarga(turno.limite) }}</p>
        </div>
      </div>

      <!-- Pie de Acuse de Recibo -->
        <div class="print:pt-10 print:mt-8 pt-2 text-center text-[11px] text-gray-600">
            <div class="max-w-xs mx-auto">
                <div class="mt-8 border-t border-gray-800 pt-1.5 font-semibold uppercase text-gray-800">
                    Sello y Firma de Recepción del Área
            </div>
            <p class="text-[10px] text-gray-500 mt-0.5">Nombre, fecha y hora de recibido</p>
        </div>
</div>

    </div>
  </div>
</template>
