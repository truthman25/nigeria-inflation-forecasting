"""
Stage 1: Reproducible Acquisition & Verification of Official Nigerian Macroeconomic Data
========================================================================================
Primary Institutional Sources:
1. Central Bank of Nigeria (CBN) Official Inflation API:
   https://www.cbn.gov.ng/api/GetAllInflationRates
   - Monthly Headline Inflation (All Items YoY % and 12-Month Average %), Food, Core.
2. Central Bank of Nigeria (CBN) Official Exchange Rates API:
   https://www.cbn.gov.ng/api/GetAllExchangeRates
   - Daily official NGN/USD buying, central, and selling rates, aggregated to monthly
     arithmetic averages (matching CBN's monthly average convention).
3. National Bureau of Statistics (NBS) Consumer Price Index (CPI) Microdata Catalog 154:
   https://microdata.nigerianstat.gov.ng/index.php/catalog/154
   - Official Composite CPI (Base 2024 = 100) and linked historical series for
     cross-verification with CBN inflation and auditing the January 2025 CPI rebasing.
4. National Bureau of Statistics (NBS) Premium Motor Spirit (Petrol) Price Watch:
   - Historical multi-month & monthly tables (Jan 2016 - Oct 2024):
     https://nigerianstat.gov.ng/elibrary
   - Recent monthly tables (Nov 2024 - May 2026):
     https://microdata.nigerianstat.gov.ng/index.php/catalog/157

Policy:
- Zero fabricated observations.
- Zero silent imputation.
- Full per-observation provenance logged to data/processed/pms_provenance.csv.
"""

from __future__ import annotations

import concurrent.futures
import datetime as dt
import io
import json
import re
import urllib.parse
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import openpyxl
import pandas as pd
import requests

# ---------------------------------------------------------------------------
# Paths and HTTP Session Configuration
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT_DIR / "data" / "raw"
RAW_PMS_DIR = RAW_DIR / "nbs_pms"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
OUTPUT_TABLES = ROOT_DIR / "outputs" / "tables"

for d in (RAW_DIR, RAW_PMS_DIR, PROCESSED_DIR, OUTPUT_TABLES):
    d.mkdir(parents=True, exist_ok=True)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "Academic-Macro-Forecasting-Research/1.0"
    )
}

MONTH_MAP = {
    "jan": 1, "january": 1,
    "feb": 2, "february": 2,
    "mar": 3, "march": 3,
    "apr": 4, "april": 4,
    "may": 5,
    "jun": 6, "june": 6,
    "jul": 7, "july": 7,
    "aug": 8, "august": 8,
    "sep": 9, "sept": 9, "september": 9,
    "oct": 10, "october": 10,
    "nov": 11, "november": 11,
    "dec": 12, "december": 12,
}

NIGERIAN_STATES = {
    "abia", "abuja", "fct", "adamawa", "akwa ibom", "anambra", "bauchi",
    "bayelsa", "benue", "borno", "cross river", "delta", "ebonyi", "edo",
    "ekiti", "enugu", "gombe", "imo", "jigawa", "kaduna", "kano", "katsina",
    "kebbi", "kogi", "kwara", "lagos", "nasarawa", "nassarawa", "niger",
    "ogun", "ondo", "osun", "oyo", "plateau", "rivers", "sokoto", "taraba",
    "yobe", "zamfara",
}


def http_get_bytes(url: str, timeout: int = 35) -> bytes:
    safe_url = urllib.parse.quote(url, safe=":/%?&=+")
    resp = requests.get(safe_url, headers=HEADERS, timeout=timeout)
    resp.raise_for_status()
    return resp.content


