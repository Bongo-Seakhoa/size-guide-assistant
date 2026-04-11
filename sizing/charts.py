"""
Size chart reference data for Asian-based fashion retailers.

All measurements are stored in centimeters (cm). The engine converts to
other units on demand. Each size entry uses (min, max) ranges where
possible, and single values where a brand publishes only a target.

Sources: published size charts from Shein, Temu, Zaful, Romwe, Cider as
of the 2024-2025 seasons. These retailers update charts frequently and
per-product, so the engine also supports product-specific overrides.
"""

# Author: Bongo Seakhoa
# Email: Bongokosa@gmail.com

# ---------------------------------------------------------------------------
# WOMEN: TOPS / DRESSES / OUTERWEAR (uses bust, waist, hip, shoulder)
# ---------------------------------------------------------------------------

SHEIN_WOMEN_TOPS = {
    "XXS": {"bust": (78, 82), "waist": (58, 62), "hip": (84, 88), "shoulder": (35, 36)},
    "XS":  {"bust": (82, 86), "waist": (62, 66), "hip": (88, 92), "shoulder": (36, 37)},
    "S":   {"bust": (86, 90), "waist": (66, 70), "hip": (92, 96), "shoulder": (37, 38)},
    "M":   {"bust": (90, 94), "waist": (70, 74), "hip": (96, 100), "shoulder": (38, 39)},
    "L":   {"bust": (94, 99), "waist": (74, 79), "hip": (100, 105), "shoulder": (39, 40.5)},
    "XL":  {"bust": (99, 105), "waist": (79, 85), "hip": (105, 111), "shoulder": (40.5, 42)},
    "XXL": {"bust": (105, 112), "waist": (85, 92), "hip": (111, 118), "shoulder": (42, 43.5)},
    "3XL": {"bust": (112, 120), "waist": (92, 100), "hip": (118, 126), "shoulder": (43.5, 45)},
    "4XL": {"bust": (120, 128), "waist": (100, 108), "hip": (126, 134), "shoulder": (45, 46.5)},
}

# Temu women's generic chart: slightly tighter than Shein in the bust.
TEMU_WOMEN_TOPS = {
    "XS":  {"bust": (80, 84), "waist": (60, 64), "hip": (86, 90), "shoulder": (35.5, 36.5)},
    "S":   {"bust": (84, 88), "waist": (64, 68), "hip": (90, 94), "shoulder": (36.5, 37.5)},
    "M":   {"bust": (88, 92), "waist": (68, 72), "hip": (94, 98), "shoulder": (37.5, 38.5)},
    "L":   {"bust": (92, 97), "waist": (72, 77), "hip": (98, 103), "shoulder": (38.5, 40)},
    "XL":  {"bust": (97, 103), "waist": (77, 83), "hip": (103, 109), "shoulder": (40, 41.5)},
    "XXL": {"bust": (103, 110), "waist": (83, 90), "hip": (109, 116), "shoulder": (41.5, 43)},
    "3XL": {"bust": (110, 118), "waist": (90, 98), "hip": (116, 124), "shoulder": (43, 44.5)},
}

# ---------------------------------------------------------------------------
# WOMEN: BOTTOMS (pants/skirts, waist, hip, thigh, inseam are key)
# ---------------------------------------------------------------------------

SHEIN_WOMEN_BOTTOMS = {
    "XXS": {"waist": (58, 62), "hip": (84, 88), "thigh": (48, 50), "inseam": (74, 76)},
    "XS":  {"waist": (62, 66), "hip": (88, 92), "thigh": (50, 52), "inseam": (74, 76)},
    "S":   {"waist": (66, 70), "hip": (92, 96), "thigh": (52, 54), "inseam": (75, 77)},
    "M":   {"waist": (70, 74), "hip": (96, 100), "thigh": (54, 56), "inseam": (75, 77)},
    "L":   {"waist": (74, 79), "hip": (100, 105), "thigh": (56, 59), "inseam": (76, 78)},
    "XL":  {"waist": (79, 85), "hip": (105, 111), "thigh": (59, 62), "inseam": (76, 78)},
    "XXL": {"waist": (85, 92), "hip": (111, 118), "thigh": (62, 65), "inseam": (77, 79)},
    "3XL": {"waist": (92, 100), "hip": (118, 126), "thigh": (65, 68), "inseam": (77, 79)},
}

