from django.utils import timezone
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework import viewsets
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import CustomTokenObtainPairSerializer
from .models import Emision, Responsable, Area, Departamento, Documento, TipoDocumento, SerieNumerica, NumeroDocumento
from .serializers import EmisionSerializer, TipoDocumentoSerializer

class TipoDocumentoListView(APIView):
    def get(self, request):
        queryset = TipoDocumento.objects.filter(activo=True)
        queryset = queryset.filter(general=True)
        serializer = TipoDocumentoSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)


class EmisionView(APIView):
    # 1. LISTADO (GET /api/emision/)
    def get(self, request):
        mes = request.query_params.get('mes')
        anio = request.query_params.get('anio')
        area_id = request.query_params.get('area_id')
        departamento_id = request.query_params.get('departamento_id')

        if not mes or not anio:
            return Response(
                {'error': 'Los parámetros mes y anio son obligatorios.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        queryset = Emision.objects.select_related(
            'documento',
            'documento__tipo_documento',
            'area',
            'departamento',
            'numero_documento__serie_numerica'
        ).filter(
            documento__fecha_documento__month=mes,
            documento__fecha_documento__year=anio
        )

        if departamento_id:
            # Nivel 3 (Departamento): ve todo lo que su departamento emitió (sin importar si el folio fue propio, de SA o de DG)
            queryset = queryset.filter(departamento_id=departamento_id)
        elif area_id:
            # Nivel 1 o 2 (Dirección / Subdirección): ve lo emitido directamente por el área
            # O lo emitido por cualquier departamento usando la serie numérica de esta área
            queryset = queryset.filter(
                Q(area_id=area_id, departamento__isnull=True) |
                Q(numero_documento__serie_numerica__area_id=area_id, numero_documento__serie_numerica__departamento__isnull=True)
            ).distinct()
        queryset = queryset.order_by('-activo', '-fecha_asignacion')
        serializer = EmisionSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    # 2. REGISTRO (POST /api/emision/)
    def post(self, request):
        data = request.data
        tipo_doc_id = data.get('tipo_documento_id')
        fecha_doc = data.get('fecha_documento')
        asunto = data.get('asunto', '').upper()
        descripcion = data.get('descripcion_breve', '')
        ccp = data.get('ccp', '')
        registro_multiple = data.get('registro_multiple', False)
        destinatarios = data.get('destinatarios', [])
        
        remitente_nombre = data.get('nombre_remitente', '').strip().upper()
        remitente_cargo = data.get('cargo_remitente', '').strip().upper()
        actualizar_resp = data.get('actualizar_responsable', False)

        if not tipo_doc_id or not fecha_doc or not asunto or not destinatarios:
            return Response(
                {'error': 'Faltan campos obligatorios para registrar la emisión.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        anio_serie = int(fecha_doc.split('-')[0])
        perfil = getattr(request.user, 'perfil', None)

        # 1. Adscripción real del emisor (desde el request o desde su perfil en BD)
        emisor_area_id = data.get('area_id')
        emisor_depto_id = data.get('departamento_id')

        if not emisor_area_id and perfil:
            if perfil.departamento and perfil.departamento.area:
                emisor_area_id = perfil.departamento.area.id
                emisor_depto_id = perfil.departamento.id
            elif perfil.area:
                emisor_area_id = perfil.area.id

        # 2. IDs de la serie elegida (si no llegan del front, usa los propios del emisor)
        serie_area_id = data.get('serie_area_id') or emisor_area_id
        serie_depto_id = data.get('serie_departamento_id') if 'serie_departamento_id' in data else emisor_depto_id


        # Preparar lotes según checkbox múltiple
        if registro_multiple:
            lotes = [
                {'nombre': d['nombre'].strip().upper(), 'cargo': d['cargo'].strip().upper()}
                for d in destinatarios
            ]
        else:
            lotes = [{
                'nombre': ', '.join(d['nombre'].strip().upper() for d in destinatarios),
                'cargo': ', '.join(d['cargo'].strip().upper() for d in destinatarios)
            }]

        descripcion_final = f"{descripcion}\nC.c.p. {ccp}".strip() if ccp else descripcion

        try:
            with transaction.atomic():
                # Si el usuario confirmó actualizar al titular del área/departamento elegido en la serie:
                if actualizar_resp and remitente_nombre:
                    target_obj = (
                        Departamento.objects.select_for_update().get(pk=serie_depto_id)
                        if serie_depto_id
                        else Area.objects.select_for_update().get(pk=serie_area_id)
                    )

                    # Desactivar el responsable anterior en el historial
                    if target_obj.responsable:
                        target_obj.responsable.activo = False
                        target_obj.responsable.save(update_fields=['activo'])

                    # Crear el nuevo titular vigente y enlazarlo
                    nuevo_resp = Responsable.objects.create(
                        nombre=remitente_nombre,
                        cargo=remitente_cargo,
                        activo=True
                    )
                    target_obj.responsable = nuevo_resp
                    target_obj.save(update_fields=['responsable'])

                # Buscar o crear la SerieNumerica usando serie_area_id y serie_depto_id
                filtro_serie = {
                    'tipo_documento_id': tipo_doc_id,
                    'anio': anio_serie,
                    'area_id': serie_area_id,
                }
                if serie_depto_id:
                    filtro_serie['departamento_id'] = serie_depto_id
                else:
                    filtro_serie['departamento__isnull'] = True

                serie = SerieNumerica.objects.select_for_update().filter(**filtro_serie).first()

                if not serie:
                    area_obj = Area.objects.get(pk=serie_area_id)
                    prefijo_base = area_obj.siglas.strip().upper()

                    if serie_depto_id:
                        depto_obj = Departamento.objects.get(pk=serie_depto_id)
                        prefijo_base = f"{prefijo_base}/{depto_obj.siglas.strip().upper()}"

                    serie = SerieNumerica.objects.create(
                        area_id=serie_area_id,
                        departamento_id=serie_depto_id,
                        tipo_documento_id=tipo_doc_id,
                        anio=anio_serie,
                        prefijo=prefijo_base,
                        ultimo_folio=0,
                        activo=True
                    )

                emisiones_creadas = []

                for item in lotes:
                    num_doc = NumeroDocumento.objects.select_for_update().filter(
                        serie_numerica=serie,
                        disponible=True
                    ).order_by('id').first()

                    if num_doc:
                        num_doc.disponible = False
                        num_doc.save(update_fields=['disponible'])
                    else:
                        serie.ultimo_folio += 1
                        serie.save(update_fields=['ultimo_folio'])

                        folio_formateado = f"{serie.prefijo}/{str(serie.ultimo_folio).zfill(4)}/{serie.anio}"
                        num_doc = NumeroDocumento.objects.create(
                            serie_numerica=serie,
                            numero=folio_formateado,
                            disponible=False
                        )

                    # Al crear cada Documento en el ciclo:
                    doc = Documento.objects.create(
                        numero_documento=num_doc.numero,
                        fecha_documento=fecha_doc,
                        dependencia='IVEA',
                        asunto=asunto,
                        nombre_destinatario=item['nombre'],
                        cargo_destinatario=item['cargo'],
                        descripcion_breve=descripcion_final,
                        nombre_remitente=remitente_nombre,
                        cargo_remitente=remitente_cargo,
                        estado='Registrado',
                        tipo_documento_id=tipo_doc_id
                    )

                    # Guardamos siempre emisor_area_id y emisor_depto_id (quién realmente lo emitió)
                    emision = Emision.objects.create(
                        numero_documento=num_doc,
                        documento=doc,
                        area_id=emisor_area_id,
                        departamento_id=emisor_depto_id,
                        usuario=request.user,
                        activo=True
                    )
                    emisiones_creadas.append(emision)

                serializer = EmisionSerializer(emisiones_creadas, many=True)
                return Response(serializer.data, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response(
                {'error': f'Error interno al registrar la emisión: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class EmisionDetalleView(APIView):
    # EDITAR DOCUMENTO EMITIDO (PATCH /api/emision/<int:pk>/)
    def patch(self, request, pk):
        emision = get_object_or_404(Emision.objects.select_related('documento'), pk=pk)
        doc = emision.documento

        if doc.estado == 'Cancelado':
            return Response(
                {'error': 'No se puede editar un documento que ya fue cancelado.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        data = request.data
        doc.fecha_documento = data.get('fecha_documento', doc.fecha_documento)
        doc.asunto = data.get('asunto', doc.asunto).strip().upper()
        doc.nombre_destinatario = data.get('nombre_destinatario', doc.nombre_destinatario).strip().upper()
        doc.cargo_destinatario = data.get('cargo_destinatario', doc.cargo_destinatario).strip().upper()
        doc.descripcion_breve = data.get('descripcion_breve', doc.descripcion_breve).strip()
        doc.estado = 'Editado'
        doc.save()

        serializer = EmisionSerializer(emision)
        return Response(serializer.data, status=status.HTTP_200_OK)


class EmisionCancelarView(APIView):
    # CANCELAR EMISIÓN Y LIBERAR FOLIO (POST /api/emision/<int:pk>/cancelar/)
    def post(self, request, pk):
        emision = get_object_or_404(
            Emision.objects.select_related('documento', 'numero_documento'),
            pk=pk
        )

        if emision.documento.estado == 'Cancelado':
            return Response(
                {'error': 'Este documento ya se encuentra cancelado.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        with transaction.atomic():
            # 1. Marcar el documento como Cancelado (se mantiene en el historial del mes)
            doc = emision.documento
            doc.estado = 'Cancelado'
            doc.save(update_fields=['estado'])

            # 2. Desactivar la emisión y registrar fecha de cancelación
            emision.activo = False
            emision.fecha_cancelacion = timezone.now().date()
            emision.save(update_fields=['activo', 'fecha_cancelacion'])

            # 3. Liberar el NumeroDocumento para que el próximo registro lo recicle
            num_doc = emision.numero_documento
            num_doc.disponible = True
            num_doc.save(update_fields=['disponible'])

        serializer = EmisionSerializer(emision)
        return Response(serializer.data, status=status.HTTP_200_OK)

# Login 
class CustomLoginView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer