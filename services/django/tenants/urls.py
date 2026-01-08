"""
URL routing for tenants API
"""

from django.urls import path
from . import views

app_name = 'tenants'

urlpatterns = [
    # Tenant management
    path('', views.TenantListCreateView.as_view(), name='tenant-list'),
    path('<uuid:pk>/', views.TenantDetailView.as_view(), name='tenant-detail'),
    path('<uuid:pk>/verify-license/', views.TenantLicenseVerifyView.as_view(), name='tenant-verify-license'),
    path('<uuid:pk>/activate/', views.TenantActivateView.as_view(), name='tenant-activate'),
    path('<uuid:pk>/suspend/', views.TenantSuspendView.as_view(), name='tenant-suspend'),

    # Staff management
    path('<uuid:tenant_id>/staff/', views.PharmacyStaffListView.as_view(), name='staff-list'),
    path('<uuid:tenant_id>/staff/<uuid:pk>/', views.PharmacyStaffDetailView.as_view(), name='staff-detail'),
]
