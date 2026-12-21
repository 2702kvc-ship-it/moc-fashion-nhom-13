from django.core.management.base import BaseCommand, CommandError

from banhang.services import payment_gateways, payments


class Command(BaseCommand):
    help = "Chủ động đối soát giao dịch đang chờ kết quả ở các cổng sandbox đã bật."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=25)

    def handle(self, **options):
        limit = options["limit"]
        if not 1 <= limit <= 100:
            raise CommandError("--limit phải từ 1 đến 100.")
        if not payment_gateways.configured_gateways():
            raise CommandError("Cần cấu hình ít nhất một cổng sandbox.")
        for payment in payments.review_queue()[:limit]:
            result = payments.reconcile(payment)
            self.stdout.write(f"{result.pk} {result.trang_thai}")

