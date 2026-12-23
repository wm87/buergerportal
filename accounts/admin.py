from collections.abc import Iterable

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.db.models import Count, QuerySet
from django.db.models.functions import Lower
from django.http import HttpRequest

from .models import CustomUser


class MehrfacheAdresse(admin.SimpleListFilter):
    """Findet Konten, die sich eine E-Mail-Adresse teilen, etwa vor einer Freischaltung."""

    title = 'E-Mail-Adresse'
    parameter_name = 'adresse'

    def lookups(self, *_args: object) -> Iterable[tuple[str, str]]:
        return [('mehrfach', 'mehrfach verwendet')]

    def queryset(
        self, _request: HttpRequest, queryset: QuerySet[CustomUser]
    ) -> QuerySet[CustomUser]:
        if self.value() != 'mehrfach':
            return queryset
        mehrfach = (
            CustomUser.objects.exclude(email='')
            .order_by()
            .values(adresse=Lower('email'))
            .annotate(anzahl=Count('pk'))
            .filter(anzahl__gt=1)
        )
        return queryset.annotate(adresse=Lower('email')).filter(
            adresse__in=mehrfach.values('adresse')
        )


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'display_name', 'rolle', 'verifiziert', 'is_active']
    list_filter = ['rolle', 'verifiziert', 'is_active', MehrfacheAdresse]
    list_editable = ['verifiziert', 'is_active']
    search_fields = ['username', 'email', 'vorname', 'nachname', 'dienstausweis_nr']
    fieldsets = (
        *(UserAdmin.fieldsets or ()),
        ('Rolle und Freigabe', {'fields': ('rolle', 'verifiziert')}),
        (
            'Dienstliche Angaben',
            {'fields': ('behoerde', 'abteilung', 'dienstbezeichnung', 'dienstausweis_nr')},
        ),
        (
            'Kontakt',
            {
                'fields': (
                    ('vorname', 'nachname'),
                    'strasse',
                    ('plz', 'ort'),
                    'telefon',
                    'bio',
                    'profilbild',
                )
            },
        ),
    )
    actions = ['verifizieren']

    @admin.action(description='Ausgewählte Konten freischalten')
    def verifizieren(self, request: HttpRequest, queryset: QuerySet[CustomUser]) -> None:
        anzahl = queryset.update(verifiziert=True)
        self.message_user(request, f'{anzahl} Konten freigeschaltet.')
