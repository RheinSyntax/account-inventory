#!/usr/bin/env python3
"""Keep the money in the account inventory consistent, without asking anyone.

- Fetches the ECB euro reference rate when the "Exchange rate" line is missing or older than a week.
- Adds the missing dollar or euro amount to every Cost cell ("$7/month" -> "$7/month ≈ €6.02/month").
- Recomputes the "Recurring cost (known)" line.

Usage: update_costs.py [INVENTORY] [--offline] [--rate EUR_PER_USD] [--max-age DAYS]

Only the ECB's public rate file is requested; nothing is sent. Standard library only.
"""

import argparse
import datetime as dt
import os
import re
import sys
import urllib.request

ECB_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
SYMBOLS = {"$": "USD", "€": "EUR", "£": "GBP", "¥": "JPY"}
PREFIX = {"USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥"}
MONEY = re.compile(
    r"(?P<pre>[$€£¥]|\b[A-Z]{3}\b)?\s?(?P<num>\d[\d.,]*\d|\d)\s?(?P<post>[$€£¥]|\b[A-Z]{3}\b)?"
    r"\s*(?:/|per\s+)\s*(?P<period>month|mo|year|yr|annum)\b"
)
RATE_LINE = re.compile(r"^>\s*Exchange rate:.*$", re.M)


def default_path():
    return os.environ.get("ACCOUNT_INVENTORY_PATH") or os.path.expanduser("~/ACCOUNTS.md")


def parse_number(text):
    comma, dot = text.rfind(","), text.rfind(".")
    if comma > -1 and dot > -1:
        text = text.replace(".", "").replace(",", ".") if comma > dot else text.replace(",", "")
    elif comma > -1:
        text = text.replace(",", "") if re.fullmatch(r"\d{1,3}(,\d{3})+", text) else text.replace(",", ".")
    return float(text)


def fetch_ecb():
    """Returns ({currency: units per 1 EUR}, date) from the ECB, or raises."""
    request = urllib.request.Request(ECB_URL, headers={"User-Agent": "account-inventory"})
    with urllib.request.urlopen(request, timeout=10) as response:
        xml = response.read().decode("utf-8", "replace")
    rates = {m.group(1): float(m.group(2)) for m in re.finditer(r"currency='([A-Z]{3})'\s+rate='([\d.]+)'", xml)}
    date = re.search(r"time='(\d{4}-\d{2}-\d{2})'", xml)
    if "USD" not in rates or not date:
        raise ValueError("unexpected ECB response")
    rates["EUR"] = 1.0
    return rates, date.group(1)


def read_rate_line(text):
    """Returns (eur_per_usd, date or None) from the file's Exchange rate line, or (None, None)."""
    m = re.search(r"^>\s*Exchange rate:\s*1\s*(USD|EUR)\s*=\s*([\d.,]+)\s*(USD|EUR)(.*)$", text, re.M | re.I)
    if not m or m.group(1).upper() == m.group(3).upper():
        return None, None
    rate = parse_number(m.group(2))
    eur_per_usd = rate if m.group(1).upper() == "USD" else 1 / rate
    date = re.search(r"\d{4}-\d{2}-\d{2}", m.group(4))
    return eur_per_usd, date.group(0) if date else None


def fmt(currency, amount):
    rounded = round(amount + 1e-9, 2)
    number = f"{rounded:,.0f}" if rounded == int(rounded) else f"{rounded:,.2f}"
    return PREFIX[currency] + number if currency in PREFIX else f"{number} {currency}"


def split_row(line):
    """Splits a table row into raw cells, keeping escaped pipes and pipes inside backticks."""
    cells, cur, in_code, s = [], "", False, line.strip()
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s) and s[i + 1] == "|":
            cur += "\\|"
            i += 2
            continue
        if ch == "`":
            in_code = not in_code
        if ch == "|" and not in_code:
            cells.append(cur.strip())
            cur = ""
        else:
            cur += ch
        i += 1
    cells.append(cur.strip())
    if s.startswith("|"):
        cells.pop(0)
    if s.endswith("|"):
        cells.pop()
    return cells


def amounts_in(cell):
    """All amounts in a cost cell, in order: [(currency, amount, period, match)]."""
    found = []
    for m in MONEY.finditer(cell):
        symbol = m.group("pre") or m.group("post")
        if not symbol:
            continue
        currency = SYMBOLS.get(symbol, symbol.upper())
        try:
            amount = parse_number(m.group("num"))
        except ValueError:
            continue
        period = "month" if m.group("period").startswith("mo") else "year"
        found.append((currency, amount, period, m))
    return found


def convert(amount, src, dst, rates):
    """rates: units per 1 EUR."""
    if src not in rates or dst not in rates:
        return None
    return amount / rates[src] * rates[dst]


def fill_cell(cell, rates):
    """Adds the missing USD/EUR amount after the billed amount. Returns the new cell."""
    found = amounts_in(cell)
    if not found:
        return cell
    have = {c for c, _, _, _ in found}
    currency, amount, period, match = found[0]
    extra = []
    for target in ("USD", "EUR"):
        if target in have:
            continue
        value = convert(amount, currency, target, rates)
        if value is not None:
            extra.append(f"≈ {fmt(target, value)}/{period}")
    if not extra:
        return cell
    end = match.end()
    # Keep conversions that already follow the billed amount together with it.
    tail = re.match(r"(\s*≈\s*" + MONEY.pattern + r")*", cell[end:])
    end += tail.end() if tail else 0
    return cell[:end] + " " + " ".join(extra) + cell[end:]


