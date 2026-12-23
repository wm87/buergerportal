from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.db.models import QuerySet
from django.http import HttpRequest

from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = [
        'username',
        'email',
        'neue_email',
        'display_name',
        'rolle',
        'verifiziert',
        'is_active',
    ]
    list_filter = ['rolle', 'verifiziert', 'is_active']
    list_editable = ['verifiziert', 'is_active']
    readonly_fields = ['neue_email']
    search_fields = ['username', 'email', 'neue_email', 'vorname', 'nachname', 'dienstausweis_nr']
    fieldsets = (
        *(UserAdmin.fieldsets or ()),
        ('Rolle und Freigabe', {'fields': ('rolle', 'verifiziert', 'neue_email')}),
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
