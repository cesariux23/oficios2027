# api/services.py
from .models import SerieNumerica, NumeroDocumento, Area, Departamento, Directorio, Responsable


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
    Crea o recupera el contacto en Directorio y actualiza el titular vigente
    del Área o Departamento en la tabla Responsable.
    """
    nombre_limpio = nombre.strip().upper()
    cargo_limpio = cargo.strip().upper()
    if not nombre_limpio:
        return None

    contacto, _ = Directorio.objects.get_or_create(
        nombre=nombre_limpio,
        cargo=cargo_limpio,
        dependencia='IVEA',
    )

    if departamento_id:
        resp, _ = Responsable.objects.update_or_create(
            departamento_id=departamento_id,
            defaults={'directorio': contacto, 'area': None}
        )
    else:
        resp, _ = Responsable.objects.update_or_create(
            area_id=area_id,
            defaults={'directorio': contacto, 'departamento': None}
        )

    return resp

def limpiar_y_registrar_destinatarios(destinatarios_raw, registrar_en_directorio=True):
    """
    Limpia la lista de destinatarios recibida desde Vue (solo 'nombre' es obligatorio),
    normaliza a mayúsculas y opcionalmente alimenta el Directorio sin duplicados.
    """
    if not destinatarios_raw or not isinstance(destinatarios_raw, list):
        return []

    dest_limpios = []
    for d in destinatarios_raw:
        nombre = str(d.get('nombre', '')).strip().upper()
        if not nombre:
            continue

        cargo = str(d.get('cargo', '')).strip().upper()
        dependencia = str(d.get('dependencia', '')).strip().upper() or None

        dest_limpios.append({
            'nombre': nombre,
            'cargo': cargo,
            'dependencia': dependencia,
        })

        if registrar_en_directorio:
            Directorio.objects.get_or_create(
                nombre=nombre,
                cargo=cargo,
                defaults={'dependencia': dependencia}
            )

    return dest_limpios
