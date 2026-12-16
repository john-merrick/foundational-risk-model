"""Fetch the overseas series for the tail library (official statistics only).

    uv run --with openpyxl python data/tails/fetch_tails.py

Writes data/tails/{series_id}.csv (date,value; date = last day of the month) and catalog_tails.csv. Sources:
  * Federal Reserve Board, G.17 Industrial Production, seasonally adjusted indexes (ip_sa.txt), from 1960;
  * US Census Bureau: new residential construction (housing units started, NSA, annual table -> monthly sheet),
    new houses sold (NSA), Monthly Retail Trade (mrtssales92-present.xlsx, not adjusted, by NAICS);
  * World Bank Commodity Markets "Pink Sheet" monthly prices (CMO-Historical-Data-Monthly.xlsx), from 1960;
  * UK Office for National Statistics time series (generator CSV).
Australian series in the library are read from data/macro (see library.csv).
"""
import io
import re
import time
import urllib.request
from pathlib import Path

import pandas as pd

OUT = Path(__file__).resolve().parent
START = pd.Period("1960-01", "M")
UA = {"User-Agent": "Mozilla/5.0"}

G17_URL = "https://www.federalreserve.gov/releases/g17/Current/ipdisk/ip_sa.txt"
G17 = {  # series_id -> (G.17 code, name)
    "us_ip_total": ("B50001", "Total index"), "us_ip_manufacturing": ("B00004", "Manufacturing (SIC)"),
    "us_ip_mining": ("G21", "Mining"), "us_ip_oil_gas": ("G211", "Oil and gas extraction"),
    "us_ip_utilities_power": ("G2211", "Electric power generation, transmission and distribution"),
    "us_ip_food": ("G311", "Food"), "us_ip_apparel": ("G315", "Apparel"), "us_ip_wood": ("G321", "Wood product"),
    "us_ip_paper": ("G322", "Paper"), "us_ip_printing": ("G323", "Printing and related support activities"),
    "us_ip_chemical": ("G325", "Chemical"), "us_ip_plastics": ("G326", "Plastics and rubber products"),
    "us_ip_nonmetallic": ("G327", "Nonmetallic mineral product"), "us_ip_primary_metal": ("G331", "Primary metal"),
    "us_ip_fabricated_metal": ("G332", "Fabricated metal product"), "us_ip_machinery": ("G333", "Machinery"),
    "us_ip_motor_vehicles": ("G3361T3", "Motor vehicles and parts"), "us_ip_aerospace": ("G3364", "Aerospace product and parts"),
    "us_ip_furniture": ("G337", "Furniture and related product"),
}
CENSUS_RETAIL_URL = "https://www.census.gov/retail/mrts/www/mrtssales92-present.xlsx"
CENSUS_RETAIL = {  # series_id -> (NAICS code, name)
    "us_retail_motor_vehicles": ("441", "Motor vehicle and parts dealers"),
    "us_retail_furniture": ("442", "Furniture and home furnishings stores"),
    "us_retail_electronics": ("443", "Electronics and appliance stores"),
    "us_retail_building_materials": ("444", "Building mat. and garden equip. and supplies dealers"),
    "us_retail_food_beverage": ("445", "Food and beverage stores"),
    "us_retail_gasoline": ("447", "Gasoline stations"),
    "us_retail_clothing": ("448", "Clothing and clothing access. stores"),
    "us_retail_general_merchandise": ("452", "General merchandise stores"),
    "us_food_services": ("722", "Food services and drinking places"),
}
CENSUS_STARTS_URL = "https://www.census.gov/construction/nrc/xls/starts_cust.xlsx"
CENSUS_SOLD_URL = "https://www.census.gov/construction/nrs/xls/sold_cust.xlsx"
WB_URL = "https://thedocs.worldbank.org/en/doc/5d903e848db1d1b83e0ec8f744e55570-0350012021/related/CMO-Historical-Data-Monthly.xlsx"
WB = {  # series_id -> column header in 'Monthly Prices'
    "wb_brent": "Crude oil, Brent", "wb_coal_australia": "Coal, Australian", "wb_gas_us": "Natural gas, US",
    "wb_lng_japan": "Liquefied natural gas, Japan", "wb_iron_ore": "Iron ore, cfr spot", "wb_copper": "Copper",
    "wb_aluminum": "Aluminum", "wb_nickel": "Nickel", "wb_zinc": "Zinc", "wb_urea": "Urea ", "wb_wheat_hrw": "Wheat, US HRW",
    "wb_maize": "Maize", "wb_sugar_world": "Sugar, world", "wb_beef": "Beef **",
}
ONS = {  # series_id -> (uri, name)
    "uk_ip_total": ("/economy/economicoutputandproductivity/output/timeseries/k222/diop", "Index of Production, total (K222)"),
    "uk_ip_manufacturing": ("/economy/economicoutputandproductivity/output/timeseries/k22a/diop", "Index of Production, manufacturing (K22A)"),
    "uk_retail_volume": ("/businessindustryandtrade/retailindustry/timeseries/j5ek/drsi", "Retail sales index, volume, all retailing (J5EK)"),
}


