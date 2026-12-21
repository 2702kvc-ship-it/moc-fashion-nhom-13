from django.core.management.base import BaseCommand
from django.utils import timezone

from banhang.models import DonHang
from banhang.services.orders import expire_one


class Command(BaseCommand):
    help = "Đóng đơn chưa trả tiền khi quá hạn và giải phóng số lượng đang giữ."

    def handle(self, **options):
        expired = 0
        while True:
            order_ids = list(DonHang.objects.filter(
                trang_thai_don_hang_id="CHO_THANH_TOAN", het_han_giu_hang_luc__lte=timezone.now(),
            ).order_by("pk").values_list("pk", flat=True)[:200])
            if not order_ids:
                break
            expired += sum(expire_one(pk) for pk in order_ids)
        self.stdout.write(self.style.SUCCESS(f"Đã đóng {expired} đơn hết hạn."))

