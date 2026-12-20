from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import CustomUser


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    list_display = ['username', 'email', 'display_name', 'rolle', 'verifiziert', 'is_active']
    list_filter = ['rolle', 'verifiziert', 'is_active']
    list_editable = ['verifiziert', 'is_active']
    search_fields = ['username', 'email', 'vorname', 'nachname']
    fieldsets = UserAdmin.fieldsets + (
        ('Erweitert', {'fields': ('rolle', 'vorname', 'nachname', 'strasse', 'plz', 'ort',
                                  'telefon', 'bio', 'profilbild', 'verifiziert',
                                  'behoerde', 'abteilung', 'dienstbezeichnung')}),
    )
    actions = ['verifizieren']

    def verifizieren(self, request, qs):
        qs.update(verifiziert=True)
        self.message_user(request, f'{qs.count()} Benutzer verifiziert.')

    verifizieren.short_description = 'Ausgewählte Amtsträger verifizieren'
