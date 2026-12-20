from django.urls import path

from . import views

app_name = 'portal'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('behoerden/', views.behoerden_dashboard, name='behoerden_dashboard'),
    path('antraege/', views.antraege_liste, name='antraege_liste'),
    path('antraege/neu/', views.antrag_erstellen, name='antrag_erstellen'),
    path('antraege/<int:pk>/', views.antrag_detail, name='antrag_detail'),
    path('statistiken/', views.statistiken, name='statistiken'),
    path('notifs/gelesen/', views.notifs_gelesen, name='notifs_gelesen'),
    path('notifs/count/', views.notifs_count, name='notifs_count'),
]
