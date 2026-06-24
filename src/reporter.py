"""
reporter.py — Output & report generation for NetRecon
------------------------------------------------------
Takes scan results and saves them as:
  • JSON  — machine-readable, good for parsing / automation
  • CSV   — opens in Excel, easy to read
  • TXT   — human-readable summary report
"""

import json
import csv
import os
from datetime import datetime


# ─────────────────────────────────────────────
#  ENSURE REPORTS DIRECTORY EXISTS
# ─────────────────────────────────────────────
def ensure_reports_dir(reports_dir: str = "reports") -> str:
    """Create the reports/ folder if it doesn't exist yet."""
    os.makedirs(reports_dir, exist_ok=True)
    return reports_dir


# ─────────────────────────────────────────────
#  FILENAME GENERATOR
#  Creates unique filenames using timestamp + target IP
#  Example: reports/scan_192.168.1.1_20240615_143022.json
# ─────────────────────────────────────────────
def make_filename(target: str, ext: str, reports_dir: str = "reports") -> str:
    """
    Generate a timestamped filename for a scan report.

    Args:
        target      : IP address of scanned host
        ext         : File extension without dot (e.g., "json", "csv", "txt")
        reports_dir : Folder to save reports in

    Returns:
        Full file path string
    """
    safe_ip = target.replace(".", "_")          # Dots in filenames cause issues on Windows
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"scan_{safe_ip}_{timestamp}.{ext}"
    return os.path.join(reports_dir, filename)


# ─────────────────────────────────────────────
#  JSON REPORT
#  Saves the raw scan data — useful for feeding into other tools
# ─────────────────────────────────────────────
def save_json(scan_data: dict, reports_dir: str = "reports") -> str:
    """
    Save full scan results as a JSON file.

    JSON structure:
    {
        "target": "192.168.1.1",
        "scan_time": "2024-06-15 14:30:22",
        "duration_seconds": 4.21,
        "total_ports_scanned": 1000,
        "open_ports_count": 3,
        "results": [
            {"port": 22, "state": "open", "service": "ssh", "banner": "OpenSSH..."},
            {"port": 80, "state": "open", "service": "http", "banner": ""},
            ...
        ]
    }
    """
    ensure_reports_dir(reports_dir)
    path = make_filename(scan_data["target"], "json", reports_dir)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(scan_data, f, indent=4)   # indent=4 makes it human-readable

    print(f"[+] JSON report saved: {path}")
    return path


# ─────────────────────────────────────────────
#  CSV REPORT
#  Only saves OPEN ports — easier to review in spreadsheet
# ─────────────────────────────────────────────
def save_csv(scan_data: dict, reports_dir: str = "reports") -> str:
    """
    Save open ports as a CSV file (spreadsheet-compatible).

    Columns: Port, State, Service, Banner
    Only includes open ports (closed ports clutter the file).
    """
    ensure_reports_dir(reports_dir)
    path = make_filename(scan_data["target"], "csv", reports_dir)

    open_results = [r for r in scan_data["results"] if r["state"] == "open"]

    with open(path, "w", newline="", encoding="utf-8") as f:
        # DictWriter maps dict keys to CSV columns automatically
        writer = csv.DictWriter(f, fieldnames=["port", "state", "service", "banner"])
        writer.writeheader()
        writer.writerows(open_results)

    print(f"[+] CSV report saved: {path}")
    return path


# ─────────────────────────────────────────────
#  TXT REPORT
#  Pretty human-readable summary — looks professional
# ─────────────────────────────────────────────
def save_txt(scan_data: dict, reports_dir: str = "reports") -> str:
    """
    Save a formatted text summary report.

    This is the report you'd attach to a penetration testing deliverable.
    Shows target info, open ports table, and banner details.
    """
    ensure_reports_dir(reports_dir)
    path = make_filename(scan_data["target"], "txt", reports_dir)

    open_results = [r for r in scan_data["results"] if r["state"] == "open"]

    lines = [
        "=" * 60,
        "           N E T R E C O N   S C A N   R E P O R T",
        "=" * 60,
        f"  Target IP      : {scan_data['target']}",
        f"  Scan Date/Time : {scan_data['scan_time']}",
        f"  Duration       : {scan_data['duration_seconds']}s",
        f"  Ports Scanned  : {scan_data['total_ports_scanned']}",
        f"  Open Ports     : {scan_data['open_ports_count']}",
        "=" * 60,
        "",
        "  OPEN PORTS",
        "  " + "-" * 56,
        f"  {'PORT':<8} {'STATE':<10} {'SERVICE':<15} {'BANNER'}",
        "  " + "-" * 56,
    ]

    if open_results:
        for r in open_results:
            banner = r["banner"][:30] + "..." if len(r["banner"]) > 30 else r["banner"]
            lines.append(f"  {r['port']:<8} {r['state']:<10} {r['service']:<15} {banner}")
    else:
        lines.append("  No open ports found.")

    lines += [
        "",
        "=" * 60,
        "  Generated by NetRecon | github.com/raza360ahmed/NetRecon",
        "=" * 60,
    ]

    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    print(f"[+] TXT report saved: {path}")
    return path


# ─────────────────────────────────────────────
#  SAVE ALL FORMATS AT ONCE
# ─────────────────────────────────────────────
def save_all(scan_data: dict, reports_dir: str = "reports") -> dict:
    """
    Convenience function: saves JSON + CSV + TXT in one call.
    Returns a dict of {format: filepath}.
    """
    return {
        "json": save_json(scan_data, reports_dir),
        "csv":  save_csv(scan_data, reports_dir),
        "txt":  save_txt(scan_data, reports_dir),
    }
