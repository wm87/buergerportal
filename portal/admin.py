from django.contrib import admin

from .models import Antrag, WorkflowSchritt, Kommentar, Abstimmung, Entscheidung, Benachrichtigung


class WorkflowSchrittInline(admin.TabularInline):
    model = WorkflowSchritt
    extra = 0
    readonly_fields = ['schritt_nr', 'bezeichnung', 'rolle_label', 'deadline', 'status', 'abgeschlossen_am']
    fields = ['schritt_nr', 'bezeichnung', 'rolle_label', 'status', 'bearbeiter', 'deadline', 'abgeschlossen_am',
              'notiz']


@admin.register(Antrag)
class AntragAdmin(admin.ModelAdmin):
    list_display = ['aktenzeichen', 'titel', 'kategorie', 'status', 'prioritaet', 'ersteller', 'erstellt_am',
                    'gesamtdeadline']
    list_filter = ['kategorie', 'status', 'prioritaet']
    search_fields = ['titel', 'aktenzeichen', 'beschreibung']
    list_editable = ['status', 'prioritaet']
    readonly_fields = ['aktenzeichen', 'erstellt_am', 'aktualisiert_am', 'fortschritt_prozent']
    inlines = [WorkflowSchrittInline]
    date_hierarchy = 'erstellt_am'


@admin.register(WorkflowSchritt)
class WorkflowSchrittAdmin(admin.ModelAdmin):
    list_display = ['antrag', 'schritt_nr', 'bezeichnung', 'status', 'bearbeiter', 'deadline']
    list_filter = ['status']
    search_fields = ['antrag__aktenzeichen', 'bezeichnung']
    list_editable = ['status']


@admin.register(Kommentar)
class KommentarAdmin(admin.ModelAdmin):
    list_display = ['autor', 'antrag', 'ist_behoerden_kommentar', 'erstellt_am', 'oeffentlich']
    list_filter = ['ist_behoerden_kommentar', 'oeffentlich']
    list_editable = ['oeffentlich']


@admin.register(Abstimmung)
class AbstimmungAdmin(admin.ModelAdmin):
    list_display = ['buerger', 'antrag', 'stimme', 'erstellt_am']
    list_filter = ['stimme']


@admin.register(Entscheidung)
class EntscheidungAdmin(admin.ModelAdmin):
    list_display = ['antrag', 'amtstraeger', 'ergebnis', 'erstellt_am']
    list_filter = ['ergebnis']


@admin.register(Benachrichtigung)
class BenachrichtigungAdmin(admin.ModelAdmin):
    list_display = ['empfaenger', 'typ', 'gelesen', 'erstellt_am']
    list_filter = ['typ', 'gelesen']
    list_editable = ['gelesen']
