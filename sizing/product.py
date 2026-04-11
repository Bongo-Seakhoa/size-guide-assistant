"""
Product-link analyzer.

Shein, Temu, and similar Asian retailers heavily protect their product
pages with JS rendering, bot detection, and region-locked CDNs. A
100% reliable scraper is not realistic without a headless browser and
residential proxies. This module therefore does three things:

1. Best-effort HTML fetch with a polite browser-like User-Agent and
   JSON-LD / embedded JSON extraction. When it works, we parse the size
   chart directly.

2. Heuristic detection of the retailer from the URL, so we can fall
   back to that brand's generic chart if the scrape fails.

3. A manual "paste your size chart" input path: the engine accepts a
   plain-text table and parses it into the same chart format the
   recommender consumes. This is the reliable fallback.

All three paths return the same structured object so the frontend never
has to care which source was used.
"""

# Author: Bongo Seakhoa
# Email: Bongokosa@gmail.com

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlparse

try:
    import requests
    from bs4 import BeautifulSoup
    _HAS_NET = True
except ImportError:
    _HAS_NET = False


BRAND_DOMAINS = {
    "shein.com":  "shein",
    "us.shein.com": "shein",
    "shein.co.uk": "shein",
    "romwe.com":  "romwe",
    "temu.com":   "temu",
    "zaful.com":  "zaful",
    "shopcider.com": "cider",
    "cider.com":  "cider",
    "yesstyle.com":  "yesstyle",
    "rosegal.com":   "rosegal",
    "chicme.com":    "chicme",
}


@dataclass
class ProductInfo:
    url: str
    brand: str
    title: Optional[str] = None
    category: Optional[str] = None      # tops, bottoms, dresses, outerwear, underwear, shoes
    gender: Optional[str] = None
    size_chart: Dict[str, Dict[str, Tuple[float, float]]] = field(default_factory=dict)
    fit_notes: List[str] = field(default_factory=list)
    irregularities: List[str] = field(default_factory=list)
    # Aggregate adjustment in "size steps" derived from the product text.
    # Positive = product runs small (recommend sizing up), negative = runs large.
    # This is applied by the recommendation engine on top of (or instead of)
    # brand-level bias, and directly shapes the fit_verdict.
    product_bias: float = 0.0
    source: str = "unknown"             # "scrape", "fallback", "manual"
    raw_snippet: Optional[str] = None

    def as_dict(self):
        return {
            "url": self.url,
            "brand": self.brand,
            "title": self.title,
            "category": self.category,
            "gender": self.gender,
            "size_chart": {
                size: {k: list(v) for k, v in rules.items()}
                for size, rules in self.size_chart.items()
            },
            "fit_notes": self.fit_notes,
            "irregularities": self.irregularities,
            "product_bias": round(self.product_bias, 2),
            "source": self.source,
        }


# ---------------------------------------------------------------------------
# Brand + category detection
# ---------------------------------------------------------------------------


def detect_brand(url: str) -> str:
    try:
        host = urlparse(url).netloc.lower()
    except Exception:
        return "generic"
    host = host.lstrip("www.")
    for domain, brand in BRAND_DOMAINS.items():
        if domain in host:
            return brand
    return "generic"


# NOTE: order matters. The detector returns the first category whose
# keywords match, so more specific categories (shoes, underwear, outerwear)
# are listed before the general "tops" bucket, otherwise e.g. "low-top
# sneaker" would match the "top" keyword before the "sneaker" keyword.
CATEGORY_KEYWORDS = {
    "shoes":     ["sneaker", "boot", "heel", "sandal", "loafer",
                  "flip-flop", "mule", "pump ", "ballet flat", "shoe"],
    "underwear": ["bra", "bralette", "pantie", "panty", "thong", "brief",
                  "lingerie", "boxer", "boyshort"],
    "outerwear": ["jacket", "coat", "blazer", "parka", "puffer", "trench"],
    "dresses":   ["dress", "gown", "jumpsuit", "romper", "playsuit"],
    "bottoms":   ["pants", "trouser", "jean", "skirt", "shorts", "legging",
                  "jogger", "culotte"],
    "tops":      ["shirt", "blouse", "tee", "sweater", "hoodie",
                  "cardigan", "pullover", "tank", "crop top", "bodysuit", "top"],
}


