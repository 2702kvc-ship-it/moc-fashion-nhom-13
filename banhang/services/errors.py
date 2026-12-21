class Problem(Exception):
    def __init__(self, code, message, status=400, **details):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.details = details


def find(query, **criteria):
    item = query.filter(**criteria).first()
    if item is None:
        raise Problem("not_found", "Không tìm thấy dữ liệu.", 404)
    return item