TEMU_WOMEN_BOTTOMS = {
    "XS":  {"waist": (60, 64), "hip": (86, 90), "thigh": (49, 51), "inseam": (73, 75)},
    "S":   {"waist": (64, 68), "hip": (90, 94), "thigh": (51, 53), "inseam": (74, 76)},
    "M":   {"waist": (68, 72), "hip": (94, 98), "thigh": (53, 55), "inseam": (74, 76)},
    "L":   {"waist": (72, 77), "hip": (98, 103), "thigh": (55, 58), "inseam": (75, 77)},
    "XL":  {"waist": (77, 83), "hip": (103, 109), "thigh": (58, 61), "inseam": (75, 77)},
    "XXL": {"waist": (83, 90), "hip": (109, 116), "thigh": (61, 64), "inseam": (76, 78)},
}

# ---------------------------------------------------------------------------
# WOMEN: UNDERWEAR / BRAS
# ---------------------------------------------------------------------------

# Generic bra band to underbust mapping (US conventions still used on
# Shein/Temu). Each range is lower-inclusive and upper-exclusive, and
# adjacent ranges share their boundary value so a whole-cm underbust
# reading (72, 77, etc.) always lands in exactly one band. The last
# band's upper bound is widened by 1 cm so 102 still resolves.
BRA_BAND_SIZES_CM = {
    "30": (63, 68),
    "32": (68, 73),
    "34": (73, 78),
    "36": (78, 83),
    "38": (83, 88),
    "40": (88, 93),
    "42": (93, 98),
    "44": (98, 103),
}

# Cup = bust − underbust (cm)
BRA_CUP_SIZES_CM = {
    "AA": (10, 12),
    "A":  (12, 14),
    "B":  (14, 16),
    "C":  (16, 18),
    "D":  (18, 20),
    "DD": (20, 22),
    "E":  (22, 24),
    "F":  (24, 26),
    "G":  (26, 28),
}

# Panty sizes (Shein/Temu typically sell by S/M/L against hip)
SHEIN_PANTY = {
    "XS": {"waist": (58, 64), "hip": (82, 88)},
    "S":  {"waist": (64, 70), "hip": (88, 94)},
    "M":  {"waist": (70, 76), "hip": (94, 100)},
    "L":  {"waist": (76, 82), "hip": (100, 106)},
    "XL": {"waist": (82, 90), "hip": (106, 114)},
    "XXL":{"waist": (90, 100), "hip": (114, 122)},
}

# ---------------------------------------------------------------------------
# MEN: TOPS
# ---------------------------------------------------------------------------

SHEIN_MEN_TOPS = {
    "XS": {"chest": (84, 88), "waist": (70, 74), "shoulder": (42, 43), "arm_length": (57, 58)},
    "S":  {"chest": (88, 94), "waist": (74, 80), "shoulder": (43, 44.5), "arm_length": (58, 59.5)},
    "M":  {"chest": (94, 100), "waist": (80, 86), "shoulder": (44.5, 46), "arm_length": (59.5, 61)},
    "L":  {"chest": (100, 106), "waist": (86, 92), "shoulder": (46, 47.5), "arm_length": (61, 62.5)},
    "XL": {"chest": (106, 112), "waist": (92, 98), "shoulder": (47.5, 49), "arm_length": (62.5, 64)},
    "XXL":{"chest": (112, 120), "waist": (98, 106), "shoulder": (49, 50.5), "arm_length": (64, 65.5)},
    "3XL":{"chest": (120, 128), "waist": (106, 114), "shoulder": (50.5, 52), "arm_length": (65.5, 67)},
}

