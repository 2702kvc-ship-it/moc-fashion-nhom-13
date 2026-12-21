from banhang.services import accounts, notifications

from .http import endpoint


@endpoint(("GET",), accounts.ROLES)
def inbox(request):
    return notifications.inbox(request.account, summary=request.GET.get("summary") == "1")


@endpoint(("POST",), accounts.ROLES)
def read_one(request, notification_id):
    notifications.mark_read(request.account, notification_id=notification_id)
    return HttpResponse(status=204)


@endpoint(("POST",), accounts.ROLES)
def read_all(request):
    through = request.data.integer("den_thong_bao_id")
    notifications.mark_read(request.account, through=through)
    return HttpResponse(status=204)
from django.http import HttpResponse

