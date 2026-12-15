from rest_framework import serializers
from .api_support import StrictInput
from .models import Persona, Terreno, Vivienda, PuntoAcceso, Participacion


class PersonaSerializer(StrictInput, serializers.ModelSerializer):
    nombre = serializers.CharField(min_length=3, max_length=120)
    class Meta:
        model = Persona
        fields = ['id', 'identificador', 'nombre', 'email']


class TerrenoSerializer(StrictInput, serializers.ModelSerializer):
    nombre = serializers.CharField(min_length=3, max_length=100)
    class Meta:
        model = Terreno
        fields = ['id', 'nombre', 'direccion', 'administrador', 'duracion_invitacion_minutos']
        read_only_fields = ['duracion_invitacion_minutos']


class ViviendaSerializer(StrictInput, serializers.ModelSerializer):
    class Meta:
        model = Vivienda
        fields = ['id', 'terreno', 'codigo', 'tipo']

    def validate(self, attrs):
        if self.instance and 'terreno' in attrs:
            if self.instance.puntos.exclude(terreno=attrs['terreno']).exists():
                raise serializers.ValidationError({'terreno': 'No se puede mover: existen puntos del terreno original.'})
        return attrs


class PuntoAccesoSerializer(StrictInput, serializers.ModelSerializer):
    nombre = serializers.CharField(min_length=3, max_length=100)
    class Meta:
        model = PuntoAcceso
        fields = ['id', 'terreno', 'vivienda', 'nombre', 'activo']

    def validate(self, attrs):
        terreno = attrs.get('terreno', getattr(self.instance, 'terreno', None))
        vivienda = attrs.get('vivienda', getattr(self.instance, 'vivienda', None))
        if vivienda and vivienda.terreno_id != terreno.pk:
            raise serializers.ValidationError({'vivienda': 'Debe pertenecer al mismo terreno.'})
        return attrs


class AsignacionInput(StrictInput, serializers.Serializer):
    persona = serializers.PrimaryKeyRelatedField(queryset=Persona.objects.all())
    tipo = serializers.ChoiceField(choices=Participacion.Tipo.choices)


class ParticipacionSerializer(StrictInput, serializers.ModelSerializer):
    class Meta:
        model = Participacion
        fields = ['id', 'persona', 'vivienda', 'tipo', 'asignada_por', 'creada']
        read_only_fields = fields
