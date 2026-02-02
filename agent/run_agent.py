
# import sys
# from pathlib import Path
# from datetime import datetime, date
# import requests
# from bs4 import BeautifulSoup
# import pandas as pd

# URL = "http://127.0.0.1:5000/"
# DAYS_WINDOW = 7

# def fetch_inventory_rows():
#     try:
#         resp = requests.get(URL, timeout=10)
#         resp.raise_for_status()
#     except Exception as e:
#         print(f"[ERROR] Unable to reach {URL}. Is the Flask app running? -> {e}")
#         sys.exit(1)

#     soup = BeautifulSoup(resp.text, "html.parser")
#     print(soup)
#     rows = soup.select("#inventory-table tbody tr")
#     if not rows:
#         print("[WARN] No rows found in #inventory-table. Check the page structure.")
#     return rows

# def parse_rows(rows):
#     items = []
#     today = date.today()
#     for r in rows:
#         name = (r.select_one(".name") or {}).get_text(strip=True)
#         lot  = (r.select_one(".lot") or {}).get_text(strip=True)
#         qty  = (r.select_one(".qty") or {}).get_text(strip=True)
#         unit = (r.select_one(".unit") or {}).get_text(strip=True)
#         expiry_cell = r.select_one(".expiry")
#         expiry_str = expiry_cell.get("data-expiry") if expiry_cell else None
#         if not expiry_str and expiry_cell:
#             expiry_str = expiry_cell.get_text(strip=True)

#         try:
#             expiry_date = datetime.fromisoformat(expiry_str).date()
#         except Exception:
#             # Skip invalid dates
#             continue

#         days_to_expire = (expiry_date - today).days
#         items.append({
#             "Name": name,
#             "Lot": lot,
#             "Quantity": qty,
#             "Unit": unit,
#             "ExpiryDate": expiry_date.isoformat(),
#             "DaysToExpire": days_to_expire
#         })
#     return items

# def filter_expiring(items, window_days=DAYS_WINDOW):
#     # Include items that expire in 0..window_days, exclude already expired (negative)
#     return [it for it in items if 0 <= it["DaysToExpire"] <= window_days]

# def write_reports(expiring, scanned_count):
#     out_dir = Path(__file__).resolve().parents[1] / "outputs"
#     out_dir.mkdir(exist_ok=True)
#     stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

#     # CSV
#     csv_path = out_dir / f"expiring_reagents_{stamp}.csv"
#     pd.DataFrame(expiring).to_csv(csv_path, index=False)

#     # Summary
#     lines = []
#     lines.append(f"Scan Time: {stamp}")
#     lines.append(f"Source URL: {URL}")
#     lines.append(f"Total reagents scanned: {scanned_count}")
#     lines.append(f"Expiring in next {DAYS_WINDOW} days: {len(expiring)}")

#     if expiring:
#         lines.append("\nDetails:")
#         for it in sorted(expiring, key=lambda x: x['DaysToExpire']):
#             lines.append(f" - {it['Name']} (Lot {it['Lot']}) → {it['ExpiryDate']} "
#                          f"({it['DaysToExpire']} day(s))")
#         urgent = min(expiring, key=lambda x: x["DaysToExpire"])
#         lines.append(f"\nUrgent: {urgent['Name']} (Lot {urgent['Lot']}) in {urgent['DaysToExpire']} day(s)")
#     else:
#         lines.append("\nNo reagents expiring in the next 7 days.")

#     txt_path = out_dir / f"summary_{stamp}.txt"
#     txt_path.write_text("\n".join(lines), encoding="utf-8")

#     print("\n".join(lines))
#     print(f"\nSaved: {csv_path.name} and {txt_path.name} -> {out_dir}")

# def main():
#     rows = fetch_inventory_rows()
#     items = parse_rows(rows)
#     expiring = filter_expiring(items, DAYS_WINDOW)
#     write_reports(expiring, scanned_count=len(items))

# if __name__ == "__main__":
#     main()
import sys
from pathlib import Path
from datetime import datetime, date
import requests
from bs4 import BeautifulSoup
import pandas as pd

