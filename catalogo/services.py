from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Comic, Reserva


def crear_reserva(*, usuario, comic_id, rut_cliente, cantidad_ejemplares):
    if not 1 <= cantidad_ejemplares <= 3:
        raise ValidationError({
            'cantidad_ejemplares': 'La cantidad debe estar entre 1 y 3.'
        })

    with transaction.atomic():
        try:
            comic = Comic.objects.select_for_update().get(pk=comic_id)
        except Comic.DoesNotExist as exc:
            raise ValidationError({
                'comic': 'El cómic seleccionado no existe.'
            }) from exc

        if not comic.disponible:
            raise ValidationError({
                'comic': 'Este cómic no está disponible para reserva.'
            })

        if cantidad_ejemplares > comic.stock:
            raise ValidationError({
                'cantidad_ejemplares': (
                    f'Solo hay {comic.stock} ejemplares disponibles.'
                )
            })

        reserva = Reserva.objects.create(
            comic=comic,
            usuario=usuario,
            nombre_cliente=usuario.first_name or usuario.get_username(),
            correo_cliente=usuario.email,
            rut_cliente=rut_cliente,
            cantidad_ejemplares=cantidad_ejemplares,
        )
        comic.stock -= cantidad_ejemplares
        comic.save(update_fields=['stock'])

    return reserva
