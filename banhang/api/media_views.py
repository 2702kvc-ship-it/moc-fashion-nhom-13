from uuid import uuid4

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

from banhang.services.accounts import hit_limit
from banhang.services.images import check_upload_length, jpeg_bytes
from .http import ADMIN, CUSTOMER, endpoint

@endpoint(("POST",), (*CUSTOMER, *ADMIN), multipart=True)
def image_upload(request):
    hit_limit("image-upload", request.account.pk, 30, 3600)
    check_upload_length(request.META.get("CONTENT_LENGTH", ""))
    content = jpeg_bytes(request.FILES.get("anh"))
    name = default_storage.save(f"images/{uuid4().hex}.jpg", ContentFile(content))
    return {"url": default_storage.url(name)}, 201

