from django.urls import path, re_path
from showcase.views import interface

urlpatterns = [
    path('', interface, name='home'),
    re_path(r'^(?:products|product/\d+|promotions|contact|login|register|verify|forgot-password|reset-password|cart|checkout|payment/[^/]+|order-success/[^/]+|account(?:/(?:orders(?:/[^/]+)?|addresses|security|support))?|manage(?:/(?:orders|products|categories|inventory|accounts|promotions|support|reports|tasks|feedback))?)/$', interface, name='interface'),
]
