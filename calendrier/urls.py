from django.urls import path
from . import views

app_name = 'calendrier'

urlpatterns = [
    path('', views.calendar_view, name='calendar'),
]
