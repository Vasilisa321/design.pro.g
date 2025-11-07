from django.urls import path
from . import views

urlpatterns = [
    path('', views.admin_dashboard, name='admin_dashboard'),
    path('application/<int:pk>/', views.update_application_status, name='update_application_status'),
    path('categories/', views.manage_categories, name='manage_categories'),
]