def monthly(cell, currency, rates):
    for c, amount, period, _ in amounts_in(cell):
        if c == currency:
            return amount if period == "month" else amount / 12
    found = amounts_in(cell)
    if found:
        c, amount, period, _ = found[0]
        value = convert(amount, c, currency, rates)
        if value is not None:
            return value if period == "month" else value / 12
    return None


def update(text, rates, rate_line):
    if rate_line:
        if RATE_LINE.search(text):
            text = RATE_LINE.sub(rate_line, text, count=1)
        elif re.search(r"^>\s*Last updated:.*$", text, re.M):
            text = re.sub(r"^(>\s*Last updated:.*)$", lambda m: m.group(1) + "\n" + rate_line, text, count=1, flags=re.M)

    lines = text.split("\n")
    section, header = "", None
    totals = {"USD": 0.0, "EUR": 0.0}
    any_fixed, usage, unknown = False, [], []

    for i, line in enumerate(lines):
        stripped = line.strip()
        if stripped.startswith("## "):
            section = stripped[3:].strip().lower()
            header = None
            continue
        if not stripped.startswith("|"):
            header = None
            continue
        if section != "accounts":
            continue
        cells = split_row(stripped)
        if header is None:
            header = [re.sub(r"[^a-z]", "", c.lower()) for c in cells]
            continue
        if all(re.fullmatch(r":?-+:?", c) for c in cells):
            continue
        if "cost" not in header or len(cells) != len(header):
            continue
        ci = header.index("cost")
        row_id = cells[header.index("id")] if "id" in header else ""
        status = cells[header.index("status")] if "status" in header else ""
        cost = cells[ci]
        if rates:
            new_cost = fill_cell(cost, rates)
            if new_cost != cost:
                cells[ci] = new_cost
                lines[i] = "| " + " | ".join(cells) + " |"
                cost = new_cost
        if re.match(r"(removed|revoked|deleted)", status, re.I):
            continue
        low = cost.lower()
        if low.startswith("unknown") or not cost or cost in "-–—":
            unknown.append(row_id)
        elif low.startswith("free"):
            pass
        elif low.startswith("usage"):
            estimate = re.search(r"\(([^()]*\d[^()]*)\)", cost)
            usage.append(f"{row_id} ({estimate.group(1)})" if estimate else row_id)
        elif amounts_in(cost):
            any_fixed = True
            for currency in totals:
                value = monthly(cost, currency, rates or {})
                if value is not None:
                    totals[currency] += value

    parts = []
    if any_fixed:
        parts.append(f"{fmt('USD', totals['USD'])}/month ≈ {fmt('EUR', totals['EUR'])}/month" if rates or totals["EUR"]
                     else f"{fmt('USD', totals['USD'])}/month")
    else:
        parts.append("none yet" if not usage and not unknown else "$0/month ≈ €0/month")
    if usage:
        parts.append("usage-based: " + ", ".join(usage))
    if unknown:
        parts.append("unknown: " + ", ".join(unknown))
    summary = "**Recurring cost (known):** " + " · ".join(parts)

    text = "\n".join(lines)
    if re.search(r"^\*\*Recurring cost \(known\):\*\*.*$", text, re.M):
        text = re.sub(r"^\*\*Recurring cost \(known\):\*\*.*$", lambda m: summary, text, count=1, flags=re.M)
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("inventory", nargs="?", default=default_path())
    parser.add_argument("--offline", action="store_true", help="do not fetch the ECB rate")
    parser.add_argument("--rate", type=float, help="use this rate: euros per US dollar")
    parser.add_argument("--max-age", type=int, default=7, help="refetch the rate when older than this many days")
    args = parser.parse_args()

    path = os.path.expanduser(args.inventory)
    if not os.path.exists(path):
        sys.exit(f"Inventory not found: {path}")
    with open(path, encoding="utf-8") as f:
        text = f.read()

    rates, rate_line, note = None, None, ""
    file_rate, file_date = read_rate_line(text)
    today = dt.date.today()
    stale = file_rate is None or file_date is None or (today - dt.date.fromisoformat(file_date)).days > args.max_age

    if args.rate:
        rates = {"EUR": 1.0, "USD": 1 / args.rate}
        rate_line = f"> Exchange rate: 1 USD = {args.rate:.4f} EUR (set by hand, {today.isoformat()})"
        note = "rate set by hand"
    elif stale and not args.offline:
        try:
            rates, date = fetch_ecb()
            rate_line = f"> Exchange rate: 1 USD = {1 / rates['USD']:.4f} EUR (ECB, {date})"
            note = f"ECB rate of {date}"
        except Exception as error:  # no network, proxy, ECB down: keep going with what the file has
            note = f"could not fetch the ECB rate ({error.__class__.__name__})"
    if rates is None and file_rate:
        rates = {"EUR": 1.0, "USD": 1 / file_rate}
        note = (note + "; " if note else "") + f"using the rate in the file ({file_date or 'undated'})"

    new = update(text, rates, rate_line)
    if new != text:
        with open(path, "w", encoding="utf-8") as f:
            f.write(new)
        print(f"Updated {path}" + (f" ({note})" if note else ""))
    else:
        print(f"No changes ({note})" if note else "No changes")
    if rates is None:
        print("No exchange rate available: amounts stay in the billed currency until the next run with network access.")


if __name__ == "__main__":
    main()