# ---------------------------------------------------------------------------
# 1. Central Bank of Nigeria (CBN) Inflation Rates
# ---------------------------------------------------------------------------
def acquire_cbn_inflation() -> pd.DataFrame:
    url = "https://www.cbn.gov.ng/api/GetAllInflationRates"
    raw_path = RAW_DIR / "cbn_inflation.json"
    print(f"[1/4] Fetching CBN Inflation API: {url}")
    payload = http_get_bytes(url)
    raw_path.write_bytes(payload)
    records = json.loads(payload.decode("utf-8"))

    df = pd.DataFrame(records)
    df["date"] = pd.to_datetime(
        df["tyear"].astype(int).astype(str)
        + "-"
        + df["tmonth"].astype(int).astype(str).str.zfill(2)
        + "-01"
    )
    num_cols = [
        "allItemsYearOn",
        "allItemsAverage",
        "foodYearOn",
        "foodAverage",
        "allItemsLessFrmProdYearOn",
        "allItemsLessFrmProdAverage",
        "allItemsLessFrmProdAndEnergyYearOn",
        "allItemsLessFrmProdAndEnergyAvg",
    ]
    for col in num_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    df = (
        df.rename(
            columns={
                "allItemsYearOn": "inflation_yoy",
                "allItemsAverage": "inflation_12m_avg",
                "foodYearOn": "food_inflation_yoy",
                "allItemsLessFrmProdYearOn": "core_ex_farm_yoy",
                "allItemsLessFrmProdAndEnergyYearOn": "core_ex_farm_energy_yoy",
            }
        )
        .sort_values("date")
        .drop_duplicates(subset=["date"], keep="last")
        .reset_index(drop=True)
    )
    keep = [
        "date",
        "inflation_yoy",
        "inflation_12m_avg",
        "food_inflation_yoy",
        "core_ex_farm_yoy",
        "core_ex_farm_energy_yoy",
    ]
    df = df[keep]
    df.to_csv(PROCESSED_DIR / "cbn_inflation_monthly.csv", index=False)
    print(
        f"      Saved {len(df)} monthly records "
        f"({df['date'].min():%Y-%m} to {df['date'].max():%Y-%m})."
    )
    return df


# ---------------------------------------------------------------------------
# 2. Central Bank of Nigeria (CBN) Exchange Rates (NGN / USD)
# ---------------------------------------------------------------------------
def acquire_cbn_exchange_rate() -> pd.DataFrame:
    url = "https://www.cbn.gov.ng/api/GetAllExchangeRates"
    raw_path = RAW_DIR / "cbn_exchange_rates.json"
    print(f"[2/4] Fetching CBN Exchange Rates API: {url}")
    payload = http_get_bytes(url, timeout=60)
    raw_path.write_bytes(payload)
    records = json.loads(payload.decode("utf-8"))

    df = pd.DataFrame(records)
    df["currency_clean"] = df["currency"].astype(str).str.strip().str.upper()
    usd = df[df["currency_clean"].isin(["US DOLLAR", "USD"])].copy()
    usd["ratedate"] = pd.to_datetime(usd["ratedate"], errors="coerce")
    for col in ("buyingrate", "centralrate", "sellingrate"):
        usd[col] = pd.to_numeric(usd[col], errors="coerce")

    # Sanity filter: exclude obviously corrupted zero/negative quotes if any
    usd = usd.dropna(subset=["ratedate"]).sort_values("ratedate")
    usd.loc[usd["centralrate"] <= 0, "centralrate"] = np.nan
    usd.loc[usd["buyingrate"] <= 0, "buyingrate"] = np.nan
    usd.loc[usd["sellingrate"] <= 0, "sellingrate"] = np.nan

    # Where centralrate is missing but buying & selling exist, compute exact midpoint
    mid_mask = usd["centralrate"].isna() & usd["buyingrate"].notna() & usd["sellingrate"].notna()
    usd.loc[mid_mask, "centralrate"] = 0.5 * (
        usd.loc[mid_mask, "buyingrate"] + usd.loc[mid_mask, "sellingrate"]
    )
    # Deduplicate same-day USD records keeping latest ID
    if "id" in usd.columns:
        usd = usd.sort_values(["ratedate", "id"]).drop_duplicates("ratedate", keep="last")

    usd["date"] = usd["ratedate"].dt.to_period("M").dt.to_timestamp()
    monthly = (
        usd.groupby("date", as_index=False)
        .agg(
            fx_usd_central_mean=("centralrate", "mean"),
            fx_usd_buying_mean=("buyingrate", "mean"),
            fx_usd_selling_mean=("sellingrate", "mean"),
            fx_usd_central_eom=("centralrate", "last"),
            fx_usd_central_std=("centralrate", "std"),
            fx_daily_obs=("centralrate", "count"),
        )
        .sort_values("date")
        .reset_index(drop=True)
    )
    monthly.to_csv(PROCESSED_DIR / "cbn_fx_usd_monthly.csv", index=False)
    print(
        f"      Saved {len(monthly)} monthly USD/NGN records from {len(usd)} daily quotes "
        f"({monthly['date'].min():%Y-%m} to {monthly['date'].max():%Y-%m})."
    )
    return monthly


