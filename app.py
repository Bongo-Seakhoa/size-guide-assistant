"""
Flask application for the Size Guide assistant.

Endpoints
---------
GET  /                         → single-page HTML frontend
GET  /api/guide                → measurement guide (body parts, how-to, tips)
GET  /api/profiles             → list saved profiles
GET  /api/profiles/<name>      → get a profile
POST /api/profiles             → create or update a profile
DEL  /api/profiles/<name>      → delete a profile
POST /api/recommend            → recommend a size from measurements
POST /api/recommend/shoes      → recommend a shoe size
POST /api/recommend/bra        → recommend a bra size
POST /api/product              → analyze a product URL (or pasted chart)
POST /api/product/recommend    → analyze + recommend in a single call
"""

from __future__ import annotations

import os
from typing import Optional

from flask import Flask, jsonify, render_template, request

from sizing import charts, product as product_mod
from sizing.diagrams import DIAGRAMS
from sizing.engine import (
    Measurements,
    recommend,
    recommend_bra,
    recommend_shoes,
)
from sizing.profile import ProfileStore

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
PROFILE_PATH = os.path.join(DATA_DIR, "profiles.json")

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)

store = ProfileStore(PROFILE_PATH)


# ---------------------------------------------------------------------------
# Measurement guide — the educational content served to the frontend
# ---------------------------------------------------------------------------

