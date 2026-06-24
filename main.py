"""
main.py — NetRecon CLI Entry Point
------------------------------------
This is where the program starts. It:
  1. Parses command-line arguments (what the user typed)
  2. Resolves the target IP (handles hostnames too)
  3. Builds the list of ports to scan
  4. Calls the scanner
  5. Saves reports in all formats

Usage examples:
  python main.py 192.168.1.1
  python main.py 192.168.1.1 --preset web
  python main.py scanme.nmap.org --ports 22,80,443,3389
  python main.py 10.0.0.1 --ports 1-1024 --threads 200 --timeout 0.5
"""

import argparse   # Standard library for parsing command-line arguments
import socket     # Used to resolve hostnames to IP addresses
import sys        # Used for sys.exit() on errors

# Import our own modules (src/ folder)
from src.scanner   import scan_target
from src.reporter  import save_all
from src.port_lists import get_preset, parse_port_range, TOP_100


# ─────────────────────────────────────────────
#  PRINT BANNER
#  Shown every time the tool runs — looks professional
# ─────────────────────────────────────────────
def print_banner():
    print(r"""
  _   _      _   ____
 | \ | | ___| |_|  _ \ ___  ___ ___  _ __
 |  \| |/ _ \ __| |_) / _ \/ __/ _ \| '_ \
 | |\  |  __/ |_|  _ <  __/ (_| (_) | | | |
 |_| \_|\___|\__|_| \_\___|\___\___/|_| |_|

  Python Network Reconnaissance Tool
  For educational use in authorized environments only.
""")


# ─────────────────────────────────────────────
#  ARGUMENT PARSER
#  Defines all CLI flags and their behavior
# ─────────────────────────────────────────────
def build_parser() -> argparse.ArgumentParser:
    """
    Define and return the argument parser.

    argparse reads sys.argv[] (the command the user typed)
    and converts it into a neat Namespace object.
    """
    parser = argparse.ArgumentParser(
        prog="NetRecon",
        description="Python network port scanner for cybersecurity students",
        epilog="Example: python main.py 192.168.1.1 --preset web --threads 100"
    )

    # REQUIRED: target IP or hostname
    parser.add_argument(
        "target",
        help="IP address or hostname to scan (e.g., 192.168.1.1 or scanme.nmap.org)"
    )

    # OPTIONAL: specific ports or ranges
    parser.add_argument(
        "--ports", "-p",
        type=str,
        default=None,
        help="Ports to scan. Examples: 80  |  22,80,443  |  1-1024  |  22,8000-8100"
    )

    # OPTIONAL: preset port list
    parser.add_argument(
        "--preset",
        type=str,
        choices=["top100", "web", "database", "remote", "all"],
        default=None,
        help="Use a predefined port list. Overridden by --ports if both given."
    )

    # OPTIONAL: thread count
    parser.add_argument(
        "--threads", "-t",
        type=int,
        default=100,
        help="Number of concurrent threads (default: 100). Higher = faster but more CPU/RAM."
    )

    # OPTIONAL: connection timeout per port
    parser.add_argument(
        "--timeout",
        type=float,
        default=1.0,
        help="Seconds to wait per port before declaring it closed (default: 1.0)"
    )

    # OPTIONAL: output directory
    parser.add_argument(
        "--output", "-o",
        type=str,
        default="reports",
        help="Directory to save reports in (default: reports/)"
    )

    return parser


# ─────────────────────────────────────────────
#  RESOLVE TARGET
#  Converts hostnames like "google.com" → "142.250.x.x"
#  Plain IPs are returned unchanged.
# ─────────────────────────────────────────────
def resolve_target(target: str) -> str:
    """
    Resolve hostname to IP address.

    socket.gethostbyname() does a DNS lookup:
      "scanme.nmap.org" → "45.33.32.156"
      "192.168.1.1"     → "192.168.1.1"  (unchanged)

    Exits with error message if hostname can't be resolved.
    """
    try:
        ip = socket.gethostbyname(target)
        if ip != target:
            print(f"[*] Resolved {target} → {ip}")
        return ip
    except socket.gaierror:
        print(f"[ERROR] Cannot resolve hostname: {target}")
        print("        Check spelling or your DNS / internet connection.")
        sys.exit(1)


# ─────────────────────────────────────────────
#  BUILD PORT LIST
#  Figures out which ports to scan based on CLI args
# ─────────────────────────────────────────────
def build_port_list(args) -> list:
    """
    Determine which ports to scan from the parsed arguments.

    Priority order:
      1. --ports flag  (most specific, user-defined)
      2. --preset flag (named preset)
      3. Default: TOP_100 (if neither given)
    """
    if args.ports:
        # User gave specific ports like "22,80,1-1024"
        ports = parse_port_range(args.ports)
        print(f"[*] Using custom port list: {len(ports)} port(s)")
    elif args.preset:
        # User chose a preset like "web" or "database"
        ports = get_preset(args.preset)
        print(f"[*] Using preset '{args.preset}': {len(ports)} port(s)")
    else:
        # Default: top 100 most common ports
        ports = TOP_100
        print(f"[*] Using default TOP_100 port list: {len(ports)} port(s)")

    return ports


# ─────────────────────────────────────────────
#  MAIN — ENTRY POINT
# ─────────────────────────────────────────────
def main():
    print_banner()

    parser = build_parser()
    args = parser.parse_args()

    # Step 1: Resolve the target
    ip = resolve_target(args.target)

    # Step 2: Build port list
    ports = build_port_list(args)

    # Step 3: Run the scan
    scan_data = scan_target(
        ip=ip,
        ports=ports,
        timeout=args.timeout,
        threads=args.threads
    )

    # Step 4: Save reports
    print("\n[*] Saving reports...")
    saved = save_all(scan_data, reports_dir=args.output)

    print("\n[✓] Done! Reports saved:")
    for fmt, path in saved.items():
        print(f"    {fmt.upper():<5} → {path}")


# ─────────────────────────────────────────────
#  PYTHON CONVENTION: only run main() if this
#  file is executed directly, not when imported
# ─────────────────────────────────────────────
if __name__ == "__main__":
    main()
