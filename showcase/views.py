from django.shortcuts import render


def interface(request):
    """Các trang và tương tác được dựng bằng HTML/CSS/JS; không xử lý nghiệp vụ server."""
    return render(request, 'showcase.html')


def live_shop(request):
    """Serve the shell whose page modules read and write through the SQL-backed API."""
    return render(request, "shop.html")