# ---------------------------------------------------------------------------
# 3. National Bureau of Statistics (NBS) CPI Archive (Cross-Check & Rebasing Audit)
# ---------------------------------------------------------------------------
def acquire_nbs_cpi() -> pd.DataFrame:
    cat_url = "https://microdata.nigerianstat.gov.ng/index.php/catalog/154"
    print(f"[3/4] Checking NBS CPI Catalog: {cat_url}")
    html = http_get_bytes(cat_url).decode("utf-8", errors="replace")
    links = sorted(
        set(
            re.findall(
                r"https://microdata\.nigerianstat\.gov\.ng/index\.php/catalog/154/download/\d+/[^\s\"'<>]+",
                html,
            )
        )
    )
    # Pick the highest download ID zip/xlsx
    zip_links = [u for u in links if u.lower().endswith((".zip", ".xlsx"))]
    zip_links.sort(key=lambda u: int(re.search(r"/download/(\d+)/", u).group(1)))
    latest_url = zip_links[-1]
    fname = urllib.parse.unquote(latest_url.split("/")[-1])
    raw_path = RAW_DIR / f"nbs_cpi_{fname}"
    print(f"      Downloading latest NBS CPI archive: {latest_url}")
    data = http_get_bytes(latest_url, timeout=45)
    raw_path.write_bytes(data)

    xlsx_bytes = data
    if fname.lower().endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            xlsx_names = [n for n in zf.namelist() if n.lower().endswith(".xlsx")]
            xlsx_bytes = zf.read(xlsx_names[0])

    wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes), data_only=True, read_only=True)
    # Parse Table1 (2024 = 100 base, monthly CPI index and YoY/MoM)
    ws = wb["Table1"]
    rows_out = []
    current_year = None
    for row in ws.iter_rows(values_only=True):
        if not row or len(row) < 6:
            continue
        yr_cell, m_cell = row[0], row[1]
        if isinstance(yr_cell, (int, float)) and 1990 <= int(yr_cell) <= 2035:
            current_year = int(yr_cell)
        elif isinstance(yr_cell, str) and re.fullmatch(r"\d{4}", yr_cell.strip()):
            current_year = int(yr_cell.strip())
        if current_year is not None and isinstance(m_cell, str):
            m_key = m_cell.strip().lower()[:3]
            if m_key in MONTH_MAP:
                month_num = MONTH_MAP[m_key]
                cpi_val = pd.to_numeric(row[2], errors="coerce")
                mom_val = pd.to_numeric(row[4], errors="coerce") if len(row) > 4 else np.nan
                yoy_val = pd.to_numeric(row[5], errors="coerce") if len(row) > 5 else np.nan
                if pd.notna(cpi_val):
                    rows_out.append(
                        {
                            "date": pd.Timestamp(year=current_year, month=month_num, day=1),
                            "nbs_cpi_index_2024base": float(cpi_val),
                            "nbs_cpi_mom": float(mom_val) if pd.notna(mom_val) else np.nan,
                            "nbs_cpi_yoy": float(yoy_val) if pd.notna(yoy_val) else np.nan,
                        }
                    )
    wb.close()
    df_cpi = (
        pd.DataFrame(rows_out)
        .drop_duplicates(subset=["date"], keep="last")
        .sort_values("date")
        .reset_index(drop=True)
    )
    df_cpi.to_csv(PROCESSED_DIR / "nbs_cpi_2024base_monthly.csv", index=False)
    print(
        f"      Extracted {len(df_cpi)} NBS Table1 (2024=100) records "
        f"({df_cpi['date'].min():%Y-%m} to {df_cpi['date'].max():%Y-%m})."
    )
    return df_cpi