def detect_category(text: str) -> Optional[str]:
    if not text:
        return None
    t = text.lower()
    for cat, words in CATEGORY_KEYWORDS.items():
        if any(w in t for w in words):
            return cat
    return None


# ---------------------------------------------------------------------------
# Scraping
# ---------------------------------------------------------------------------


_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def fetch_page(url: str, timeout: int = 12) -> Optional[str]:
    if not _HAS_NET:
        return None
    try:
        r = requests.get(url, headers=_HEADERS, timeout=timeout)
        if r.status_code == 200:
            return r.text
    except Exception:
        return None
    return None


def extract_jsonld(html: str) -> List[dict]:
    try:
        soup = BeautifulSoup(html, "lxml")
    except Exception:
        soup = BeautifulSoup(html, "html.parser")
    out = []
    for tag in soup.find_all("script", {"type": "application/ld+json"}):
        try:
            data = json.loads(tag.string or "")
            if isinstance(data, list):
                out.extend(data)
            else:
                out.append(data)
        except Exception:
            continue
    return out


def extract_title(html: str) -> Optional[str]:
    try:
        soup = BeautifulSoup(html, "lxml")
    except Exception:
        soup = BeautifulSoup(html, "html.parser")
    if soup.title and soup.title.string:
        return soup.title.string.strip()
    og = soup.find("meta", property="og:title")
    if og and og.get("content"):
        return og["content"].strip()
    return None


_GENERIC_STOREFRONT_TITLES = {
    "shein": {
        "women's & men's clothing, shop online fashion | shein",
    },
}


def _is_generic_storefront_title(title: Optional[str], brand: str) -> bool:
    if not title:
        return False
    return title.strip().lower() in _GENERIC_STOREFRONT_TITLES.get(brand, set())


# Detect a size label at the start of a row. Accepts letter sizes
# (XS..4XL), plain numeric sizes ("7", "7.5", "38"), and optionally
# region prefixes ("US 7", "EU 38", "UK 6") plus an optional leading
# "Size" keyword. The region prefix is discarded; the numeric or
# letter size is what gets stored as the chart key.
_SIZE_TOKEN_RE = re.compile(
    r"^\s*(?:size\s+)?(?:us|uk|eu|au|cn|jp|asia)?\s*"
    r"(?P<size>"
    r"\d+XL|XXS|XS|S|M|L|XL|XXL|3XL|4XL|5XL|"
    r"\d{1,3}(?:\.\d+)?(?:\s*[/\-]\s*\d{1,3}(?:\.\d+)?)+|"
    r"\d{1,3}(?:\.\d+)?"
    r")\b",
    re.IGNORECASE,
)

# Match "<field-name> <value>[-<value>] [unit]" anywhere in the row.
# * The unit is optional because many real-world charts write values
#   as bare numbers once the header row has established "all in cm".
# * A second value separated by "-" or the en/em dash is parsed as
#   the upper bound of a range, so rows like "Bust 88-92cm" survive.
# * \b guards each field name so "armpit 62" does not match "arm".
_FIELD_RE = re.compile(
    r"\b(?P<key>foot[\s_-]?length|bust|chest|waist|hip|shoulder|sleeve|arm|"
    r"inseam|thigh|neck|length|foot)\b"
    r"\s*[:\-]?\s*"
    r"(?P<val1>\d+(?:\.\d+)?)"
    r"(?:\s*[\u2013\u2014\-]\s*(?P<val2>\d+(?:\.\d+)?))?"
    r"\s*(?P<unit>cm|in|mm|\")?",
    re.IGNORECASE,
)

_HEADER_FIELD_RE = re.compile(
    r"\b(foot[\s_-]?length|bust|chest|waist|hip|shoulder|sleeve|arm|"
    r"inseam|thigh|neck|length|foot)\b",
    re.IGNORECASE,
)

_KEY_NORM = {
    "bust": "bust", "chest": "chest", "waist": "waist", "hip": "hip",
    "shoulder": "shoulder", "sleeve": "arm_length", "arm": "arm_length",
    "inseam": "inseam", "thigh": "thigh", "neck": "neck",
    "length": "garment_length",
    "foot": "foot_length", "foot length": "foot_length",
    "foot_length": "foot_length", "foot-length": "foot_length",
}

