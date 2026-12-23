"""Covenant classes, disclosed financial covenants and the fair-value field (SPEC_v2 §2, §3, §4.3).

1. Classes (`data/universe/covenant_class.csv`, `ticker,covenant_class,reason,source`): `CLASS_TABLE` holds the
   hand assignment for every non-financial ticker, made from the principal-activities text of the latest annual
   report (page located by `activity_page`, cited in `source`) with GICS industry group as a cross-check. v1 groups
   bank/insurer/divfin are `financial`.
2. Disclosed covenants: pages that mention financial covenants / undertakings / covenant ratios are located without
   a model (`score_page`, `select_pages`); only those pages go to the model, which returns every disclosed financial
   covenant (SPEC_v2 §3). Code parses the threshold, checks it is printed on the cited page (`prov_fail:<printed>`
   blanks it) and that lender/covenant wording surrounds it (`no_context`: likely a target, rating threshold or actual
   ratio). Cheap tier first; one escalation to `default` with a wider page set when a threshold fails provenance, has
   no lender context or cites a page that was not sent. Row checks are listed in `cov_rows`. Every report yields at
   least one row; report-level rows have metric blank and `check` = `no_disclosure` (nothing found), `mention_only`
   (covenants said to exist, none named), `states_none` (borrowings said to carry no financial covenants),
   `no_text` / `needs_ocr` (no readable text layer).
   Units: interest cover and leverage thresholds are multiples (x); gearing thresholds are percent (50 = 50%).
3. Fair value (`fair_value_gain`, schema definition) for FY reports of `reit`-class tickers and of
   `corporate`/`infrastructure` tickers in years whose FY facts show investment property > 0: current and
   comparative values from the income-statement pages the v1 facts cite (else located) plus fair-value note pages,
   signed (loss negative, `fv_negative`), cited and provenance-checked, written in `arf.schema.FACT_COLUMNS` format to
   `data/asx/facts_fv/{TICKER}.csv`. A value is blank when its digits are not on the cited page (`prov`) or its scale
   contradicts the page heading (`scale`); `not_presented` rows mark reports read without a fair-value line. Reports
   whose current value disagrees with the comparative in the adjacent year's report are re-read with `default`;
   remaining disagreements are flagged `cmp_diff` (restatements or a wrong line set).

Raw model responses are cached (`data/asx/covenants/raw/`, `data/asx/facts_fv/raw/`), so reruns only call the model
for new reports and outputs can be rebuilt offline (`uv run python -m arf.covenants {covenant|fair_value} --offline`;
classes: `uv run python -m arf.covenants classes`). Every call is logged in `data/asx/covenants_log.csv`
(`task` = covenant | fair_value).

Usage inside the eval kernel (which supplies `completion`):
    from arf import covenants
    covenants.run("covenant", ask=ask, workers=4, max_cost=120, deadline=time.time() + 3300)
    covenants.run("fair_value", ask=ask, workers=4, max_cost=40, deadline=...)
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Callable

from arf.extract import llm, locate
from arf.extract.checks import page_numbers
from arf.extract.run import Report, Spend, doc_hash, fiscal_year_of, load_groups, load_index
from arf.schema import FACT_COLUMNS, FIN_GROUPS

ROOT = Path(__file__).resolve().parents[2]
Ask = Callable[[str, str, dict, str], dict]

CLASSES = ("infrastructure", "utility", "reit", "resources", "corporate", "financial")
CLASS_COLUMNS = ("ticker", "covenant_class", "reason", "source")
COV_COLUMNS = ("ticker", "fiscal_year", "report_date", "metric", "comparator", "threshold", "definition", "basis",
               "facility", "doc_ids_id", "page", "method", "check")
LOG_COLUMNS = ("task", "ticker", "fiscal_year", "ids_id", "pages_sent", "tier", "chars_in", "chars_out", "est_cost",
               "checks", "seconds", "model", "chosen")
METRICS = ("interest_cover", "leverage", "gearing", "other")
BASES = ("ebitda_interest", "ebit_interest", "net_debt_ebitda", "gross_debt_ebitda", "net_debt_assets",
         "gross_debt_assets", "net_debt_net_debt_equity", "gross_debt_debt_equity", "unspecified")
COMPARATORS = (">=", ">", "<=", "<")
MAX_PAGE_CHARS = 9000
MIN_CHARS_PER_PAGE = 100  # below this average the PDF has no usable text layer (needs OCR)

# ---------------------------------------------------------------------------------------------------------------
# 1. Covenant classes
# ---------------------------------------------------------------------------------------------------------------

# ticker -> (class, principal activities in brief [; judgement note]). Financial tickers are not listed (v1 group).
CLASS_TABLE: dict[str, tuple[str, str]] = {
    # infrastructure
    "AIA": ("infrastructure", "owns and operates Auckland Airport (aeronautical, retail, property)"),
    "ALX": ("infrastructure", "owns and operates toll roads (APRR France, Warnow Tunnel, Dulles Greenway)"),
    "APA": ("infrastructure", "gas transmission pipelines and energy infrastructure; GICS Utilities, but a pipeline/"
            "network owner, which SPEC_v2 lists under infrastructure (judgement)"),
    "AZJ": ("infrastructure", "owns the regulated Central Queensland Coal Network and runs rail haulage; network "
            "dominates assets and debt (judgement: haulage is a transport business)"),
    "CNU": ("infrastructure", "New Zealand wholesale fixed-line fibre/copper network (telecom fixed-line network)"),
    "DBI": ("infrastructure", "owns the regulated Dalrymple Bay coal export terminal (port)"),
    "IFT": ("infrastructure", "infrastructure investor: data centres (CDC), airports, renewables, telecom network; "
            "GICS Capital Goods (judgement)"),
    "NXT": ("infrastructure", "develops and operates data centres (data-centre platform); GICS Software & Services"),
    "TCL": ("infrastructure", "develops, operates and maintains toll roads in Australia and North America"),
    # utility
    "AGL": ("utility", "electricity generation and energy retail (gentailer)"),
    "CEN": ("utility", "electricity generation (geothermal, hydro, thermal) and energy retail (gentailer)"),
    "GNE": ("utility", "electricity generation and energy retail (gentailer); also Kupe oil and gas interest"),
    "MCY": ("utility", "renewable electricity generation and energy retail (gentailer)"),
    "MEZ": ("utility", "renewable electricity generation and energy retail (gentailer)"),
    "ORG": ("utility", "energy retail and generation (gentailer) plus interest in Australia Pacific LNG"),
    # reit (v1 group reit)
    "BWP": ("reit", "property investment (large-format retail, Bunnings warehouses)"),
    "CHC": ("reit", "stapled property group: property funds management and co-investment in property funds "
            "(note: earnings mostly funds management; kept reit as v1 group)"),
    "CIP": ("reit", "property investment (industrial)"),
    "CLW": ("reit", "property investment (long-WALE property)"),
    "CNP": ("reit", "property investment, management, development and funds management (Centro)"),
    "CQR": ("reit", "property investment (convenience retail)"),
    "DXS": ("reit", "owns, manages and develops real assets (office, industrial) and manages funds"),
    "GMG": ("reit", "stapled property group owning, developing and managing industrial property and data centres "
            "(note: large development and funds management earnings; kept reit as v1 group)"),
    "GPT": ("reit", "stapled property group: property investment, development and funds management"),
    "HDN": ("reit", "property investment (convenience-based retail and services)"),
    "MGR": ("reit", "stapled group: real estate investment, capital management and development (incl. residential "
            "development; kept reit as v1 group)"),
    "NSR": ("reit", "self-storage owner/operator (stapled REIT)"),
    "RGN": ("reit", "investment in and management of convenience retail properties"),
    "SCG": ("reit", "stapled group owning and operating shopping centres (Westfield Australia/NZ)"),
    "SGP": ("reit", "stapled group: commercial property investment and residential/land lease communities "
            "development (kept reit as v1 group)"),
    "SKG": ("reit", "self-storage property investment and operation (formerly Abacus Storage King)"),
    "VCX": ("reit", "property investment, management, development and leasing (shopping centres)"),
    # resources
    "AAI": ("resources", "bauxite mining, alumina refining and aluminium smelting (integrated producer)"),
    "AGO": ("resources", "exploration, development, mining and sale of iron ore"),
    "ALK": ("resources", "gold mining (Tomingley, Costerfield, Björkdal) and development"),
    "ARI": ("resources", "iron ore mining and supply, mining consumables and steel (judgement: mining was the "
            "largest segment; steel-making alone would be corporate)"),
    "BGL": ("resources", "gold exploration, development, mining and processing (Bellevue)"),
    "BHP": ("resources", "diversified mining (iron ore, copper, coal, potash)"),
    "BPT": ("resources", "oil and gas exploration and production"),
    "CIA": ("resources", "iron ore concentrate production and exploration (Labrador Trough)"),
    "CMM": ("resources", "gold exploration, development and production (Karlawinda)"),
    "CSC": ("resources", "copper mining (Capstone Copper)"),
    "CYL": ("resources", "gold mining and exploration (Plutonic)"),
    "DML": ("resources", "copper production (Boseto) and exploration"),
    "DRR": ("resources", "mining royalty portfolio (Mining Area C etc.); GICS Materials (judgement: royalty holder, "
            "revenue tied to mine output)"),
    "DYL": ("resources", "uranium exploration and development (Tumas)"),
    "EMR": ("resources", "gold mining (Okvau) and development"),
    "EVN": ("resources", "gold mining"),
    "FMG": ("resources", "iron ore exploration, development, production and sale"),
    "GGP": ("resources", "gold and copper production (Telfer) and development"),
    "GMD": ("resources", "gold mining, development and exploration"),
    "IGO": ("resources", "nickel, copper, cobalt mining and lithium interests"),
    "ILU": ("resources", "mineral sands mining and processing, rare earths"),
    "KZL": ("resources", "mineral exploration, development and production"),
    "LTR": ("resources", "lithium exploration, development and mining (Kathleen Valley)"),
    "LYC": ("resources", "rare earths mining and processing"),
    "MBN": ("resources", "nickel mining and concentrate production (Brazil)"),
    "MIN": ("resources", "mining (iron ore, lithium) and mining services (judgement: mining dominates assets)"),
    "NEM": ("resources", "gold production"),
    "NHC": ("resources", "coal mining, port infrastructure and agriculture"),
    "NIC": ("resources", "nickel mining and nickel pig iron / matte processing (Indonesia)"),
    "NST": ("resources", "gold exploration, development, mining and processing"),
    "NXG": ("resources", "uranium exploration and development (exploration and development stage)"),
    "OBM": ("resources", "gold exploration, mining and development (Davyhurst)"),
    "PDI": ("resources", "gold mining (Kiniéro, Nampala) and exploration"),
    "PDN": ("resources", "uranium mining (Langer Heinrich)"),
    "PLS": ("resources", "lithium mining (Pilgangoora)"),
    "PRU": ("resources", "gold mining in West Africa"),
    "RIO": ("resources", "diversified mining"),
    "RMS": ("resources", "gold mining, development and exploration"),
    "RRL": ("resources", "gold production (Duketon, Tropicana)"),
    "RSG": ("resources", "gold mining and exploration"),
    "S32": ("resources", "diversified mining and metals"),
    "SFR": ("resources", "copper, zinc and lead concentrate production"),
    "SMR": ("resources", "metallurgical coal mining"),
    "STO": ("resources", "oil and gas exploration, development and production"),
    "VAU": ("resources", "gold mining and exploration"),
    "WAF": ("resources", "gold production (Sanbrado, Kiaka)"),
    "WDS": ("resources", "hydrocarbon exploration, development, production and marketing"),
    "WGX": ("resources", "gold exploration, development and mining"),
    "WHC": ("resources", "coal mining"),
    "YAL": ("resources", "coal mining"),
    "ZIM": ("resources", "platinum group metals mining (Great Dyke)"),
    # corporate where GICS group would suggest otherwise (judgement)
    "ALD": ("corporate", "fuel import, refining, distribution and convenience retail; GICS Energy but not a "
            "producer (judgement)"),
    "VEA": ("corporate", "fuel refining, distribution and convenience retail; GICS Energy but not a producer "
            "(judgement)"),
    "BLY": ("corporate", "drilling services and drilling equipment for miners; GICS Energy but a services business "
            "(judgement)"),
    "AMC": ("corporate", "packaging manufacture"),
    "ORA": ("corporate", "packaging manufacture"),
    "BSL": ("corporate", "steel manufacture"),
    "JHX": ("corporate", "fibre cement building products manufacture"),
    "DNL": ("corporate", "explosives and fertiliser manufacture and distribution"),
    "ORI": ("corporate", "explosives and blasting services manufacture and distribution"),
    "SGM": ("corporate", "metal recycling and IT asset lifecycle services"),
    "IMD": ("corporate", "mining technology and drilling products; GICS Materials but a services business "
            "(judgement)"),
    "PRN": ("corporate", "contract mining services; GICS Materials but a services business (judgement)"),
    "QIN": ("corporate", "sandalwood plantation investment and products"),
    "GNS": ("corporate", "timber plantations and wood products"),
    "QUB": ("corporate", "import-export logistics, including port services and logistics property (judgement: "
            "logistics operator, not an owner of a regulated port)"),
    "TLS": ("corporate", "telecommunications services (judgement: integrated telco; fixed-line network is a "
            "minority of the business)"),
    "LLC": ("corporate", "property development, construction and investment management (judgement: stapled, but "
            "v1 group nonfin and not a REIT)"),
}
CORPORATE_NOTES: dict[str, str] = {
    "SDA": "remote satellite communications services",
    "360": "family location technology platform", "4DX": "medical lung imaging technology",
    "A2M": "branded milk products", "ALL": "gaming content and machines", "ALQ": "testing and inspection services",
    "ANN": "protective gloves and clothing", "APE": "motor vehicle retail and servicing",
    "ARB": "4WD accessories manufacture", "ASB": "shipbuilding", "BGA": "dairy and food products",
    "BRG": "small appliances", "BXB": "pallet and container pooling", "CAR": "online vehicle marketplaces",
    "CDA": "electronic equipment", "COH": "hearing implants", "COL": "supermarkets", "CPU": "share registry services",
    "CSL": "biotherapies", "CTD": "travel management", "CWY": "waste management", "DOW": "integrated services",
    "DRO": "counter-drone technology", "EBO": "healthcare and animal care distribution",
    "EDV": "drinks retail and hotels", "EOS": "space and defence systems", "EVT": "cinemas, hotels and property",
    "FBU": "building products and construction", "FLT": "travel retail", "FPH": "medical devices",
    "FRW": "express package and mail", "HVN": "integrated retail, franchise and property",
    "JBH": "consumer electronics retail", "LNW": "games", "LOV": "fashion jewellery retail",
    "MND": "engineering and construction services", "MSB": "cellular medicines (biotech)",
    "MTS": "grocery and hardware wholesale", "NWH": "engineering, construction and mining services",
    "NWS": "media and information services", "PME": "medical imaging software", "PMV": "specialty retail",
    "PXA": "electronic property settlement exchange", "QAN": "airline", "RDX": "chemical distribution",
    "REA": "online property advertising", "REG": "residential aged care", "REH": "plumbing and HVAC supply",
    "RHC": "private hospitals", "RMD": "sleep and respiratory devices", "RWC": "plumbing products",
    "RYM": "retirement villages and aged care", "SEK": "online employment marketplace",
    "SGH": "diversified operating and investment group (industrial services, media)",
    "SHL": "medical diagnostic services", "SIG": "pharmacy wholesale and franchising",
    "SNZ": "retirement villages and aged care", "SPK": "telecommunications services",
    "SUL": "specialty retail", "TAH": "wagering and media", "TLC": "lotteries and Keno", "TLX": "radiopharmaceuticals",
    "TNE": "enterprise software", "TPG": "telecommunications services", "TUA": "mobile telecommunications (Singapore)",
    "TWE": "wine", "VAH": "airline", "VGN": "airline", "VNT": "essential infrastructure services",
    "WES": "diversified retail and industrial conglomerate", "WOR": "engineering services", "WOW": "supermarkets",
    "WTC": "logistics software", "XRO": "small-business accounting software", "TEN": "free-to-air television",
    "DSH": "consumer electronics retail", "RCR": "engineering and infrastructure services",
    "SGH_6353": "legal practices", "EHL": "mining equipment rental", "BBG": "surf apparel",
    "HST": "building technical services", "RFG": "food franchising", "ABS": "childcare centres",
    "TIM": "agribusiness managed investment schemes", "GTP": "agribusiness managed investment schemes",
}
# Pages cited where the automatic finder lands on a weak page: ticker -> (fiscal_year, ids_id, page).
CITE_OVERRIDES: dict[str, tuple[int, str, int]] = {
    "MSB": (2026, "03151280", 4), "NXG": (2025, "03068269", 12), "CSC": (2025, "03067553", 11),
    "SGP": (2026, "03126747", 14), "GPT": (2024, "02914708", 8), "AMC": (2026, "03145683", 1),
}

_PA = re.compile(r"principal\s+(?:continuing\s+)?activit(?:y|ies)", re.I)
_PA_ALT = re.compile(r"nature of (?:the )?(?:operations|business)|item\s*1\.?\s*business|principal business|"
                     r"description of (?:the )?business|reporting entity", re.I)
_VERB = re.compile(r"\b(?:were|was|is|are|consist|comprise|include|involve)", re.I)
_TOC = re.compile(r"\.{4,}|\b\d{1,3}\s+[A-Z][a-z]+ \d{1,3}\b")


def activity_page(rep: Report) -> tuple[float, str, int, str] | None:
    """Best page describing the business: (score, ids_id, page, snippet). Prefers a 'principal activities' heading
    followed by a verb (a sentence, not a contents line)."""
    pages, where = rep.load()
    best = None
    for i, tx in enumerate(pages, start=1):
        flat = re.sub(r"\s+", " ", tx)
        for pat, base in ((_PA, 10), (_PA_ALT, 4)):
            for m in pat.finditer(flat):
                win = flat[m.end():m.end() + 250]
                s = base + (5 if _VERB.search(win[:120]) else 0) - (6 if _TOC.search(win[:120]) else 0) \
                    - (6 if re.search(r"%|incorporation|country|holding|ownership", win[:150], re.I) else 0)
                if best is None or s > best[0]:
                    best = (s, where[i - 1][0], where[i - 1][1], flat[m.start():m.start() + 400])
    return best


def build_classes(universe_csv: Path | None = None, index_csv: Path | None = None, out_csv: Path | None = None,
                  docs_root: Path | None = None) -> list[dict]:
    universe_csv = universe_csv or ROOT / "data/universe/universe.csv"
    index_csv = index_csv or ROOT / "data/asx/docs/index.csv"
    out_csv = out_csv or ROOT / "data/universe/covenant_class.csv"
    docs_root = docs_root or ROOT / "data/asx/docs"
    with open(universe_csv, newline="") as f:
        uni = list(csv.DictReader(f))
    reps = load_index(index_csv, docs_root, load_groups(universe_csv))
    by: dict[str, list[Report]] = {}
    for r in reps:
        by.setdefault(r.ticker, []).append(r)
    rows = []
    for u in uni:
        t, gics, group = u["ticker"], u["gics_industry_group"], u["group"]
        if group in FIN_GROUPS:
            cls, why = "financial", f"v1 group {group} (rules unchanged from v1)"
        elif t in CLASS_TABLE:
            cls, why = CLASS_TABLE[t]
        elif t in CORPORATE_NOTES:
            cls, why = "corporate", CORPORATE_NOTES[t]
        else:
            raise KeyError(f"no covenant class for {t}")
        if group == "reit" and cls != "reit" or cls == "reit" and group != "reit":
            why += f" (differs from v1 group {group})"
        src = ""
        if t in CITE_OVERRIDES:
            fy, ids, page = CITE_OVERRIDES[t]
            src = f"annual report FY{fy} ids_id {ids} p{page}"
        else:
            for rep in sorted(by.get(t, []), key=lambda r: (r.fiscal_year, r.date), reverse=True)[:3]:
                hit = activity_page(rep)
                if hit and hit[0] >= 4:
                    src = f"annual report FY{rep.fiscal_year} ids_id {hit[1]} p{hit[2]}"
                    break
        rows.append({"ticker": t, "covenant_class": cls,
                     "reason": f"{why}; GICS industry group: {gics}", "source": src or "no annual report text"})
    _write_csv(out_csv, CLASS_COLUMNS, rows)
    return rows


def load_classes(path: Path | None = None) -> dict[str, str]:
    path = path or ROOT / "data/universe/covenant_class.csv"
    with open(path, newline="") as f:
        return {r["ticker"]: r["covenant_class"] for r in csv.DictReader(f)}


# ---------------------------------------------------------------------------------------------------------------
# 2. Locating covenant pages
# ---------------------------------------------------------------------------------------------------------------

_FIN_COV = re.compile(
    r"financial (?:covenants?|undertakings?)|covenant (?:ratios?|tests?|requirements?|compliance|levels?|headroom)|"
    r"(?:debt|borrowings?|banking|bank|lending|loan|facility|financing|lender) covenants?|"
    r"compl(?:y|ied|iance|ying) with (?:all )?(?:of )?(?:the |its |our |their |these |such )?"
    r"(?:financial |debt |banking )?covenants|breach(?:es|ed)? (?:of |in )?(?:any )?(?:the |its |our |a )?"
    r"(?:financial |debt |banking )?covenants?|covenants? (?:under|in respect of|relating to|attached to|of|on) "
    r"(?:the |its |our |all )?(?:debt|borrowings?|bank|loan|facilit|financ|notes|bonds)|"
    r"(?:financial )?maintenance covenants?|(?:no|free of) (?:\w+ ){0,3}covenants", re.I)
_COV = re.compile(r"covenant", re.I)
_TENANT = re.compile(r"(?:tenant|tenancy|lessee|retailer|customer|strong|quality|anchor)s?.? covenants?|"
                     r"covenants? (?:mix|strength|quality|security|profile)|restrictive covenant|"
                     r"covenants? (?:not to compete|in (?:the )?lease)|liabilities with covenants|"
                     r"packaging covenant|employment covenant", re.I)
_METRIC = re.compile(
    r"interest cover|\bICR\b|gearing|leverage ratio|net debt\s*(?:to|/|:)\s*(?:EBITDA|earnings)|"
    r"debt\s*(?:to|/)\s*EBITDA|EBITDA\s*(?:to|/)\s*(?:net )?interest|loan[- ]to[- ]value|\bLVR\b|"
    r"debt to (?:total )?(?:assets|equity|capitali[sz]ation)|fixed charge cover|debt service cover|\bDSCR\b|"
    r"(?:tangible )?net worth|priority debt|leverage", re.I)
_LIMIT = re.compile(
    r"(?:not (?:to )?(?:exceed|be (?:less|greater|more) than|fall below|more than|less than)|minimum|maximum|"
    r"at least|no (?:more|less|greater) than|greater than|less than|below|above|exceed|under|>=?|<=?|≥|≤)"
    r"[^.\n]{0,40}?\d+(?:\.\d+)?\s*(?:x\b|times|%|per ?cent|:\s?1)", re.I)
_CAPMGMT = re.compile(r"capital (?:risk )?management|managing capital|debt metrics|funding and liquidity", re.I)
_NUMUNIT = re.compile(r"\d+(?:\.\d+)?\s*(?:x\b|times\b|:\s?1\b|%|per ?cent)", re.I)
_MULT = re.compile(r"\d+(?:\.\d+)?\s*(?:x\b|times\b|:\s?1\b)", re.I)
_COVP = re.compile(r"(?<!tenant )(?<!tenants )covenant", re.I)


def _near(text: str, a: re.Pattern, b: re.Pattern, gap: int) -> int:
    """Number of `a` matches with a `b` match within `gap` characters."""
    spans = [m.span() for m in b.finditer(text)]
    if not spans:
        return 0
    return sum(1 for m in a.finditer(text) if any(s - gap <= m.end() and m.start() <= e + gap for s, e in spans))


def score_page(text: str) -> float:
    """Likelihood that a page discloses financial covenants (tenant/lease covenants do not count). Stated limits
    (a ratio metric with a multiple or percentage nearby, or a multiple near the word covenant) weigh most, so a
    note stating '... must not exceed 3.5 times net debt to EBITDA' outranks pages of covenant boilerplate."""
    flat = re.sub(r"\s+", " ", text)
    tenant = len(_TENANT.findall(flat))
    cov = max(0, len(_COV.findall(flat)) - tenant)
    capm = bool(_CAPMGMT.search(flat))
    if cov == 0 and not capm and not _FIN_COV.search(flat):
        return 0.0
    s = 3.0 * min(3, len(_FIN_COV.findall(flat)))
    s += 1.0 * min(4, cov)
    s += 3.0 * min(3, _near(flat, _METRIC, _COVP, 300))
    if cov or capm:
        s += 3.0 * min(3, _near(flat, _NUMUNIT, _METRIC, 150))
        s += 2.0 * min(2, _near(flat, _LIMIT, _METRIC, 150))
    if cov:
        s += 2.0 * min(2, _near(flat, _MULT, _COVP, 300))
    if capm:
        s += 1.0
    return s


def select_pages(pages: list[str], wide: bool = False) -> list[int]:
    """Pages to send (1-based): the best-scoring pages above the threshold; `wide` keeps more and adds the page
    after each selected page (notes often continue)."""
    scored = sorted(((score_page(t), i) for i, t in enumerate(pages, start=1) if t.strip()), key=lambda t: (-t[0], t[1]))
    keep = 8 if wide else 5
    sel = [p for s, p in scored if s >= (4.0 if not wide else 3.0)][:keep]
    if wide:
        sel += [p + 1 for p in list(sel) if p < len(pages) and score_page(pages[p]) > 0]
    return sorted(set(sel))


# ---------------------------------------------------------------------------------------------------------------
# 2b. Prompt, parsing and checks
# ---------------------------------------------------------------------------------------------------------------

COV_SYSTEM = """You read pages of an ASX-listed entity's annual report and report the FINANCIAL COVENANTS (financial
undertakings) that its lenders or noteholders impose on its borrowings. Pages are pdftotext layout text; each starts
with a marker `=== PAGE n ===` (two-column layouts can interleave lines).

