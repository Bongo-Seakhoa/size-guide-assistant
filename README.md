<!-- Author: Bongo Seakhoa | Email: Bongokosa@gmail.com -->
# Size Guide: Sizing assistant for Shein, Temu & Asian fashion retailers

A full measurement-based sizing assistant that goes beyond a static size
chart. Built with **Flask** (Python) on the backend and plain **HTML / CSS /
JavaScript** on the frontend, with no build step and no bundler.

## What it does

1. **Educates** you on how to measure every body part correctly (15 measurements
    with step-by-step instructions and why each one matters).
2. **Saves a persistent measurement profile** so you don't re-enter your
   numbers every time. Each save is logged, so you can track fluctuation.
3. **Recommends sizes across every sizing system**: S/M/L, US, UK, EU, AU,
   JP / Asia, IT, FR, adjusted for the brand's typical fit bias (Shein
   runs small, Temu runs especially small in shoes, etc.).
4. **Analyzes specific product links** from Shein, Temu, Romwe, Zaful, or
   Cider. It detects the brand, attempts to fetch the product's own size
   chart, scans the page for fit notes ("runs small", "bodycon", etc.),
   and recommends the right size against *your* profile.
5. **Covers everything**: tops, dresses, outerwear, bottoms, underwear
   (including bras via underbust + bust), and footwear.

## Running it

```bash
python -m venv .venv
.venv\Scripts\activate            # on Windows
# source .venv/bin/activate       # on Mac/Linux

pip install -r requirements.txt
python app.py
```

Then open <http://127.0.0.1:5000> in your browser.

Your measurement profiles are stored locally in `data/profiles.json`.
Nothing is sent to any external service.

## Architecture

```
Size Guide/
├── app.py                    # Flask app + HTTP API
├── requirements.txt
├── sizing/
│   ├── charts.py             # Brand size charts (cm) + fit biases + conversions
│   ├── diagrams.py           # Inline SVG measurement diagrams
│   ├── engine.py             # Scoring + recommendation engine
│   ├── product.py            # Product URL analyzer + size-chart parser
│   └── profile.py            # JSON-backed profile store
├── templates/
│   └── index.html            # Single-page UI with 4 tabs
├── static/
│   ├── style.css
│   └── app.js
└── data/
    └── profiles.json         # Created on first run
```

### The scoring model

For each candidate size and each relevant measurement, the engine
computes a fit score:

- **Inside the range** → full credit, with a small preference for being
  ~55% into the range (a touch of breathing room).
- **Below the range** (garment too large) → penalised gently; a wider
  size is still wearable.
- **Above the range** (garment too small) → penalised ~2× as hard; "too
  tight" is a worse buyer experience than "slightly loose".

Per-category weights (`engine.CATEGORY_WEIGHTS`) decide how much bust vs.
waist vs. hip contributes to the final score. Then a brand-specific fit
bias shifts the scores toward larger sizes for brands that are known to
run small, **unless** the chart came from the product page itself, in
which case the bias is skipped (the chart already reflects actual
garment dimensions).

### Product-link analysis

Shein and Temu heavily block server-side scrapers (JS-rendered product
pages, bot detection, region-locked CDNs). A reliable scrape would
require a headless browser and residential proxies. Instead we do three
things, in order of preference:

1. **Direct fetch** with a polite browser-like User-Agent. When it
   works, we pull the size chart from visible text and JSON-LD.
2. **Brand fallback**: if the fetch fails, we use the brand's
   generic chart plus its known fit bias.
3. **Manual paste fallback**: the UI has a hidden `<details>` block
   where the user can paste the product's size chart directly. This
   *always* works and gives the most accurate result, because it uses
   the product's own chart with no brand-level bias correction.

The size-chart parser (`product.parse_size_chart_text`) accepts several
real-world formats, including:

- Inline labeled rows like `S Bust 88cm Waist 68cm Hip 94cm`
- Range rows like `S Bust 88-92cm Waist 68-72cm Hip 94-98cm`
- Unitless rows like `M chest 108 shoulder 45 arm 62 waist 100`
- Header-based tables like `Size Bust Waist Hip` followed by `S 88 68 94`
- Shoe rows like `US 7 foot length 24.0 cm` or `US Size Foot Length(cm)` followed by `7 24.5`

## API reference

| Method | Path                        | Body                                                              | Description |
| ------ | --------------------------- | ----------------------------------------------------------------- | ----------- |
| GET    | `/api/guide`                | (none)                                                            | Measurement guide + available brands and categories |
| GET    | `/api/profiles`             | (none)                                                            | List saved profile names |
| GET    | `/api/profiles/<name>`      | (none)                                                            | Fetch one profile (with history) |
| POST   | `/api/profiles`             | `{ name, gender, measurements: {...} }`                           | Create or update a profile |
| DELETE | `/api/profiles/<name>`      | (none)                                                            | Delete a profile |
| POST   | `/api/recommend`            | `{ profile_name? | measurements, brand, category }`               | One category recommendation |
| POST   | `/api/recommend/all`        | `{ profile_name? | measurements, brand }`                         | Recommend across every category |
| POST   | `/api/recommend/shoes`      | `{ profile_name? | measurements, brand }`                         | Foot-length-based shoe rec |
| POST   | `/api/recommend/bra`        | `{ profile_name? | measurements }`                                | Bra rec from bust + underbust |
| POST   | `/api/product`              | `{ url?, pasted_text?, pasted_size_chart?, category?, gender? }`  | Analyze a product |
| POST   | `/api/product/recommend`    | same as `/api/product` plus `profile_name?` or `measurements`     | Analyze **and** recommend in one call |

## Extending it

- **Add a new brand**: add an entry to `sizing/charts.py`:
  `CHART_REGISTRY[(brand, gender, category)] = {...}` and a
  `BRAND_FIT_BIAS[brand]` block.
- **Tune the model**: adjust weights in `engine.CATEGORY_WEIGHTS`, or
  the asymmetry constants in `engine._score_measurement`.
- **Improve scraping**: swap `sizing/product.fetch_page` for a
  Playwright-based fetch if you have access to residential proxies.
