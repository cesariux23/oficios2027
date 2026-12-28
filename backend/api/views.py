from django.utils import timezone
from django.db import transaction
from django.db.models import Q, Exists, OuterRef
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.views import TokenObtainPairView
from .serializers import CustomTokenObtainPairSerializer
from .serializers import PaqueteSerializer
from .models import (
    Emision,
    Responsable,
    Area,
    Departamento,
    Documento,
    TipoDocumento,
    SerieNumerica,
    NumeroDocumento,
    Turno,
    Responsable,
    Directorio,
    Paquete,
)
from .serializers import EmisionSerializer, TipoDocumentoSerializer, TurnoSerializer
from .services import obtener_siguiente_folio, liberar_folio, actualizar_responsable_area, limpiar_y_registrar_destinatarios

# Constantes de Oficialía (Departamento de Archivo y Control Documental)
OFICIALIA_AREA_ID = 1       # Ajusta al ID real del Área padre de DACD en tu BD
OFICIALIA_DEPTO_ID = 29      # Ajusta al ID real del Departamento DACD en tu BD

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
        elaboro = data.get('elaboro', '').strip().upper()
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


        # Limpiar lista de destinatarios desde el request
        destinatarios_limpios = limpiar_y_registrar_destinatarios(destinatarios)

        # Preparar lotes según checkbox múltiple
        lotes = [[d] for d in destinatarios_limpios] if registro_multiple else [destinatarios_limpios]

        try:
            with transaction.atomic():
                # Si el usuario confirmó actualizar al titular del área/departamento elegido en la serie:
                if remitente_nombre:
                    if actualizar_resp:
                        # Crea el contacto en Directorio y actualiza el titular en Responsable
                        actualizar_responsable_area(
                            area_id=serie_area_id,
                            departamento_id=serie_depto_id,
                            nombre=remitente_nombre,
                            cargo=remitente_cargo
                        )
                    else:
                        # Solo lo guarda en el Directorio general para futuros autocompletados
                        Directorio.objects.get_or_create(
                            nombre=remitente_nombre,
                            cargo=remitente_cargo,
                            dependencia='IVEA', # pertenecen a la organización del ivea
                        )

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

                for lista_dest in lotes:
                    num_doc = obtener_siguiente_folio(
                        area_id=serie_area_id,
                        departamento_id=serie_depto_id,
                        tipo_documento_id=tipo_doc_id,
                        anio=anio_serie
                    )

                    # Al crear cada Documento en el ciclo:
                    doc = Documento.objects.create(
                        numero_documento=num_doc.numero,
                        fecha_documento=fecha_doc,
                        dependencia='IVEA',
                        asunto=asunto,
                        destinatarios=lista_dest,
                        descripcion_breve=descripcion,
                        nombre_remitente=remitente_nombre,
                        cargo_remitente=remitente_cargo,
                        estado='Registrado',
                        tipo_documento_id=tipo_doc_id,
                    )

                    # Guardamos siempre emisor_area_id y emisor_depto_id (quién realmente lo emitió)
                    emision = Emision.objects.create(
                        numero_documento=num_doc,
                        documento=doc,
                        area_id=emisor_area_id,
                        departamento_id=emisor_depto_id,
                        usuario=request.user,
                        activo=True,
                        elaboro = elaboro,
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

        with transaction.atomic():
            # 1. Actualizar campos propios de Emision (si se envió 'elaboro')
            if 'elaboro' in data:
                emision.elaboro = data['elaboro'].strip().upper()
                emision.save(update_fields=['elaboro'])

            # 2. Actualizar campos del Documento
            doc.fecha_documento = data.get('fecha_documento', doc.fecha_documento)
            doc.asunto = data.get('asunto', doc.asunto).strip().upper()
            doc.descripcion_breve = data.get('descripcion_breve', doc.descripcion_breve).strip()

            if 'destinatarios' in data and data['destinatarios']:
                
                doc.destinatarios = limpiar_y_registrar_destinatarios(data['destinatarios'])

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

            liberar_folio(emision.numero_documento)

        serializer = EmisionSerializer(emision)
        return Response(serializer.data, status=status.HTTP_200_OK)

# Login 
class CustomLoginView(TokenObtainPairView):
    serializer_class = CustomTokenObtainPairSerializer

# Directorio
class DirectorioSearchView(APIView):
    # GET /api/directorio/?q=juan
    def get(self, request):
        q = request.query_params.get('q', '').strip()
        if len(q) < 2:
            return Response([], status=status.HTTP_200_OK)

        # Anota dinámicamente si este contacto está vinculado a un Área o Departamento
        es_titular_subquery = Responsable.objects.filter(directorio=OuterRef('pk'))

        resultados = (
            Directorio.objects
            .annotate(es_responsable=Exists(es_titular_subquery))
            .filter(nombre__icontains=q)
            .order_by('-es_responsable', 'nombre')[:8]
        )

        data = [
            {
                'id': item.id,
                'nombre': item.nombre,
                'cargo': item.cargo,
                'dependencia': item.dependencia,
                'es_responsable': item.es_responsable,
            }
            for item in resultados
        ]
        return Response(data, status=status.HTTP_200_OK)


class DirectorioDeleteView(APIView):
    # DELETE /api/directorio/<int:pk>/
    def delete(self, request, pk):
        contacto = get_object_or_404(Directorio, pk=pk)

        # Protege los contactos vinculados a la estructura organizacional
        if Responsable.objects.filter(directorio=contacto).exists():
            return Response(
                {'error': 'No se puede eliminar un titular vinculado a un área o departamento.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        contacto.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

#Turnos
class TurnoView(APIView):
    # 1. LISTADO (GET /api/turnos/?mes=12&anio=2026)
    def get(self, request):
        mes = request.query_params.get('mes')
        anio = request.query_params.get('anio')

        if not mes or not anio:
            return Response(
                {'error': 'Los parámetros mes y anio son obligatorios.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        queryset = Turno.objects.select_related(
            'documento',
            'documento__tipo_documento',
            'numero_documento'
        ).filter(
            fecha_recepcion__month=mes,
            fecha_recepcion__year=anio
        ).order_by('-activo', '-fecha_recepcion')

        serializer = TurnoSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    # 2. REGISTRAR TURNO (POST /api/turnos/)
    def post(self, request):
        data = request.data
        tipo_doc_id = data.get('tipo_documento_id')
        numero_doc_recibido = data.get('numero_documento', '').strip().upper()
        fecha_doc = data.get('fecha_documento')
        fecha_recepcion = data.get('fecha_recepcion') or timezone.now()
        asunto = data.get('asunto', '').strip().upper()
        dependencia = data.get('dependencia', '').strip().upper()
        remitente_nombre = data.get('nombre_remitente', '').strip().upper()
        remitente_cargo = data.get('cargo_remitente', '').strip().upper()
        descripcion = data.get('descripcion_breve', '').strip()
        indicacion = data.get('indicacion', 'TOME LA ACCIÓN ADECUADA').strip().upper()
        limite = data.get('limite') or None
        urgente = bool(data.get('urgente', False))
        destinatarios = data.get('destinatarios', [])  # Lista [{ nombre, cargo }]

        if not tipo_doc_id or not numero_doc_recibido or not fecha_doc or not asunto or not destinatarios:
            return Response(
                {'error': 'Faltan campos obligatorios para registrar el turno.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        tipo_turno = TipoDocumento.objects.filter(tipo__iexact='TURNO', activo=True).first()
        if not tipo_turno:
            return Response(
                {'error': 'No se encontró el tipo de documento TURNO en el catálogo.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # 1. Limpiar lista de destinatarios turnados
        dest_limpios = limpiar_y_registrar_destinatarios(destinatarios)

        anio_serie = int(str(fecha_recepcion)[:4])

        try:
            with transaction.atomic():
                # 1. Obtener folio consecutivo interno de TURNO (ej. DACD/0801/2026)
                num_doc = obtener_siguiente_folio(
                    area_id=OFICIALIA_AREA_ID,
                    departamento_id=OFICIALIA_DEPTO_ID,
                    tipo_documento_id=tipo_turno.id,
                    anio=anio_serie
                )

                # 2. Guardar datos del oficio recibido en Documento
                doc = Documento.objects.create(
                    numero_documento=numero_doc_recibido,
                    fecha_documento=fecha_doc,
                    dependencia=dependencia,
                    asunto=asunto,
                    destinatarios=dest_limpios,
                    descripcion_breve=descripcion,
                    nombre_remitente=remitente_nombre,
                    cargo_remitente=remitente_cargo,
                    estado='Registrado',
                    tipo_documento_id=tipo_doc_id
                )

                # 3. Guardar el Turno
                turno = Turno.objects.create(
                    numero_documento=num_doc,
                    documento=doc,
                    fecha_recepcion=fecha_recepcion,
                    indicacion=indicacion,
                    limite=limite,
                    urgente=urgente,
                    usuario=request.user,
                    activo=True
                )

                serializer = TurnoSerializer(turno)
                return Response(serializer.data, status=status.HTTP_201_CREATED)

        except Exception as e:
            return Response(
                {'error': f'Error al registrar el turno: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class TurnoDetalleView(APIView):
    def get(self, request, pk):
        turno = get_object_or_404(
            Turno.objects.select_related('documento', 'documento__tipo_documento', 'numero_documento'),
            pk=pk
        )
        serializer = TurnoSerializer(turno)
        return Response(serializer.data, status=status.HTTP_200_OK)

    def patch(self, request, pk):
        turno = get_object_or_404(Turno.objects.select_related('documento'), pk=pk)

        if not turno.activo:
            return Response(
                {'error': 'No se puede editar un turno cancelado.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        data = request.data
        with transaction.atomic():
            doc = turno.documento
            if 'tipo_documento_id' in data:
                doc.tipo_documento_id = data['tipo_documento_id']
            if 'numero_documento' in data:
                doc.numero_documento = data['numero_documento'].strip().upper()
            if 'fecha_documento' in data:
                doc.fecha_documento = data['fecha_documento']
            if 'asunto' in data:
                doc.asunto = data['asunto'].strip().upper()
            if 'dependencia' in data:
                doc.dependencia = data['dependencia'].strip().upper()
            if 'nombre_remitente' in data:
                doc.nombre_remitente = data['nombre_remitente'].strip().upper()
            if 'cargo_remitente' in data:
                doc.cargo_remitente = data['cargo_remitente'].strip().upper()
            if 'descripcion_breve' in data:
                doc.descripcion_breve = data['descripcion_breve'].strip()

            # Usamos el helper centralizado para limpiar y guardar el arreglo JSON
            if 'destinatarios' in data:
                dest_limpios = limpiar_y_registrar_destinatarios(data['destinatarios'])
                if not dest_limpios:
                    return Response(
                        {'error': 'Debes capturar al menos un destinatario válido.'},
                        status=status.HTTP_400_BAD_REQUEST
                    )
                doc.destinatarios = dest_limpios

            doc.estado = 'Editado'
            doc.save()

            if 'fecha_recepcion' in data:
                turno.fecha_recepcion = data['fecha_recepcion']
            if 'indicacion' in data:
                turno.indicacion = data['indicacion'].strip().upper()
            if 'limite' in data:
                turno.limite = data['limite'] or None
            if 'urgente' in data:
                turno.urgente = bool(data['urgente'])

            turno.save()

        serializer = TurnoSerializer(turno)
        return Response(serializer.data, status=status.HTTP_200_OK)


class TurnoCancelarView(APIView):
    # CANCELAR TURNO Y LIBERAR FOLIO (POST /api/turnos/<int:pk>/cancelar/)
    def post(self, request, pk):
        turno = get_object_or_404(
            Turno.objects.select_related('documento', 'numero_documento'),
            pk=pk
        )

        with transaction.atomic():
            turno.activo = False
            turno.fecha_cancelacion = timezone.now()
            turno.save(update_fields=['activo', 'fecha_cancelacion'])

            turno.documento.estado = 'Cancelado'
            turno.documento.save(update_fields=['estado'])

            liberar_folio(turno.numero_documento)

        serializer = TurnoSerializer(turno)
        return Response(serializer.data, status=status.HTTP_200_OK)

class PaqueteView(APIView):
    # LISTADO DEL DÍA (GET /api/paquetes/?fecha=2026-12-22)
    def get(self, request):
        fecha = request.query_params.get('fecha')
        if not fecha:
            return Response(
                {'error': 'El parámetro fecha (YYYY-MM-DD) es obligatorio.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        queryset = Paquete.objects.select_related(
            'area_destino',
            'departamento_destino'
        ).filter(
            fecha_recepcion__date=fecha,
            activo=True
        ).order_by('-fecha_recepcion', '-id')

        serializer = PaqueteSerializer(queryset, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)

    # REGISTRAR PAQUETE (POST /api/paquetes/)
    def post(self, request):
        data = request.data
        area_id = data.get('area_destino')
        depto_id = data.get('departamento_destino') or None
        fecha_recepcion = data.get('fecha_recepcion') or timezone.now()
        remitente = data.get('remitente', '').strip().upper()
        tipo_paquete = data.get('tipo_paquete', 'SOBRE CERRADO').strip().upper()
        guia = data.get('guia_referencia', '').strip().upper() or 'SIN GUÍA'
        fecha_doc = data.get('fecha_documento') or None
        observaciones = data.get('observaciones', '').strip().upper()

        if not area_id or not remitente or not observaciones:
            return Response(
                {'error': 'Área destino, remitente y observaciones son obligatorios.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        paquete = Paquete.objects.create(
            area_destino_id=area_id,
            departamento_destino_id=depto_id,
            fecha_recepcion=fecha_recepcion,
            remitente=remitente,
            tipo_paquete=tipo_paquete,
            guia_referencia=guia,
            fecha_documento=fecha_doc,
            observaciones=observaciones,
            usuario=request.user,
            activo=True
        )

        serializer = PaqueteSerializer(paquete)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

class PaqueteDetalleView(APIView):
    # EDITAR PAQUETE (PATCH /api/paquetes/<int:pk>/)
    def patch(self, request, pk):
        paquete = get_object_or_404(Paquete, pk=pk, activo=True)
        data = request.data

        if 'area_destino' in data:
            paquete.area_destino_id = data['area_destino']
        if 'departamento_destino' in data:
            paquete.departamento_destino_id = data['departamento_destino'] or None
        if 'fecha_recepcion' in data:
            paquete.fecha_recepcion = data['fecha_recepcion']
        if 'remitente' in data:
            paquete.remitente = data['remitente'].strip().upper()
        if 'tipo_paquete' in data:
            paquete.tipo_paquete = data['tipo_paquete'].strip().upper()
        if 'guia_referencia' in data:
            paquete.guia_referencia = data['guia_referencia'].strip().upper() or 'SIN GUÍA'
        if 'fecha_documento' in data:
            paquete.fecha_documento = data['fecha_documento'] or None
        if 'observaciones' in data:
            paquete.observaciones = data['observaciones'].strip().upper()

        paquete.save()
        serializer = PaqueteSerializer(paquete)
        return Response(serializer.data, status=status.HTTP_200_OK)

    # ELIMINACIÓN LÓGICA (DELETE /api/paquetes/<int:pk>/)
    def delete(self, request, pk):
        paquete = get_object_or_404(Paquete, pk=pk, activo=True)
        paquete.activo = False
        paquete.save(update_fields=['activo'])
        return Response(status=status.HTTP_204_NO_CONTENT)

class PaqueteMarcarImpresosView(APIView):
    # MARCAR LOTE COMO IMPRESO (POST /api/paquetes/marcar-impresos/)
    def post(self, request):
        ids = request.data.get('ids', [])
        if ids:
            Paquete.objects.filter(id__in=ids).update(impreso=True)
        return Response({'ok': True}, status=status.HTTP_200_OK)

class EstructuraOrganizacionalView(APIView):
    def get(self, request):
        areas = Area.objects.filter(activo=True).order_by('id')
        resultado = []

        for area in areas:
            # 1. Entrada del Área (departamento_id=None)
            resultado.append({
                'area_id': area.id,
                'departamento_id': None,
                'nombre': area.nombre,
                'siglas': area.siglas,
            })

            # 2. Departamentos hijos activos de esa Área
            deptos = Departamento.objects.filter(area=area, activo=True).order_by('id')
            for depto in deptos:
                resultado.append({
                    'area_id': area.id,
                    'departamento_id': depto.id,
                    'nombre': depto.nombre,
                    'siglas': depto.siglas,
                })

        return Response(resultado, status=status.HTTP_200_OK)

class PerfilUsuarioView(APIView):
    permission_classes = [IsAuthenticated]

    # ACTUALIZAR NOMBRE Y/O CONTRASEÑA (PATCH /api/auth/perfil/)
    def patch(self, request):
        user = request.user
        data = request.data

        # 1. Actualizar nombre y apellidos
        if 'first_name' in data:
            user.first_name = data['first_name'].strip().upper()
        if 'last_name' in data:
            user.last_name = data['last_name'].strip().upper()

        # 2. Cambio de contraseña (opcional: solo si envían password_nueva)
        password_nueva = data.get('password_nueva', '').strip()
        if password_nueva:
            password_actual = data.get('password_actual', '')
            if not user.check_password(password_actual):
                return Response(
                    {'error': 'La contraseña actual es incorrecta.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            if len(password_nueva) < 6:
                return Response(
                    {'error': 'La nueva contraseña debe tener al menos 6 caracteres.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            user.set_password(password_nueva)

        user.save()

        nombre_completo = f"{user.first_name} {user.last_name}".strip() or user.username
        return Response({
            'id': user.id,
            'username': user.username,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'nombre_completo': nombre_completo,
        }, status=status.HTTP_200_OK)
