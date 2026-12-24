from django.urls import path

from .views import oeffentlich, uebersichten, vorgang

app_name = 'portal'

urlpatterns = [
    path('', uebersichten.dashboard, name='dashboard'),
    path('behoerden/', uebersichten.behoerden_dashboard, name='behoerden_dashboard'),
    path('statistiken/', oeffentlich.statistiken, name='statistiken'),
    path('statistiken/anliegen.csv', oeffentlich.statistik_csv, name='statistik_csv'),
    path('karte/', oeffentlich.karte, name='karte'),
    path('karte/anliegen.json', oeffentlich.kartendaten, name='kartendaten'),
    path('karte/lichter.json', oeffentlich.lichter, name='lichter'),
    path('karte/texte.json', oeffentlich.kartentexte, name='kartentexte'),
    path('suche.json', oeffentlich.suchverzeichnis, name='suchverzeichnis'),
    # Anliegen
    path('antraege/', oeffentlich.antraege_liste, name='antraege_liste'),
    path('antraege/neu/', vorgang.antrag_erstellen, name='antrag_erstellen'),
    path('antraege/<int:pk>/', oeffentlich.antrag_detail, name='antrag_detail'),
    path('antraege/<int:pk>/bearbeiten/', vorgang.antrag_bearbeiten, name='antrag_bearbeiten'),
    path('antraege/<int:pk>/kommentare/', vorgang.kommentieren, name='kommentieren'),
    path('antraege/<int:pk>/stimme/', vorgang.abstimmen, name='abstimmen'),
    # Verwaltung
    path(
        'antraege/<int:pk>/schritte/<int:schritt_pk>/abschliessen/',
        vorgang.schritt_abschliessen,
        name='schritt_abschliessen',
    ),
    path('antraege/<int:pk>/entscheidung/', vorgang.entscheiden, name='entscheiden'),
    path('antraege/<int:pk>/vorgang/', vorgang.vorgang_aktualisieren, name='vorgang_aktualisieren'),
    # Benachrichtigungen
    path('nachrichten/', uebersichten.benachrichtigungen, name='benachrichtigungen'),
    path('notifs/gelesen/', uebersichten.notifs_gelesen, name='notifs_gelesen'),
    path('notifs/count/', uebersichten.notifs_count, name='notifs_count'),
]