def get(url: str) -> bytes:
    for attempt in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                return r.read()
        except Exception:
            if attempt == 4:
                raise
            time.sleep(20 * (attempt + 1))


def write(sid: str, s: pd.Series) -> dict:
    s = s.dropna().sort_index()
    s = s[s.index >= START]
    pd.DataFrame({"date": s.index.to_timestamp(how="end").strftime("%Y-%m-%d"), "value": s.values.round(4)}).to_csv(
        OUT / f"{sid}.csv", index=False)
    print(sid, len(s), s.index[0], s.index[-1])
    return {"start": s.index[0].to_timestamp(how="end").date().isoformat(), "end": s.index[-1].to_timestamp(how="end").date().isoformat()}


def g17() -> list[dict]:
    txt = get(G17_URL).decode("latin-1")
    rows = {}
    for line in txt.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[0].startswith('"') and not parts[0].endswith(':"') and parts[1].isdigit():
            code, year = parts[0].strip('"'), int(parts[1])
            for m, v in enumerate(parts[2:14]):
                rows.setdefault(code, {})[pd.Period(f"{year}-{m + 1:02d}", "M")] = float(v)
    out = []
    for sid, (code, name) in G17.items():
        rng = write(sid, pd.Series(rows[code]))
        out.append({"series_id": sid, "name": f"US industrial production: {name}", "source": "Federal Reserve Board, G.17",
                    "source_id": code, "url": G17_URL, "frequency": "M", "unit": "index 2017=100", "seasonal_adjustment": "SA",
                    **rng, "release_lag_days": 16, "group": "activity", "country": "US", "notes": ""})
    return out


def census_retail() -> list[dict]:
    x = pd.ExcelFile(io.BytesIO(get(CENSUS_RETAIL_URL)))
    vals = {sid: {} for sid in CENSUS_RETAIL}
    for sheet in x.sheet_names:
        d = pd.read_excel(x, sheet, header=None)
        hdr = d.index[d.iloc[:, 2].astype(str).str.match(r"^[A-Z][a-z]{2}\. \d{4}$")]
        if not len(hdr):
            continue
        months = d.loc[hdr[0]]
        stop = d.index[d.iloc[:, 1].astype(str).str.strip() == "ADJUSTED"]
        block = d.loc[hdr[0] + 1: (stop[0] if len(stop) else len(d)) - 1]
        for sid, (code, _) in CENSUS_RETAIL.items():
            r = block[block.iloc[:, 0].astype(str).str.strip() == code]
            if not len(r):
                continue
            for j in range(2, d.shape[1]):
                lab = str(months.iloc[j])
                if re.match(r"^[A-Z][a-z]{2}\. \d{4}$", lab):
                    v = pd.to_numeric(r.iloc[0, j], errors="coerce")
                    if pd.notna(v):
                        vals[sid][pd.Period(pd.to_datetime(lab.replace(".", ""), format="%b %Y"), "M")] = float(v)
    out = []
    for sid, (code, name) in CENSUS_RETAIL.items():
        rng = write(sid, pd.Series(vals[sid]))
        out.append({"series_id": sid, "name": f"US retail sales: {name}", "source": "US Census Bureau, Monthly Retail Trade",
                    "source_id": f"NAICS {code}", "url": CENSUS_RETAIL_URL, "frequency": "M", "unit": "USD million",
                    "seasonal_adjustment": "NSA", **rng, "release_lag_days": 45, "group": "activity", "country": "US", "notes": ""})
    return out


