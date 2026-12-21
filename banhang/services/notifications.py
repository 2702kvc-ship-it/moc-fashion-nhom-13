import logging

from django.conf import settings
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone

from banhang.models import ThongBao

from .errors import Problem

logger = logging.getLogger(__name__)


def send(subject, message, address):
    if not address:
        return False
    try:
        return bool(send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [address]))
    except Exception:
        logger.exception("Could not deliver a Mộc Fashion notification")
        return False


def after_commit(subject, message, address):
    transaction.on_commit(lambda: send(subject, message, address), robust=True)


def publish(account_id, title, message, path):
    """Ghi thông báo cùng giao dịch nghiệp vụ để khách chỉ thấy sự kiện đã commit."""
    if account_id is not None:
        ThongBao.objects.create(tai_khoan_id=account_id, tieu_de=title, noi_dung=message, duong_dan=path)


def inbox(account, summary=False):
    items = account.thong_bao.all()
    data = {"chua_doc": items.filter(da_doc_luc__isnull=True).count()}
    if not summary:
        data["items"] = list(items.order_by("-pk").values(
            "thong_bao_id", "tieu_de", "noi_dung", "duong_dan", "tao_luc", "da_doc_luc",
        )[:20])
    return data


def mark_read(account, *, notification_id=None, through=None):
    items = account.thong_bao.all()
    if notification_id is not None:
        items = items.filter(pk=notification_id)
        if not items.exists():
            raise Problem("not_found", "Không tìm thấy thông báo.", 404)
    else:
        items = items.filter(pk__lte=through)
    items.filter(da_doc_luc__isnull=True).update(da_doc_luc=timezone.now())

