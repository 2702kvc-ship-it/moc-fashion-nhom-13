"""Kiểm tra URL và tệp giao diện, không khởi tạo database."""
from pathlib import Path
import os
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
import django
django.setup()
from django.test import Client
from django.contrib.staticfiles import finders

routes = [
    '/', '/products/', '/product/1/', '/promotions/', '/contact/',
    '/login/', '/register/', '/verify/', '/forgot-password/', '/reset-password/',
    '/cart/', '/checkout/', '/payment/MOC1021/', '/order-success/MOC1027/',
    '/account/', '/account/addresses/', '/account/security/', '/account/support/',
    '/account/orders/', '/account/orders/MOC1023/', '/manage/',
    '/manage/orders/', '/manage/products/', '/manage/categories/',
    '/manage/inventory/', '/manage/accounts/', '/manage/promotions/',
    '/manage/support/', '/manage/reports/', '/manage/tasks/', '/manage/feedback/',
]
client = Client()
for route in routes:
    response = client.get(route)
    assert response.status_code == 200, (route, response.status_code)
    assert b'lang="vi"' in response.content, route
for asset in ['css/style.css', 'js/data.js', 'js/app.js', 'js/storefront.js',
              'js/management.js', 'js/interactions.js', 'img/hero.jpg',
              'img/story.jpg', *[f'img/p{i}.jpg' for i in range(1, 9)]]:
    assert finders.find(asset), asset
assert client.get('/page-does-not-exist/').status_code == 404
print(f'PASS: {len(routes)} URLs, all local assets, and unknown-route 404.')
