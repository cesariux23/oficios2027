# api/services.py
from .models import SerieNumerica, NumeroDocumento, Area, Departamento, Responsable


def obtener_siguiente_folio(area_id, departamento_id, tipo_documento_id, anio):
    """
    Busca o crea la SerieNumerica correspondiente, barre NumeroDocumento buscando
    folios disponibles (cancelados) y, si no hay, incrementa el consecutivo.
    Debe ejecutarse siempre dentro de `with transaction.atomic():`.
    """
    filtro_serie = {
        'tipo_documento_id': tipo_documento_id,
        'anio': anio,
        'area_id': area_id,
    }
    if departamento_id:
        filtro_serie['departamento_id'] = departamento_id
    else:
        filtro_serie['departamento__isnull'] = True

    serie = SerieNumerica.objects.select_for_update().filter(**filtro_serie).first()

    if not serie:
        area_obj = Area.objects.get(pk=area_id)
        prefijo_base = area_obj.siglas.strip().upper()

        if departamento_id:
            depto_obj = Departamento.objects.get(pk=departamento_id)
            prefijo_base = f"{prefijo_base}/{depto_obj.siglas.strip().upper()}"

        serie = SerieNumerica.objects.create(
            area_id=area_id,
            departamento_id=departamento_id,
            tipo_documento_id=tipo_documento_id,
            anio=anio,
            prefijo=prefijo_base,
            ultimo_folio=0,
            activo=True
        )

    # Barrer folios reciclables
    num_doc = NumeroDocumento.objects.select_for_update().filter(
        serie_numerica=serie,
        disponible=True
    ).order_by('id').first()

    if num_doc:
        num_doc.disponible = False
        num_doc.save(update_fields=['disponible'])
        return num_doc

    # Incrementar consecutivo y generar folio nuevo
    serie.ultimo_folio += 1
    serie.save(update_fields=['ultimo_folio'])

    folio_formateado = f"{serie.prefijo}/{str(serie.ultimo_folio).zfill(4)}/{serie.anio}"
    return NumeroDocumento.objects.create(
        serie_numerica=serie,
        numero=folio_formateado,
        disponible=False
    )


def liberar_folio(numero_documento):
    """
    Marca un NumeroDocumento como disponible=True al cancelar una Emisión, Turno o Paquete.
    """
    if numero_documento and not numero_documento.disponible:
        numero_documento.disponible = True
        numero_documento.save(update_fields=['disponible'])


def actualizar_responsable_area(area_id, departamento_id, nombre, cargo):
    """
    Desactiva al responsable anterior de un Área/Departamento, crea el nuevo titular
    vigente y actualiza la referencia. Reutilizable en Emisión y Turnos.
    """
    nombre_limpio = nombre.strip().upper()
    cargo_limpio = cargo.strip().upper()
    if not nombre_limpio:
        return None

    target_obj = (
        Departamento.objects.select_for_update().get(pk=departamento_id)
        if departamento_id
        else Area.objects.select_for_update().get(pk=area_id)
    )

    if target_obj.responsable:
        target_obj.responsable.activo = False
        target_obj.responsable.save(update_fields=['activo'])

    nuevo_resp = Responsable.objects.create(
        nombre=nombre_limpio,
        cargo=cargo_limpio,
        activo=True
    )
    target_obj.responsable = nuevo_resp
    target_obj.save(update_fields=['responsable'])
    return nuevo_resp
