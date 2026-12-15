from rest_framework import serializers, filters
from rest_framework.pagination import PageNumberPagination
from rest_framework.exceptions import ValidationError


class StrictInput:
    def to_internal_value(self, data):
        if isinstance(data, dict):
            allowed = {k for k, f in self.fields.items() if not f.read_only}
            extras = set(data) - allowed
            if extras:
                raise serializers.ValidationError({k: 'Campo no permitido.' for k in sorted(extras)})
        return super().to_internal_value(data)


class Pagination(PageNumberPagination):
    page_size = 10


def ordenar(request, queryset, allowed, default=('id',)):
    raw = request.query_params.get('ordering')
    ordering = raw.split(',') if raw else list(default)
    if not ordering or any(f.lstrip('-') not in allowed for f in ordering):
        raise ValidationError({'ordering': 'Atributos disponibles: ' + ', '.join(allowed)})
    if not any(f.lstrip('-') == 'id' for f in ordering):
        ordering.append('-id' if ordering[0].startswith('-') else 'id')
    return queryset.order_by(*ordering)


class StableOrdering(filters.BaseFilterBackend):
    def filter_queryset(self, request, queryset, view):
        return ordenar(request, queryset, getattr(view, 'ordering_fields', ['id']), getattr(view, 'ordering', ['id']))
