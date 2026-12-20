from django.urls import path

from . import views

urlpatterns = [
    path('login/', views.AnmeldenView.as_view(), name='login'),
    path('logout/', views.abmelden, name='logout'),
    path('registrieren/buerger/', views.buerger_registrieren, name='register_buerger'),
    path('registrieren/amtstraeger/', views.amtstraeger_registrieren, name='register_amtstraeger'),
    path('profil/', views.profil, name='profil'),
]
