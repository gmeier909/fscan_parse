"""解析器单元测试 — 针对 result.txt 的所有内容"""
import json
import os

from fscan_parse.parser import parse_text


def d(item):
    """快捷方式：从 parser item 中取出 data dict"""
    return json.loads(item["data_json"])


def read_fixture(filename="result.txt"):
    """读取测试数据文件"""
    fixture_path = os.path.join(os.path.dirname(__file__), "..", filename)
    with open(fixture_path, "r", encoding="utf-8") as f:
        return f.read()


def test_parse_open_ports():
    text = read_fixture()
    result = parse_text(text)

    assert "open_port" in result
    ports = result["open_port"]
    # 验证来源 result.txt 的扫描结果
    assert len(ports) > 50  # result.txt 有 100+ 条端口

    # 验证具体条目
    port_445 = [p for p in ports if d(p)["port"] == 445]
    assert len(port_445) > 0


def test_parse_ms17_010():
    text = read_fixture()
    result = parse_text(text)

    assert "ms17_010" in result
    ms = {item["ip_address"] for item in result["ms17_010"]}
    assert "192.168.5.11" in ms
    assert "192.168.5.15" in ms
    assert "192.168.5.1" in ms
    assert "192.168.5.3" in ms


def test_parse_doublepulsar():
    text = read_fixture()
    result = parse_text(text)

    assert "doublepulsar" in result
    ips = {item["ip_address"] for item in result["doublepulsar"]}
    assert "192.168.5.11" in ips


def test_parse_smbghost():
    text = read_fixture()
    result = parse_text(text)

    assert "smbghost" in result
    ips = {item["ip_address"] for item in result["smbghost"]}
    assert "192.168.5.187" in ips


def test_parse_web_titles():
    text = read_fixture()
    result = parse_text(text)

    assert "web_title" in result
    web = result["web_title"]
    assert len(web) >= 15

    # 验证有标题的 URL
    urls = {d(w)["url"] for w in web}
    assert "http://192.168.5.11" in urls
    assert "https://192.168.5.200" in urls


def test_parse_host_info():
    text = read_fixture()
    result = parse_text(text)

    assert "host_info" in result
    hosts = result["host_info"]
    assert len(hosts) >= 10

    ips = {h["ip_address"] for h in hosts}
    assert "192.168.5.26" in ips
    assert "192.168.5.1" in ips


def test_parse_net_info():
    text = read_fixture()
    result = parse_text(text)

    assert "net_info" in result
    net = result["net_info"]
    assert len(net) >= 5

    ips = {n["ip_address"] for n in net}
    assert "192.168.5.26" in ips
    assert "192.168.5.11" in ips


def test_parse_mysql_cred():
    text = read_fixture()
    result = parse_text(text)

    # mysql 凭据在 result.txt 中
    mysql_items = [item for item in result.get("mysql_cred", [])]
    assert len(mysql_items) == 1
    assert mysql_items[0]["ip_address"] == "192.168.5.11"
    assert d(mysql_items[0])["port"] == 3306


def test_parse_mssql_cred():
    text = read_fixture()
    result = parse_text(text)

    mssql_items = [item for item in result.get("mssql_cred", [])]
    assert len(mssql_items) == 1
    assert mssql_items[0]["ip_address"] == "192.168.5.3"
    assert d(mssql_items[0])["port"] == 1433


def test_unique_keys():
    """验证所有结果都有唯一键"""
    text = read_fixture()
    result = parse_text(text)

    for category, items in result.items():
        for item in items:
            assert "unique_key" in item, f"Missing unique_key in {category}: {item}"
            assert item["unique_key"], f"Empty unique_key in {category}"


def test_parse_empty_text():
    result = parse_text("")
    assert result == {}


def test_parse_no_match():
    result = parse_text("some random text\nno matches here\n")
    assert result == {}
