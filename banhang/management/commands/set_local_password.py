from getpass import getpass

from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError

from banhang.models import TaiKhoan
from banhang.services.accounts import require_password
from banhang.services.errors import Problem


class Command(BaseCommand):
    help = "Đặt mật khẩu cho một tài khoản local có sẵn. Mật khẩu được nhập ẩn."

    def add_arguments(self, parser):
        parser.add_argument("email")

    def handle(self, **options):
        account = TaiKhoan.objects.filter(email__iexact=options["email"]).first()
        if account is None:
            raise CommandError("Không tìm thấy tài khoản.")
        try:
            password = require_password(getpass("Mật khẩu mới: "), getpass("Xác nhận: "))
        except Problem as exc:
            raise CommandError(exc.message) from exc
        TaiKhoan.objects.filter(pk=account.pk).update(mat_khau_bam=make_password(password))
        self.stdout.write(self.style.SUCCESS("Đã cập nhật mật khẩu."))