URL = "http://127.0.0.1:5000/"
DAYS_WINDOW = 7

def fetch_inventory_rows():
    try:
        resp = requests.get(URL, timeout=10)
        resp.raise_for_status()
    except Exception as e:
        print(f"[ERROR] Unable to reach {URL}. Is the Flask app running? -> {e}")
        sys.exit(1)

    soup = BeautifulSoup(resp.text, "html.parser")

    # Robust: find the first table on the page (works with your current html.txt)
    table = soup.find("table")
    if not table:
        print("[WARN] No <table> found on the page.")
        return []

    # Get all rows except header row
    rows = table.find_all("tr")
    if len(rows) <= 1:
        print("[WARN] Table found, but no data rows present.")
        return []

    return rows[1:]  # skip header


def parse_rows(rows):
    items = []
    today = date.today()

    for r in rows:
        cols = [c.get_text(strip=True) for c in r.find_all(["td", "th"])]
        if len(cols) < 5:
            continue  # not enough columns

        name, lot, qty, unit, expiry_str = cols[:5]

        try:
            expiry_date = datetime.fromisoformat(expiry_str).date()
        except Exception:
            # Skip invalid dates
            continue

        days_to_expire = (expiry_date - today).days

        items.append({
            "Name": name,
            "Lot": lot,
            "Quantity": qty,
            "Unit": unit,
            "ExpiryDate": expiry_date.isoformat(),
            "DaysToExpire": days_to_expire
        })

    return items


def filter_expiring(items, window_days=DAYS_WINDOW):
    # 0..window_days (includes expiring today)
    return [it for it in items if 0 <= it["DaysToExpire"] <= window_days]


def filter_expired(items):
    # negative days are expired
    return [it for it in items if it["DaysToExpire"] < 0]


def write_reports(expiring, expired, scanned_count):
    out_dir = Path(__file__).resolve().parents[1] / "outputs"
    out_dir.mkdir(exist_ok=True)

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    # CSVs
    expiring_csv = out_dir / f"expiring_reagents_{stamp}.csv"
    expired_csv  = out_dir / f"expired_reagents_{stamp}.csv"

    pd.DataFrame(expiring).to_csv(expiring_csv, index=False)
    pd.DataFrame(expired).to_csv(expired_csv, index=False)

    # Summary
    lines = []
    lines.append(f"Scan Time: {stamp}")
    lines.append(f"Source URL: {URL}")
    lines.append(f"Total reagents scanned: {scanned_count}")
    lines.append(f"Expired items: {len(expired)}")
    lines.append(f"Expiring in next {DAYS_WINDOW} days: {len(expiring)}")

    if expired:
        lines.append("\nExpired Details:")
        for it in sorted(expired, key=lambda x: x["DaysToExpire"]):
            lines.append(
                f" - {it['Name']} (Lot {it['Lot']}) -> {it['ExpiryDate']} "
                f"({it['DaysToExpire']} day(s))"
            )

    if expiring:
        lines.append("\nExpiring Soon Details:")
        for it in sorted(expiring, key=lambda x: x["DaysToExpire"]):
            lines.append(
                f" - {it['Name']} (Lot {it['Lot']}) -> {it['ExpiryDate']} "
                f"({it['DaysToExpire']} day(s))"
            )

        urgent = min(expiring, key=lambda x: x["DaysToExpire"])
        lines.append(
            f"\nUrgent: {urgent['Name']} (Lot {urgent['Lot']}) in {urgent['DaysToExpire']} day(s)"
        )
    else:
        lines.append("\nNo reagents expiring in the next 7 days.")

    txt_path = out_dir / f"summary_{stamp}.txt"
    txt_path.write_text("\n".join(lines), encoding="utf-8")

    print("\n".join(lines))
    print(f"\nSaved: {expiring_csv.name}, {expired_csv.name}, and {txt_path.name} -> {out_dir}")


def main():
    rows = fetch_inventory_rows()
    items = parse_rows(rows)

    expiring = filter_expiring(items, DAYS_WINDOW)
    expired = filter_expired(items)

    write_reports(expiring, expired, scanned_count=len(items))


if __name__ == "__main__":
    main()
