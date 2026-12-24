from django.urls import path

from . import views

urlpatterns = [
    path('login/', views.AnmeldenView.as_view(), name='login'),
    path('logout/', views.AbmeldenView.as_view(), name='logout'),
    path('registrieren/buerger/', views.buerger_registrieren, name='register_buerger'),
    path('registrieren/amtstraeger/', views.amtstraeger_registrieren, name='register_amtstraeger'),
    path('bestaetigung/', views.bestaetigung_anfordern, name='bestaetigung'),
    path('bestaetigung/<int:pk>/<str:token>/', views.bestaetigen, name='bestaetigen'),
    path('profil/', views.profil, name='profil'),
    path('email/', views.email_aendern, name='email_aendern'),
    path('passwort/vergessen/', views.passwort_vergessen, name='passwort_vergessen'),
    path('passwort/verschickt/', views.passwort_verschickt, name='passwort_verschickt'),
    path('passwort/neu/<uidb64>/<token>/', views.PasswortNeuView.as_view(), name='passwort_neu'),
    path('passwort/', views.PasswortAendernView.as_view(), name='passwort_aendern'),
]