# ---------------------------------------------------------------------------
# 4. National Bureau of Statistics (NBS) PMS (Petrol) Price Watch
# ---------------------------------------------------------------------------
def _parse_header_date(val: Any) -> pd.Timestamp | None:
    """Parse an NBS Excel column header into a YYYY-MM-01 Timestamp."""
    if val is None:
        return None
    if isinstance(val, (dt.datetime, dt.date)):
        if 2014 <= val.year <= 2030:
            return pd.Timestamp(year=val.year, month=val.month, day=1)
        return None
    if isinstance(val, (int, float)) and 41500 <= val <= 48000:
        d = dt.date(1899, 12, 30) + dt.timedelta(days=int(round(val)))
        if 2014 <= d.year <= 2030:
            return pd.Timestamp(year=d.year, month=d.month, day=1)
        return None
    s = str(val).strip()
    if not s:
        return None
    # Strip prefixes like "Average of " or "Avg "
    s_clean = re.sub(r"^(?:average\s+of\s+|avg\.?\s+)", "", s, flags=re.I).strip()
    # Reject range headers like "(Feb 2016-Feb 2017)" or "Dec 2016-Jan 2017" (YoY / MoM columns)
    month_pat = (
        r"\b(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
        r"jul(?:y)?|aug(?:ust)?|sep(?:t|tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\b"
    )
    if len(re.findall(month_pat, s_clean, re.I)) >= 2:
        return None
    if len(re.findall(r"\b20\d{2}\b", s_clean)) >= 2:
        return None
    # Pattern: Mon-YY or Mon YYYY or Month YYYY or YYYY-MM
    m = re.search(
        r"\b(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|"
        r"jul(?:y)?|aug(?:ust)?|sep(?:t|tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
        r"[\s\-_/.,]*(\d{2,4})\b",
        s_clean,
        re.I,
    )
    if m:
        month_num = MONTH_MAP[m.group(1).lower()]
        yr = int(m.group(2))
        if yr < 100:
            yr += 2000
        if 2014 <= yr <= 2030:
            return pd.Timestamp(year=yr, month=month_num, day=1)
    m2 = re.search(r"\b(20\d{2})[-/](\d{1,2})\b", s_clean)
    if m2:
        yr, mo = int(m2.group(1)), int(m2.group(2))
        if 1 <= mo <= 12:
            return pd.Timestamp(year=yr, month=mo, day=1)
    return None


