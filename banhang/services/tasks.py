from django.db import transaction
from django.utils import timezone

from banhang.models import CongViec, TaiKhoan
from . import notifications
from .errors import Problem, find

STATES = ("CHUA_THUC_HIEN", "DANG_THUC_HIEN", "HOAN_THANH", "DA_HUY")
STAFF_TRANSITIONS = {"CHUA_THUC_HIEN": {"DANG_THUC_HIEN"}, "DANG_THUC_HIEN": {"HOAN_THANH"}}


def notify_assignment(task):
    notifications.publish(task.nguoi_duoc_giao_id, "Bạn được giao công việc", task.ten_cong_viec, "/manage/tasks/")


@transaction.atomic
def save_task(actor, task_id, fields, version=None):
    if "nguoi_duoc_giao_id" in fields:
        find(TaiKhoan.objects.select_for_update(), pk=fields["nguoi_duoc_giao_id"],
             vai_tro="NHAN_VIEN", trang_thai="HOAT_DONG")
    now = timezone.now()
    if "den_han_luc" in fields and fields["den_han_luc"] < now:
        raise Problem("deadline_in_past", "Thời hạn mới phải từ thời điểm hiện tại trở đi.")
    if task_id is None:
        task = CongViec.objects.create(nguoi_tao=actor, tao_luc=now, **fields)
        task.refresh_from_db()
        notify_assignment(task)
        return task

    query = CongViec.objects.select_for_update()
    if actor.vai_tro != "QUAN_LY":
        query = query.filter(nguoi_duoc_giao=actor)
    task = find(query, pk=task_id)
    if bytes(task.phien_ban) != version:
        raise Problem("stale_version", "Công việc đã thay đổi. Hãy tải lại.", 409)
    if task.trang_thai == "DA_HUY":
        raise Problem("task_canceled", "Công việc đã hủy.", 409)
    if actor.vai_tro != "QUAN_LY" and fields.get("trang_thai") not in STAFF_TRANSITIONS.get(task.trang_thai, set()):
        raise Problem("invalid_task_state", "Trạng thái tiến độ không phù hợp.", 409)
    if fields:
        previous_assignee = task.nguoi_duoc_giao_id
        CongViec.objects.filter(pk=task.pk).update(**fields)
        task.refresh_from_db()
        if previous_assignee != task.nguoi_duoc_giao_id:
            notify_assignment(task)
    return task

