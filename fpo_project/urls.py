from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from core import views as core_views

urlpatterns = [
    path('admin/register/', core_views.admin_register, name='admin_register'),
    path('admin/verify/', core_views.admin_verify, name='admin_verify'),
    path('admin/send-action-code/', core_views.send_action_code, name='send_action_code'),
    path('admin/verify-action-code/', core_views.verify_action_code, name='verify_action_code'),
    path('grappelli/', include('grappelli.urls')),
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
    path('cours/', include('courses.urls')),
    path('calendrier/', include('calendrier.urls')),
    path('api/', include('chatbot.urls')),
     path('accounts/', include('django.contrib.auth.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

