from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('tool/<str:tool_id>', views.show_tool, name='show_tool'),
    path('download/<str:filename>', views.download_file, name='download_file'),
    path('dashboard/', views.dashboard_view, name='dashboard'),

    # ZIP Tools
    path('api/create-zip', views.process_create_zip, name='process_create_zip'),
    path('api/unzip', views.process_unzip, name='process_unzip'),
    path('api/rar-to-zip', views.process_rar_to_zip, name='process_rar_to_zip'),
    path('api/zip-to-rar', views.process_zip_to_rar, name='process_zip_to_rar'),
]