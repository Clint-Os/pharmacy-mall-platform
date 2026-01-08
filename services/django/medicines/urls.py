"""URL routing for medicines API"""
from django.urls import path
from . import views

app_name = 'medicines'

urlpatterns = [
    path('', views.MedicineListView.as_view(), name='medicine-list'),
    path('<uuid:pk>/', views.MedicineDetailView.as_view(), name='medicine-detail'),
    path('search/', views.MedicineSearchView.as_view(), name='medicine-search'),
]
