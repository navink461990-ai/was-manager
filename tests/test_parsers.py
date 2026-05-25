"""tests/test_parsers.py — Unit tests for WAS output parsers."""
from app.services.was_parser import (
    parse_log_output, parse_cert_output, parse_server_status, parse_was_version
)


def test_parse_log_output_empty():
    result = parse_log_output('')
    assert result['summary']['total_errors'] == 0
    assert result['summary']['total_warnings'] == 0


def test_parse_log_output_errors():
    log = (
        "[7/21/24 09:14:33:421 UTC] 00000045 SystemErr     R "
        "java.io.IOException: Connection reset\n"
        "[7/21/24 09:01:44 UTC] 00000034 W WARNING: WSVR0605W Thread pool full"
    )
    result = parse_log_output(log)
    assert result['summary']['total_warnings'] >= 1


def test_parse_server_status_started():
    stdout = "ADMU0508I: The Application Server \"server1\" is STARTED."
    result = parse_server_status(stdout)
    assert len(result['app_servers']) == 1
    assert result['app_servers'][0]['status'] == 'STARTED'


def test_parse_was_version():
    stdout = "Name                  IBM WebSphere Application Server\nVersion               9.0.5.13"
    version = parse_was_version(stdout)
    assert version == '9.0.5.13'


def test_parse_cert_output_empty():
    certs = parse_cert_output('')
    assert certs == []
