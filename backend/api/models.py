from django.db import models
from django_mysql.models import EnumField
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError


class EstadoDocumento(models.TextChoices):
    REGISTRADO = "Registrado"
    EDITADO = "Editado"
    CANCELADO = "Cancelado"

class Directorio(models.Model):
    nombre = models.CharField(max_length=250)
    cargo = models.CharField(max_length=250, blank=True, default='')
    dependencia = models.CharField(max_length=150, null=True, blank=True)

    class Meta:
        unique_together = ('nombre', 'cargo')

    def __str__(self):
        return f"{self.nombre} - {self.cargo}"


class Responsable(models.Model):
    directorio = models.ForeignKey(Directorio, on_delete=models.PROTECT, related_name='titularidades', null=True, blank=True)
    area = models.OneToOneField('Area', on_delete=models.CASCADE, null=True, blank=True, related_name='responsable_actual')
    departamento = models.OneToOneField('Departamento', on_delete=models.CASCADE, null=True, blank=True, related_name='responsable_actual')
    
    def __str__(self):
        adscripcion = self.departamento or self.area
        return f"{self.directorio.nombre} ({adscripcion})"

class Area(models.Model):
    nombre = models.CharField(max_length=150)
    siglas = models.CharField(max_length=20, blank=True, default='') # Sin unique=True
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.siglas} - {self.nombre}"

class Departamento(models.Model):
    nombre = models.CharField(max_length=150)
    siglas = models.CharField(max_length=20, blank=True, default='') # Sin unique=True
    nivel =  models.CharField(max_length=20)
    area = models.ForeignKey(Area, on_delete=models.PROTECT, null= True)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.siglas} - {self.nombre}"

class TipoDocumento(models.Model):
    tipo = models.CharField(max_length=20, unique=True)
    general = models.BooleanField(default=False, db_comment="¿Disponible para todas la areas / departamentos?")
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.id} - {self.tipo}"


class SerieNumerica(models.Model):
    tipo_documento = models.ForeignKey(TipoDocumento, on_delete=models.PROTECT)
    area = models.ForeignKey(Area, on_delete=models.PROTECT, default= 1)
    departamento = models.ForeignKey(Departamento, on_delete=models.PROTECT, null = True, blank=True)
    prefijo = models.CharField(max_length=50)
    anio= models.IntegerField(default=2027) #año
    ultimo_folio= models.IntegerField(default=0)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.id} - {self.prefijo}/000x/{self.anio} ({self.tipo_documento.tipo})"

class NumeroDocumento(models.Model):
    serie_numerica= models.ForeignKey(SerieNumerica, on_delete=models.PROTECT)
    numero = models.CharField(max_length=150)
    disponible = models.BooleanField(default=True)
    def __str__(self):
        return f"{self.id} - {self.numero} ({self.serie_numerica.tipo_documento})"


class Documento(models.Model):
    ESTADOS = [
        ('Registrado', 'Registrado'),
        ('Editado', 'Editado'),
        ('Cancelado', 'Cancelado'),
    ]

    numero_documento = models.CharField(max_length=100)
    fecha_documento = models.DateField()
    dependencia = models.CharField(max_length=150, blank=True, default='')
    asunto = models.CharField(max_length=250)
    
    # Reemplaza nombre_destinatario y cargo_destinatario por JSONField
    destinatarios = models.JSONField(default=list)
    
    descripcion_breve = models.TextField()
    nombre_remitente = models.CharField(max_length=250, blank=True, default='')
    cargo_remitente = models.CharField(max_length=250, blank=True, default='')
    estado = models.CharField(max_length=20, choices=ESTADOS, default='Registrado')
    tipo_documento = models.ForeignKey('TipoDocumento', on_delete=models.PROTECT)

    def __str__(self):
        return f"{self.numero_documento} - {self.asunto}"

class Emision(models.Model):
    numero_documento = models.ForeignKey(NumeroDocumento, on_delete=models.PROTECT, related_name='emisiones')
    documento = models.OneToOneField(Documento, on_delete=models.PROTECT, related_name='emision')
    area = models.ForeignKey(Area, on_delete=models.PROTECT, default=1)
    departamento = models.ForeignKey(Departamento, on_delete=models.PROTECT, null=True, blank=True)
    elaboro = models.CharField(max_length=250, blank=True, default='')
    usuario = models.ForeignKey(User, on_delete=models.PROTECT)
    activo = models.BooleanField(default=True)
    fecha_asignacion = models.DateTimeField(auto_now_add=True)
    fecha_cancelacion = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"Emisión: {self.documento.numero_documento} ({self.documento.fecha_documento})"

# turnos
class Turno(models.Model):
    numero_documento = models.ForeignKey(NumeroDocumento, on_delete=models.PROTECT, related_name='turnos')
    documento = models.OneToOneField(Documento, on_delete=models.PROTECT, related_name='turno')
    
    fecha_recepcion = models.DateTimeField()
    indicacion = models.TextField(default='TOME LA ACCIÓN ADECUADA')
    limite = models.DateField(null=True, blank=True)
    urgente = models.BooleanField(default=False)
    
    fecha_cancelacion = models.DateTimeField(null=True, blank=True)
    usuario = models.ForeignKey(User, on_delete=models.PROTECT)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"Turno {self.numero_documento.numero} - {self.documento.numero_documento}"

#Paquete
class Paquete(models.Model):
    TIPOS_PAQUETE = [
        ('SOBRE CERRADO', 'Sobre cerrado'),
        ('PAQUETE / CAJA', 'Paquete / Caja'),
        ('VALIJA', 'Valija'),
        ('RECIBO DE SERVICIOS', 'Recibo de servicios'),
        ('OTRO', 'Otro'),
    ]

    area_destino = models.ForeignKey(Area, on_delete=models.PROTECT, related_name='paquetes')
    departamento_destino = models.ForeignKey(Departamento, on_delete=models.PROTECT, null=True, blank=True, related_name='paquetes')
    
    fecha_recepcion = models.DateTimeField()
    remitente = models.CharField(max_length=250)
    tipo_paquete = models.CharField(max_length=50, choices=TIPOS_PAQUETE, default='SOBRE CERRADO')
    guia_referencia = models.CharField(max_length=150, blank=True, default='SIN GUÍA')
    fecha_documento = models.DateField(null=True, blank=True)
    observaciones = models.CharField(max_length=250)
    
    impreso = models.BooleanField(default=False)
    usuario = models.ForeignKey(User, on_delete=models.PROTECT)
    activo = models.BooleanField(default=True)

    def __str__(self):
        return f"Paquete #{self.id} - {self.remitente}"

# Usuarios
class Perfil(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='perfil')
    area = models.ForeignKey(Area, on_delete=models.SET_NULL, null=True, blank=True, related_name='usuarios')
    departamento = models.ForeignKey(Departamento, on_delete=models.SET_NULL, null=True, blank=True, related_name='usuarios')

    def clean(self):
        # Valida en el Admin de Django que tenga asignado uno u otro, pero no ambos ni ninguno
        if self.area and self.departamento:
            raise ValidationError("Un usuario no puede pertenecer a un Área y a un Departamento al mismo tiempo.")
        if not self.area and not self.departamento:
            raise ValidationError("Debes asignar un Área o un Departamento al usuario.")

    def __str__(self):
        adscripcion = self.departamento or self.area or "Sin adscripción"
        return f"{self.user.username} - {adscripcion}"