Return JSON:
- covenant_statement: true if the pages state that the entity's (or the group's) borrowings/facilities are subject to
  financial covenants or financial undertakings (even without numbers); false otherwise (tenant lease covenants,
  restrictive covenants in employment contracts, and covenants of investees do not count).
- statement_page: page number of that statement (0 if none).
- no_covenants: true only if the pages state that the entity's borrowings carry NO financial (maintenance)
  covenants (e.g. "no financial maintenance covenants apply to any of the Company's debt"); statement_page then cites
  that statement.
- covenants: one item per disclosed financial covenant (per metric, threshold and facility), each with
  metric: "interest_cover" (EBIT or EBITDA or similar earnings over interest / finance costs),
          "leverage" (debt or net debt over EBITDA / earnings),
          "gearing" (debt or net debt over total assets / tangible assets / property value at group level, or over
                     debt + equity),
          "other" (anything else: loan-to-value of specific secured properties, fixed charge cover (EBITDAR over
                   interest + rent), debt service cover, asset cover (assets over debt), net worth, priority debt,
                   debt to equity, liquidity, etc.);
  name: the covenant's name as printed (e.g. "Interest cover ratio");
  comparator: ">=" or ">" for a minimum, "<=" or "<" for a maximum; "" if not stated;
  threshold: the covenant LIMIT exactly as printed (e.g. "2.0x", "1.75 times", "50%", "3.5:1"); "" if the covenant
             is named without a number. Never the entity's actual achieved ratio, never an internal target range,
             policy or credit-rating metric, never a number you compute. It must be printed on page p.
  definition: the definition of the ratio, copied from the page (max 250 characters), "" if none is printed;
  basis: how the ratio is defined: "ebitda_interest", "ebit_interest" (interest cover; EBIT-like earnings such as
         operating earnings / net property income before interest count as EBIT), "net_debt_ebitda",
         "gross_debt_ebitda" (debt or senior/total debt, not reduced by cash), "net_debt_assets", "gross_debt_assets"
         (debt or total liabilities over total or tangible assets), "net_debt_net_debt_equity",
         "gross_debt_debt_equity"; "unspecified" when the definition is not printed or fits none;
  facility: the facility or instrument it applies to as printed (e.g. "syndicated bank facility", "USPP notes"),
            "" if not stated;
  p: the page number (from the marker) where the threshold (or, without a threshold, the covenant name) is printed.