_HEADER_META_WORDS = {"size", "us", "uk", "eu", "au", "cn", "jp", "asia", "product"}


def _convert(val: float, unit: Optional[str]) -> float:
    """Normalize a numeric value to cm. None / "cm" leave it unchanged."""
    if not unit:
        return val
    u = unit.lower()
    if u in ("in", '"'):
        return val * 2.54
    if u == "mm":
        return val / 10.0
    return val


def _normalize_size_label(label: str) -> str:
    return re.sub(r"\s+", "", label.upper())


def _header_columns(line: str) -> Optional[List[Optional[str]]]:
    """Infer measurement columns from a header-only row.

    Examples:
      "Size Bust Waist Hip"          -> ["bust", "waist", "hip"]
      "Size US Bust Waist Hip"       -> [None, "bust", "waist", "hip"]
      "US Size Foot Length(cm)"      -> ["foot_length"]
    """
    if re.search(r"\d", line):
        return None

    normalized = (
        line.lower()
        .replace("_", " ")
        .replace("-", " ")
        .replace("|", " ")
        .replace(",", " ")
        .replace(":", " ")
        .replace(";", " ")
        .replace("(", " ")
        .replace(")", " ")
    )
    matches = list(_HEADER_FIELD_RE.finditer(normalized))
    if not matches:
        return None

    prefix_tokens = [t for t in normalized[:matches[0].start()].split() if t]
    fields: List[Optional[str]] = []
    for match in matches:
        raw_key = match.group(0).lower().replace("-", " ").replace("_", " ")
        key = _KEY_NORM.get(raw_key) or _KEY_NORM.get(raw_key.replace(" ", ""))
        if key:
            fields.append(key)
    if not fields:
        return None

    extra_columns = 0
    if prefix_tokens:
        if prefix_tokens[0] == "size":
            # "Size US Bust Waist Hip" means the first column is the
            # seller's size label and the second is a conversion column.
            extra_columns = max(0, len(prefix_tokens) - 1)
        elif prefix_tokens[-1] == "size" and all(t in _HEADER_META_WORDS for t in prefix_tokens):
            # "US Size Foot Length" describes a single size-label column.
            extra_columns = 0
        elif all(t in _HEADER_META_WORDS for t in prefix_tokens):
            extra_columns = max(0, len(prefix_tokens) - 1)
        else:
            return None

    return [None] * extra_columns + fields


def _parse_numeric_cells(rest: str, columns: List[Optional[str]]) -> Dict[str, Tuple[float, float]]:
    """Parse a row whose measurement names live only in the header row."""
    cells = re.findall(r"\d+(?:\.\d+)?(?:\s*[\u2013\u2014\-]\s*\d+(?:\.\d+)?)?", rest)
    if len(cells) < len(columns):
        return {}

    fields: Dict[str, Tuple[float, float]] = {}
    for raw_value, field_name in zip(cells, columns):
        if field_name is None:
            continue
        parts = re.split(r"\s*[\u2013\u2014\-]\s*", raw_value)
        values = [float(p) for p in parts if p]
        if not values:
            continue
        if len(values) >= 2:
            lo, hi = (values[0], values[1]) if values[0] <= values[1] else (values[1], values[0])
            fields[field_name] = (lo, hi)
        else:
            tol = 0.25 if field_name == "foot_length" else 2.0
            fields[field_name] = (values[0] - tol, values[0] + tol)
    return fields