TEMU_MEN_TOPS = {
    "S":  {"chest": (86, 92), "waist": (72, 78), "shoulder": (42.5, 44), "arm_length": (57.5, 59)},
    "M":  {"chest": (92, 98), "waist": (78, 84), "shoulder": (44, 45.5), "arm_length": (59, 60.5)},
    "L":  {"chest": (98, 104), "waist": (84, 90), "shoulder": (45.5, 47), "arm_length": (60.5, 62)},
    "XL": {"chest": (104, 110), "waist": (90, 96), "shoulder": (47, 48.5), "arm_length": (62, 63.5)},
    "XXL":{"chest": (110, 118), "waist": (96, 104), "shoulder": (48.5, 50), "arm_length": (63.5, 65)},
    "3XL":{"chest": (118, 126), "waist": (104, 112), "shoulder": (50, 51.5), "arm_length": (65, 66.5)},
}

# ---------------------------------------------------------------------------
# MEN: BOTTOMS
# ---------------------------------------------------------------------------

SHEIN_MEN_BOTTOMS = {
    "XS": {"waist": (70, 74), "hip": (86, 90), "thigh": (52, 54), "inseam": (76, 78)},
    "S":  {"waist": (74, 80), "hip": (90, 96), "thigh": (54, 56), "inseam": (77, 79)},
    "M":  {"waist": (80, 86), "hip": (96, 102), "thigh": (56, 58), "inseam": (78, 80)},
    "L":  {"waist": (86, 92), "hip": (102, 108), "thigh": (58, 61), "inseam": (79, 81)},
    "XL": {"waist": (92, 98), "hip": (108, 114), "thigh": (61, 64), "inseam": (80, 82)},
    "XXL":{"waist": (98, 106), "hip": (114, 121), "thigh": (64, 67), "inseam": (81, 83)},
}

# ---------------------------------------------------------------------------
# MEN: UNDERWEAR (boxers / briefs / trunks)
#
# Asian retailers size men's underwear by body waist and hip against an
# S/M/L label. Ranges below reflect Shein/Temu published charts averaged
# across common boxer-brief and trunk cuts. These sit at the low waist
# (just below the navel) rather than the true natural waist, so the body
# waist values below are ~2 cm under the wearer's natural-waist number.
# ---------------------------------------------------------------------------

SHEIN_MEN_UNDERWEAR = {
    "XS": {"waist": (67, 73), "hip": (85, 91)},
    "S":  {"waist": (73, 79), "hip": (91, 97)},
    "M":  {"waist": (79, 85), "hip": (97, 103)},
    "L":  {"waist": (85, 91), "hip": (103, 109)},
    "XL": {"waist": (91, 97), "hip": (109, 115)},
    "XXL":{"waist": (97, 103), "hip": (115, 121)},
    "3XL":{"waist": (103, 110), "hip": (121, 128)},
}

TEMU_MEN_UNDERWEAR = {
    "S":  {"waist": (70, 76), "hip": (88, 94)},
    "M":  {"waist": (76, 82), "hip": (94, 100)},
    "L":  {"waist": (82, 88), "hip": (100, 106)},
    "XL": {"waist": (88, 94), "hip": (106, 112)},
    "XXL":{"waist": (94, 100), "hip": (112, 118)},
    "3XL":{"waist": (100, 107), "hip": (118, 125)},
}

# ---------------------------------------------------------------------------
# SIZE LETTER <-> NUMERIC / INCH CONVERSIONS
#
# Conversion tables are split by **category family** because US sizing
# semantics change across families. Women's tops use a numeric dress
# size (0, 2, 4…) while women's bottoms additionally carry a waist
# inch label (W26, W28…). Men's tops are usually labeled by chest
# inches (40, 42, 44…) while men's bottoms use waistband inches
# (W30, W32, W34…): the single biggest source of confusion in any
# size guide. The engine routes each recommendation to the matching
# table via ``_build_conversion(gender, letter, category)``.
#
# All "inch" columns are body-measurement equivalents: the circumference
# in inches of the landmark the garment is sized against (chest, waist,
# hip, bust). Where a single size spans multiple inch labels we show the
# range, e.g. "34-36".
# ---------------------------------------------------------------------------