Rules: report only what is printed on these pages; never recall covenants from memory. Exclude covenants of
associates, joint ventures or funds managed by the entity unless they bind the entity's own borrowings. The entity's
own capital-management targets, policy ranges and credit-rating metrics are NOT covenants unless the page calls them
covenants or lender requirements; a reported actual ratio (e.g. "gearing 28.5%") is not a covenant either. If the
same covenant is repeated on several pages, report it once (cite the page with the clearest statement). Return an
empty list when no specific financial covenant is described.
"""


def cov_schema() -> dict:
    item = {
        "type": "object",
        "properties": {
            "metric": {"type": "string", "enum": list(METRICS)},
            "name": {"type": "string"},
            "comparator": {"type": "string", "enum": list(COMPARATORS) + [""]},
            "threshold": {"type": "string"},
            "definition": {"type": "string"},
            "basis": {"type": "string", "enum": list(BASES)},
            "facility": {"type": "string"},
            "p": {"type": "integer"},
        },
        "required": ["metric", "name", "comparator", "threshold", "definition", "basis", "facility", "p"],
    }
    return {"type": "object",
            "properties": {"covenant_statement": {"type": "boolean"}, "statement_page": {"type": "integer"},
                           "no_covenants": {"type": "boolean"},
                           "covenants": {"type": "array", "items": item}},
            "required": ["covenant_statement", "statement_page", "no_covenants", "covenants"]}


def cov_prompt(ticker: str, fiscal_year: int, pages: dict[int, str], failed: list[str] | None = None) -> str:
    head = f"Entity ASX code: {ticker}. Annual report for the financial year ending in {fiscal_year}.\n"
    kinds = {f.split(":")[0] for f in failed or []}
    if kinds & {"prov", "page"}:
        head += ("A previous reading of these pages returned thresholds that are not printed on the cited page. Copy "
                 "each covenant limit exactly as printed and cite the page that prints it.\n")
    if "ctx" in kinds:
        head += ("A previous reading returned thresholds printed without any lender/covenant wording nearby. Report a "
                 "number only if the page states it is a covenant, financial undertaking or lender requirement / "
                 "default trigger of the entity's borrowings; exclude internal targets, 'comfort zones', "
                 "rating-agency thresholds and actual ratios.\n")
    return head + "\n" + "\n\n".join(f"=== PAGE {p} ===\n{t}" for p, t in sorted(pages.items()))


_THR = re.compile(r"(\d[\d,]*(?:\.\d+)?|\.\d+)\s*(%|per ?cent|x\b|times|:\s?1|to 1)?", re.I)


def parse_threshold(raw: str, metric: str) -> tuple[float | None, str, str]:
    """Covenant threshold in storage units: multiples for cover/leverage, percent for gearing.
    Returns (value, printed number, unit) with unit "pct", "mult" or "" — the printed number is what the provenance
    check looks for."""
    m = _THR.search(raw or "")
    if not m:
        return None, "", ""
    num = m.group(1).replace(",", "")
    try:
        v = float(num)
    except ValueError:
        return None, "", ""
    u = (m.group(2) or "").lower()
    unit = "pct" if ("%" in u or "cent" in u) else "mult" if u else ""
    if metric == "gearing" and unit != "pct" and v <= 1.0:
        v *= 100.0  # printed as a fraction (0.5)
    return round(v, 4), num, unit


# Lender / covenant wording expected near a covenant limit (±700 characters of flattened page text).
_CTX = re.compile(r"covenant|undertaking|lender|financier|facility agreement|financing agreement|note purchase|"
                  r"event of default|defaults? on|repayable|breach|requires? (?:the \w+ (?:\w+ )?)?to maintain|"
                  r"must (?:maintain|not|be)|will not be (?:less|greater|more)|not to exceed|agreements? (?:also )?"
                  r"require|required to (?:maintain|comply|be)", re.I)


def limit_context(printed: str, page_text: str | None, gap: int = 700) -> bool:
    """Some occurrence of the threshold number on the page has lender/covenant wording within `gap` characters.
    Internal targets, rating-agency thresholds and achieved ratios usually fail this test."""
    if not page_text or not printed:
        return False
    v = float(printed)
    flat = re.sub(r"\s+", " ", page_text)
    for m in re.finditer(r"\d[\d,]*(?:\.\d+)?", flat):
        try:
            x = float(m.group(0).replace(",", ""))
        except ValueError:
            continue
        if abs(x - v) < 1e-9 and _CTX.search(flat[max(0, m.start() - gap):m.end() + gap]):
            return True
    return False



def _page_floats(text: str) -> set[float]:
    out = set()
    for d in page_numbers(text):
        try:
            out.add(round(float(d), 6))
        except ValueError:
            pass
    return out


def threshold_on_page(printed: str, page_text: str | None) -> bool:
    """The printed threshold number appears on the page (numeric comparison: 2.0 matches 2.00 and 2)."""
    if not page_text or not printed:
        return False
    try:
        v = round(float(printed), 6)
    except ValueError:
        return False
    return v in _page_floats(page_text)


def _words(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]{4,}", s.lower())}


def cov_rows(rep: Report, rec: dict, pages: list[str], where: list[tuple[str, int]]) -> tuple[list[dict], list[str]]:
    """Rows for one attempt and report-level failure flags (`prov:<n>`, `page:<n>`, `ctx:<n>`).

    Row checks: `prov_fail:<printed>` (threshold not on the cited page; blanked), `unparsed` (threshold not
    numeric, e.g. 'three'; blanked), `no_threshold`, `page` (cited page not sent), `no_context` (no lender/covenant
    wording near the threshold; kept, but likely a target or actual ratio), `metric_unit` (metric changed because the
    printed unit contradicts it: a percentage leverage is gearing, a percentage interest cover or a multiple gearing
    is `other`), `def_not_on_page` (definition text not found on the page)."""
    resp = rec.get("response") or {}
    sent = set(rec.get("pages_sent") or [])
    method = f"llm:{rec['model']}"
    rows, seen, prov, badpage, noctx = [], set(), 0, 0, 0
    for it in resp.get("covenants") or []:
        metric = it.get("metric") if it.get("metric") in METRICS else "other"
        p = int(it.get("p") or 0)
        text = pages[p - 1] if 0 < p <= len(pages) else None
        flags = []
        value, printed, unit = parse_threshold(it.get("threshold", ""), metric)
        if value is not None:
            new = {("leverage", "pct"): "gearing", ("interest_cover", "pct"): "other"}.get((metric, unit))
            text_ = f"{it.get('name', '')} {it.get('definition', '')}"
            if metric == "gearing" and unit == "mult" and not (
                    float(printed) < 1 and re.search(r"capitali[sz]|assets|gearing", text_, re.I)):
                new = "other"  # e.g. debt to (tangible) net worth 0.5x, liabilities to NTA 1.0x
            if new:
                metric = new
                value, printed, unit = parse_threshold(it.get("threshold", ""), metric)
                flags.append("metric_unit")
        if p not in sent:
            flags.append("page")
            badpage += 1
        if (it.get("threshold") or "").strip() and value is None:
            flags.append("unparsed")
        if value is not None and not threshold_on_page(printed, text):
            flags.append(f"prov_fail:{it.get('threshold')}")
            prov += 1
            value = None
        if value is not None and metric != "other" and not limit_context(printed, text):
            flags.append("no_context")
            noctx += 1
        if value is None and not any(f.startswith(("prov_fail", "unparsed")) for f in flags):
            flags.append("no_threshold")
        defin = re.sub(r"\s+", " ", it.get("definition") or "").strip()[:250]
        if defin and text and len(_words(defin)) >= 3 and \
                len(_words(defin) & _words(text)) < 0.6 * len(_words(defin)):
            flags.append("def_not_on_page")
        key = (metric, it.get("comparator"), value, it.get("basis"), (it.get("facility") or "").lower())
        if key in seen:
            continue
        seen.add(key)
        doc, page = where[p - 1] if 0 < p <= len(where) else (rep.ids_id, "")
        rows.append({"ticker": rep.ticker, "fiscal_year": rep.fiscal_year, "report_date": rep.date,
                     "metric": metric, "comparator": it.get("comparator") or "",
                     "threshold": "" if value is None else value, "definition": defin,
                     "basis": it.get("basis") if it.get("basis") in BASES else "unspecified",
                     "facility": (it.get("facility") or "").strip()[:120], "doc_ids_id": doc, "page": page,
                     "method": method, "check": ";".join(flags) or "ok"})
    if not rows:
        p = int(resp.get("statement_page") or 0)
        doc, page = where[p - 1] if 0 < p <= len(where) else (rep.ids_id, "")
        stated = bool(resp.get("covenant_statement"))
        none = bool(resp.get("no_covenants"))
        check = "states_none" if none else "mention_only" if stated else "no_disclosure"
        rows.append(_blank_row(rep, doc if stated or none else rep.ids_id, page if stated or none else "", method,
                               check))
    report = ([f"prov:{prov}"] if prov else []) + ([f"page:{badpage}"] if badpage else []) + \
        ([f"ctx:{noctx}"] if noctx else [])
    return rows, report


def _blank_row(rep: Report, doc: str, page, method: str, check: str) -> dict:
    return {"ticker": rep.ticker, "fiscal_year": rep.fiscal_year, "report_date": rep.date, "metric": "",
            "comparator": "", "threshold": "", "definition": "", "basis": "", "facility": "", "doc_ids_id": doc,
            "page": page, "method": method, "check": check}


# ---------------------------------------------------------------------------------------------------------------
# 3. Fair-value field
# ---------------------------------------------------------------------------------------------------------------

FV_SYSTEM = """You transcribe one figure from the consolidated financial statements of an ASX-listed entity's annual
report: the NET FAIR-VALUE GAIN/(LOSS) RECOGNISED IN PROFIT OR LOSS on investment property and on financial
instruments (derivatives, interest rate swaps, cross-currency swaps, other financial assets/liabilities at fair value
through profit or loss). Pages are pdftotext layout text; each starts with `=== PAGE n ===`.