def parse_size_chart_text(text: str) -> Dict[str, Dict[str, Tuple[float, float]]]:
    """Parse a block of freeform size-chart text into our chart format.

    Accepts rows like:
        S   Bust 88cm  Waist 68cm  Hip 94cm
        M : Bust 92cm, Waist 72cm, Hip 98cm
        L , Bust 36in Waist 30in Hip 39in
        S   Bust 88-92cm  Waist 68-72cm  Hip 94-98cm     (ranges)
        M   chest 108 shoulder 45 arm 62 waist 100       (unitless, assumed cm)
        US 7  foot length 24.0 cm                        (shoe row)

    Returns {size: {field: (lo, hi)}}. Single-value fields are expanded
    into a +/- tolerance band so the scoring engine treats them as true
    ranges; range fields are stored as-is.
    """
    chart: Dict[str, Dict[str, Tuple[float, float]]] = {}
    header_columns: Optional[List[Optional[str]]] = None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        size_match = _SIZE_TOKEN_RE.match(line)
        if not size_match:
            header_columns = _header_columns(line) or header_columns
            continue
        size = _normalize_size_label(size_match.group("size"))
        rest = line[size_match.end():]

        fields: Dict[str, Tuple[float, float]] = {}
        for fm in _FIELD_RE.finditer(rest):
            raw_key = fm.group("key").lower().replace("-", " ").replace("_", " ")
            key = _KEY_NORM.get(raw_key) or _KEY_NORM.get(raw_key.replace(" ", ""))
            if not key:
                continue

            unit = fm.group("unit")
            val1 = _convert(float(fm.group("val1")), unit)
            val2_raw = fm.group("val2")
            if val2_raw is not None:
                val2 = _convert(float(val2_raw), unit)
                lo, hi = (val1, val2) if val1 <= val2 else (val2, val1)
                fields[key] = (lo, hi)
            else:
                # Narrower tolerance for shoes (+/- 0.25 cm) than for
                # clothing (+/- 2 cm).
                tol = 0.25 if key == "foot_length" else 2.0
                fields[key] = (val1 - tol, val1 + tol)

        if not fields and header_columns:
            fields = _parse_numeric_cells(rest, header_columns)

        if fields:
            chart[size] = fields
    return chart


def is_shoe_chart(chart: Dict[str, Dict[str, Tuple[float, float]]]) -> bool:
    """True if the parsed chart looks like a shoe chart (has foot_length)."""
    return any("foot_length" in fields for fields in chart.values())


# ---------------------------------------------------------------------------
# Irregularity detection
# ---------------------------------------------------------------------------


# Each hint is (regex, message, bias_delta). The bias_delta contributes
# additively to the product's total bias. Positive = runs small, negative
# = runs large. Values are capped at ±1.5 total to prevent runaway from
# multiple overlapping hints.
IRREGULARITY_HINTS = [
    (r"runs?\s+small",          "Product description says it runs small; consider sizing up.", 1.0),
    (r"runs?\s+(?:big|large)",  "Product description says it runs large; consider sizing down.", -1.0),
    (r"siz(?:e|ing)\s+up",      "Seller explicitly recommends sizing up.",                      0.5),
    (r"siz(?:e|ing)\s+down",    "Seller explicitly recommends sizing down.",                    -0.5),
    (r"oversized|boxy",         "Oversized fit; sizing down is usually safe if you want a regular fit.", -0.5),
    (r"slim\s+fit|fitted\s+cut|body\s*con|bodycon",
                                "Slim/bodycon fit; sizing up may give more comfort.",          0.3),
    (r"non[-\s]?stretch|no\s+stretch",
                                "Non-stretch fabric; leave breathing room on hips/bust.",      0.2),
    # Match "stretch"/"stretchy"/"elastic" but not when preceded by "non-"/"no ".
    (r"(?<!non-)(?<!non )(?<!no )\b(?:stretch(?:y)?|elastic|spandex)\b",
                                 "Stretchy fabric; snug sizing is usually fine.",               0.0),
    (r"see[-\s]?through|sheer", "Fabric may be sheer; consider layering.",                     0.0),
    (r"crop(ped)?",             "Cropped cut; check length vs. your torso.",                   0.0),
]


def find_irregularities(text: str) -> Tuple[List[str], float]:
    """Scan product text for fit hints. Returns (messages, total_bias_steps)."""
    if not text:
        return [], 0.0
    t = text.lower()
    hits: List[str] = []
    bias = 0.0
    for pattern, message, delta in IRREGULARITY_HINTS:
        if re.search(pattern, t):
            hits.append(message)
            bias += delta
    # Clamp to ±1.5 so multiple overlapping hints don't run away.
    bias = max(-1.5, min(1.5, bias))
    return hits, bias


