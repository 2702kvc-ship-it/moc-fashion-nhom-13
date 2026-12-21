from django.db import models
from django.utils import timezone


class VarCharField(models.CharField):
    """Use the VARCHAR type where the ERD specifies it."""

    def db_type(self, connection):
        return f"varchar({self.max_length})"


class DateTime3Field(models.DateTimeField):
    def db_type(self, connection):
        return "datetime2(3)"


class TinyIntegerField(models.PositiveSmallIntegerField):
    def db_type(self, connection):
        return "tinyint"


class UniqueIdentifierField(models.UUIDField):
    def db_type(self, connection):
        return "uniqueidentifier"

    def get_db_prep_value(self, value, connection, prepared=False):
        return str(self.to_python(value)) if value is not None else None


class RowVersionField(models.BinaryField):
    """SQL Server writes this token on insert and update."""

    generated = True

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("max_length", 8)
        super().__init__(*args, **kwargs)

    def db_type(self, connection):
        return "rowversion"


def utc_timestamp():
    return DateTime3Field(
        default=timezone.now,
        db_default=models.Func(
            function="SYSUTCDATETIME",
            arity=0,
            output_field=models.DateTimeField(),
        ),
    )