MEASUREMENT_GUIDE = [
    {
        "key": "bust",
        "label": "Bust (women) / Chest (men)",
        "why": "Determines the main torso size for tops, dresses, and outerwear.",
        "how": [
            "Stand upright, relaxed, arms at your sides.",
            "Wrap a soft tape measure around the fullest part of your bust/chest.",
            "Keep the tape parallel to the floor and not pressed into the skin.",
            "Breathe normally, then read the measurement at the front.",
        ],
        "tips": "If you wear a bra, measure while wearing a non-padded one. Record in cm.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "underbust",
        "label": "Underbust (bra band)",
        "why": "Used for bra band sizing and for any bust-darted tops.",
        "how": [
            "Wrap the tape directly under the bust, where a bra band would sit.",
            "Keep the tape snug but not tight — you should be able to fit two fingers.",
            "Make sure it is level all the way around.",
        ],
        "tips": "Round to the nearest whole cm. Commonly 5–10 cm less than bust.",
        "applies_to": ["women"],
    },
    {
        "key": "waist",
        "label": "Natural waist",
        "why": "Drives the fit of bottoms, dresses, and fitted tops.",
        "how": [
            "Find the narrowest part of your torso, usually just above the navel.",
            "Bend sideways — the point where your body creases is your natural waist.",
            "Wrap the tape horizontally at that point, with the tape snug.",
            "Relax your stomach — do not pull it in.",
        ],
        "tips": "If you cannot find a 'narrowest' point, measure 2–3 cm above the navel.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "hip",
        "label": "Hip",
        "why": "Drives the fit of bottoms, bodycon dresses, and high-rise items.",
        "how": [
            "Stand with feet together.",
            "Measure around the fullest part of your hips/seat — usually 18–23 cm below the waist.",
            "Keep the tape level front-to-back.",
        ],
        "tips": "If in doubt, slide the tape up and down and record the *largest* reading.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "shoulder",
        "label": "Shoulder width",
        "why": "Critical for shirts, jackets, and structured tops — too narrow and the sleeve caps pinch.",
        "how": [
            "Stand straight, arms relaxed.",
            "Have a friend measure across the back from the outer tip of one shoulder to the other.",
            "The tape should follow the curve of the upper back, not sag straight across.",
        ],
        "tips": "If measuring alone, use a wall and mark each shoulder edge, then measure the distance.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "arm_length",
        "label": "Arm length (sleeve)",
        "why": "Needed for long-sleeve tops, jackets, and especially structured blazers.",
        "how": [
            "Slightly bend your arm at the elbow.",
            "Measure from the shoulder bone, down the outside of the arm, past the elbow, to the wrist bone.",
        ],
        "tips": "Use the arm you write with — it's usually slightly longer.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "neck",
        "label": "Neck",
        "why": "Used for collared shirts and turtlenecks.",
        "how": [
            "Wrap the tape around the base of your neck where a shirt collar sits.",
            "Keep it snug but leave room for one finger between tape and skin.",
        ],
        "tips": "Round up to the nearest 0.5 cm for comfort.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "inseam",
        "label": "Inseam (inner leg)",
        "why": "Drives trouser and jean length.",
        "how": [
            "Stand straight with feet slightly apart.",
            "Measure from the crotch seam of a well-fitting pair of pants down to the ankle bone.",
            "If measuring on your body, measure the inside of the leg from crotch to where you want the hem to land.",
        ],
        "tips": "Alternatively: lay a pair of pants flat and measure along the inside seam.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "outseam",
        "label": "Outseam (outer leg)",
        "why": "Used for skirt length, leggings, and high-rise bottoms.",
        "how": [
            "Measure from your natural waist down the outside of the leg to the ankle bone.",
        ],
        "tips": "Outseam minus inseam is roughly the rise of the pants.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "thigh",
        "label": "Thigh",
        "why": "Drives the fit of skinny jeans, pencil skirts, and high-cut shorts.",
        "how": [
            "Stand with feet shoulder-width apart.",
            "Measure around the fullest part of the thigh, just below the crotch.",
        ],
        "tips": "Measure both thighs and use the larger of the two.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "height",
        "label": "Height",
        "why": "Used for length-sensitive items (dresses, trench coats, maxi skirts).",
        "how": [
            "Stand flat against a wall without shoes.",
            "Mark the top of your head on the wall with a level object.",
            "Measure from the floor to the mark.",
        ],
        "tips": "Record in cm. Helpful even if you do not enter other measurements.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "weight",
        "label": "Weight",
        "why": "Used as a secondary sanity check when multiple sizes score similarly.",
        "how": [
            "Weigh yourself in light clothing, first thing in the morning.",
        ],
        "tips": "Record in kg. Weight alone is not a sizing signal — we use it only as a tiebreaker.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "foot_length",
        "label": "Foot length",
        "why": "The single most important shoe measurement.",
        "how": [
            "Place a piece of paper flat against a wall.",
            "Stand with your heel touching the wall and the paper under your foot.",
            "Mark the tip of your longest toe on the paper.",
            "Measure from the wall edge of the paper to the mark in cm.",
        ],
        "tips": "Measure both feet in the late afternoon (when feet are largest) and use the longer reading.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "foot_width",
        "label": "Foot width (ball)",
        "why": "Helps decide between narrow/regular/wide shoes and predicts comfort in closed-toe styles.",
        "how": [
            "While standing, wrap a tape around the widest part of your foot — typically across the ball of the foot, just behind the toes.",
            "Read the measurement in cm.",
        ],
        "tips": "Asian-retailer shoes are often built on narrow lasts — if you measure wide, size up half a size.",
        "applies_to": ["women", "men"],
    },
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _measurements_from_request(payload: dict) -> Measurements:
    m = payload.get("measurements") or {}
    return Measurements(
        gender=payload.get("gender", "women"),
        bust=_float(m.get("bust")),
        chest=_float(m.get("chest")),
        underbust=_float(m.get("underbust")),
        waist=_float(m.get("waist")),
        hip=_float(m.get("hip")),
        shoulder=_float(m.get("shoulder")),
        neck=_float(m.get("neck")),
        arm_length=_float(m.get("arm_length")),
        inseam=_float(m.get("inseam")),
        outseam=_float(m.get("outseam")),
        thigh=_float(m.get("thigh")),
        height=_float(m.get("height")),
        weight=_float(m.get("weight")),
        foot_length=_float(m.get("foot_length")),
        foot_width=_float(m.get("foot_width")),
    )


def _float(v) -> Optional[float]:
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _load_measurements_from_profile(profile_name: Optional[str]) -> Optional[Measurements]:
    if not profile_name:
        return None
    profile = store.get(profile_name)
    if not profile:
        return None
    return ProfileStore.to_measurements(profile)


# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------


@app.route("/")
def index():
    return render_template("index.html")


# ---------------------------------------------------------------------------
# Guide
# ---------------------------------------------------------------------------


@app.route("/api/guide")
def api_guide():
    # Attach an inline SVG diagram to each guide entry so the frontend
    # can render a visual-first, dummy-proof measurement card without
    # loading any extra assets.
    guide_with_svg = []
    for entry in MEASUREMENT_GUIDE:
        enriched = dict(entry)
        enriched["svg"] = DIAGRAMS.get(entry["key"], "")
        guide_with_svg.append(enriched)
    return jsonify({
        "guide": guide_with_svg,
        "categories": ["tops", "dresses", "outerwear", "bottoms", "underwear", "shoes"],
        "brands": sorted({
            b for (b, _, _) in charts.CHART_REGISTRY.keys()
            if b != "generic"
        }),
    })


# ---------------------------------------------------------------------------
# Profiles
# ---------------------------------------------------------------------------


@app.route("/api/profiles", methods=["GET"])
def api_profiles_list():
    return jsonify({"profiles": store.list_profiles()})


@app.route("/api/profiles/<name>", methods=["GET"])
def api_profiles_get(name):
    profile = store.get(name)
    if not profile:
        return jsonify({"error": f"Profile '{name}' not found"}), 404
    return jsonify(profile)


@app.route("/api/profiles", methods=["POST"])
def api_profiles_save():
    payload = request.get_json(force=True) or {}
    name = payload.get("name")
    if not name:
        return jsonify({"error": "name is required"}), 400
    measurements = payload.get("measurements") or {}
    gender = payload.get("gender", "women")
    saved = store.save(name, measurements, gender=gender)
    return jsonify(saved)


@app.route("/api/profiles/<name>", methods=["DELETE"])
def api_profiles_delete(name):
    ok = store.delete(name)
    if not ok:
        return jsonify({"error": f"Profile '{name}' not found"}), 404
    return jsonify({"deleted": name})


# ---------------------------------------------------------------------------
# Recommendations — profile mode (no URL)
# ---------------------------------------------------------------------------


@app.route("/api/recommend", methods=["POST"])
def api_recommend():
    payload = request.get_json(force=True) or {}
    brand = payload.get("brand", "generic")
    category = payload.get("category", "tops")

    measurements = (
        _load_measurements_from_profile(payload.get("profile_name"))
        or _measurements_from_request(payload)
    )

    rec = recommend(measurements, category=category, brand=brand)
    return jsonify(rec.as_dict())


@app.route("/api/recommend/all", methods=["POST"])
def api_recommend_all():
    """Recommend across every category in one call — a one-page profile overview."""
    payload = request.get_json(force=True) or {}
    brand = payload.get("brand", "generic")

    measurements = (
        _load_measurements_from_profile(payload.get("profile_name"))
        or _measurements_from_request(payload)
    )

    out = {"brand": brand, "gender": measurements.gender, "categories": {}}
    for cat in ("tops", "dresses", "outerwear", "bottoms", "underwear"):
        try:
            out["categories"][cat] = recommend(measurements, category=cat, brand=brand).as_dict()
        except Exception as e:
            out["categories"][cat] = {"error": str(e)}

    out["shoes"] = recommend_shoes(measurements, brand=brand)
    if measurements.gender == "women":
        out["bra"] = recommend_bra(measurements)

    return jsonify(out)


@app.route("/api/recommend/shoes", methods=["POST"])
def api_recommend_shoes():
    payload = request.get_json(force=True) or {}
    brand = payload.get("brand", "generic")

    measurements = (
        _load_measurements_from_profile(payload.get("profile_name"))
        or _measurements_from_request(payload)
    )
    return jsonify(recommend_shoes(measurements, brand=brand))


@app.route("/api/recommend/bra", methods=["POST"])
def api_recommend_bra():
    payload = request.get_json(force=True) or {}
    measurements = (
        _load_measurements_from_profile(payload.get("profile_name"))
        or _measurements_from_request(payload)
    )
    return jsonify(recommend_bra(measurements))


# ---------------------------------------------------------------------------
# Product-URL analysis + recommend-in-one
# ---------------------------------------------------------------------------


@app.route("/api/product", methods=["POST"])
def api_product_analyze():
    payload = request.get_json(force=True) or {}
    info = product_mod.analyze(
        url=payload.get("url"),
        pasted_text=payload.get("pasted_text"),
        pasted_size_chart=payload.get("pasted_size_chart"),
        hint_category=payload.get("category"),
        hint_gender=payload.get("gender", "women"),
    )
    return jsonify(info.as_dict())


@app.route("/api/product/recommend", methods=["POST"])
def api_product_recommend():
    """One-shot: analyze a product and pick a size in the same call.

    Load the user's measurements *first* so we can pass their gender as
    a hint to analyze() and never clobber it afterward — see Finding #4.
    """
    payload = request.get_json(force=True) or {}

    # Step 1 — load the authoritative measurements (and therefore gender)
    # from the saved profile, or from the inline request body.
    measurements = (
        _load_measurements_from_profile(payload.get("profile_name"))
        or _measurements_from_request(payload)
    )

    # Step 2 — analyze the product with the user's gender as a hint so
    # category detection picks up men's jackets vs women's blazers etc.
    info = product_mod.analyze(
        url=payload.get("url"),
        pasted_text=payload.get("pasted_text"),
        pasted_size_chart=payload.get("pasted_size_chart"),
        hint_category=payload.get("category"),
        hint_gender=measurements.gender,
    )

    # The profile's gender is authoritative — we do NOT overwrite
    # measurements.gender from info.gender (that was the bug).

    # Shoes — dedicated engine, supports product-specific foot-length charts.
    if info.category == "shoes":
        # Only pass the parsed chart if it actually looks like a shoe chart.
        shoe_chart = info.size_chart if product_mod.is_shoe_chart(info.size_chart) else None
        rec = recommend_shoes(
            measurements,
            brand=info.brand,
            custom_chart=shoe_chart,
            extra_bias=info.product_bias,
        )
        return jsonify({"product": info.as_dict(), "recommendation": rec, "type": "shoes"})

    if info.category == "underwear" and measurements.gender == "women":
        bra = recommend_bra(measurements)
        panty = recommend(
            measurements, category="underwear", brand=info.brand,
            custom_chart=info.size_chart or None,
            extra_bias=info.product_bias,
        ).as_dict()
        return jsonify({"product": info.as_dict(), "recommendation": {"bra": bra, "panty": panty}, "type": "underwear"})

    category = info.category or "tops"
    rec = recommend(
        measurements,
        category=category,
        brand=info.brand,
        custom_chart=info.size_chart or None,
        extra_bias=info.product_bias,
    )
    return jsonify({
        "product": info.as_dict(),
        "recommendation": rec.as_dict(),
        "type": "clothing",
    })


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