# ---------------------------------------------------------------------------
# Top-level analyze() function
# ---------------------------------------------------------------------------


def analyze(
    url: Optional[str] = None,
    pasted_text: Optional[str] = None,
    pasted_size_chart: Optional[str] = None,
    hint_category: Optional[str] = None,
    hint_gender: Optional[str] = None,
) -> ProductInfo:
    """Analyze a product, using whichever inputs are available.

    Any combination of url / pasted text / pasted chart is accepted.
    The function will populate as much of ProductInfo as it can.

    Note: ``hint_gender`` is *only* used as a tie-breaker for category
    detection and as a default when no other gender source exists. The
    caller (the Flask handler) is responsible for using the saved
    profile's gender as the authoritative gender for recommendation.
    """

    brand = detect_brand(url) if url else "generic"
    info = ProductInfo(url=url or "(manual)", brand=brand, gender=hint_gender)

    combined_text = pasted_text or ""
    html = None
    if url:
        html = fetch_page(url)

    if html:
        info.title = extract_title(html)
        # Strip tags to get a plain text blob we can scan for fit notes.
        try:
            soup = BeautifulSoup(html, "lxml")
        except Exception:
            soup = BeautifulSoup(html, "html.parser")
        text_blob = soup.get_text(" ", strip=True)
        combined_text += " " + text_blob

        # Try to parse a chart from the page's visible text.
        chart_from_html = parse_size_chart_text(text_blob)
        if chart_from_html:
            info.size_chart = chart_from_html
            info.source = "scrape"
        else:
            # Shein and Temu render the size popover in JS, so the HTML
            # we just fetched will almost never contain a real chart.
            # Be honest about it: this is a brand-level fallback, not a
            # product-level scrape. Brand sizing is still applied via
            # the recommend() call downstream, and fit-note bias from
            # the visible text is still extracted below.
            info.source = "fallback"
            info.irregularities.append(
                "Fetched the product page, but the size chart is rendered via JS "
                "and was not present in the HTML. Sizing is based on the brand's "
                "default chart. For product-accurate sizing, paste the chart into "
                "the box below."
            )
            if _is_generic_storefront_title(info.title, info.brand):
                info.title = None
    elif url:
        info.source = "fallback"
        info.irregularities.append(
            "Could not fetch the product page directly (Shein and Temu block "
            "server-side requests). Using brand-level defaults. For best "
            "accuracy, paste the product's size chart below."
        )

    # If the user pasted a size chart, that trumps the scrape: it's
    # guaranteed to be the correct chart for this product.
    if pasted_size_chart:
        parsed = parse_size_chart_text(pasted_size_chart)
        if parsed:
            info.size_chart = parsed
            info.source = "manual"
        else:
            info.irregularities.append(
                "A size chart was pasted, but the parser could not recognize its layout. "
                "Try pasting each size on its own line with labels like 'Bust', 'Waist', "
                "'Hip', or 'Foot length'."
            )

    # Category detection: prefer an explicit hint, then title, then url.
    if hint_category:
        info.category = hint_category
    else:
        info.category = (
            detect_category(info.title or "")
            or detect_category(url or "")
            or detect_category(combined_text)
        )
    # If the parsed chart is clearly a shoe chart, trust that over any
    # other signal.
    if is_shoe_chart(info.size_chart):
        info.category = "shoes"

    # Collect irregularities AND the numerical bias those signals imply.
    irregularity_msgs, bias_from_text = find_irregularities(combined_text)
    info.irregularities += irregularity_msgs
    info.product_bias = bias_from_text

    # Always surface brand-level fit notes so the user sees them even if
    # the scraper succeeded.
    if brand == "shein":
        info.fit_notes.append("Shein items typically run 0.5–1 size small in the bust.")
    elif brand == "temu":
        info.fit_notes.append("Temu items typically run 1 full size small; shoes especially.")
    elif brand == "romwe":
        info.fit_notes.append("Romwe items run about half a size small.")
    elif brand == "zaful":
        info.fit_notes.append("Zaful items run slightly small, closer to true Asian sizing.")
    elif brand == "cider":
        info.fit_notes.append("Cider tends to run true to Western sizing.")

    return info