Return JSON:
- period_end / prior_period_end: balance dates (YYYY-MM-DD) of the current and prior-year columns.
- currency: ISO code of the presentation currency.
- items: one per printed line and column, with
  b: "cur" (this financial year) or "pri" (the immediately preceding year's comparative);
  v: the number EXACTLY as printed (keep brackets/minus signs, commas, decimals; "-" for a dash/nil);
  s: presented scale: "u" units, "k" thousands ($'000), "m" millions, "bn" billions;
  gain: true if the line is a gain (increase in fair value) for that column, false if a loss/decrement;
  kind: "investment_property", "financial_instruments", or "combined" (a single line covering both);
  p: page number of the marker where the number is printed;
  l: the row label as printed (max 60 characters).
Rules:
- Consolidated columns only. Use the income statement (statement of profit or loss) lines; use a note only when the
  income statement shows no such line (e.g. revaluations included in 'other income', with the split in a note).
- If one printed line covers all fair-value movements, return just that line (kind "combined"). Otherwise return each
  line separately (investment property revaluation gain/loss; derivative / financial instrument fair-value
  gain/loss); they are summed in code. Never return both a total and its components.
- Exclude: share of profit of associates/joint ventures (even if it contains revaluations), impairments, foreign
  exchange gains/losses, gains on disposal/sale, revaluations recognised in other comprehensive income, fair-value
  movements of biological assets, and movements of non-financial items other than investment property.
- Only numbers printed on the supplied pages; never calculate. If no such line is printed, return an empty list.
"""


def fv_schema() -> dict:
    item = {"type": "object",
            "properties": {"b": {"type": "string", "enum": ["cur", "pri"]}, "v": {"type": "string"},
                           "s": {"type": "string", "enum": list(llm.SCALES)}, "gain": {"type": "boolean"},
                           "kind": {"type": "string", "enum": ["investment_property", "financial_instruments",
                                                              "combined"]},
                           "p": {"type": "integer"}, "l": {"type": "string"}},
            "required": ["b", "v", "s", "gain", "kind", "p", "l"]}
    return {"type": "object",
            "properties": {"period_end": {"type": "string"}, "prior_period_end": {"type": "string"},
                           "currency": {"type": "string"}, "items": {"type": "array", "items": item}},
            "required": ["period_end", "prior_period_end", "currency", "items"]}


_FV_LINE = re.compile(r"fair value|revaluation|valuation (?:gain|loss|increment|decrement)|"
                      r"(?:increment|decrement|change) in (?:the )?(?:fair )?value", re.I)
_FV_CONTEXT = re.compile(r"investment propert|derivative|financial (?:instrument|asset|liabilit)|swap|"
                         r"property revaluation|revaluation (?:increment|decrement)", re.I)
_FV_PENALTY = re.compile(r"segment|half[- ]year|interim|five[- ]year|ten[- ]year|summary|parent entity|"
                         r"directors.? report|highlights", re.I)


def fv_score(text: str) -> float:
    """Lines naming fair-value / revaluation movements that carry figures, on pages about investment property or
    financial instruments."""
    if not _FV_CONTEXT.search(re.sub(r"\s+", " ", text)):
        return 0.0
    n = 0
    for ln in text.splitlines():
        if _FV_LINE.search(ln) and re.search(r"\d[\d,]*(?:\.\d+)?\)?\s*$", ln.strip()):
            n += 1
    s = float(min(n, 6))
    if _FV_PENALTY.search(" ".join(text.split()[:40])):
        s -= 1.5
    return s


def fv_select_pages(pages: list[str], wide: bool = False, income: list[int] | None = None) -> list[int]:
    """Income-statement pages (those the v1 facts cite for the report's current-year income lines when given, else
    located) plus the pages with the most fair-value lines (notes). `wide` adds neighbours and more note pages."""
    if income:
        sel = set(income) | ({p + 1 for p in income if p < len(pages)} if wide else set())
    else:
        sel = set(locate.select_pages(pages, wide=wide).get("income", []))
    scored = sorted(((fv_score(t), i) for i, t in enumerate(pages, start=1) if t.strip()),
                    key=lambda t: (-t[0], t[1]))
    sel |= {p for s, p in scored[: (4 if wide else 2)] if s >= (1 if wide else 2)}
    return sorted(sel)


_INCOME_FIELDS = ("npat", "profit_before_tax", "revenue")
_FACT_PAGES: dict[str, dict[str, set[int]]] = {}
_FACT_LOCK = threading.Lock()


def income_pages(ticker: str, facts_dir: Path, where: list[tuple[str, int]]) -> list[int]:
    """Virtual page numbers of the report pages that the v1 facts cite for current-year income lines."""
    with _FACT_LOCK:
        if ticker not in _FACT_PAGES:
            got: dict[str, set[int]] = {}
            path = facts_dir / f"{ticker}.csv"
            if path.exists():
                with open(path, newline="") as f:
                    for r in csv.DictReader(f):
                        if r["basis"] == "current" and r["field"] in _INCOME_FIELDS and r["page"]:
                            got.setdefault(r["doc_ids_id"], set()).add(int(r["page"]))
            _FACT_PAGES[ticker] = got
        cited = _FACT_PAGES[ticker]
    return sorted(i for i, (ids, p) in enumerate(where, start=1) if p in cited.get(ids, set()))


_LOSS = re.compile(r"\bloss|decrement|decrease|devaluation|write[- ]?down|deficit", re.I)
_GAIN = re.compile(r"\bgain|increment|increase|uplift|revaluation surplus|\bprofit\b", re.I)
_PL = re.compile(r"profit (?:or|and|&|/) ?loss|profit/\(loss\)|through p(?:rofit)?\s?(?:&|or|and)?\s?l\b", re.I)
_BRACKET_LOSS = re.compile(r"\(\s*(?:net\s+)?(?:loss|losses|decrement|decrease|deficit)", re.I)
_BRACKET_GAIN = re.compile(r"\(\s*(?:net\s+)?(?:gain|gains|increment|increase|profit)", re.I)
_SCALE_K = re.compile(r"\$\s?['’]?000\b|['’]000\b|\$000\b|\bthousands\b", re.I)
_SCALE_M = re.compile(r"\$\s?['’]?m\b|\$\s?million|\bmillions\b|\$M\b|\bin millions\b", re.I)


def page_scale(text: str | None) -> str | None:
    """'k' or 'm' when the page's column headings show exactly one presentation scale, else None."""
    if not text:
        return None
    k, m = bool(_SCALE_K.search(text)), bool(_SCALE_M.search(text))
    return "k" if k and not m else "m" if m and not k else None


def is_reconciliation(page_text: str | None) -> bool:
    """Page headed by a reconciliation of profit to operating cash flow (non-cash items there are add-backs, so a
    fair-value gain is printed negative)."""
    if not page_text:
        return False
    head = " ".join(ln.strip() for ln in page_text.splitlines() if ln.strip())[:600]
    return bool(re.search(r"reconciliation of (?:net )?(?:profit|result|loss)", head, re.I))


def fv_negative(label: str, printed_neg: bool, page_text: str | None, model_gain: bool) -> bool:
    """Whether a printed fair-value line is a loss.
    - reconciliation of profit to operating cash flow: add-back convention, a printed negative is a gain;
    - label naming both directions ("gain/(loss)", "loss/(gain)"): the bracketed word says what a bracketed print is;
    - label naming only a loss: a plain figure is a loss; a bracketed one is a loss in an income section but a gain
      (negative loss) in an expense block printed plain, which only the reader of the page can tell: the model's
      gain/loss reading decides;
    - otherwise (gain-only or neutral label, e.g. 'Fair value adjustment'): brackets/minus = loss."""
    lab = _PL.sub(" ", label)
    if is_reconciliation(page_text):
        return not printed_neg
    loss, gain = bool(_LOSS.search(lab)), bool(_GAIN.search(lab))
    if loss and gain:
        if _BRACKET_GAIN.search(lab) and not _BRACKET_LOSS.search(lab):
            return not printed_neg
        return printed_neg
    if loss:
        return True if not printed_neg else not model_gain
    return printed_neg


def fv_item_value(it: dict, page_text: str | None) -> tuple[float | None, list[str]]:
    """Signed value (millions; loss negative) of one returned line and its flags (`prov`, `scale`, `sign` = the
    model's gain/loss reading disagrees with the sign derived from the page (see `fv_negative`), `recon` = cited on a
    cash-flow reconciliation)."""
    raw = str(it.get("v", ""))
    flags = []
    num = llm.parse_number(raw)
    if num is None or it.get("s") not in llm.SCALES:
        return None, ["unparsed"]
    if not _prov(raw, page_text):
        flags.append("prov")
    ps = page_scale(page_text)
    if ps and it["s"] != ps:
        flags.append("scale")
    if is_reconciliation(page_text):
        flags.append("recon")
    mag = abs(num) * llm.SCALES[it["s"]]
    printed_neg = llm.printed_sign(raw, page_text)
    if printed_neg is None:
        printed_neg = num < 0
    neg = fv_negative(str(it.get("l", "")), printed_neg, page_text, bool(it.get("gain")))
    if mag and bool(it.get("gain")) == neg:
        flags.append("sign")
    return (-mag if neg else mag), flags


def _prov(raw: str, page_text: str | None) -> bool:
    if page_text is None:
        return False
    if raw.strip() in {"-", "–", "—", "nil", "Nil", "NIL", "−", "--"}:
        return True
    target = llm.norm_number(raw)
    return bool(re.search(r"\d", target)) and target in page_numbers(page_text)


def fv_rows(rep: Report, rec: dict, pages: list[str], where: list[tuple[str, int]]) -> tuple[list[dict], list[str]]:
    resp = rec.get("response") or {}
    currency = (resp.get("currency") or "").upper()
    sent = set(rec.get("pages_sent") or [])
    per: dict[str, list[tuple[dict, float | None, list[str]]]] = {"current": [], "comparative": []}
    seen = set()
    for it in resp.get("items") or []:
        basis = {"cur": "current", "pri": "comparative"}.get(it.get("b"))
        if basis is None:
            continue
        p = int(it.get("p") or 0)
        key = (basis, llm.norm_number(str(it.get("v", ""))), p, str(it.get("l", "")).lower())
        if key in seen:
            continue
        seen.add(key)
        text = pages[p - 1] if 0 < p <= len(pages) else None
        val, flags = fv_item_value(it, text)
        if p not in sent:
            flags.append("page")
        per[basis].append((it, val, flags))
    rows, report = [], []
    fy_cur = fiscal_year_of(resp.get("period_end")) or rep.fiscal_year
    fy_pri = fiscal_year_of(resp.get("prior_period_end")) or fy_cur - 1
    for basis, lst in per.items():
        if not lst:
            continue
        flags = sorted({f for _, _, fl in lst for f in fl})
        vals = [v for _, v, _ in lst]
        # a value whose digits are not on the cited page, or whose scale contradicts the page heading, is not kept
        value = None if any(v is None for v in vals) or {"prov", "scale"} & set(flags) else sum(vals)
        p = int(lst[0][0].get("p") or 0)
        doc, page = where[p - 1] if 0 < p <= len(where) else (rep.ids_id, "")
        rows.append({"ticker": rep.ticker, "fiscal_year": fy_cur if basis == "current" else fy_pri,
                     "period_end": resp.get("period_end") if basis == "current" else resp.get("prior_period_end"),
                     "report_date": rep.date, "basis": basis, "field": "fair_value_gain",
                     "value": "" if value is None else round(value, 6), "currency": currency, "doc_ids_id": doc,
                     "page": page, "method": f"llm:{rec['model']}" if len(lst) == 1 else "derived:sum_lines",
                     "check": ";".join(flags) or "ok"})
        report += [f"{f}:{basis}" for f in flags]
    if not per["current"]:
        report.append("missing:current")
        rows.append({"ticker": rep.ticker, "fiscal_year": fy_cur, "period_end": resp.get("period_end") or "",
                     "report_date": rep.date, "basis": "current", "field": "fair_value_gain", "value": "",
                     "currency": currency, "doc_ids_id": rep.ids_id, "page": "", "method": f"llm:{rec['model']}",
                     "check": "not_presented"})
    return rows, report


FV_ESCALATE = ("prov", "sign", "page", "unparsed", "missing", "scale")


# ---------------------------------------------------------------------------------------------------------------
# Batch run
# ---------------------------------------------------------------------------------------------------------------

TASKS = {
    "covenant": {"out": "data/asx/covenants", "columns": COV_COLUMNS},
    "fair_value": {"out": "data/asx/facts_fv", "columns": FACT_COLUMNS},
}


def raw_path(out_dir: Path, rep: Report, tier: str) -> Path:
    return out_dir / "raw" / rep.ticker / f"{rep.ids_id}.{tier}.json"


def _call(task: str, rep: Report, pages: list[str], sel: list[int], ask: Ask, tier: str, out_dir: Path,
          failed: list[str] | None) -> dict:
    texts = {p: locate.compact(pages[p - 1])[:MAX_PAGE_CHARS] for p in sel}
    if task == "covenant":
        prompt, system, schema = cov_prompt(rep.ticker, rep.fiscal_year, texts, failed), COV_SYSTEM, cov_schema()
    else:
        head = f"Entity ASX code: {rep.ticker}. Annual report for the financial year ending in {rep.fiscal_year}.\n"
        if failed:
            head += ("A previous transcription failed these checks: " + ", ".join(failed) +
                     " (prov = number not printed on the cited page; sign = gain/loss flag disagrees with the printed "
                     "sign; scale = the scale differs from the page's column heading ($'000 = k, $m = m); missing = "
                     "no current-year value; cmp = the result disagreed with the same year's figure in the adjacent "
                     "year's report: use the group's consolidated income statement and include every fair-value line "
                     "on investment property and financial instruments). Read the pages carefully; transcribe "
                     "exactly.\n")
        prompt = head + "\n" + "\n\n".join(f"=== PAGE {p} ===\n{t}" for p, t in sorted(texts.items()))
        system, schema = FV_SYSTEM, fv_schema()
    t0 = time.time()
    resp = ask(prompt, system, schema, tier)
    model = resp.pop("_model", tier)
    chars_in, chars_out = len(prompt) + len(system), len(json.dumps(resp, separators=(",", ":")))
    rec = {"task": task, "tier": tier, "model": model, "doc_hash": doc_hash(pages), "pages_sent": sel,
           "failed_hint": failed or [], "chars_in": chars_in, "chars_out": chars_out,
           "est_cost": llm.estimate_cost(chars_in, chars_out, tier), "seconds": round(time.time() - t0, 1),
           "response": resp}
    path = raw_path(out_dir, rep, tier)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec))
    tmp.replace(path)
    return rec


