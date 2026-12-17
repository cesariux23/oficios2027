from django.contrib import admin
from .models import Responsable, Area, Departamento, Emision, TipoDocumento, SerieNumerica, NumeroDocumento, Documento, Directorio
from .models import Responsable

from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User
from .models import Perfil

class PerfilInline(admin.StackedInline):
    model = Perfil
    can_delete = False
    verbose_name_plural = 'Adscripción'

class UserAdmin(BaseUserAdmin):
    inlines = (PerfilInline,)

admin.site.unregister(User)
admin.site.register(User, UserAdmin)


admin.site.register(Responsable)
admin.site.register(Directorio)
admin.site.register(Area)
admin.site.register(Departamento)
admin.site.register(TipoDocumento)
admin.site.register(SerieNumerica)
admin.site.register(NumeroDocumento)
admin.site.register(Documento)
admin.site.register(Emision)
