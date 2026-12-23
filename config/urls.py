from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from core.views import RechtlichesView
from portal.views.medien import medien
from portal.views.oeffentlich import home

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home, name='home'),
    path('accounts/', include('accounts.urls')),
    path('portal/', include('portal.urls')),
    path('media/<path:pfad>', medien, name='medien'),
    path('favicon.ico', RedirectView.as_view(url='/static/img/favicon.svg')),
    path(
        'datenschutz/',
        RechtlichesView.as_view(template_name='rechtliches/datenschutz.html'),
        name='datenschutz',
    ),
    path(
        'impressum/',
        RechtlichesView.as_view(template_name='rechtliches/impressum.html'),
        name='impressum',
    ),
    path(
        'barrierefreiheit/',
        RechtlichesView.as_view(template_name='rechtliches/barrierefreiheit.html'),
        name='barrierefreiheit',
    ),
]
