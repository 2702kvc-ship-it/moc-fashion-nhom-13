import re
from datetime import date
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator, validate_email
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from banhang.services.errors import Problem

MISSING = object()
IMAGE_URL = URLValidator(schemes=("http", "https"))


class Data:
    """Validate the public JSON contract before passing typed values to services."""

    def __init__(self, values):
        if not hasattr(values, "get"):
            raise Problem("invalid_body", "Dữ liệu phải là một đối tượng JSON.")
        self.values = values

    @staticmethod
    def invalid(key):
        raise Problem("invalid_field", f"Trường {key} thiếu hoặc không hợp lệ.", field=key)

    def has(self, key):
        return key in self.values

    def raw(self, key, default=MISSING):
        value = self.values.get(key, default)
        if value is MISSING:
            self.invalid(key)
        return value

    def text(self, key, max_length, *, default=MISSING, strip=True, allow_blank=False):
        value = self.raw(key, default)
        if value is None and default is None:
            return None
        if isinstance(value, str):
            value = value.strip() if strip else value
            try:
                if (value or allow_blank) and len(value.encode("utf-16-le")) // 2 <= max_length and "\x00" not in value:
                    return value
            except UnicodeEncodeError:
                pass
        self.invalid(key)

    def choice(self, key, allowed, *, default=MISSING):
        value = self.raw(key, default)
        if value not in allowed:
            self.invalid(key)
        return value

    def boolean(self, key, *, default=MISSING):
        value = self.raw(key, default)
        if type(value) is not bool:
            self.invalid(key)
        return value

    def integer(self, key, *, default=MISSING, minimum=1, maximum=9223372036854775807):
        value = self.raw(key, default)
        if value is None and default is None:
            return None
        if isinstance(value, str) and len(value) <= 20 and re.fullmatch(r"-?[0-9]+", value):
            value = int(value)
        if type(value) is int and minimum <= value <= maximum:
            return value
        self.invalid(key)

    def money(self, key, *, default=MISSING, minimum=0):
        value = self.raw(key, default)
        if value is None and default is None:
            return None
        try:
            if type(value) not in (str, int, float) or len(str(value)) > 40:
                self.invalid(key)
            value = Decimal(str(value))
            if value.is_finite() and Decimal(str(minimum)) <= value < Decimal("1e17") and value == value.quantize(Decimal("0.01")):
                return value.quantize(Decimal("0.01"))
        except InvalidOperation:
            pass
        self.invalid(key)

    def email(self, key, *, default=MISSING):
        value = self.text(key, 254, default=default)
        if value is None:
            return None
        try:
            validate_email(value)
            if value.isascii():
                return value.lower()
        except ValidationError:
            pass
        self.invalid(key)

    def phone(self, key, *, default=MISSING):
        value = self.text(key, 20, default=default)
        if value is None:
            return None
        if re.fullmatch(r"\+?[0-9]{8,15}", value):
            return "0" + value[3:] if value.startswith("+84") and len(value) == 12 else value
        self.invalid(key)

    def date(self, key, *, default=MISSING):
        value = self.text(key, 10, default=default)
        if value is None:
            return None
        try:
            return date.fromisoformat(value)
        except ValueError:
            self.invalid(key)

    def timestamp(self, key, *, default=MISSING):
        value = self.text(key, 40, default=default)
        if value is None:
            return None
        try:
            parsed = parse_datetime(value)
            if parsed and timezone.is_aware(parsed):
                return parsed
        except (ValueError, OverflowError):
            pass
        self.invalid(key)

    def url(self, key, *, default=MISSING, static=False):
        value = self.text(key, 1000, default=default)
        if value is None:
            return None
        if static and re.fullmatch(r"/static/img/[A-Za-z0-9_-]+\.(jpg|jpeg|png|webp|gif)", value):
            return value
        if re.fullmatch(r"/media/images/[0-9a-f]{32}\.jpg", value):
            return value
        try:
            IMAGE_URL(value)
            return value
        except ValidationError:
            self.invalid(key)

    def images(self, key, *, limit, static=False):
        items = self.raw(key, [])
        if not isinstance(items, list) or len(items) > limit:
            self.invalid(key)
        return [
            {
                "thu_tu": index,
                "url": Data(item).url("url", static=static),
                "mo_ta_anh": Data(item).text("mo_ta_anh", 250, default=None),
            }
            for index, item in enumerate(items, 1)
        ]

    def version(self):
        value = self.text("phien_ban", 16)
        if re.fullmatch(r"[0-9a-fA-F]{16}", value):
            return bytes.fromhex(value)
        self.invalid("phien_ban")

