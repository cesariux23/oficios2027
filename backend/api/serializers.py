from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import Departamento, Area
from .models import Documento, TipoDocumento, Emision, Responsable
from .models import Turno
from .models import Paquete

class AreaSerializer(serializers.ModelSerializer):
    responsable = serializers.SerializerMethodField()

    class Meta:
        model = Area
        fields = ['id', 'nombre', 'siglas', 'activo', 'responsable']

    def get_responsable(self, obj):
        resp = getattr(obj, 'responsable_actual', None)
        if resp and resp.directorio:
            return {
                'id': resp.directorio.id,
                'nombre': resp.directorio.nombre,
                'cargo': resp.directorio.cargo,
            }
        return None


class DepartamentoSerializer(serializers.ModelSerializer):
    responsable = serializers.SerializerMethodField()

    class Meta:
        model = Departamento
        fields = ['id', 'nombre', 'siglas', 'nivel', 'activo', 'responsable']

    def get_responsable(self, obj):
        resp = getattr(obj, 'responsable_actual', None)
        if resp and resp.directorio:
            return {
                'id': resp.directorio.id,
                'nombre': resp.directorio.nombre,
                'cargo': resp.directorio.cargo,
            }
        return None


class TipoDocumentoSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoDocumento
        fields = ['id', 'tipo']

class DocumentoDetalleSerializer(serializers.ModelSerializer):
    tipo_documento = TipoDocumentoSerializer(read_only=True)

    class Meta:
        model = Documento
        fields = [
            'id',
            'numero_documento',
            'fecha_documento',
            'dependencia',
            'asunto',
            'destinatarios',
            'descripcion_breve',
            'nombre_remitente',
            'cargo_remitente',
            'estado',
            'tipo_documento',
        ]

class EmisionSerializer(serializers.ModelSerializer):
    documento = DocumentoDetalleSerializer(read_only=True)
    # Indica qué departamento/área emitió realmente el documento
    emisor_nombre = serializers.SerializerMethodField()

    class Meta:
        model = Emision
        fields = [
            'id',
            'fecha_asignacion',
            'fecha_cancelacion',
            'activo',
            'area_id',
            'departamento_id',
            'emisor_nombre',
            'documento',
            'elaboro',
        ]

    def get_emisor_nombre(self, obj):
        if obj.departamento:
            return obj.departamento.nombre
        return obj.area.nombre if obj.area else ''

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        data = super().validate(attrs)

        perfil = getattr(self.user, 'perfil', None)
        area = None
        depto = None

        if perfil:
            if perfil.departamento:
                depto = DepartamentoSerializer(perfil.departamento).data
                # Si Departamento tiene relación con Area (ej. departamento.area), la extraemos también:
                area = AreaSerializer(perfil.departamento.area).data
            elif perfil.area:
                area = AreaSerializer(perfil.area).data
        
        direccion_obj = Area.objects.filter(pk=1).first()
        direccion_data = AreaSerializer(direccion_obj).data if direccion_obj else None

        # Agregamos el objeto 'user' al JSON de respuesta para Vue
        data['user'] = {
            'id': self.user.id,
            'username': self.user.username,
            'first_name': self.user.first_name,
            'last_name': self.user.last_name,
            'nombre': self.user.first_name,
            'nombre_completo': f"{self.user.first_name} {self.user.last_name}".strip() or self.user.username,
            'area': area,
            'departamento': depto,
            'direccion': direccion_data,
        }
        return data

class TurnoSerializer(serializers.ModelSerializer):
    documento = DocumentoDetalleSerializer(read_only=True)
    folio_turno = serializers.CharField(source='numero_documento.numero', read_only=True)

    class Meta:
        model = Turno
        fields = [
            'id',
            'folio_turno',
            'fecha_recepcion',
            'indicacion',
            'limite',
            'urgente',
            'fecha_cancelacion',
            'activo',
            'documento',
        ]

class PaqueteSerializer(serializers.ModelSerializer):
    area_nombre = serializers.CharField(source='area_destino.nombre', read_only=True)
    departamento_nombre = serializers.CharField(source='departamento_destino.nombre', read_only=True, default=None)

    class Meta:
        model = Paquete
        fields = [
            'id',
            'area_destino',
            'area_nombre',
            'departamento_destino',
            'departamento_nombre',
            'fecha_recepcion',
            'remitente',
            'tipo_paquete',
            'guia_referencia',
            'fecha_documento',
            'observaciones',
            'impreso',
            'activo',
        ]