def _log(task: str, rep: Report, rec: dict | None, checks: list[str] | str, chosen: bool) -> dict:
    rec = rec or {}
    return {"task": task, "ticker": rep.ticker, "fiscal_year": rep.fiscal_year, "ids_id": rep.ids_id,
            "pages_sent": ";".join(map(str, rec.get("pages_sent", []))), "tier": rec.get("tier", ""),
            "chars_in": rec.get("chars_in", 0), "chars_out": rec.get("chars_out", 0),
            "est_cost": round(rec.get("est_cost", 0.0), 5),
            "checks": checks if isinstance(checks, str) else (";".join(checks) or "ok"),
            "seconds": rec.get("seconds", 0), "model": rec.get("model", ""), "chosen": int(chosen)}


class Halt(Exception):
    pass


def process_report(task: str, rep: Report, ask: Ask | None, out_dir: Path, spend: Spend,
                   halt: threading.Event, facts_dir: Path | None = None,
                   force: bool = False) -> tuple[list[dict], list[dict]]:
    """Rows and log rows for one report (cached attempts are reused; at most one escalation; `force` escalates a
    fair-value report regardless of its own checks, used when it disagrees with the adjacent year's report)."""
    if rep.unreadable:
        return ([_blank_row(rep, rep.ids_id, "", "locate", "needs_ocr")] if task == "covenant" else []), \
            [_log(task, rep, None, "needs_ocr", False)]
    pages, where = rep.load()
    if sum(len(p.strip()) for p in pages) < MIN_CHARS_PER_PAGE * max(1, len(pages)):
        # image-only PDF without a text layer (not flagged in the index): nothing can be read, which is not the same
        # as no disclosure
        return ([_blank_row(rep, rep.ids_id, "", "locate", "no_text")] if task == "covenant" else []), \
            [_log(task, rep, None, "no_text", False)]
    if task == "covenant":
        sel_fn = select_pages
    else:
        income = income_pages(rep.ticker, facts_dir or ROOT / "data/asx/facts", where)
        def sel_fn(pages, wide):
            return fv_select_pages(pages, wide, income)
    rows_fn = cov_rows if task == "covenant" else fv_rows
    dh = doc_hash(pages)
    attempts = []  # (rec, rows, report_flags)
    for tier, wide in (("smol", False), ("default", True)):
        path = raw_path(out_dir, rep, tier)
        if path.exists():
            rec = json.loads(path.read_text())
            if rec.get("doc_hash") != dh:  # page text changed (e.g. OCR): re-extract
                path.rename(path.with_suffix(".stale.json"))
                rec = None
        else:
            rec = None
        if rec is None:
            if tier == "default":
                if not attempts:
                    break
                fl = attempts[-1][2]
                if task == "covenant" and not any(f.startswith(("prov", "page", "ctx")) for f in fl):
                    break
                if task == "fair_value" and not force and not any(f.split(":")[0] in FV_ESCALATE for f in fl):
                    break
            sel = sel_fn(pages, wide=wide)
            if not sel:
                if tier == "smol":
                    if task == "covenant":
                        return [_blank_row(rep, rep.ids_id, "", "locate", "no_disclosure")], \
                            [_log(task, rep, None, "no_pages", False)]
                    return [], [_log(task, rep, None, "no_pages", False)]
                break
            if ask is None or halt.is_set() or not spend.can_spend():
                break
            try:
                rec = _call(task, rep, pages, sel, ask, tier, out_dir,
                            (list(attempts[-1][2]) + (["cmp"] if force else [])) if attempts else None)
            except Exception as e:  # rate limit or transport error: stop the run, resume later
                halt.set()
                raise Halt(repr(e)[:300]) from e
            spend.add(rec["est_cost"])
        rows, report = rows_fn(rep, rec, pages, where)
        attempts.append((rec, rows, report))
    if not attempts:
        return [], []

    def severity(a):
        rows, report = a[1], a[2]
        n = sum(int(f.split(":")[1]) if f.split(":")[-1].isdigit() else 1 for f in report
                if f.split(":")[0] in ("prov", "page", "ctx", "sign", "unparsed", "missing", "scale"))
        numeric = sum(1 for r in rows if r.get("threshold") not in ("", None) or r.get("value") not in ("", None))
        return n, -numeric
    best = min(range(len(attempts)), key=lambda i: (*severity(attempts[i]), -i))
    logs = [_log(task, rep, rec, report, i == best) for i, (rec, _, report) in enumerate(attempts)]
    return attempts[best][1], logs


