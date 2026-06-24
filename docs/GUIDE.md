# NetRecon — Complete Learning Guide
### "What does every line, command, and concept actually do?"

---

## TABLE OF CONTENTS

1. [The Big Picture](#1-the-big-picture)
2. [How the Internet Works (What We're Actually Scanning)](#2-how-the-internet-works)
3. [Python Concepts Used in This Project](#3-python-concepts)
4. [File-by-File Deep Dive](#4-file-by-file-deep-dive)
5. [How All Files Connect Together](#5-how-all-files-connect)
6. [Every CLI Command Explained](#6-every-cli-command-explained)
7. [How to Upload to GitHub (Step-by-Step)](#7-github-upload-guide)
8. [What Interviewers Will Ask You](#8-interview-questions)
9. [What to Build Next](#9-what-to-build-next)

---

## 1. THE BIG PICTURE

### What is NetRecon?

NetRecon is a **port scanner**. Its job is to knock on the doors of a computer and report back which doors are open.

Every computer connected to a network has **65,535 doors** called ports. Each port can run a service:
- Port 22 → SSH (remote login)
- Port 80 → HTTP (web server)
- Port 3306 → MySQL (database)

When a port is **open**, a service is listening on it. When it's **closed**, nothing is listening.

NetRecon's job: scan a target IP, find open ports, identify what's running, and write a report.

### Why This Matters in Cybersecurity

Port scanning is **Step 1 of every penetration test**. Before attacking anything, you must know what's exposed. This is called **reconnaissance** — which is where the name "NetRecon" comes from.

Real tools like **Nmap**, **Masscan**, and **ZMap** all do exactly what NetRecon does — just more advanced.

### Data Flow (How Information Moves Through the Tool)

```
YOU TYPE:
  python main.py 192.168.1.1 --preset web

    │
    ▼
[main.py]
  - argparse reads your command
  - resolves IP (DNS lookup if hostname)
  - calls build_port_list() → [80, 443, 8080, ...]
  - calls scan_target(ip, ports)

    │
    ▼
[scanner.py → scan_target()]
  - Creates ThreadPoolExecutor with 100 threads
  - Each thread calls scan_port(ip, port)
  - scan_port() tries TCP connect()
  - If open → calls grab_banner()
  - Returns dict: {port, state, service, banner}
  - Collects all results into a list

    │
    ▼
[reporter.py → save_all()]
  - Takes the complete scan_data dict
  - Writes scan_*.json (full raw data)
  - Writes scan_*.csv (open ports only)
  - Writes scan_*.txt (human-readable summary)

    │
    ▼
YOU SEE:
  Terminal output + 3 saved files in reports/
```

---

## 2. HOW THE INTERNET WORKS

### IP Addresses

Every device on a network has an **IP address** — a unique number like `192.168.1.1`.

- **Private IPs** (inside your home/office network): `192.168.x.x`, `10.x.x.x`, `172.16.x.x`
- **Public IPs** (visible on the internet): everything else

### Ports

A port is a **logical channel** on a device. Think of it like apartment numbers in a building:
- Building address = IP address
- Apartment number = Port number
- Resident = Service (SSH, HTTP, MySQL...)

Port numbers go from **0 to 65535**:
- 0–1023: **Well-known ports** (assigned by IANA, need admin to use)
- 1024–49151: **Registered ports** (common software)
- 49152–65535: **Dynamic/private ports** (temporary use)

### TCP vs UDP

**TCP (Transmission Control Protocol)**:
- Reliable — guarantees delivery
- Has a 3-way handshake: SYN → SYN-ACK → ACK
- NetRecon uses TCP because we can detect open/closed definitively

**UDP (User Datagram Protocol)**:
- Faster but unreliable — no guarantee
- Used by DNS (port 53), DHCP (67/68), VoIP
- Harder to scan (no connection response)

### TCP 3-Way Handshake (How We Detect Open Ports)

```
NetRecon                    Target Server
    │                            │
    │──── SYN (port 80) ────────►│   "Hey, can I connect?"
    │                            │
    │◄─── SYN-ACK ───────────────│   "Yes! I'm listening."  → PORT IS OPEN
    │                            │
    │──── ACK ──────────────────►│   "Great, connected."
    │                            │

OR:

    │──── SYN (port 9999) ──────►│
    │◄─── RST (Reset) ───────────│   "Nothing here." → PORT IS CLOSED

OR:

    │──── SYN (port 8888) ──────►│
    │    (no response)            │   Timeout → PORT IS FILTERED (firewall)
```

`socket.connect_ex()` returns:
- **0** → Handshake succeeded → **OPEN**
- **Non-zero** → Failed → **CLOSED or FILTERED**

### DNS (Domain Name System)

DNS converts human-readable names to IP addresses:
```
"scanme.nmap.org" ──DNS lookup──► "45.33.32.156"
"google.com"      ──DNS lookup──► "142.250.x.x"
```

`socket.gethostbyname("scanme.nmap.org")` does this lookup for us.

---

## 3. PYTHON CONCEPTS

### 3.1 — socket (The Core of Everything)

`socket` is Python's built-in networking module. It lets Python talk to other computers.

```python
import socket

# Create a TCP socket
s = socket.socket(
    socket.AF_INET,      # Address family: IPv4
    socket.SOCK_STREAM   # Socket type: TCP (stream)
)

# Set timeout: give up after 1 second
s.settimeout(1.0)

# Try to connect to port 80 on target
result = s.connect_ex(("192.168.1.1", 80))
# result == 0 → connected (open)
# result != 0 → failed (closed)

s.close()
```

**Key socket methods:**
| Method | What It Does |
|--------|-------------|
| `socket.socket(AF_INET, SOCK_STREAM)` | Create a TCP socket |
| `s.settimeout(t)` | Set max wait time in seconds |
| `s.connect_ex((ip, port))` | Try to connect, returns 0 on success |
| `s.connect((ip, port))` | Connect, raises exception on failure |
| `s.recv(1024)` | Receive up to 1024 bytes of data |
| `s.send(data)` | Send bytes to the server |
| `s.close()` | Close the connection |
| `socket.gethostbyname(host)` | DNS: hostname → IP |
| `socket.getservbyport(port, "tcp")` | Port number → service name |

**`with` statement (context manager):**
```python
# This automatically calls s.close() when the block ends
# Even if an error occurs — no resource leaks
with socket.socket(AF_INET, SOCK_STREAM) as s:
    s.connect_ex((ip, port))
# s is automatically closed here
```

---

### 3.2 — concurrent.futures (Threading)

Without threading, scanning 100 ports takes ~100 seconds (each waits 1s for timeout).
With 100 threads, all 100 ports scan simultaneously → ~1 second total.

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

# Create a pool of 100 worker threads
with ThreadPoolExecutor(max_workers=100) as executor:

    # Submit tasks to the pool
    # Each task = one call to scan_port(ip, port)
    futures = {
        executor.submit(scan_port, ip, port): port
        for port in ports
    }
    # executor.submit() returns a "Future" object
    # A Future represents "work that will be done later"

    # as_completed() yields futures as they FINISH (not in submission order)
    for future in as_completed(futures):
        result = future.result()   # Get the return value of scan_port()
        # Do something with result...
```

**Why `as_completed()` instead of a loop?**
- `as_completed()` processes results immediately as each thread finishes
- Lets us print `[OPEN]` results in real-time as they're discovered
- More efficient than waiting for ALL threads to finish first

---

### 3.3 — argparse (Command-Line Interface)

argparse reads what the user typed and turns it into Python variables.

```python
import argparse

parser = argparse.ArgumentParser(description="My tool")

# Positional argument (required, no -- prefix)
parser.add_argument("target", help="IP address to scan")

# Optional argument with -- prefix
parser.add_argument("--ports", "-p", type=str, default=None)
parser.add_argument("--threads", "-t", type=int, default=100)
parser.add_argument("--timeout", type=float, default=1.0)

args = parser.parse_args()

# Now use args:
print(args.target)   # "192.168.1.1"
print(args.threads)  # 100
print(args.timeout)  # 1.0
```

When you type:
```
python main.py 192.168.1.1 --threads 200 --timeout 0.5
```
argparse sets:
- `args.target = "192.168.1.1"`
- `args.threads = 200`
- `args.timeout = 0.5`

---

### 3.4 — json (Data Serialization)

JSON = JavaScript Object Notation. Universal format for storing/sharing structured data.

```python
import json

data = {
    "target": "192.168.1.1",
    "open_ports": [22, 80, 443],
    "duration": 3.21
}

# Write to file (indent=4 makes it readable)
with open("report.json", "w") as f:
    json.dump(data, f, indent=4)

# Read from file
with open("report.json", "r") as f:
    loaded = json.load(f)
```

JSON output looks like:
```json
{
    "target": "192.168.1.1",
    "open_ports": [22, 80, 443],
    "duration": 3.21
}
```

---

### 3.5 — csv (Spreadsheet Files)

CSV = Comma-Separated Values. Opens in Excel, Google Sheets, LibreOffice.

```python
import csv

rows = [
    {"port": 22, "state": "open", "service": "ssh"},
    {"port": 80, "state": "open", "service": "http"},
]

with open("report.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["port", "state", "service"])
    writer.writeheader()   # Writes: port,state,service
    writer.writerows(rows) # Writes the data rows
```

---

### 3.6 — Exception Handling

Network code fails constantly. Exception handling prevents crashes.

```python
try:
    # Code that might fail
    result = s.connect_ex((ip, port))

except socket.timeout:
    # Specifically: connection timed out
    pass

except socket.error as e:
    # Any socket error
    print(f"Socket error: {e}")

except Exception as e:
    # Any other error (catch-all)
    print(f"Unexpected error: {e}")

finally:
    # Runs no matter what — for cleanup
    s.close()
```

In scanner.py, we use `except Exception: pass` in many places because:
- Network scanning generates LOTS of expected errors (connections refused, timeouts)
- We don't care WHY it failed — just that the port is closed

---

### 3.7 — Type Hints

```python
def scan_port(ip: str, port: int, timeout: float = 1.0) -> dict:
```

- `ip: str` → ip should be a string
- `port: int` → port should be an integer
- `timeout: float = 1.0` → optional, default is 1.0
- `-> dict` → function returns a dictionary

Python doesn't enforce these — they're documentation for humans.

---

## 4. FILE-BY-FILE DEEP DIVE

### 4.1 — main.py

**Role:** The front door. Reads your command, coordinates everything.

**Key functions:**

`print_banner()` — Just aesthetics. Prints the ASCII art logo.

`build_parser()` — Defines what arguments are valid. Returns an ArgumentParser object.

`resolve_target(target)` — DNS lookup.
```python
socket.gethostbyname("scanme.nmap.org")  # → "45.33.32.156"
```

`build_port_list(args)` — Decides which ports to scan:
```
--ports given?  → parse_port_range("22,80-90")
--preset given? → get_preset("web")
Neither?        → TOP_100 (default)
```

`main()` — Orchestrates everything:
1. Parse args
2. Resolve IP
3. Build port list
4. Call `scan_target()`
5. Call `save_all()`

**`if __name__ == "__main__": main()`**
- `__name__` is a special Python variable
- When you run `python main.py`, Python sets `__name__ = "__main__"`
- When another file imports main.py, `__name__ = "main"` (not `"__main__"`)
- This prevents `main()` from auto-running when imported

---

### 4.2 — src/scanner.py

**Role:** The engine. Does the actual scanning.

**`grab_banner(ip, port, timeout)`**

Banners are text a server sends when you connect. They often reveal:
- Software name and version
- Operating system hints
- Security misconfigurations

```python
# FTP banner example:
# "220 ProFTPD 1.3.5b Server (ProFTPD) [127.0.0.1]"

# SSH banner example:
# "SSH-2.0-OpenSSH_8.2p1 Ubuntu-4ubuntu0.2"

# HTTP banner example:
# "HTTP/1.1 200 OK\r\nServer: Apache/2.4.41"
```

The function:
1. Connects to the port
2. Waits for data with `s.recv(1024)` — receives up to 1024 bytes
3. If nothing arrives, sends an HTTP GET request as a probe
4. Returns whatever text arrives

**`scan_port(ip, port, timeout)`**

The core scan:
```python
code = s.connect_ex((ip, port))
if code == 0:
    result["state"] = "open"
```

**`scan_target(ip, ports, timeout, threads)`**

The threaded orchestrator:
- Creates ThreadPoolExecutor
- Submits one `scan_port()` call per port
- Collects results as they complete
- Returns structured dict with all results

**`get_service_name(port)`**

```python
socket.getservbyport(80, "tcp")   # → "http"
socket.getservbyport(22, "tcp")   # → "ssh"
socket.getservbyport(3306, "tcp") # → "mysql"
```

Uses the OS's built-in service database (`/etc/services` on Linux).

---

### 4.3 — src/reporter.py

**Role:** Saves results in three formats.

**`make_filename(target, ext)`**
```python
# Input:  target="192.168.1.1", ext="json"
# Output: "reports/scan_192_168_1_1_20240615_143022.json"
```
- Replaces dots with underscores (dots in filenames cause problems on Windows)
- Adds timestamp so each scan gets a unique file

**`save_json(scan_data)`**
- Saves the complete raw dict as JSON
- Good for feeding into other tools or scripts
- `indent=4` makes it human-readable

**`save_csv(scan_data)`**
- Only saves OPEN ports (closed ports would clutter the file)
- DictWriter maps dict keys to CSV columns automatically
- `newline=""` prevents blank lines in the CSV on Windows

**`save_txt(scan_data)`**
- Formats a professional-looking text table
- This is what you'd include in a penetration testing report
- Looks like real security tool output

---

### 4.4 — src/port_lists.py

**Role:** Defines which ports to scan in each mode.

**Why presets?**
- Scanning all 65535 ports takes minutes
- Most services run on predictable ports
- Focused scanning = faster results + less noise

**`parse_port_range("22,80-90,443")`**
```python
"22,80-90,443"
  │   │      │
  22  80,81,82,...,90  443
```
Logic:
- Split by comma → ["22", "80-90", "443"]
- For each part: if has `-`, it's a range → use `range(start, end+1)`
- Otherwise it's single → `{int(part)}`
- Use a `set` to deduplicate, then `sorted()` for ordering

---

### 4.5 — tests/test_scanner.py

**Role:** Verifies the code works correctly.

**Why write tests?**
- Catch bugs before they cause issues in real scans
- Proves to employers you write professional code
- Documents expected behavior

**pytest** — the test runner:
```bash
python -m pytest tests/ -v
# -v = verbose, shows each test name and PASSED/FAILED
```

Test structure:
```python
class TestPortListParsing:
    def test_single_port(self):
        assert parse_port_range("80") == [80]
        # assert = "this must be true, otherwise FAIL"
```

---

## 5. HOW ALL FILES CONNECT

```
main.py
├── imports → src/scanner.py      (scan_target function)
├── imports → src/reporter.py     (save_all function)
└── imports → src/port_lists.py   (get_preset, parse_port_range, TOP_100)

src/scanner.py
└── uses only Python standard library (socket, concurrent.futures, datetime)

src/reporter.py
└── uses only Python standard library (json, csv, os, datetime)

src/port_lists.py
└── uses only Python standard library (no imports needed)

tests/test_scanner.py
├── imports → src/scanner.py      (get_service_name)
└── imports → src/port_lists.py   (parse_port_range, get_preset, PRESETS)
```

**Execution order when you run `python main.py 192.168.1.1`:**

```
1. Python reads main.py
2. Executes imports at the top
3. __name__ == "__main__" → True → calls main()
4. main() calls build_parser() → parser object
5. parser.parse_args() reads sys.argv → args object
6. resolve_target(args.target) → ip string
7. build_port_list(args) → list of port numbers
8. scan_target(ip, ports, ...) is called:
     └── Creates ThreadPoolExecutor
     └── 100 threads run scan_port() simultaneously
     └── Each scan_port() may call grab_banner()
     └── Results collected into list of dicts
     └── Returns scan_data dict
9. save_all(scan_data) is called:
     └── save_json() → writes .json file
     └── save_csv()  → writes .csv file
     └── save_txt()  → writes .txt file
10. Program exits
```

---

## 6. EVERY CLI COMMAND EXPLAINED

### Running the scanner

```bash
python main.py 192.168.1.1
```
- `python` — runs the Python interpreter
- `main.py` — the script to run
- `192.168.1.1` — positional argument (required), becomes `args.target`

---

```bash
python main.py scanme.nmap.org --preset web
```
- `scanme.nmap.org` — hostname (gets DNS-resolved to IP automatically)
- `--preset web` — use the WEB_PORTS list [80, 443, 8080, 3000, 5000, ...]

---

```bash
python main.py 192.168.1.1 --ports 22,80,443,3389
```
- `--ports 22,80,443,3389` — scan exactly these 4 ports

---

```bash
python main.py 192.168.1.1 --ports 1-1024 --threads 200 --timeout 0.5
```
- `--ports 1-1024` — all ports from 1 to 1024 (1024 ports total)
- `--threads 200` — use 200 concurrent threads (faster)
- `--timeout 0.5` — only wait 0.5 seconds per port (faster, may miss slow services)

---

```bash
python main.py 192.168.1.1 --preset database --output my_reports
```
- `--preset database` — check database ports (MySQL, Postgres, MongoDB, Redis...)
- `--output my_reports` — save reports in `my_reports/` instead of `reports/`

---

### Testing

```bash
python -m pytest tests/ -v
```
- `-m pytest` — run pytest as a module
- `tests/` — look for test files in the tests/ directory
- `-v` — verbose output (shows each test name)

---


## 8. WHAT INTERVIEWERS WILL ASK YOU

These are REAL interview questions you'll face. Answer them using your own project.

**Q: "Walk me through how your port scanner works."**

A: "NetRecon uses Python's socket module to attempt TCP connections to each port on a target IP. If `connect_ex()` returns 0, the port is open. To make it fast, I used ThreadPoolExecutor to scan up to 100 ports simultaneously instead of sequentially. On open ports, it also attempts banner grabbing — receiving the first bytes a service sends, which often reveals the software version. Results are saved as JSON, CSV, and TXT reports."

---

**Q: "What's the difference between TCP and UDP scanning?"**

A: "TCP is connection-based. You attempt a full handshake — SYN, SYN-ACK, ACK — and if it completes, the port is definitively open. NetRecon uses TCP. UDP is connectionless, so you send a packet and either get a response (open) or an ICMP unreachable message (closed), or nothing (open|filtered). UDP scanning is slower and less reliable."

---

**Q: "Why do you use threading instead of just a loop?"**

A: "Sequential scanning means waiting for each port's timeout before moving to the next. At 1 second per port, 100 ports = 100 seconds. With threading, all 100 ports scan concurrently — the timeout runs in parallel, so 100 ports still take ~1 second total. I used ThreadPoolExecutor because it handles thread lifecycle automatically and lets me control max concurrent threads."

---

**Q: "What is banner grabbing and why does it matter?"**

A: "Banner grabbing is receiving the first bytes a service sends upon connection. Most services announce themselves: SSH sends its version string, FTP sends a welcome message, HTTP returns headers. In penetration testing, banners help identify software versions. If a banner says 'Apache 2.4.29', you can look up known CVEs for that version and find exploitable vulnerabilities."

---

**Q: "How would you make this scanner faster?"**

A: "Several ways:
1. Increase thread count (diminishing returns past ~500)
2. Reduce per-port timeout (trade accuracy for speed)
3. Use async I/O (asyncio) instead of threads — less overhead
4. Send SYN packets directly (raw sockets) without completing the handshake — this is how Nmap's SYN scan works
5. Use UDP for a different approach on services like DNS"

---

**Q: "Is this tool legal to use?"**

A: "Port scanning is only legal on systems you own or have explicit written permission to scan. Unauthorized scanning may violate laws like Pakistan's PECA 2016 or the US Computer Fraud and Abuse Act. I tested this on scanme.nmap.org, which is Nmap's official public server specifically for this purpose."

---

## 9. WHAT TO BUILD NEXT

Based on the tier list from the image you shared, here's your progression path:

### Project 2 (C Tier → B Tier): Wireshark-Style Packet Analyzer

**What:** Capture live network packets and analyze their contents.
**Key learning:** `scapy`, packet headers, Ethernet/IP/TCP layers, protocol analysis.
**Time:** 2 weeks at 1-2 hours/day.

### Project 3 (B Tier): Vulnerability Management Lab

**What:** Scan targets for known vulnerabilities using CVE databases.
**Key learning:** CVE APIs, version comparison, risk scoring (CVSS).
**Time:** 3 weeks.

### Project 4 (A Tier): Incident Response Simulation

**What:** Build a tool that detects suspicious activity in log files.
**Key learning:** Log parsing, pattern matching, alerting systems.
**Time:** 3-4 weeks.

### Project 5 (S Tier): Home SOC Lab

**What:** Set up a full Security Operations Center environment with real tools.
**Stack:** Wazuh (SIEM) + Suricata (IDS) + Elastic Stack + VirtualBox VMs.
**Time:** 1-2 months, ongoing.

---

## GLOSSARY

| Term | Meaning |
|------|---------|
| Port | Logical channel on a device (0–65535) |
| TCP | Reliable, connection-based protocol |
| UDP | Fast, connectionless protocol |
| Socket | Software endpoint for network communication |
| Banner | Text a service sends on connection |
| Thread | Lightweight unit of execution running in parallel |
| DNS | Converts hostnames to IP addresses |
| SYN | TCP connection request packet |
| Reconnaissance | First phase of a pentest — information gathering |
| CVE | Common Vulnerabilities and Exposures — public vulnerability database |
| SIEM | Security Information and Event Management |
| SOC | Security Operations Center |
| Nmap | Industry-standard network scanner (what NetRecon is based on) |

---

*This guide was written specifically for Ahmed Raza — BS Digital Forensics & Cyber Security, Hamdard University.*
*Build it. Understand it. Own it.*
