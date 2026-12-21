from ipaddress import ip_address


def proxy_client_ip(get_response):
    """Use the address set by the only public proxy in the Compose deployment."""
    def middleware(request):
        value = request.META.get("HTTP_X_MOC_CLIENT_IP")
        if value:
            try:
                request.META["REMOTE_ADDR"] = str(ip_address(value))
            except ValueError:
                pass
        return get_response(request)

    return middleware