def census_housing(url: str, sid: str, name: str, col_label: str) -> dict:
    x = pd.ExcelFile(io.BytesIO(get(url)))
    sheet = next(s for s in x.sheet_names if s.lower().startswith(("not seasonally", "monthly")))
    d = pd.read_excel(x, sheet, header=None)
    vals = {}
    for _, r in d.iterrows():
        p = pd.to_datetime(str(r.iloc[0]).strip(), errors="coerce", format="mixed")
        v = pd.to_numeric(r.iloc[1], errors="coerce")
        if pd.notna(p) and pd.notna(v) and 1950 < p.year < 2100:
            vals[pd.Period(p, "M")] = float(v)
    rng = write(sid, pd.Series(vals))
    return {"series_id": sid, "name": name, "source": "US Census Bureau", "source_id": col_label, "url": url, "frequency": "M",
            "unit": "thousand units", "seasonal_adjustment": "NSA", **rng, "release_lag_days": 25, "group": "activity",
            "country": "US", "notes": ""}


def world_bank() -> list[dict]:
    d = pd.read_excel(io.BytesIO(get(WB_URL)), "Monthly Prices", header=None)
    head = d.iloc[4].tolist()
    units = d.iloc[5].tolist()
    data = d.iloc[6:]
    per = pd.PeriodIndex([pd.Period(f"{s[:4]}-{s[5:]}", "M") for s in data.iloc[:, 0].astype(str)])
    out = []
    for sid, col in WB.items():
        j = head.index(col)
        s = pd.Series(pd.to_numeric(data.iloc[:, j], errors="coerce").to_numpy(), index=per)
        rng = write(sid, s)
        out.append({"series_id": sid, "name": f"World Bank commodity price: {col.strip(' *')}", "source": "World Bank, Commodity Markets (Pink Sheet)",
                    "source_id": col.strip(), "url": WB_URL, "frequency": "M", "unit": str(units[j]), "seasonal_adjustment": "NSA",
                    **rng, "release_lag_days": 5, "group": "price", "country": "World", "notes": "Nominal USD."})
    return out


def ons() -> list[dict]:
    out = []
    for sid, (uri, name) in ONS.items():
        raw = get(f"https://www.ons.gov.uk/generator?format=csv&uri={uri}").decode("utf-8", "replace")
        vals = {}
        for line in raw.splitlines():
            m = re.match(r'^"?(\d{4}) ([A-Z]{3})"?,"?([-\d.]+)"?$', line.strip())
            if m:
                vals[pd.Period(pd.to_datetime(f"{m[2]} {m[1]}", format="%b %Y"), "M")] = float(m[3])
        rng = write(sid, pd.Series(vals))
        out.append({"series_id": sid, "name": f"UK {name}", "source": "UK Office for National Statistics", "source_id": uri.split("/")[-2].upper(),
                    "url": f"https://www.ons.gov.uk{uri}", "frequency": "M", "unit": "index", "seasonal_adjustment": "SA", **rng,
                    "release_lag_days": 45, "group": "activity", "country": "UK", "notes": ""})
        time.sleep(10)
    return out


def main() -> None:
    cat = g17() + census_retail()
    cat.append(census_housing(CENSUS_STARTS_URL, "us_housing_starts_long", "US new privately-owned housing units started, total",
                              "Total housing units started (NSA)"))
    cat.append(census_housing(CENSUS_SOLD_URL, "us_new_houses_sold", "US new single-family houses sold", "Houses sold, US total (NSA)"))
    cat += world_bank() + ons()
    pd.DataFrame(cat).to_csv(OUT / "catalog_tails.csv", index=False)


if __name__ == "__main__":
    main()