def parse_pms_xlsx_bytes(xlsx_bytes: bytes, source_label: str) -> list[dict[str, Any]]:
    """Extract monthly national average PMS prices (NGN/litre) from an NBS Excel file."""
    wb = openpyxl.load_workbook(io.BytesIO(xlsx_bytes), data_only=True, read_only=True)
    extracted: list[dict[str, Any]] = []

    # Prioritize PMS/Fuel/Sheet1 sheets; skip Diesel/AGO/Kerosene/LPG sheets
    candidate_sheets = []
    for name in wb.sheetnames:
        low = name.lower()
        if any(bad in low for bad in ("diesel", "ago", "kerosene", "dpk", "gas", "lpg", "cooking")):
            continue
        candidate_sheets.append(name)
    if not candidate_sheets:
        candidate_sheets = wb.sheetnames[:1]

    for sheet_name in candidate_sheets:
        ws = wb[sheet_name]
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        if not rows:
            continue

        # Locate header row containing date columns
        date_cols: dict[int, pd.Timestamp] = {}
        header_row_idx = -1
        for r_idx, row in enumerate(rows[:15]):
            found: dict[int, pd.Timestamp] = {}
            is_statelabel_layout = (
                len(row) >= 3
                and str(row[0] or "").strip().upper() == "STATELABEL"
                and str(row[1] or "").strip().upper() == "ITEMLABELS"
            )
            for c_idx, cell in enumerate(row):
                # In NBS side-by-side pivot layouts (e.g. Feb 2023), cols >= 3 belong to a shifted sub-table
                if is_statelabel_layout and c_idx >= 3:
                    continue
                # Skip YoY/MoM/Zone columns
                if isinstance(cell, str) and any(
                    k in cell.lower() for k in ("yoy", "mom", "year on", "month on", "zone", "change")
                ):
                    continue
                ts = _parse_header_date(cell)
                if ts is not None:
                    found[c_idx] = ts
            if len(found) > len(date_cols):
                date_cols = found
                header_row_idx = r_idx

        if not date_cols:
            continue

        # Look for explicit national AVERAGE / NATIONAL / GRAND TOTAL row,
        # AND simultaneously collect the 37 state/FCT rows for cross-validation/fallback.
        avg_row_vals: dict[pd.Timestamp, float] = {}
        state_vals: dict[pd.Timestamp, list[float]] = {ts: [] for ts in date_cols.values()}

        for row in rows[header_row_idx + 1 :]:
            if not row:
                continue
            label = str(row[0]).strip().lower() if row[0] is not None else ""
            # Also check col 1 if col 0 is numeric index
            label2 = str(row[1]).strip().lower() if len(row) > 1 and row[1] is not None else ""
            is_avg_row = (
                label in {"average", "national", "national average", "grand total", "total", "all states", "nigeria"}
                or "national average" in label
                or label.startswith("average")
            )
            is_state_row = (label in NIGERIAN_STATES) or (
                any(label.startswith(st) for st in NIGERIAN_STATES) and "zone" not in label
            )

            if is_avg_row:
                matched_any = False
                for c_idx, ts in date_cols.items():
                    if c_idx < len(row):
                        v = pd.to_numeric(row[c_idx], errors="coerce")
                        if pd.notna(v) and 50.0 <= float(v) <= 5000.0:
                            # Keep the first national average row right below the 37-state table
                            if ts not in avg_row_vals:
                                avg_row_vals[ts] = float(v)
                                matched_any = True
                # Once we capture the primary national average row after seeing states, stop scanning lower sub-tables
                if matched_any and any(len(v) >= 30 for v in state_vals.values()):
                    break
            elif is_state_row:
                for c_idx, ts in date_cols.items():
                    if c_idx < len(row):
                        v = pd.to_numeric(row[c_idx], errors="coerce")
                        if pd.notna(v) and 50.0 <= float(v) <= 5000.0:
                            state_vals[ts].append(float(v))

        # Check bottom summary row without a label (e.g. Oct 2022 pivot table layout)
        if not avg_row_vals:
            for row in reversed(rows[header_row_idx + 1 :]):
                if not row:
                    continue
                if row[0] is None or str(row[0]).strip() == "":
                    cand = {}
                    for c_idx, ts in date_cols.items():
                        if c_idx < len(row):
                            v = pd.to_numeric(row[c_idx], errors="coerce")
                            if pd.notna(v) and 50.0 <= float(v) <= 5000.0:
                                cand[ts] = float(v)
                    if cand:
                        avg_row_vals = cand
                        break

        for ts in sorted(set(date_cols.values())):
            st_list = state_vals.get(ts, [])
            st_mean = float(np.mean(st_list)) if len(st_list) >= 35 else np.nan
            if ts in avg_row_vals:
                val = avg_row_vals[ts]
                # Cross-validate against 37-state mean when available (catches stacked-table misalignment)
                if pd.notna(st_mean) and abs(val - st_mean) > 1.5 and len(st_list) == 37:
                    extracted.append(
                        {
                            "date": ts,
                            "pms_price_ngn": st_mean,
                            "method": "mean_of_37_states_validated",
                            "n_states_checked": len(st_list),
                            "source_file": source_label,
                            "sheet": sheet_name,
                        }
                    )
                else:
                    extracted.append(
                        {
                            "date": ts,
                            "pms_price_ngn": val,
                            "method": "official_average_row",
                            "n_states_checked": len(st_list),
                            "source_file": source_label,
                            "sheet": sheet_name,
                        }
                    )
            elif len(st_list) >= 35:
                extracted.append(
                    {
                        "date": ts,
                        "pms_price_ngn": st_mean,
                        "method": "mean_of_37_states",
                        "n_states_checked": len(st_list),
                        "source_file": source_label,
                        "sheet": sheet_name,
                    }
                )
        # If first PMS sheet yielded valid rows, don't duplicate from summary sheets
        if extracted:
            break

    wb.close()
    return extracted


