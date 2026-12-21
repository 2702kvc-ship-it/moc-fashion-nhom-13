from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path, re_path
from django.views.generic import RedirectView

from showcase.views import live_shop

urlpatterns = [
    path("api/v1/", include("banhang.api.urls")),
    path("", live_shop, name="home"),
    path(
        "payment/<int:order_id>/momo-return/<int:payment_id>/",
        RedirectView.as_view(url="/payment/%(order_id)s/?gateway_return=1&payment_id=%(payment_id)s"),
        name="momo-return",
    ),
    re_path(
        r"^(?:products(?:/[1-9]\d*)?|product/[1-9]\d*|promotions|contact|login|register|verify|forgot-password|reset-password"
        r"|cart|checkout|payment/[1-9]\d*|order-success/[1-9]\d*"
        r"|account(?:/(?:orders(?:/[1-9]\d*)?|addresses|security|support(?:/[1-9]\d*)?))?"
        r"|manage(?:/(?:orders(?:/[1-9]\d*)?|products(?:/[1-9]\d*)?|categories|inventory(?:/[1-9]\d*)?"
        r"|accounts|promotions|support(?:/[1-9]\d*)?|reports|tasks|feedback(?:/(?:danh-gia|ho-tro)/[1-9]\d*)?))?)/$",
        live_shop, name="shop-page",
    ),
]
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

