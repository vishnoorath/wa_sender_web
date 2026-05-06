"""
URL routing for campaign_manager app.
"""

from django.urls import path
from . import views

app_name = 'campaign_manager'

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('health/', views.health_check, name='health_check'),
    path('settings/', views.settings_view, name='settings'),
    path('settings/save/', views.save_settings, name='save_settings'),
    path('campaigns/', views.campaign_list, name='campaign_list'),
    path('campaigns/create/', views.campaign_create, name='campaign_create'),
    path('campaigns/<int:campaign_id>/', views.campaign_detail, name='campaign_detail'),
    path('campaigns/<int:campaign_id>/edit/', views.campaign_edit, name='campaign_edit'),
    path('campaigns/<int:campaign_id>/reset/', views.campaign_reset, name='campaign_reset'),
    path('campaigns/<int:campaign_id>/delete/', views.campaign_delete, name='campaign_delete'),
    path('campaigns/<int:campaign_id>/upload/', views.campaign_upload_csv, name='campaign_upload_csv'),
    path('campaigns/<int:campaign_id>/map/', views.campaign_map_columns, name='campaign_map_columns'),
    path('campaigns/<int:campaign_id>/templates/', views.campaign_template_mapping, name='campaign_template_mapping'),
    path('campaigns/<int:campaign_id>/start/', views.campaign_start, name='campaign_start'),
    path('campaigns/<int:campaign_id>/stop/', views.campaign_stop, name='campaign_stop'),
    path('campaigns/<int:campaign_id>/export/', views.campaign_export_logs, name='campaign_export_logs'),
    path('api/campaigns/<int:campaign_id>/status/', views.campaign_status_api, name='campaign_status_api'),
]
