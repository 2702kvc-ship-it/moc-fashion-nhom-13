"""Prepare synthetic data and enable selected accounts in the isolated public demo."""

import json
import os
import sys

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings_sqlserver")

import django
from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.core.management import call_command
from django.db import transaction


def main():
    django.setup()
    from banhang.management.commands.enrich_demo_catalog import DEMO_DATABASES
    from banhang.management.commands.seed_demo import EMAIL_DOMAIN, SKU_PREFIX
    from banhang.models import BienTheSanPham, TaiKhoan

    if settings.DATABASES["default"]["NAME"] not in DEMO_DATABASES:
        raise SystemExit("Select an isolated demo database.")
    credentials = json.load(sys.stdin)
    if not credentials or any(not email.endswith(EMAIL_DOMAIN) for email in credentials):
        raise SystemExit("Only synthetic demo accounts can be enabled here.")

    if not TaiKhoan.objects.filter(email__endswith=EMAIL_DOMAIN).exists():
        call_command("seed_demo")
    if BienTheSanPham.objects.filter(sku__startswith=SKU_PREFIX).count() == 240:
        call_command("enrich_demo_catalog")

    with transaction.atomic():
        for email, password in credentials.items():
            if len(password) < 16:
                raise SystemExit("Use a random password of at least 16 characters.")
            account = TaiKhoan.objects.select_for_update().get(email=email, trang_thai="HOAT_DONG")
            if not check_password(password, account.mat_khau_bam):
                TaiKhoan.objects.filter(pk=account.pk).update(mat_khau_bam=make_password(password))
    print(f"Ready: {len(credentials)} synthetic demo logins.")


if __name__ == "__main__":
    main()
