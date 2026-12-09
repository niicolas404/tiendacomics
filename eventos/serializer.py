from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from catalogo.models import Comic, Editorial, Reserva
from catalogo.services import crear_reserva
from catalogo.validators import validar_rut


class EditorialSerializer(serializers.ModelSerializer):
    class Meta:
        model = Editorial
        fields = ('id', 'nombre', 'descripcion')


class ComicSerializer(serializers.ModelSerializer):
    editorial = serializers.CharField(source='editorial.nombre', read_only=True)
    agotado = serializers.SerializerMethodField()

    class Meta:
        model = Comic
        fields = (
            'id',
            'titulo',
            'editorial',
            'precio',
            'stock',
            'agotado',
            'portada',
        )

    def get_agotado(self, comic):
        return comic.stock == 0


class ComicUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comic
        fields = ('precio', 'stock', 'disponible')


class ReservaSerializer(serializers.ModelSerializer):
    comic = serializers.PrimaryKeyRelatedField(queryset=Comic.objects.all())
    comic_titulo = serializers.CharField(source='comic.titulo', read_only=True)
    rut_cliente = serializers.CharField(validators=[validar_rut])
    cantidad_ejemplares = serializers.IntegerField(
        min_value=1,
        max_value=3,
        error_messages={
            'min_value': 'La cantidad mínima es 1.',
            'max_value': 'La cantidad máxima es 3.',
        },
    )

    class Meta:
        model = Reserva
        fields = (
            'id',
            'comic',
            'comic_titulo',
            'nombre_cliente',
            'correo_cliente',
            'rut_cliente',
            'cantidad_ejemplares',
            'fecha_reserva',
            'codigo',
        )
        read_only_fields = (
            'id',
            'nombre_cliente',
            'correo_cliente',
            'fecha_reserva',
            'codigo',
        )

    def validate_comic(self, comic):
        if not comic.disponible:
            raise serializers.ValidationError(
                'Este cómic no está disponible para reserva.'
            )
        return comic

    def create(self, validated_data):
        request = self.context['request']
        comic = validated_data['comic']
        try:
            return crear_reserva(
                usuario=request.user,
                comic_id=comic.pk,
                rut_cliente=validated_data['rut_cliente'],
                cantidad_ejemplares=validated_data['cantidad_ejemplares'],
            )
        except DjangoValidationError as exc:
            detail = (
                exc.message_dict
                if hasattr(exc, 'message_dict')
                else exc.messages
            )
            raise serializers.ValidationError(detail) from exc