from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from .models import Departamento, Area
from .models import Documento, TipoDocumento, Emision, Responsable


class ResponsableSerializer(serializers.ModelSerializer):
    class Meta:
        model = Responsable
        fields = ['id', 'nombre', 'cargo', 'activo']

class AreaSerializer(serializers.ModelSerializer):
    responsable = ResponsableSerializer(read_only=True)

    class Meta:
        model = Area
        fields = ['id', 'nombre', 'siglas', 'activo', 'responsable']

class DepartamentoSerializer(serializers.ModelSerializer):
    responsable = ResponsableSerializer(read_only=True)

    class Meta:
        model = Departamento
        fields = ['id', 'nombre', 'siglas', 'nivel', 'activo', 'responsable']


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
            'nombre_destinatario',
            'cargo_destinatario',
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
            'nombre': self.user.first_name.strip() or self.user.username,
            'nombre_completo': f"{self.user.first_name} {self.user.last_name}".strip() or self.user.username,
            'area': area,
            'departamento': depto,
            'direccion': direccion_data,
        }
        return data
