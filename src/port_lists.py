"""
port_lists.py — Predefined port ranges for NetRecon
----------------------------------------------------
Instead of always typing port numbers manually, this module
provides named presets for common scanning scenarios.

Why predefined lists?
  • Faster than scanning all 65535 ports
  • Focused on ports actually used by real services
  • Mirrors what professional tools like Nmap use by default
"""


# ─────────────────────────────────────────────
#  TOP 100 MOST COMMON PORTS
#  Based on Nmap's frequency data (most frequently open in the real world)
# ─────────────────────────────────────────────
TOP_100 = [
    21, 22, 23, 25, 53, 80, 110, 111, 135, 139,
    143, 443, 445, 993, 995, 1723, 3306, 3389, 5900, 8080,
    8443, 8888, 9090, 9200, 27017, 6379, 5432, 1433, 1521, 2049,
    4443, 4848, 5000, 5001, 5601, 6000, 6001, 7000, 7001, 7070,
    7443, 7474, 8000, 8001, 8008, 8009, 8010, 8081, 8082, 8083,
    8085, 8086, 8087, 8088, 8089, 8090, 8091, 8092, 8093, 8094,
    8095, 8096, 8097, 8098, 8099, 8100, 8180, 8181, 8243, 8280,
    8281, 8333, 8400, 8443, 8500, 8800, 8888, 8983, 9000, 9001,
    9002, 9080, 9090, 9091, 9100, 9200, 9300, 9418, 9999, 10000,
    10001, 10002, 10003, 10004, 10009, 10010, 49152, 49153, 49154, 49155
]

# ─────────────────────────────────────────────
#  COMMON WEB PORTS
#  For when you're specifically looking at web services
# ─────────────────────────────────────────────
WEB_PORTS = [
    80,    # HTTP — standard unencrypted web
    443,   # HTTPS — SSL/TLS encrypted web
    8080,  # HTTP alternate (common for dev servers, proxies)
    8443,  # HTTPS alternate
    8000,  # Common dev server port (Django, etc.)
    8888,  # Jupyter Notebook default
    3000,  # Node.js / React dev servers
    3001,  # React dev (alternate)
    4000,  # Various dev servers
    5000,  # Flask default dev server
    5001,  # Flask HTTPS or alternate
    9090,  # Prometheus, Cockpit
    9000,  # Various (SonarQube, Portainer)
]

# ─────────────────────────────────────────────
#  DATABASE PORTS
#  For finding exposed database services (huge security risk!)
# ─────────────────────────────────────────────
DATABASE_PORTS = [
    3306,   # MySQL / MariaDB
    5432,   # PostgreSQL
    1433,   # Microsoft SQL Server
    1521,   # Oracle Database
    27017,  # MongoDB
    6379,   # Redis
    9200,   # Elasticsearch HTTP
    9300,   # Elasticsearch cluster
    5601,   # Kibana
    7474,   # Neo4j HTTP
    7687,   # Neo4j Bolt
    8529,   # ArangoDB
    5984,   # CouchDB
    28015,  # RethinkDB
]

# ─────────────────────────────────────────────
#  REMOTE ACCESS PORTS
#  Services that allow remote control of a machine
# ─────────────────────────────────────────────
REMOTE_ACCESS_PORTS = [
    22,    # SSH — Secure Shell (Linux remote access)
    23,    # Telnet — INSECURE! (sends data in plaintext)
    3389,  # RDP — Remote Desktop Protocol (Windows)
    5900,  # VNC — Virtual Network Computing
    5901,  # VNC display :1
    5902,  # VNC display :2
    4899,  # RAdmin — Remote Administrator
    5800,  # VNC over HTTP
    5938,  # TeamViewer
    6881,  # BitTorrent (sometimes used by RATs)
]

# ─────────────────────────────────────────────
#  FULL RANGE — ALL PORTS
#  Slow but thorough. Use only when you need complete coverage.
#  65535 ports × ~1s timeout = hours without threading
#  With 500 threads ≈ 2-5 minutes
# ─────────────────────────────────────────────
ALL_PORTS = list(range(1, 65536))    # Ports 1–65535 (port 0 is reserved)

# ─────────────────────────────────────────────
#  PRESET REGISTRY
#  Maps CLI argument names to port lists.
#  Used by main.py to translate --preset flag to actual port numbers.
# ─────────────────────────────────────────────
PRESETS = {
    "top100":   TOP_100,
    "web":      WEB_PORTS,
    "database": DATABASE_PORTS,
    "remote":   REMOTE_ACCESS_PORTS,
    "all":      ALL_PORTS,
}


def get_preset(name: str) -> list:
    """
    Return a port list by preset name.

    Args:
        name : One of "top100", "web", "database", "remote", "all"

    Returns:
        List of port numbers

    Raises:
        ValueError if preset name is unknown
    """
    if name not in PRESETS:
        available = ", ".join(PRESETS.keys())
        raise ValueError(f"Unknown preset '{name}'. Available: {available}")
    return PRESETS[name]


def parse_port_range(port_string: str) -> list:
    """
    Parse a port string into a list of port numbers.

    Supports:
        "80"          → [80]
        "80,443,8080" → [80, 443, 8080]
        "1-1024"      → [1, 2, 3, ..., 1024]
        "22,80-90"    → [22, 80, 81, ..., 90]

    Args:
        port_string : Comma-separated ports and/or ranges

    Returns:
        Sorted list of unique port numbers (no duplicates)
    """
    ports = set()

    for part in port_string.split(","):
        part = part.strip()
        if "-" in part:
            # It's a range like "1-1024"
            start, end = part.split("-", 1)
            ports.update(range(int(start), int(end) + 1))
        else:
            # It's a single port like "80"
            ports.add(int(part))

    return sorted(ports)