def fv_mismatched(reps: list[Report], res: dict[str, tuple[list[dict], list[dict]]], mark: bool = False) -> set[str]:
    """ids_id of reports whose current-year fair-value gain differs (>5% and >1m) from the comparative printed for
    the same year in another report of the ticker. `mark` adds `cmp_diff` to the checks of both rows."""
    cur: dict[int, tuple[str, dict]] = {}
    cmp: dict[int, list[tuple[str, dict]]] = {}
    for rep in reps:
        for r in res.get(rep.ids_id, ([], []))[0]:
            if r["value"] in ("", None):
                continue
            if r["basis"] == "current":
                cur[int(r["fiscal_year"])] = (rep.ids_id, r)
            else:
                cmp.setdefault(int(r["fiscal_year"]), []).append((rep.ids_id, r))
    out = set()
    for fy, (ids_a, a) in cur.items():
        for ids_b, b in cmp.get(fy, []):
            x, y = float(a["value"]), float(b["value"])
            if abs(x - y) > max(0.05 * max(abs(x), abs(y)), 1.0):
                out |= {ids_a, ids_b}
                if mark:
                    for r in (a, b):
                        if "cmp_diff" not in r["check"]:
                            r["check"] = "cmp_diff" if r["check"] == "ok" else r["check"] + ";cmp_diff"
    return out