# ---------- Women: tops, dresses, outerwear (bust is primary) ----------
WOMEN_TOPS_CONVERSIONS = [
    # letter, us, us_bust_in, us_waist_in, uk, eu, au, jp_asia, it, fr
    ("XXS", "00",    "31",    "23",    "2",   "30", "4",  "3",  "34", "30"),
    ("XS",  "0-2",   "32-34", "24-26", "4-6", "32-34", "6-8", "5-7",  "36-38", "32-34"),
    ("S",   "4",     "34-35", "26-27", "8",   "36", "10", "9",  "40", "36"),
    ("M",   "6-8",   "35-37", "27-29", "10-12","38-40","12-14","11-13","42-44","38-40"),
    ("L",   "10-12", "37-39", "29-31", "14-16","42-44","16-18","15-17","46-48","42-44"),
    ("XL",  "14",    "39-41", "31-33", "18",  "46", "20", "19", "50", "46"),
    ("XXL", "16",    "41-44", "33-36", "20",  "48", "22", "21", "52", "48"),
    ("3XL", "18",    "44-47", "36-39", "22",  "50", "24", "23", "54", "50"),
    ("4XL", "20",    "47-50", "39-42", "24",  "52", "26", "25", "56", "52"),
]

# ---------- Women: bottoms (waist + hip are primary) ----------
WOMEN_BOTTOMS_CONVERSIONS = [
    # letter, us, us_waist_in, us_hip_in, uk, eu, au, jp_asia, it, fr
    ("XXS", "00",    "23",    "33-35", "2",   "30", "4",  "3",  "34", "30"),
    ("XS",  "0-2",   "24-26", "35-36", "4-6", "32-34", "6-8", "5-7",  "36-38", "32-34"),
    ("S",   "4",     "26-27", "36-38", "8",   "36", "10", "9",  "40", "36"),
    ("M",   "6-8",   "27-29", "38-39", "10-12","38-40","12-14","11-13","42-44","38-40"),
    ("L",   "10-12", "29-31", "39-41", "14-16","42-44","16-18","15-17","46-48","42-44"),
    ("XL",  "14",    "31-33", "41-44", "18",  "46", "20", "19", "50", "46"),
    ("XXL", "16",    "33-36", "44-46", "20",  "48", "22", "21", "52", "48"),
    ("3XL", "18",    "36-39", "46-50", "22",  "50", "24", "23", "54", "50"),
    ("4XL", "20",    "39-42", "50-53", "24",  "52", "26", "25", "56", "52"),
]

# ---------- Women: underwear (panty numeric + hip/waist inches) ----------
WOMEN_UNDERWEAR_CONVERSIONS = [
    # letter, us_panty, us_waist_in, us_hip_in, uk, eu, au
    ("XS",  "5",    "23-25", "32-35", "8",  "36", "8"),
    ("S",   "5-6",  "25-28", "35-37", "10", "38", "10"),
    ("M",   "6-7",  "28-30", "37-39", "12", "40", "12"),
    ("L",   "7-8",  "30-32", "39-42", "14", "42", "14"),
    ("XL",  "8-9",  "32-35", "42-45", "16", "44", "16"),
    ("XXL", "9-10", "35-39", "45-48", "18", "46", "18"),
]

# ---------- Men: tops / outerwear (chest is primary) ----------
MEN_TOPS_CONVERSIONS = [
    # letter, us_alpha, us_chest_in, us_neck_in, eu, uk, jp
    ("XS",  "XS",  "33-35", "14-14.5",  "42-44", "32-34", "S"),
    ("S",   "S",   "35-37", "14.5-15",  "44-46", "34-36", "M"),
    ("M",   "M",   "37-39", "15-15.5",  "48-50", "38-40", "L"),
    ("L",   "L",   "39-42", "15.5-16",  "52-54", "42-44", "LL"),
    ("XL",  "XL",  "42-44", "16-17",    "56-58", "46-48", "3L"),
    ("XXL", "XXL", "44-47", "17-17.5",  "60-62", "50-52", "4L"),
    ("3XL", "3XL", "47-50", "17.5-18",  "64-66", "54-56", "5L"),
]

