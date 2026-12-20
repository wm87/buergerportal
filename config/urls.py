from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

from portal import views as pv

urlpatterns = [
                  path('admin/', admin.site.urls),
                  path('', pv.home, name='home'),
                  path('accounts/', include('accounts.urls')),
                  path('portal/', include('portal.urls')),
              ] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
