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

# Author: Bongo Seakhoa
# Email: Bongokosa@gmail.com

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
# Measurement guide: the educational content served to the frontend
# ---------------------------------------------------------------------------

MEASUREMENT_GUIDE = [
    {
        "key": "bust",
        "label": "Bust (women) / Chest (men)",
        "why": "Determines the main torso size for tops, dresses, and outerwear. The single most important measurement above the waist.",
        "how": [
            "Stand upright, relaxed, arms hanging at your sides, and don't flex or puff out your chest.",
            "Wrap the tape around your torso at the FULLEST part: for women that's across the nipples; for men it's usually 1–2 cm above the nipples, across the widest part of the pectorals.",
            "Pass the tape flat across the back at the SAME height all the way around. Use a mirror or have someone check that the tape is level, not riding up or sagging down anywhere.",
            "The tape should rest gently against the skin, not press in. Breathe normally, exhale lightly, then read the number where the tape meets at the front.",
        ],
        "tips": (
            "Sanity check: a typical adult bust/chest is roughly equal to your height in cm minus 60 to 75 "
            "(e.g. at 170 cm, expect ~95–110 cm). If your number is far below that, you're probably measuring "
            "under the chest instead of across the fullest point. Women: wear a regular non-padded bra."
        ),
        "applies_to": ["women", "men"],
    },
    {
        "key": "underbust",
        "label": "Underbust (bra band)",
        "why": "Used for bra band sizing and for any bust-darted tops.",
        "how": [
            "Wrap the tape directly under the bust, in the crease where the breast tissue ends and a bra band would sit.",
            "Pull the tape SNUG, tighter than for the bust measurement. A bra band needs to grip, so this should feel firm but still allow you to slide one finger underneath.",
            "Make sure the tape is level all the way around the back at the same height.",
            "Exhale before reading the number.",
        ],
        "tips": (
            "Sanity check: underbust is normally 5–15 cm smaller than the bust. "
            "Round to the nearest whole cm."
        ),
        "applies_to": ["women"],
    },
    {
        "key": "waist",
        "label": "Natural waist",
        "why": "Drives the fit of bottoms, dresses, and fitted tops.",
        "how": [
            "Find the narrowest point of your torso. It is usually 2–4 cm ABOVE the navel, NOT at the navel and NOT at the belly's widest point.",
            "Method to locate it: stand straight, then bend sideways at the waist. The horizontal crease that forms is your natural waist.",
            "Wrap the tape horizontally around that point. Keep it parallel to the floor all the way around.",
            "Stand normally and relax your stomach; do NOT suck in. Breathe out lightly, then read the number.",
        ],
        "tips": (
            "Sanity check: for most adults the waist is smaller than the hip. If your waist comes out "
            "BIGGER than your hip, you've almost certainly measured the belly's widest point instead "
            "of the natural waist; go back up to just above the navel."
        ),
        "applies_to": ["women", "men"],
    },
    {
        "key": "low_waist",
        "label": "Low waist (jean line)",
        "why": "Where pants and jeans actually sit on your body (usually 5–10 cm below the natural waist). Critical for bottoms sizing because brand size charts often label this 'waist' even though it's measured at the iliac crest, not the navel.",
        "how": [
            "Find the top of your hip bones: press your fingers into your sides just below the natural waist and feel for the bony ridge of the iliac crest. That's the line where the waistband of jeans, chinos, and most low/mid-rise pants will sit.",
            "Wrap the tape horizontally around your body at that level, passing across the top of the hip bones at the front and the small of your back at the rear.",
            "Keep the tape parallel to the floor. Stand normally; do NOT suck in.",
            "Read the number where the tape meets at the front.",
        ],
        "tips": (
            "Sanity check: low waist is typically 4–10 cm LARGER than your natural waist (because the "
            "torso flares out toward the hips). If it comes out smaller than your natural waist, you've "
            "slid the tape too high; drop it 2–3 cm and retake."
        ),
        "applies_to": ["women", "men"],
    },
    {
        "key": "hip",
        "label": "Hip",
        "why": "Drives the fit of bottoms, bodycon dresses, and high-rise items.",
        "how": [
            "Stand with feet together (this matters; feet apart shrinks the reading).",
            "Wrap the tape around the FULLEST part of your hips and seat. For most people that's 18–23 cm below the natural waist, at the widest point of the buttocks.",
            "Check yourself in a side mirror: the tape should pass over the most prominent point of your seat at the back, not above it.",
            "Keep the tape level front-to-back and side-to-side. Read the number at the front.",
        ],
        "tips": (
            "Sanity check: hip should always be EQUAL TO or LARGER than your waist. If your hip "
            "comes out smaller, slide the tape down 2–3 cm at a time until the reading stops growing. "
            "that's the true fullest point."
        ),
        "applies_to": ["women", "men"],
    },
    {
        "key": "shoulder",
        "label": "Shoulder width",
        "why": "Critical for shirts, jackets, and structured tops: too narrow and the sleeve caps pinch; too wide and the seam drops down your upper arm.",
        "how": [
            "Stand straight with arms relaxed at your sides.",
            "Locate the bony point on each side where your shoulder meets your arm: press your finger down on top of your shoulder until you feel the hard edge of bone (the acromion). This is the SAME point that the shoulder seam of a well-fitting shirt sits on.",
            "Have a helper measure across your upper BACK between those two points, following the natural curve of your back (not sagging straight across like a chord). The tape should rest on the skin, not float.",
            "Solo method: stand with your back against a wall. Mark the wall at each shoulder bone with a sticky note, step away, and measure the distance between the marks.",
        ],
        "tips": (
            "Sanity check: shoulder width is typically 22–28% of your height (at 170 cm, expect ~38–48 cm). "
            "If it's much larger, you're measuring all the way out to the deltoid muscle bulge instead of "
            "to the bone."
        ),
        "applies_to": ["women", "men"],
    },
    {
        "key": "arm_length",
        "label": "Arm length (sleeve)",
        "why": "Needed for long-sleeve tops, jackets, and especially structured blazers. Garment makers measure this from the shoulder seam, not from the neck.",
        "how": [
            "Stand straight. Bend the arm you're measuring slightly (about 15°) at the elbow, the same angle the arm rests in naturally when you stand. A fully straight arm gives a shorter, wrong reading.",
            "Find your starting point: the SAME bony shoulder tip you used for the shoulder-width measurement (the acromion, where shoulder meets arm). NOT the side of your neck and NOT the collarbone.",
            "Run the tape from that bony point, down the OUTSIDE of the upper arm, over the point of the elbow, and continue down the outside of the forearm to the wrist bone (the bump on the pinky side of the wrist).",
            "Stop at the wrist bone. Do NOT continue onto the back of the hand.",
        ],
        "tips": (
            "Sanity check: arm length is typically 33–37% of your height (at 170 cm, expect ~57–63 cm). "
            "If you're getting a number 10+ cm above that, you're either starting at the neck or "
            "ending at your knuckles. Use the arm you write with; it's usually 0.5–1 cm longer."
        ),
        "applies_to": ["women", "men"],
    },
    {
        "key": "neck",
        "label": "Neck",
        "why": "Used for collared shirts and turtlenecks.",
        "how": [
            "Stand normally and look straight ahead; don't tilt your head up or down.",
            "Wrap the tape around the base of your neck, just above the collarbones, where a dress-shirt collar would sit.",
            "Keep the tape snug against the skin but not tight; you should be able to slide one finger comfortably between the tape and your neck.",
            "Read the measurement where the tape meets at the front.",
        ],
        "tips": "Round UP to the nearest 0.5 cm for comfort; collars do not stretch.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "inseam",
        "label": "Inseam (inner leg)",
        "why": "Drives trouser and jean length. This is the most reliable way to predict where pants will land on you.",
        "how": [
            "Easiest and most accurate method: take a pair of pants that fit you well in the length, lay them flat on a table, and measure along the INSIDE seam from the crotch point down to the bottom hem. Record that number.",
            "On-body method: stand straight, feet a few cm apart, wearing thin clothing. Place one end of the tape at the very top of your inner thigh (where the crotch seam of pants would sit) and run it straight down the inside of your leg.",
            "Stop at the ANKLE BONE, the bony bump on the inside of your ankle. Do not stop at the floor and do not stop where you currently like your hems to land.",
        ],
        "tips": (
            "Sanity check: inseam is typically 44–48% of your height (at 170 cm, expect ~75–82 cm). "
            "If your number is much shorter, you probably stopped at the calf or measured a pair of "
            "cropped pants."
        ),
        "applies_to": ["women", "men"],
    },
    {
        "key": "outseam",
        "label": "Outseam (outer leg)",
        "why": "Used for skirt length, leggings, and high-rise bottoms.",
        "how": [
            "Stand straight, feet together.",
            "Place one end of the tape at your natural waist (the same point you used for the waist measurement, just above the navel).",
            "Run the tape straight down the OUTSIDE of your leg, past the hip and knee.",
            "Stop at the ankle bone, the bony bump on the OUTSIDE of your ankle.",
        ],
        "tips": (
            "Sanity check: outseam is typically 58–62% of your height (at 170 cm, expect ~99–105 cm). "
            "Outseam minus inseam should be roughly 22–28 cm (this difference is the rise of your pants)."
        ),
        "applies_to": ["women", "men"],
    },
    {
        "key": "thigh",
        "label": "Thigh",
        "why": "Drives the fit of skinny jeans, pencil skirts, and high-cut shorts.",
        "how": [
            "Stand with feet shoulder-width apart and weight evenly on both legs (this matters; shifting weight changes the reading by 1–2 cm).",
            "Wrap the tape horizontally around the FULLEST part of one thigh. For most people that's right at the top, just below where the leg meets the body.",
            "Keep the tape level all the way around; don't let it angle down at the back.",
        ],
        "tips": "Measure both thighs and record the LARGER of the two; most people aren't perfectly symmetrical.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "height",
        "label": "Height",
        "why": "Used for length-sensitive items (dresses, trench coats, maxi skirts) and for sanity-checking your other measurements.",
        "how": [
            "Take off your shoes and stand with your back, heels, and head all touching a wall.",
            "Look straight ahead; don't tilt your chin up.",
            "Place a flat, level object (a hardcover book works) on top of your head so it touches the wall, and mark the wall along the bottom edge of the object.",
            "Step away and measure from the floor up to the mark in cm.",
        ],
        "tips": "Record in cm. Even if you skip other measurements, this one is worth filling in; every other ratio in this guide cross-checks against it.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "weight",
        "label": "Weight",
        "why": "Used as a secondary tiebreaker when two sizes score very close together.",
        "how": [
            "Weigh yourself in light clothing, ideally first thing in the morning before eating, after using the bathroom.",
        ],
        "tips": "Record in kg. Weight alone is not a sizing signal; we use it only to break ties between sizes that are within ~3% of each other.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "foot_length",
        "label": "Foot length",
        "why": "The single most important shoe measurement. Always more reliable than your usual shoe size, which varies by brand.",
        "how": [
            "Place a piece of paper flat on a hard floor with one short edge pressed against a wall.",
            "Stand on the paper with your heel touching the wall. Put your full weight on that foot; feet spread under load, so a seated measurement reads short.",
            "Have a helper mark the paper at the very tip of your LONGEST toe (this isn't always the big toe; check both).",
            "Step off and measure the straight-line distance from the wall edge of the paper to the mark, in cm.",
        ],
        "tips": "Measure both feet in the late afternoon (feet swell during the day) and use the LONGER of the two readings. Round up to the nearest 0.5 cm.",
        "applies_to": ["women", "men"],
    },
    {
        "key": "foot_width",
        "label": "Foot width (ball)",
        "why": "Helps decide between narrow/regular/wide shoes and predicts comfort in closed-toe styles. Critical for Asian-retailer shoes, which are usually built on narrow lasts.",
        "how": [
            "Stand on the same piece of paper you used for the foot-length measurement, full weight on the foot.",
            "Locate the BALL of your foot: that's the widest part, just behind the toes, where the foot would naturally bend if you raised your heel.",
            "With a pen held VERTICAL, mark the paper at the leftmost edge and the rightmost edge of the foot at that ball line.",
            "Step off and measure the STRAIGHT-LINE distance between those two marks in cm. This is a width, not a circumference; do NOT wrap the tape around the foot.",
        ],
        "tips": (
            "Sanity check: foot width is typically 7.5–11 cm. If your number is anywhere near 20+ cm, "
            "you measured the circumference (around the foot) instead of the straight-line width across "
            "it. If your width is more than ~40% of your foot length, you're in the 'wide' bracket and "
            "should size up half a size in closed-toe styles."
        ),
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
        low_waist=_float(m.get("low_waist")),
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
# Recommendations: profile mode (no URL)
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
    """Recommend across every category in one call: a one-page profile overview."""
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
    a hint to analyze() and never clobber it afterward (see Finding #4).
    """
    payload = request.get_json(force=True) or {}

    # Step 1: load the authoritative measurements (and therefore gender)
    # from the saved profile, or from the inline request body.
    measurements = (
        _load_measurements_from_profile(payload.get("profile_name"))
        or _measurements_from_request(payload)
    )

    # Step 2: analyze the product with the user's gender as a hint so
    # category detection picks up men's jackets vs women's blazers etc.
    info = product_mod.analyze(
        url=payload.get("url"),
        pasted_text=payload.get("pasted_text"),
        pasted_size_chart=payload.get("pasted_size_chart"),
        hint_category=payload.get("category"),
        hint_gender=measurements.gender,
    )

    # The profile's gender is authoritative. We do NOT overwrite
    # measurements.gender from info.gender (that was the bug).

    # Shoes: dedicated engine, supports product-specific foot-length charts.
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