def _write_csv(path: Path, columns, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(columns))
        w.writeheader()
        w.writerows(rows)
    tmp.replace(path)


def investment_property_years(facts_dir: Path) -> dict[str, set[int]]:
    """ticker -> fiscal years whose FY facts show investment property > 0 (current or comparative column)."""
    out: dict[str, set[int]] = {}
    for f in facts_dir.glob("*.csv"):
        with open(f, newline="") as fh:
            for r in csv.DictReader(fh):
                if r["field"] == "investment_property" and r["value"] and float(r["value"]) > 0:
                    out.setdefault(r["ticker"], set()).add(int(r["fiscal_year"]))
    return out


def scope(task: str, reps: list[Report], classes: dict[str, str], facts_dir: Path) -> list[Report]:
    if task == "covenant":
        return [r for r in reps if classes.get(r.ticker) not in (None, "financial")]
    ip = investment_property_years(facts_dir)
    out = []
    for r in reps:
        cls = classes.get(r.ticker)
        if cls == "reit" or cls in ("corporate", "infrastructure") and \
                ({r.fiscal_year, r.fiscal_year - 1} & ip.get(r.ticker, set())):
            out.append(r)
    return out


def task_spend(task: str) -> float:
    out = ROOT / TASKS[task]["out"]
    return sum(json.loads(p.read_text()).get("est_cost", 0.0) for p in (out / "raw").glob("*/*.json"))


