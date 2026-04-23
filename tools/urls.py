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
    path('api/merge-zip', views.process_merge_zip, name='process_merge_zip'),
    path('api/split-zip', views.process_split_zip, name='process_split_zip'),
    path('api/view-zip', views.process_dummy, name='process_view_zip'),
    path('api/zip-to-tar', views.process_zip_to_tar, name='process_zip_to_tar'),
    path('api/tar-to-zip', views.process_tar_to_zip, name='process_tar_to_zip'),
    path('api/zip-to-7z', views.process_dummy, name='process_zip_to_7z'),
    path('api/7z-to-zip', views.process_dummy, name='process_7z_to_zip'),
    path('api/protect-zip', views.process_protect_zip, name='process_protect_zip'),
    path('api/unlock-zip', views.process_unlock_zip, name='process_unlock_zip'),
]