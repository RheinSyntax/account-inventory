#!/usr/bin/env python3
"""Build a self-contained HTML viewer for an account inventory file.

Usage:
    python3 build_viewer.py [INVENTORY] [--out FILE] [--no-open]

INVENTORY defaults to $ACCOUNT_INVENTORY_PATH, then ~/ACCOUNTS.md.
The output defaults to the inventory path with an .html extension.

Only the Python standard library is used. Nothing is sent over the network:
the inventory text is embedded into a copy of assets/viewer.html.
"""

import argparse
import json
import os
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

PLACEHOLDER = '<script id="inventory-data" type="application/json">null</script>'
TEMPLATE = Path(__file__).resolve().parent.parent / "assets" / "viewer.html"


def default_inventory():
    configured = os.environ.get("ACCOUNT_INVENTORY_PATH")
    return Path(configured).expanduser() if configured else Path.home() / "ACCOUNTS.md"


def display_path(path):
    """Show paths relative to the home directory so the page does not embed the user name."""
    try:
        return "~/" + path.resolve().relative_to(Path.home().resolve()).as_posix()
    except ValueError:
        return path.name


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("inventory", nargs="?", help="path to the inventory file")
    parser.add_argument("--out", help="where to write the HTML file")
    parser.add_argument("--no-open", action="store_true", help="do not open the result in a browser")
    args = parser.parse_args()

    inventory = Path(args.inventory).expanduser() if args.inventory else default_inventory()
    if not inventory.is_file():
        sys.exit("Inventory not found: {}".format(inventory))
    if not TEMPLATE.is_file():
        sys.exit("Viewer template not found: {}".format(TEMPLATE))

    template = TEMPLATE.read_text(encoding="utf-8")
    if PLACEHOLDER not in template:
        sys.exit("Viewer template has no data placeholder: {}".format(TEMPLATE))

    payload = json.dumps(
        {
            "markdown": inventory.read_text(encoding="utf-8"),
            "source": display_path(inventory),
            "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        },
        ensure_ascii=False,
    ).replace("<", "\\u003c")  # keeps "</script>" inside the inventory from ending the data block

    out = Path(args.out).expanduser() if args.out else inventory.with_suffix(".html")
    out.write_text(
        template.replace(
            PLACEHOLDER,
            '<script id="inventory-data" type="application/json">' + payload + "</script>",
            1,
        ),
        encoding="utf-8",
    )
    print(out)

    if not args.no_open:
        webbrowser.open(out.resolve().as_uri())


if __name__ == "__main__":
    main()