# ---------- Men: bottoms (waistband inches, NOT chest) ----------
MEN_BOTTOMS_CONVERSIONS = [
    # letter, us_alpha, us_waist_in, us_hip_in, eu, uk, jp
    ("XS",  "XS",  "28",    "34-35", "40",    "28",    "S"),
    ("S",   "S",   "29-31", "35-38", "42",    "29-31", "M"),
    ("M",   "M",   "32-34", "38-40", "44",    "32-34", "L"),
    ("L",   "L",   "34-36", "40-42", "46",    "34-36", "LL"),
    ("XL",  "XL",  "36-39", "42-45", "48",    "36-39", "3L"),
    ("XXL", "XXL", "39-42", "45-48", "50-52", "39-42", "4L"),
]

# ---------- Men: underwear (waist/hip inches, alpha label) ----------
MEN_UNDERWEAR_CONVERSIONS = [
    # letter, us_alpha, us_waist_in, us_hip_in, eu, uk, jp
    ("XS",  "XS",  "26-29", "33-36", "44", "XS",  "S"),
    ("S",   "S",   "29-31", "36-38", "46", "S",   "M"),
    ("M",   "M",   "31-33", "38-41", "48", "M",   "L"),
    ("L",   "L",   "33-36", "41-43", "50", "L",   "LL"),
    ("XL",  "XL",  "36-38", "43-45", "52", "XL",  "3L"),
    ("XXL", "XXL", "38-41", "45-48", "54", "XXL", "4L"),
    ("3XL", "3XL", "41-43", "48-50", "56", "3XL", "5L"),
]

# Back-compat aliases: external callers (and tests) still importing the
# pre-split names get the tops tables, which matches the old behavior
# where the single generic table was keyed for tops.
WOMEN_SIZE_CONVERSIONS = WOMEN_TOPS_CONVERSIONS
MEN_SIZE_CONVERSIONS = MEN_TOPS_CONVERSIONS


# Routing table: (gender, category_family) -> (conversion_table, headers).
# The engine looks up the right table based on the category it just
# scored, and zips the row into a labeled dict keyed by the headers.
CONVERSION_TABLES = {
    ("women", "tops"):      (WOMEN_TOPS_CONVERSIONS,
                             ["letter", "us", "us_bust_in", "us_waist_in",
                              "uk", "eu", "au", "jp_asia", "it", "fr"]),
    ("women", "bottoms"):   (WOMEN_BOTTOMS_CONVERSIONS,
                             ["letter", "us", "us_waist_in", "us_hip_in",
                              "uk", "eu", "au", "jp_asia", "it", "fr"]),
    ("women", "underwear"): (WOMEN_UNDERWEAR_CONVERSIONS,
                             ["letter", "us", "us_waist_in", "us_hip_in",
                              "uk", "eu", "au"]),
    ("men",   "tops"):      (MEN_TOPS_CONVERSIONS,
                             ["letter", "us", "us_chest_in", "us_neck_in",
                              "eu", "uk", "jp"]),
    ("men",   "bottoms"):   (MEN_BOTTOMS_CONVERSIONS,
                             ["letter", "us", "us_waist_in", "us_hip_in",
                              "eu", "uk", "jp"]),
    ("men",   "underwear"): (MEN_UNDERWEAR_CONVERSIONS,
                             ["letter", "us", "us_waist_in", "us_hip_in",
                              "eu", "uk", "jp"]),
}

# Category family aliases: dresses and outerwear share the tops table.
CATEGORY_FAMILY = {
    "tops":      "tops",
    "dresses":   "tops",
    "outerwear": "tops",
    "bottoms":   "bottoms",
    "underwear": "underwear",
}

