"""
scanner.py — Core port scanning engine for NetRecon
----------------------------------------------------
This file does the actual work: connects to each port on a target IP
and reports whether it's open or closed, plus grabs service banners.
"""

import socket       # Built-in Python module for low-level network connections
import concurrent.futures  # Allows running many scans simultaneously (threading)
from datetime import datetime


# ─────────────────────────────────────────────
#  BANNER GRABBING
#  A "banner" is the greeting text a service sends when you connect.
#  e.g., SSH sends "OpenSSH 8.2p1", FTP sends "220 ProFTPD 1.3.5"
# ─────────────────────────────────────────────
def grab_banner(ip: str, port: int, timeout: float = 2.0) -> str:
    """
    Attempt to grab the service banner from an open port.

    Args:
        ip      : Target IP address (e.g., "192.168.1.1")
        port    : Port number (e.g., 80)
        timeout : Seconds to wait before giving up

    Returns:
        Banner string if successful, empty string otherwise
    """
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            # AF_INET  = IPv4 address family
            # SOCK_STREAM = TCP connection (reliable, ordered)
            s.settimeout(timeout)
            s.connect((ip, port))

            # Some services (HTTP, FTP, SSH) send data immediately on connect
            # Others need us to send a request first
            try:
                banner = s.recv(1024).decode(errors="ignore").strip()
                if banner:
                    return banner
            except Exception:
                pass

            # Try sending an HTTP GET as a fallback probe
            try:
                s.send(b"GET / HTTP/1.0\r\nHost: " + ip.encode() + b"\r\n\r\n")
                banner = s.recv(1024).decode(errors="ignore").strip()
                return banner[:200]   # Truncate long HTTP responses
            except Exception:
                pass

    except Exception:
        pass

    return ""


# ─────────────────────────────────────────────
#  SINGLE PORT SCAN
# ─────────────────────────────────────────────
def scan_port(ip: str, port: int, timeout: float = 1.0) -> dict:
    """
    Scan a single port on the target IP.

    How it works:
        1. Create a TCP socket
        2. Try to connect to ip:port
        3. If connect() succeeds  → port is OPEN
        4. If connect() fails/times out → port is CLOSED or FILTERED

    Returns a dict with scan results for this port.
    """
    result = {
        "port": port,
        "state": "closed",
        "service": get_service_name(port),
        "banner": ""
    }

    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(timeout)

            # connect_ex returns 0 on success, error code on failure
            # This is better than connect() which raises an exception on failure
            code = s.connect_ex((ip, port))

            if code == 0:
                result["state"] = "open"
                result["banner"] = grab_banner(ip, port)

    except socket.error:
        pass  # Any socket error means port is closed/unreachable

    return result


# ─────────────────────────────────────────────
#  SERVICE NAME LOOKUP
#  Maps well-known port numbers to their service names
# ─────────────────────────────────────────────
def get_service_name(port: int) -> str:
    """
    Try to resolve a port number to its service name using the OS database.
    Falls back to "unknown" if not found.

    Example: 80 → "http", 443 → "https", 22 → "ssh"
    """
    try:
        # getservbyport() checks /etc/services on Linux / Windows registry
        return socket.getservbyport(port, "tcp")
    except OSError:
        return "unknown"


# ─────────────────────────────────────────────
#  MULTI-PORT SCANNER (THREADED)
#  Scanning ports one by one is slow (each waits for timeout).
#  Threading lets us scan many ports at the same time.
# ─────────────────────────────────────────────
def scan_target(ip: str, ports: list, timeout: float = 1.0, threads: int = 100) -> dict:
    """
    Scan multiple ports on a target IP using threading.

    Args:
        ip      : Target IP address
        ports   : List of port numbers to scan
        timeout : Per-port connection timeout in seconds
        threads : Max concurrent threads (higher = faster but more resource use)

    Returns:
        dict with scan metadata + list of per-port results
    """
    print(f"\n[*] Starting scan on {ip}")
    print(f"[*] Scanning {len(ports)} ports with {threads} threads...")

    start_time = datetime.now()
    results = []

    # ThreadPoolExecutor manages a pool of worker threads
    # Each thread calls scan_port() for one port
    with concurrent.futures.ThreadPoolExecutor(max_workers=threads) as executor:
        # Submit all port scans to the thread pool
        # future_map: {Future object → port number}
        future_map = {
            executor.submit(scan_port, ip, port, timeout): port
            for port in ports
        }

        # as_completed() yields futures as they finish (not in order)
        for future in concurrent.futures.as_completed(future_map):
            try:
                result = future.result()
                results.append(result)

                # Print open ports immediately as found
                if result["state"] == "open":
                    banner_info = f" | {result['banner'][:50]}" if result["banner"] else ""
                    print(f"  [OPEN] Port {result['port']:5d}/tcp  {result['service']:15s}{banner_info}")

            except Exception as e:
                port = future_map[future]
                results.append({"port": port, "state": "error", "service": "unknown", "banner": str(e)})

    end_time = datetime.now()
    duration = (end_time - start_time).total_seconds()

    # Sort results by port number for clean output
    results.sort(key=lambda r: r["port"])

    open_ports = [r for r in results if r["state"] == "open"]
    print(f"\n[*] Scan complete: {len(open_ports)} open port(s) found in {duration:.2f}s")

    return {
        "target": ip,
        "scan_time": start_time.strftime("%Y-%m-%d %H:%M:%S"),
        "duration_seconds": round(duration, 2),
        "total_ports_scanned": len(ports),
        "open_ports_count": len(open_ports),
        "results": results
    }
