"""通用工具函数"""

import re


def is_valid_ip(ip: str) -> bool:
    """检查是否为合法 IPv4 地址"""
    pattern = r"^(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})$"
    m = re.match(pattern, ip)
    if not m:
        return False
    return all(0 <= int(g) <= 255 for g in m.groups())