# ---------------------------------------------------------------------------
# SHOES: foot length (cm) is the universal input
# ---------------------------------------------------------------------------

# Women's shoes: Shein/Temu normally publish both foot-length cm and EU.
# Note that Asian retailers sometimes use "insole length" which is ~1cm more
# than actual foot length; this table uses actual foot length.
WOMEN_SHOE_SIZES = [
    # foot_cm, us, uk, eu, asia_cn
    (21.0, "4",   "2",   "34", "34"),
    (21.5, "4.5", "2.5", "34.5","34.5"),
    (22.0, "5",   "3",   "35", "35"),
    (22.5, "5.5", "3.5", "35.5","35.5"),
    (23.0, "6",   "4",   "36", "36"),
    (23.5, "6.5", "4.5", "37", "37"),
    (24.0, "7",   "5",   "37.5","37.5"),
    (24.5, "7.5", "5.5", "38", "38"),
    (25.0, "8",   "6",   "38.5","38.5"),
    (25.5, "8.5", "6.5", "39", "39"),
    (26.0, "9",   "7",   "40", "40"),
    (26.5, "9.5", "7.5", "40.5","40.5"),
    (27.0, "10",  "8",   "41", "41"),
    (27.5, "10.5","8.5", "42", "42"),
    (28.0, "11",  "9",   "42.5","42.5"),
]

MEN_SHOE_SIZES = [
    (24.0, "6",   "5",   "38.5","38.5"),
    (24.5, "6.5", "5.5", "39", "39"),
    (25.0, "7",   "6",   "40", "40"),
    (25.5, "7.5", "6.5", "40.5","40.5"),
    (26.0, "8",   "7",   "41", "41"),
    (26.5, "8.5", "7.5", "42", "42"),
    (27.0, "9",   "8",   "42.5","42.5"),
    (27.5, "9.5", "8.5", "43", "43"),
    (28.0, "10",  "9",   "44", "44"),
    (28.5, "10.5","9.5", "44.5","44.5"),
    (29.0, "11",  "10",  "45", "45"),
    (29.5, "11.5","10.5","45.5","45.5"),
    (30.0, "12",  "11",  "46", "46"),
    (30.5, "12.5","11.5","46.5","46.5"),
    (31.0, "13",  "12",  "47", "47"),
]

# Foot width categories (women, at ball of foot)
WOMEN_FOOT_WIDTH = {
    "narrow":  (7.5, 8.4),
    "regular": (8.4, 9.2),
    "wide":    (9.2, 9.9),
    "xwide":   (9.9, 10.7),
}

MEN_FOOT_WIDTH = {
    "narrow":  (8.8, 9.5),
    "regular": (9.5, 10.2),
    "wide":    (10.2, 10.9),
    "xwide":   (10.9, 11.6),
}

# ---------------------------------------------------------------------------
# BRAND FIT BIASES: empirical "runs small / large" observations
# ---------------------------------------------------------------------------
#
# A positive bias means the brand runs SMALL (recommend sizing up).
# A negative bias means the brand runs LARGE (recommend sizing down).
# Values are in "size steps": 1.0 = one full size, 0.5 = half a size.
# These are applied on top of the raw chart match.

