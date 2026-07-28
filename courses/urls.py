from django.urls import path
from . import views

app_name = 'courses'

urlpatterns = [
    path('', views.courses_home, name='home'),
    path('filiere/<int:filiere_id>/', views.filiere_detail, name='filiere_detail'),
    path('semestre/<int:semester_id>/', views.semester_detail, name='semester_detail'),
    path('module/<int:module_id>/', views.module_detail, name='module_detail'),
]