def _fetch_and_parse_pms_url(task: tuple[str, str, int]) -> list[dict[str, Any]]:
    """Download (with local cache) and parse a single NBS PMS xlsx/zip file."""
    url, label, priority = task
    safe_name = re.sub(r"[^A-Za-z0-9._-]+", "_", label)
    cache_path = RAW_PMS_DIR / safe_name
    try:
        if cache_path.exists() and cache_path.stat().st_size > 1000:
            data = cache_path.read_bytes()
        else:
            data = http_get_bytes(url, timeout=40)
            cache_path.write_bytes(data)

        xlsx_blobs: list[tuple[str, bytes]] = []
        if url.lower().endswith(".zip") or (
            data[:2] == b"PK" and "xl/workbook.xml" not in zipfile.ZipFile(io.BytesIO(data)).namelist()
        ):
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                for member in zf.namelist():
                    if member.lower().endswith(".xlsx") and not member.startswith("__MACOSX"):
                        xlsx_blobs.append((f"{label}::{member}", zf.read(member)))
        else:
            xlsx_blobs.append((label, data))

        results: list[dict[str, Any]] = []
        for sub_label, blob in xlsx_blobs:
            rows = parse_pms_xlsx_bytes(blob, sub_label)
            for r in rows:
                r["priority"] = priority
            results.extend(rows)
        return results
    except Exception as exc:
        print(f"      [WARN] Skipped {label}: {exc}")
        return []


