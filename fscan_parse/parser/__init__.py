import re
import hashlib
import json


# ============================================================
# 所有解析规则 — 每个规则返回 (category, list_of_result_dicts)
# ============================================================

def parse_text(raw_text: str) -> dict:
    """解析 fscan 输出文本，返回 {category: [result_dict, ...]}"""
    results = {}

    categories = [
        _parse_open_ports,
        _parse_ms17_010,
        _parse_doublepulsar,
        _parse_smbghost,
        _parse_web_titles,
        _parse_host_info,
        _parse_net_info,
        _parse_credentials,
    ]

    for fn in categories:
        try:
            output = fn(raw_text)
            # 支持两种返回: (cat_name, [items]) 或 {cat_name: [items]}
            if isinstance(output, tuple):
                cat_name, items = output
                _merge_category(results, cat_name, items)
            elif isinstance(output, dict):
                for cat_name, items in output.items():
                    _merge_category(results, cat_name, items)
        except Exception:
            continue

    return results


def _merge_category(results: dict, cat_name: str, items: list):
    """将条目合并到 results 字典中（按 unique_key 去重）"""
    if not items:
        return
    if cat_name in results:
        existing_keys = {item["unique_key"] for item in results[cat_name]}
        for item in items:
            if item["unique_key"] not in existing_keys:
                results[cat_name].append(item)
    else:
        results[cat_name] = list(items)


def parse_and_flatten(raw_text: str) -> list:
    """解析并返回扁平化的结果列表，用于直接存入数据库"""
    grouped = parse_text(raw_text)
    flat = []
    for category, items in grouped.items():
        for item in items:
            flat.append({
                "category": item["category"],
                "ip_address": item.get("ip_address"),
                "port": item.get("port"),
                "data_json": item["data_json"],
                "unique_key": item["unique_key"],
            })
    return flat


def _parse_open_ports(text: str):
    """192.168.5.26:135 open"""
    items = []
    for m in re.finditer(r"^(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}):(\d+)\s+open\s*$", text, re.MULTILINE):
        ip, port = m.group(1), int(m.group(2))
        items.append({
            "category": "open_port",
            "ip_address": ip,
            "port": port,
            "data_json": json.dumps({"ip": ip, "port": port}, ensure_ascii=False),
            "unique_key": f"open_port|{ip}|{port}",
        })
    return "open_port", items


def _parse_ms17_010(text: str):
    """[+] 192.168.5.11	MS17-010	(Windows Server 2008 R2 ...)"""
    items = []
    for m in re.finditer(r"^\[\+\]\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\s+MS17-010\s*\((.+?)\)\s*$", text, re.MULTILINE):
        ip, os_ver = m.group(1), m.group(2).strip()
        items.append({
            "category": "ms17_010",
            "ip_address": ip,
            "port": 445,
            "data_json": json.dumps({"ip": ip, "os_version": os_ver}, ensure_ascii=False),
            "unique_key": f"ms17_010|{ip}",
        })
    return "ms17_010", items


def _parse_doublepulsar(text: str):
    """[+] 192.168.5.11 has DOUBLEPULSAR SMB IMPLANT"""
    items = []
    for m in re.finditer(r"^\[\+\]\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\s+has\s+DOUBLEPULSAR\s+SMB\s+IMPLANT\s*$", text, re.MULTILINE):
        ip = m.group(1)
        items.append({
            "category": "doublepulsar",
            "ip_address": ip,
            "port": 445,
            "data_json": json.dumps({"ip": ip, "desc": "DOUBLEPULSAR SMB IMPLANT"}, ensure_ascii=False),
            "unique_key": f"doublepulsar|{ip}",
        })
    return "doublepulsar", items


