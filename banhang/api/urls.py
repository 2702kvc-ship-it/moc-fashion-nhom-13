from django.urls import path, register_converter

from . import account_views as account
from . import chat_views as chat
from . import management_views as manage
from . import notification_views as notifications
from . import payment_callbacks as callbacks
from . import shop_views as shop
from . import support_views as support
from .http import csrf
from .media_views import image_upload


class RecordId:
    regex = r"[1-9][0-9]{0,18}"

    def to_python(self, value):
        number = int(value)
        if number > 9223372036854775807:
            raise ValueError
        return number

    def to_url(self, value):
        return str(value)


register_converter(RecordId, "id")

urlpatterns = [
    path("csrf/", csrf),
    path("auth/register/", account.register),
    path("auth/otp/", account.request_otp),
    path("auth/verify/", account.verify),
    path("auth/login/", account.login),
    path("auth/logout/", account.logout),
    path("auth/session/", account.session),
    path("notifications/", notifications.inbox),
    path("notifications/read-all/", notifications.read_all),
    path("notifications/<id:notification_id>/read/", notifications.read_one),
    path("me/", account.me),
    path("me/password/", account.change_password),
    path("me/addresses/", account.addresses),
    path("me/addresses/<id:address_id>/", account.address),
    path("me/addresses/<id:address_id>/default/", account.make_default),
    path("images/", image_upload),
    path("categories/", shop.categories),
    path("products/", shop.products),
    path("variants/<id:variant_id>/parent/", shop.legacy_variant),
    path("products/<id:product_id>/", shop.product),
    path("products/<id:product_id>/reviews/", shop.product_reviews),
    path("promotions/", shop.promotions),
    path("cart/", shop.basket),
    path("cart/<id:product_id>/", shop.basket_line),
    path("checkout/quote/", shop.quote),
    path("checkout/", shop.checkout),
    path("orders/", shop.my_orders),
    path("orders/<id:order_id>/", shop.my_order),
    path("orders/<id:order_id>/actions/<slug:action>/", shop.customer_order_action),
    path("orders/<id:order_id>/lines/<id:line_id>/review/", shop.order_review),
    path("orders/<id:order_id>/payments/", shop.order_payments),
    path("payment-methods/", shop.payment_methods),
    path("payments/<id:payment_id>/", shop.payment),
    path("payments/<id:payment_id>/qr/", shop.payment_qr, name="payment-qr"),
    path("payments/momo/ipn/", callbacks.momo_ipn, name="momo-ipn"),
    path("payments/vnpay/ipn/", callbacks.vnpay_ipn, name="vnpay-ipn"),
    path("payments/zalopay/callback/", callbacks.zalopay_callback, name="zalopay-callback"),
    path("payments/shopeepay/callback/", callbacks.shopeepay_callback, name="shopeepay-callback"),
    path("payments/demo/<id:payment_id>/", shop.demo_payment, name="demo-payment"),
    path("support/contact/", support.contact),
    path("chat/", chat.inbox),
    path("chat/<id:room_id>/messages/", chat.messages),
    path("chat/send/", chat.send),
    path("chat/images/<id:message_id>/", chat.image, name="chat-image"),
    path("support/", support.my_tickets),
    path("support/<id:ticket_id>/", support.my_ticket),
    path("support/<id:ticket_id>/replies/", support.my_reply),
    path("management/accounts/", account.admin_accounts),
    path("management/accounts/<id:account_id>/", account.admin_account),
    path("management/categories/", manage.categories),
    path("management/categories/<id:category_id>/", manage.category),
    path("management/products/", manage.products),
    path("management/products/<id:product_id>/", manage.product),
    path("management/products/<id:product_id>/variants/", manage.variants),
    path("management/products/<id:product_id>/variants/<id:variant_id>/", manage.variant),
    path("management/promotions/", manage.promotions),
    path("management/promotions/<id:promo_id>/", manage.promotion),
    path("management/orders/", manage.order_list),
    path("management/orders/<id:order_id>/", manage.order),
    path("management/orders/<id:order_id>/state/", manage.order_state),
    path("management/orders/<id:order_id>/cancel-decision/", manage.cancel_decision),
    path("management/orders/<id:order_id>/return/", manage.receive_return),
    path("management/orders/<id:order_id>/payments/<id:payment_id>/", manage.reconcile_payment),
    path("management/inventory/", manage.stock),
    path("management/inventory/<id:product_id>/movements/", manage.stock_movements),
    path("management/support/", support.tickets),
    path("management/support/<id:ticket_id>/", support.ticket),
    path("management/support/<id:ticket_id>/replies/", support.reply),
    path("management/support/<id:ticket_id>/replies/<id:reply_id>/retry/", support.retry),
    path("management/reports/<slug:kind>/", manage.report),
    path("management/task-assignees/", manage.assignees),
    path("management/tasks/", manage.task_list),
    path("management/tasks/<id:task_id>/", manage.task),
    path("management/my-tasks/", manage.my_tasks),
    path("management/my-tasks/<id:task_id>/", manage.my_task),
    path("management/feedback/", support.feedback),
    path("management/feedback/<slug:kind>/<id:item_id>/", support.feedback_item),
]