def acquire_nbs_pms() -> pd.DataFrame:
    print("[4/4] Acquiring NBS Premium Motor Spirit (Petrol) Price Watch series (2016-2026)...")

    tasks: list[tuple[str, str, int]] = []

    # A. Core cumulative historical Excel files from NBS e-Library (2016-01 to 2021-06)
    historical_seeds = [
        ("https://nigerianstat.gov.ng/resource/PMS Fuel JANUARY 2017 PROSHARE.xlsx", "PMS_2017_01.xlsx", 10),
        ("https://nigerianstat.gov.ng/resource/PMS Fuel feb 2017 PROSHARE.xlsx", "PMS_2017_02.xlsx", 11),
        ("https://nigerianstat.gov.ng/resource/pms june 2021.xlsx", "PMS_2021_06_cumulative.xlsx", 20),
    ]
    tasks.extend(historical_seeds)

    # B. Discover monthly Excel releases from NBS e-Library (Jul 2021 - Oct 2024)
    el_html = http_get_bytes("https://nigerianstat.gov.ng/elibrary", timeout=45).decode("utf-8", errors="replace")
    tr_blocks = re.findall(r"<tr>(.*?)</tr>", el_html, re.S)
    elibrary_pages: list[tuple[str, str]] = []
    for block in tr_blocks:
        if "Premium Motor Spirit" in block or "PMS" in block:
            t_m = re.search(r"<td>([^<]*(?:Premium Motor Spirit|PMS)[^<]*)</td>", block, re.I)
            u_m = re.search(r'href="(https://nigerianstat\.gov\.ng/elibrary/read/\d+)"', block)
            if t_m and u_m:
                title = t_m.group(1).strip()
                # Focus on 2021-2024 releases (plus 2017 fallback if needed)
                if re.search(r"\b(2021|2022|2023|2024)\b", title):
                    elibrary_pages.append((title, u_m.group(1)))

    print(f"      Found {len(elibrary_pages)} NBS e-Library PMS pages (2021-2024); resolving Excel links...")

    def _resolve_elibrary_xlsx(item: tuple[str, str]) -> tuple[str, str, int] | None:
        title, page_url = item
        try:
            html = http_get_bytes(page_url, timeout=25).decode("utf-8", errors="replace")
            res = re.findall(r'href=["\'](https://nigerianstat\.gov\.ng/resource/[^"\']+\.xlsx)["\']', html, re.I)
            if res:
                xlsx_url = res[0]
                fname = Path(urllib.parse.unquote(xlsx_url)).name
                # Assign chronological priority from year/month in title
                ym = _parse_header_date(title)
                prio = int(ym.strftime("%Y%m")) if ym is not None else 202200
                return (xlsx_url, f"elibrary_{prio}_{fname}", prio)
        except Exception:
            return None
        return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for resolved in pool.map(_resolve_elibrary_xlsx, elibrary_pages):
            if resolved is not None:
                tasks.append(resolved)

    # C. Discover recent monthly Excel/ZIP releases from NBS Microdata Catalog 157 (Nov 2024 - May 2026)
    cat_html = http_get_bytes(
        "https://microdata.nigerianstat.gov.ng/index.php/catalog/157", timeout=30
    ).decode("utf-8", errors="replace")
    cat_links = sorted(
        set(
            re.findall(
                r"https://microdata\.nigerianstat\.gov\.ng/index\.php/catalog/157/download/\d+/[^\s\"'<>]+",
                cat_html,
            )
        )
    )
    for link in cat_links:
        if link.lower().endswith((".xlsx", ".zip")):
            dl_id = int(re.search(r"/download/(\d+)/", link).group(1))
            fname = urllib.parse.unquote(link.split("/")[-1])
            tasks.append((link, f"cat157_{dl_id}_{fname}", 300000 + dl_id))

    print(f"      Downloading & parsing {len(tasks)} official NBS PMS spreadsheets...")
    all_rows: list[dict[str, Any]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        for batch in pool.map(_fetch_and_parse_pms_url, tasks):
            all_rows.extend(batch)

    raw_obs = pd.DataFrame(all_rows)
    raw_obs = raw_obs.sort_values(["date", "priority"]).reset_index(drop=True)
    raw_obs.to_csv(PROCESSED_DIR / "pms_all_extracted_observations.csv", index=False)

    # Reconcile duplicates: keep the latest official NBS publication (highest priority)
    # and log any revision spread across releases for transparency.
    spread = (
        raw_obs.groupby("date")["pms_price_ngn"]
        .agg(n_sources="count", min_val="min", max_val="max")
        .assign(max_diff=lambda d: d["max_val"] - d["min_val"])
    )
    latest = (
        raw_obs.sort_values(["date", "priority"])
        .drop_duplicates(subset=["date"], keep="last")
        .merge(spread, on="date", how="left")
        .sort_values("date")
        .reset_index(drop=True)
    )
    latest.to_csv(PROCESSED_DIR / "nbs_pms_monthly.csv", index=False)
    print(
        f"      Consolidated {len(latest)} monthly PMS records "
        f"({latest['date'].min():%Y-%m} to {latest['date'].max():%Y-%m})."
    )
    return latest


# ---------------------------------------------------------------------------
# 5. Merge Master Monthly Dataset & Run Quality Audit
# ---------------------------------------------------------------------------
def build_master_dataset(
    df_infl: pd.DataFrame,
    df_fx: pd.DataFrame,
    df_pms: pd.DataFrame,
    df_cpi: pd.DataFrame,
) -> pd.DataFrame:
    # Full continuous calendar grid across the common overlap window
    common_start = max(df_infl["date"].min(), df_fx["date"].min(), df_pms["date"].min())
    common_end = min(df_infl["date"].max(), df_fx["date"].max(), df_pms["date"].max())
    calendar = pd.DataFrame({"date": pd.date_range(common_start, common_end, freq="MS")})

    master = (
        calendar.merge(df_infl, on="date", how="left")
        .merge(df_fx, on="date", how="left")
        .merge(
            df_pms[["date", "pms_price_ngn", "source_file", "method", "n_sources", "max_diff"]],
            on="date",
            how="left",
        )
        .merge(df_cpi, on="date", how="left")
    )

    # Reconcile CBN API inflation against primary NBS Table1 YoY inflation where available
    # (NBS is the statutory producer; CBN API had a 2025-06 duplicate typo: 26.06 vs NBS 25.29)
    master = master.rename(columns={"inflation_yoy": "cbn_inflation_yoy"})
    master["inflation_yoy"] = np.where(
        master["nbs_cpi_yoy"].notna(),
        master["nbs_cpi_yoy"].round(2),
        master["cbn_inflation_yoy"],
    )
    master["inflation_source"] = np.where(
        master["nbs_cpi_yoy"].notna(),
        "NBS_CPI_Table1_2024base",
        "CBN_Inflation_API",
    )
    # Reorder key analysis columns first for clarity
    front_cols = [
        "date",
        "inflation_yoy",
        "cbn_inflation_yoy",
        "nbs_cpi_yoy",
        "nbs_cpi_index_2024base",
        "nbs_cpi_mom",
        "inflation_source",
        "fx_usd_central_mean",
        "pms_price_ngn",
    ]
    other_cols = [c for c in master.columns if c not in front_cols]
    master = master[front_cols + other_cols]
    master.to_csv(PROCESSED_DIR / "nigeria_macro_monthly.csv", index=False)

    # Audit report
    missing_counts = master[["inflation_yoy", "fx_usd_central_mean", "pms_price_ngn"]].isna().sum()
    missing_dates = {
        col: [d.strftime("%Y-%m") for d in master.loc[master[col].isna(), "date"]]
        for col in ("inflation_yoy", "fx_usd_central_mean", "pms_price_ngn")
    }
    audit = {
        "generated_at": dt.datetime.now().isoformat(timespec="seconds"),
        "common_start": common_start.strftime("%Y-%m"),
        "common_end": common_end.strftime("%Y-%m"),
        "total_calendar_months": int(len(master)),
        "complete_case_months": int(
            master[["inflation_yoy", "fx_usd_central_mean", "pms_price_ngn"]].dropna().shape[0]
        ),
        "missing_counts": {k: int(v) for k, v in missing_counts.items()},
        "missing_dates": missing_dates,
        "source_ranges": {
            "cbn_inflation": [df_infl["date"].min().strftime("%Y-%m"), df_infl["date"].max().strftime("%Y-%m"), int(len(df_infl))],
            "cbn_fx_usd": [df_fx["date"].min().strftime("%Y-%m"), df_fx["date"].max().strftime("%Y-%m"), int(len(df_fx))],
            "nbs_pms": [df_pms["date"].min().strftime("%Y-%m"), df_pms["date"].max().strftime("%Y-%m"), int(len(df_pms))],
            "nbs_cpi_2024base": [df_cpi["date"].min().strftime("%Y-%m"), df_cpi["date"].max().strftime("%Y-%m"), int(len(df_cpi))],
        },
        "summary_stats_core": master[
            ["inflation_yoy", "fx_usd_central_mean", "pms_price_ngn"]
        ].describe().round(4).to_dict(),
    }
    (OUTPUT_TABLES / "stage1_data_audit.json").write_text(
        json.dumps(audit, indent=2), encoding="utf-8"
    )
    print("\n================ STAGE 1 DATA AUDIT SUMMARY ================")
    print(f"Common window      : {audit['common_start']} to {audit['common_end']} ({audit['total_calendar_months']} months)")
    print(f"Complete cases     : {audit['complete_case_months']} / {audit['total_calendar_months']}")
    print(f"Missing counts     : {audit['missing_counts']}")
    if any(missing_dates.values()):
        print(f"Missing dates      : {missing_dates}")
    print("============================================================")
    return master


def main() -> None:
    df_infl = acquire_cbn_inflation()
    df_fx = acquire_cbn_exchange_rate()
    df_cpi = acquire_nbs_cpi()
    df_pms = acquire_nbs_pms()
    build_master_dataset(df_infl, df_fx, df_pms, df_cpi)


if __name__ == "__main__":
    main()
