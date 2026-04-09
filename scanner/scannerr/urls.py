from django.urls import path
from scannerr.views import generate_qr,scan_qr
urlpatterns = [
    path('generate/',generate_qr,name='generate_qr'),
    path('scan/',scan_qr,name='scan_qr')

]