def run(task: str, ask: Ask | None = None, workers: int = 4, max_cost: float = 120.0,
        tickers: list[str] | None = None, deadline: float | None = None, root: Path | None = None) -> dict:
    """Process every in-scope indexed FY report with page text; resumable; returns a summary."""
    root = root or ROOT
    out_dir = root / TASKS[task]["out"]
    columns = TASKS[task]["columns"]
    log_csv = root / "data/asx/covenants_log.csv"
    universe_csv = root / "data/universe/universe.csv"
    reps = load_index(root / "data/asx/docs/index.csv", root / "data/asx/docs", load_groups(universe_csv))
    reps = scope(task, reps, load_classes(root / "data/universe/covenant_class.csv"), root / "data/asx/facts")
    if tickers:
        reps = [r for r in reps if r.ticker in set(tickers)]
    by: dict[str, list[Report]] = {}
    for r in reps:
        by.setdefault(r.ticker, []).append(r)
    spent0 = sum(json.loads(p.read_text()).get("est_cost", 0.0) for p in (out_dir / "raw").glob("*/*.json"))
    spend = Spend(spent0, max_cost, deadline)
    halt = threading.Event()
    lock = threading.Lock()
    logs: dict[tuple[str, str], list[dict]] = {}
    if log_csv.exists():
        with open(log_csv, newline="") as f:
            for r in csv.DictReader(f):
                logs.setdefault((r["task"], r["ticker"]), []).append(r)

    def one(tic: str):
        reps_t = sorted(by[tic], key=lambda r: (r.fiscal_year, r.date))
        res: dict[str, tuple[list[dict], list[dict]]] = {}
        err = None
        try:
            for rep in reps_t:
                res[rep.ids_id] = process_report(task, rep, ask, out_dir, spend, halt, root / "data/asx/facts")
            if task == "fair_value":  # re-read both reports of a pair whose shared year disagrees
                for rep in reps_t:
                    if rep.ids_id in fv_mismatched(reps_t, res):
                        res[rep.ids_id] = process_report(task, rep, ask, out_dir, spend, halt,
                                                         root / "data/asx/facts", force=True)
                fv_mismatched(reps_t, res, mark=True)
        except Halt as e:
            err = str(e)
        rows = [r for rep in reps_t if rep.ids_id in res for r in res[rep.ids_id][0]]
        lg = [r for rep in reps_t if rep.ids_id in res for r in res[rep.ids_id][1]]
        with lock:
            if rows:
                _write_csv(out_dir / f"{tic}.csv", columns, rows)
            done_ids = {x["ids_id"] for x in lg}
            logs[(task, tic)] = lg + [r for r in logs.get((task, tic), []) if r["ids_id"] not in done_ids]
            _write_csv(log_csv, LOG_COLUMNS, [r for k in sorted(logs) for r in logs[k]])
        if err:
            raise Halt(err)
        return len(rows)

    errors = {}
    with ThreadPoolExecutor(max(1, workers)) as ex:
        futs = {ex.submit(one, t): t for t in sorted(by)}
        for fut in as_completed(futs):
            try:
                fut.result()
            except Exception as e:
                errors[futs[fut]] = repr(e)[:300]
    return {"task": task, "tickers": len(by), "reports": len(reps), "est_cost_total": round(spend.total, 2),
            "budget_hit": spend.total >= max_cost, "halted": halt.is_set(), "errors": errors}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("what", choices=("classes", "covenant", "fair_value"))
    ap.add_argument("--offline", action="store_true", help="rebuild outputs from cached responses only")
    ap.add_argument("--tickers", nargs="*")
    a = ap.parse_args()
    if a.what == "classes":
        print(len(build_classes()), "rows")
        return
    if not a.offline:
        ap.error("model calls need an injected `ask`; call run(task, ask=...) from Python or use --offline")
    print(run(a.what, None, tickers=a.tickers, max_cost=1e9))


if __name__ == "__main__":
    main()
