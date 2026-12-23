from typing import Any

from django.contrib import admin
from django.http import HttpRequest

from .models import Abstimmung, Antrag, Benachrichtigung, Entscheidung, Kommentar, WorkflowSchritt


class NurKorrektur(admin.ModelAdmin):
    """Neue Einträge entstehen nur im Portal, dort gelten die Regeln des Ablaufs."""

    def has_add_permission(self, _request: HttpRequest, *_args: Any) -> bool:
        return False


class WorkflowSchrittInline(admin.TabularInline):
    model = WorkflowSchritt
    extra = 0
    can_delete = False
    autocomplete_fields = ['bearbeiter']
    readonly_fields = [
        'schritt_nr',
        'bezeichnung',
        'rolle_label',
        'deadline',
        'status',
        'abgeschlossen_am',
    ]
    fields = [
        'schritt_nr',
        'bezeichnung',
        'rolle_label',
        'status',
        'bearbeiter',
        'deadline',
        'abgeschlossen_am',
        'notiz',
    ]


@admin.register(Antrag)
class AntragAdmin(NurKorrektur):
    list_display = [
        'aktenzeichen',
        'titel',
        'kategorie',
        'status',
        'prioritaet',
        'ersteller',
        'erstellt_am',
        'gesamtdeadline',
    ]
    list_filter = ['kategorie', 'status', 'stadtbezirk', 'prioritaet', 'oeffentlich']
    list_select_related = ['ersteller']
    search_fields = ['titel', 'aktenzeichen', 'beschreibung']
    list_editable = ['prioritaet']
    autocomplete_fields = ['ersteller', 'zugewiesen_an']
    readonly_fields = [
        'aktenzeichen',
        'status',
        'abstimmung_aktiv',
        'abstimmung_ende',
        'gesamtdeadline',
        'erstellt_am',
        'aktualisiert_am',
        'fortschritt_prozent',
    ]
    inlines = [WorkflowSchrittInline]
    date_hierarchy = 'erstellt_am'


@admin.register(WorkflowSchritt)
class WorkflowSchrittAdmin(NurKorrektur):
    list_display = ['antrag', 'schritt_nr', 'bezeichnung', 'status', 'bearbeiter', 'deadline']
    list_filter = ['status']
    list_select_related = ['antrag', 'bearbeiter']
    search_fields = ['antrag__aktenzeichen', 'bezeichnung']
    readonly_fields = ['antrag', 'schritt_nr', 'status', 'abgeschlossen_am']
    autocomplete_fields = ['bearbeiter']


@admin.register(Kommentar)
class KommentarAdmin(admin.ModelAdmin):
    list_display = ['autor', 'antrag', 'ist_behoerden_kommentar', 'erstellt_am', 'oeffentlich']
    list_filter = ['ist_behoerden_kommentar', 'oeffentlich']
    list_select_related = ['antrag', 'autor']
    list_editable = ['oeffentlich']
    autocomplete_fields = ['antrag', 'autor']


@admin.register(Abstimmung)
class AbstimmungAdmin(NurKorrektur):
    list_display = ['buerger', 'antrag', 'stimme', 'erstellt_am']
    list_filter = ['stimme']
    list_select_related = ['antrag', 'buerger']
    readonly_fields = ['antrag', 'buerger', 'stimme']


@admin.register(Entscheidung)
class EntscheidungAdmin(NurKorrektur):
    list_display = ['antrag', 'amtstraeger', 'ergebnis', 'erstellt_am']
    list_filter = ['ergebnis']
    list_select_related = ['antrag', 'amtstraeger']
    readonly_fields = ['antrag', 'amtstraeger', 'ergebnis']


@admin.register(Benachrichtigung)
class BenachrichtigungAdmin(admin.ModelAdmin):
    list_display = ['empfaenger', 'typ', 'gelesen', 'erstellt_am']
    list_filter = ['typ', 'gelesen']
    list_select_related = ['empfaenger']
    autocomplete_fields = ['empfaenger', 'antrag']
