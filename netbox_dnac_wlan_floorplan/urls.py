from django.urls import path

from . import views

urlpatterns = [
    path('', views.FloorplanView.as_view(), name='floorplan'),
    path('api/floors/', views.FloorsAPIView.as_view(), name='api_floors'),
    path('api/generate/', views.GenerateAPIView.as_view(), name='api_generate'),
]
