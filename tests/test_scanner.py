"""
test_scanner.py — Unit tests for NetRecon modules
--------------------------------------------------
Run with: python -m pytest tests/ -v

These tests verify that the scanner logic works correctly
WITHOUT actually making network connections.
"""

import pytest
import sys
import os

# Add parent dir to path so imports work
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src.port_lists import parse_port_range, get_preset, PRESETS
from src.scanner import get_service_name


class TestPortListParsing:
    """Tests for the port range parser"""

    def test_single_port(self):
        assert parse_port_range("80") == [80]

    def test_multiple_ports(self):
        assert parse_port_range("22,80,443") == [22, 80, 443]

    def test_port_range(self):
        assert parse_port_range("1-5") == [1, 2, 3, 4, 5]

    def test_mixed_ports_and_ranges(self):
        result = parse_port_range("22,80-82,443")
        assert result == [22, 80, 81, 82, 443]

    def test_deduplication(self):
        result = parse_port_range("80,80,80")
        assert result == [80]

    def test_sorted_output(self):
        result = parse_port_range("443,22,80")
        assert result == [22, 80, 443]


class TestPresets:
    """Tests for port preset loading"""

    def test_all_presets_load(self):
        for name in PRESETS:
            ports = get_preset(name)
            assert isinstance(ports, list)
            assert len(ports) > 0

    def test_invalid_preset_raises(self):
        with pytest.raises(ValueError, match="Unknown preset"):
            get_preset("nonexistent")

    def test_web_preset_has_80_and_443(self):
        ports = get_preset("web")
        assert 80 in ports
        assert 443 in ports

    def test_database_preset_has_mysql(self):
        ports = get_preset("database")
        assert 3306 in ports  # MySQL

    def test_remote_preset_has_ssh(self):
        ports = get_preset("remote")
        assert 22 in ports  # SSH


class TestServiceNames:
    """Tests for port-to-service mapping"""

    def test_known_service(self):
        # Port 80 is always "http"
        result = get_service_name(80)
        assert result == "http"

    def test_unknown_service_returns_string(self):
        # Port 65432 is not a standard service
        result = get_service_name(65432)
        assert isinstance(result, str)