def _parse_smbghost(text: str):
    """[+] 192.168.5.187 CVE-2020-0796 SmbGhost Vulnerable"""
    items = []
    for m in re.finditer(r"^\[\+\]\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\s+CVE-2020-0796\s+SmbGhost\s+Vulnerable\s*$", text, re.MULTILINE):
        ip = m.group(1)
        items.append({
            "category": "smbghost",
            "ip_address": ip,
            "port": 445,
            "data_json": json.dumps({"ip": ip, "cve": "CVE-2020-0796"}, ensure_ascii=False),
            "unique_key": f"smbghost|{ip}",
        })
    return "smbghost", items


def _parse_web_titles(text: str):
    """[*] WebTitle:http://192.168.5.26:47001 code:404 len:315    title:Not Found"""
    items = []
    for m in re.finditer(r"^\[\*\]\s+WebTitle:\s*(https?://\S+?)\s+code:(\d+)\s+len:(\d+)\s+title:(.*?)\s*$", text, re.MULTILINE):
        url, code, length, title = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4).strip()
        if title == "None":
            title = ""
        # 提取 IP
        ip_match = re.search(r"://(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})", url)
        ip = ip_match.group(1) if ip_match else ""
        items.append({
            "category": "web_title",
            "ip_address": ip,
            "port": None,
            "data_json": json.dumps({"url": url, "code": code, "len": length, "title": title}, ensure_ascii=False),
            "unique_key": f"web_title|{url}",
        })
    return "web_title", items


def _parse_host_info(text: str):
    """[*] 192.168.5.26         WORKGROUP\MDC-2             Windows Server 2012 R2 Standard 9600"""
    items = []
    for m in re.finditer(
        r"^\[\*\]\s+(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\s+(WORKGROUP\\([^\s]+))\s+(.*?)\s*$",
        text, re.MULTILINE
    ):
        ip, domain_hostname, hostname, os_ver = m.group(1), m.group(2), m.group(3), m.group(4).strip()
        items.append({
            "category": "host_info",
            "ip_address": ip,
            "port": None,
            "data_json": json.dumps({"ip": ip, "domain_hostname": domain_hostname, "hostname": hostname, "os_version": os_ver}, ensure_ascii=False),
            "unique_key": f"host_info|{ip}",
        })
    return "host_info", items


def _parse_net_info(text: str):
    """NetInfo: 多行块"""
    items = []
    seen = set()
    for m in re.finditer(r"NetInfo:\s*\n\[\*\](\S+)\n((?:\s+\[->\][^\n]+\n?)+)", text):
        ip = m.group(1).strip()
        if ip in seen:
            continue
        seen.add(ip)
        interfaces = []
        for line in m.group(2).strip().split("\n"):
            iface_match = re.match(r"\s*\[->\]\s*(.+)", line)
            if iface_match:
                interfaces.append(iface_match.group(1).strip())
        items.append({
            "category": "net_info",
            "ip_address": ip,
            "port": None,
            "data_json": json.dumps({"ip": ip, "interfaces": interfaces}, ensure_ascii=False),
            "unique_key": f"net_info|{ip}",
        })
    return "net_info", items


def _parse_credentials(text: str):
    """
    通用凭据解析:
    [+] mysql:192.168.5.11:3306:root
    [+] mssql:192.168.5.3:1433:sa sa
    [+] ssh:192.168.1.1:22:root password123
    """
    items = []
    for m in re.finditer(
        r"^\[\+\]\s+(\w+):(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}):(\d+):(\S+)(?:[ \t]+(.*?))?\s*$",
        text, re.MULTILINE
    ):
        proto, ip, port_str, user, password = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5) or ""
        port = int(port_str)
        password = password.strip()

        category = f"{proto}_cred"
        items.append({
            "category": category,
            "ip_address": ip,
            "port": port,
            "data_json": json.dumps({"protocol": proto, "ip": ip, "port": port, "username": user, "password": password}, ensure_ascii=False),
            "unique_key": f"{category}|{ip}|{port}",
        })
    # 按协议类型分组返回
    grouped = {}
    for item in items:
        cat = item["category"]
        if cat not in grouped:
            grouped[cat] = []
        grouped[cat].append(item)
    return grouped