BRAND_FIT_BIAS = {
    "shein": {
        "tops":    0.8,   # notably small in the bust on fitted tops
        "dresses": 0.8,
        "bottoms": 0.5,
        "outerwear": 1.0, # jackets often very slim
        "underwear": 0.3,
        "shoes":   0.5,
    },
    "temu": {
        "tops":    1.0,
        "dresses": 0.8,
        "bottoms": 0.7,
        "outerwear": 0.8,
        "underwear": 0.5,
        "shoes":   0.8,   # Temu shoes run notably small
    },
    "romwe": {
        "tops":    0.6,
        "dresses": 0.6,
        "bottoms": 0.4,
        "outerwear": 0.8,
        "underwear": 0.3,
        "shoes":   0.4,
    },
    "zaful": {
        "tops":    0.5,
        "dresses": 0.5,
        "bottoms": 0.3,
        "outerwear": 0.6,
        "underwear": 0.3,
        "shoes":   0.3,
    },
    "cider": {
        "tops":    0.0,   # Cider runs more true to Western sizing
        "dresses": 0.2,
        "bottoms": 0.0,
        "outerwear": 0.3,
        "underwear": 0.0,
        "shoes":   0.2,
    },
    "generic": {
        "tops":    0.4,
        "dresses": 0.4,
        "bottoms": 0.3,
        "outerwear": 0.5,
        "underwear": 0.2,
        "shoes":   0.4,
    },
}

# ---------------------------------------------------------------------------
# Registry: which chart to use for a (brand, gender, category) tuple.
# ---------------------------------------------------------------------------

CHART_REGISTRY = {
    ("shein", "women", "tops"):      SHEIN_WOMEN_TOPS,
    ("shein", "women", "dresses"):   SHEIN_WOMEN_TOPS,
    ("shein", "women", "outerwear"): SHEIN_WOMEN_TOPS,
    ("shein", "women", "bottoms"):   SHEIN_WOMEN_BOTTOMS,
    ("shein", "women", "underwear"): SHEIN_PANTY,
    ("shein", "men",   "tops"):      SHEIN_MEN_TOPS,
    ("shein", "men",   "outerwear"): SHEIN_MEN_TOPS,
    ("shein", "men",   "bottoms"):   SHEIN_MEN_BOTTOMS,
    ("shein", "men",   "underwear"): SHEIN_MEN_UNDERWEAR,

    ("temu",  "women", "tops"):      TEMU_WOMEN_TOPS,
    ("temu",  "women", "dresses"):   TEMU_WOMEN_TOPS,
    ("temu",  "women", "outerwear"): TEMU_WOMEN_TOPS,
    ("temu",  "women", "bottoms"):   TEMU_WOMEN_BOTTOMS,
    ("temu",  "women", "underwear"): SHEIN_PANTY,
    ("temu",  "men",   "tops"):      TEMU_MEN_TOPS,
    ("temu",  "men",   "outerwear"): TEMU_MEN_TOPS,
    ("temu",  "men",   "bottoms"):   SHEIN_MEN_BOTTOMS,
    ("temu",  "men",   "underwear"): TEMU_MEN_UNDERWEAR,

    # Fallback: used when the brand is unknown.
    ("generic", "women", "tops"):      SHEIN_WOMEN_TOPS,
    ("generic", "women", "dresses"):   SHEIN_WOMEN_TOPS,
    ("generic", "women", "outerwear"): SHEIN_WOMEN_TOPS,
    ("generic", "women", "bottoms"):   SHEIN_WOMEN_BOTTOMS,
    ("generic", "women", "underwear"): SHEIN_PANTY,
    ("generic", "men",   "tops"):      SHEIN_MEN_TOPS,
    ("generic", "men",   "outerwear"): SHEIN_MEN_TOPS,
    ("generic", "men",   "bottoms"):   SHEIN_MEN_BOTTOMS,
    ("generic", "men",   "underwear"): SHEIN_MEN_UNDERWEAR,
}


def get_chart(brand: str, gender: str, category: str):
    """Look up the size chart for a (brand, gender, category) tuple.

    Falls back to the generic chart if the brand is unknown.
    """
    brand = (brand or "generic").lower()
    key = (brand, gender, category)
    if key in CHART_REGISTRY:
        return CHART_REGISTRY[key]
    return CHART_REGISTRY.get(("generic", gender, category))


def get_bias(brand: str, category: str) -> float:
    """Return the empirical fit bias (in size steps) for a brand/category."""
    brand = (brand or "generic").lower()
    return BRAND_FIT_BIAS.get(brand, BRAND_FIT_BIAS["generic"]).get(category, 0.4)
