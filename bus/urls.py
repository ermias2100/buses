from django.urls import path
from . import views

urlpatterns = [
    path('',  views.bus_dashboard,name='dashboard'),
    path('api/location/', views.gprs_nearest_station, name='gprs'),# Arduino
]


# test request
# curl -X POST http://127.0.0.1:8000/api/location/ -d "bus_id=86552&lat=9.0249&lon=38.7469&speed=25.5"


# ngrok test
# curl -X POST https://paver-limit-gladly.ngrok-free.dev/api/location/ -d "bus_id=86552&lat=9.0249&lon=38.7469&speed=25.5"
