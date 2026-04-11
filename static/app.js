/* ------------------------------------------------------------------
   Size Guide: frontend logic
   Author: Bongo Seakhoa
   Email: Bongokosa@gmail.com
   ------------------------------------------------------------------ */

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => [...root.querySelectorAll(sel)];

// ------------------------------------------------------ Tab switching

$$(".tab-button").forEach(btn => {
  btn.addEventListener("click", () => {
    const tab = btn.dataset.tab;
    $$(".tab-button").forEach(b => b.classList.toggle("active", b === btn));
    $$(".tab-panel").forEach(p => p.classList.toggle("active", p.id === `tab-${tab}`));
  });
});

// ------------------------------------------------------ Measurement guide

async function loadGuide() {
  const res = await fetch("/api/guide");
  const data = await res.json();

  const container = $("#guide-list");
  container.innerHTML = "";
  data.guide.forEach((item, i) => {
    const card = document.createElement("article");
    card.className = "guide-card";
    card.dataset.measure = item.key;
    const appliesTag = item.applies_to.join(" / ");
    const diagramClass = item.key.startsWith("foot")
      ? "guide-diagram guide-diagram-foot"
      : "guide-diagram guide-diagram-body";
    // item.svg is trusted server-side HTML (assembled from our own
    // template strings in sizing/diagrams.py), so it's safe to inject
    // verbatim. Everything else in the card is escaped.
    card.innerHTML = `
      <div class="guide-card-head">
        <div class="${diagramClass}">${item.svg || ""}</div>
        <div class="guide-card-title">
          <h4>${i + 1}. ${escapeHtml(item.label)}</h4>
          <span class="applies">${escapeHtml(appliesTag)}</span>
          <p class="why">${escapeHtml(item.why)}</p>
        </div>
      </div>
      <ol>${item.how.map(step => `<li>${escapeHtml(step)}</li>`).join("")}</ol>
      <div class="tips"><strong>Tip:</strong> ${escapeHtml(item.tips)}</div>
    `;
    container.appendChild(card);
  });
}

// ------------------------------------------------------ Profiles

async function loadProfileList() {
  const res = await fetch("/api/profiles");
  const data = await res.json();
  const selects = [$("#profile-select"), $("#rec-profile"), $("#prod-profile")];
  selects.forEach(sel => {
    if (!sel) return;
    const prev = sel.value;
    // Preserve the '(new profile)' option on the profile tab selector.
    const firstOptText = sel.id === "profile-select" ? "(new profile)" : "";
    sel.innerHTML = "";
    if (sel.id === "profile-select") {
      const opt = document.createElement("option");
      opt.value = "";
      opt.textContent = firstOptText;
      sel.appendChild(opt);
    }
    data.profiles.forEach(name => {
      const opt = document.createElement("option");
      opt.value = name;
      opt.textContent = name;
      sel.appendChild(opt);
    });
    sel.value = prev;
  });
}

async function saveProfile(e) {
  e.preventDefault();
  const form = e.target;
  const fd = new FormData(form);
  const name = fd.get("name");
  const gender = fd.get("gender");
  const measurements = {};
  for (const [k, v] of fd.entries()) {
    if (k === "name" || k === "gender") continue;
    if (v === "" || v == null) continue;
    measurements[k] = parseFloat(v);
  }

  const res = await fetch("/api/profiles", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, gender, measurements }),
  });

  const status = $("#profile-status");
  if (res.ok) {
    status.className = "status ok";
    status.textContent = `Saved at ${new Date().toLocaleTimeString()}.`;
    await loadProfileList();
    $("#profile-select").value = name;
  } else {
    const err = await res.json().catch(() => ({}));
    status.className = "status err";
    status.textContent = err.error || "Failed to save profile.";
  }
}

async function loadProfileIntoForm() {
  const name = $("#profile-select").value;
  if (!name) return;
  const res = await fetch(`/api/profiles/${encodeURIComponent(name)}`);
  if (!res.ok) return;
  const profile = await res.json();

  const form = $("#profile-form");
  form.name.value = profile.name || "";
  form.gender.value = profile.gender || "women";
  const m = profile.measurements || {};
  [
    "bust", "underbust", "chest", "waist", "low_waist", "hip", "shoulder",
    "neck", "arm_length", "inseam", "outseam", "thigh", "height", "weight",
    "foot_length", "foot_width",
  ].forEach(k => {
    if (form[k]) form[k].value = m[k] != null ? m[k] : "";
  });

  $("#profile-status").textContent = `Loaded "${name}", last updated ${profile.updated_at || ""}`;
  $("#profile-status").className = "status";
}

async function deleteCurrentProfile() {
  const name = $("#profile-select").value;
  if (!name) return;
  if (!confirm(`Delete profile "${name}"? This cannot be undone.`)) return;
  const res = await fetch(`/api/profiles/${encodeURIComponent(name)}`, { method: "DELETE" });
  if (res.ok) {
    $("#profile-form").reset();
    await loadProfileList();
    $("#profile-status").textContent = `Deleted "${name}".`;
    $("#profile-status").className = "status";
  }
}

// ------------------------------------------------------ Recommend

async function runRecommendAll(e) {
  e.preventDefault();
  const fd = new FormData(e.target);
  const payload = {
    profile_name: fd.get("profile_name"),
    brand: fd.get("brand"),
  };
  const out = $("#recommend-output");
  out.innerHTML = "<p>Calculating your sizes…</p>";

  const res = await fetch("/api/recommend/all", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  renderAllRecommendations(data, out);
}

function renderAllRecommendations(data, out) {
  out.innerHTML = "";
  const header = document.createElement("div");
  header.innerHTML = `<h3 style="margin-top:24px">Your recommended sizes at ${escapeHtml(data.brand)}</h3>`;
  out.appendChild(header);

  // Clothing categories. Skip categories that have no chart for this
  // (brand, gender). recommend() returns best_size "unknown" or
  // "insufficient_data" in that case, and rendering a blank card is
  // worse than just leaving the section out.
  for (const cat of ["tops", "dresses", "outerwear", "bottoms", "underwear"]) {
    const rec = data.categories[cat];
    if (!rec || rec.error) continue;
    if (rec.best_size === "unknown" || rec.best_size === "insufficient_data") continue;
    out.appendChild(renderRecommendationCard(rec, cat));
  }

  // Shoes
  if (data.shoes && !data.shoes.error) {
    out.appendChild(renderShoeCard(data.shoes));
  }

  // Bra
  if (data.bra && !data.bra.error) {
    out.appendChild(renderBraCard(data.bra));
  }
}

// Pretty labels for conversion-table column headers. The keys come from
// sizing/charts.py::CONVERSION_TABLES; the backend may add more over
// time. Unknown keys fall back to a generic snake_case -> Title Case.
const CONVERSION_LABELS = {
  us: "US",
  us_bust_in: 'US bust (in)',
  us_chest_in: 'US chest (in)',
  us_waist_in: 'US waist (in)',
  us_hip_in: 'US hip (in)',
  us_neck_in: 'US neck (in)',
  us_panty: "US panty",
  uk: "UK",
  eu: "EU",
  au: "AU",
  jp: "JP",
  jp_asia: "JP / Asia",
  it: "IT",
  fr: "FR",
};

function conversionLabel(key) {
  if (CONVERSION_LABELS[key]) return CONVERSION_LABELS[key];
  return key.replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase());
}

function renderRecommendationCard(rec, categoryLabel) {
  const card = document.createElement("div");
  card.className = "result-card";
  const verdictClass = rec.fit_verdict.includes("small") ? "verdict-small" :
                       rec.fit_verdict.includes("large") ? "verdict-large" : "verdict-true";

  const conv = rec.conversions || {};
  const convKeys = Object.keys(conv).filter(k => k !== "letter");

  card.innerHTML = `
    <h3>${capitalize(categoryLabel)}</h3>
    <div class="result-top">
      <span class="badge size">${escapeHtml(rec.best_size)}</span>
      <span class="badge ${verdictClass}">${escapeHtml(rec.fit_verdict)}</span>
      <span class="status">${Math.round(rec.confidence * 100)}% confidence</span>
    </div>
    <div class="confidence-bar"><div class="confidence-fill" style="width:${Math.round(rec.confidence * 100)}%"></div></div>

    <strong>Equivalent sizes</strong>
    <table class="conversion-table">
      <thead><tr>${convKeys.map(k => `<th>${escapeHtml(conversionLabel(k))}</th>`).join("")}</tr></thead>
      <tbody><tr>${convKeys.map(k => `<td>${escapeHtml(String(conv[k]))}</td>`).join("")}</tr></tbody>
    </table>

    <details style="margin-top:12px">
      <summary>Top matches across all sizes</summary>
      <ul class="match-list">
        ${rec.all_matches.slice(0, 5).map(m => `
          <li><span>${escapeHtml(m.size)}</span><span class="score">${Math.round(m.score * 100)}% ${m.fit_notes.length ? "· " + escapeHtml(m.fit_notes.join(", ")) : ""}</span></li>
        `).join("")}
      </ul>
    </details>

    <ul class="explanation">
      ${rec.explanation.map(e => `<li>${escapeHtml(e)}</li>`).join("")}
    </ul>
  `;
  return card;
}

function renderShoeCard(shoe) {
  const card = document.createElement("div");
  card.className = "result-card";
  if (!shoe || shoe.error || !shoe.recommended) {
    card.innerHTML = `
      <h3>Shoes</h3>
      <p class="status">${escapeHtml((shoe && shoe.error) || "Shoe recommendation data is unavailable.")}</p>
    `;
    return card;
  }
  const rec = shoe.recommended;
  // When the backend used a product-specific chart, rec.size is the
  // seller's own size label (e.g. "39"), which is what the user will
  // click in the product's size picker. Show that as the primary badge
  // and relegate the US/UK/EU conversions to the table. Otherwise fall
  // back to the built-in table's US column.
  const hasProductSize = rec.size != null && rec.size !== "";
  const primary = hasProductSize
    ? escapeHtml(String(rec.size))
    : `US ${escapeHtml(rec.us)}`;
  const productCol = hasProductSize
    ? `<th>Product</th>`
    : "";
  const productCell = hasProductSize
    ? `<td>${escapeHtml(String(rec.size))}</td>`
    : "";
  card.innerHTML = `
    <h3>Shoes</h3>
    <div class="result-top">
      <span class="badge size">${primary}</span>
      <span class="status">Foot length ${shoe.foot_length_cm} cm</span>
    </div>
    <table class="conversion-table">
      <thead><tr>${productCol}<th>Foot (cm)</th><th>US</th><th>UK</th><th>EU</th><th>Asia/CN</th></tr></thead>
      <tbody><tr>
        ${productCell}<td>${rec.foot_cm}</td><td>${rec.us}</td><td>${rec.uk}</td><td>${rec.eu}</td><td>${rec.asia_cn}</td>
      </tr></tbody>
    </table>
    <ul class="explanation">
      ${shoe.fit_notes.map(n => `<li>${escapeHtml(n)}</li>`).join("")}
    </ul>
  `;
  return card;
}

function renderBraCard(bra) {
  const card = document.createElement("div");
  card.className = "result-card";
  card.innerHTML = `
    <h3>Bra</h3>
    <div class="result-top">
      <span class="badge size">${escapeHtml(bra.us_size || "")}</span>
      <span class="status">EU ${escapeHtml(bra.eu_size || "")}</span>
    </div>
    <p class="explanation">${escapeHtml(bra.note || "")}</p>
  `;
  return card;
}

// ------------------------------------------------------ Product analyzer

async function runProductAnalyze(e) {
  e.preventDefault();
  const fd = new FormData(e.target);
  const payload = {
    url: fd.get("url"),
    profile_name: fd.get("profile_name"),
    category: fd.get("category") || null,
    gender: fd.get("gender"),
    pasted_text: fd.get("pasted_text"),
    pasted_size_chart: fd.get("pasted_size_chart"),
  };

  const out = $("#product-output");
  out.innerHTML = "<p>Analyzing product…</p>";

  const res = await fetch("/api/product/recommend", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await res.json();
  renderProductResult(data, out);
}

function renderProductResult(data, out) {
  out.innerHTML = "";

  const p = data.product || {};
  const pcard = document.createElement("div");
  pcard.className = "result-card";

  let chartPreview = "";
  const chart = p.size_chart || {};
  const chartKeys = Object.keys(chart);
  if (chartKeys.length > 0) {
    const firstRow = chart[chartKeys[0]];
    const fields = Object.keys(firstRow);
    chartPreview = `
      <details style="margin-top:10px">
        <summary>Parsed size chart (${chartKeys.length} sizes)</summary>
        <table class="conversion-table">
          <thead><tr><th>Size</th>${fields.map(f => `<th>${escapeHtml(f)}</th>`).join("")}</tr></thead>
          <tbody>
            ${chartKeys.map(k => `<tr><td>${escapeHtml(k)}</td>${fields.map(f => {
              const rng = chart[k][f];
              return `<td>${rng ? rng.map(v => v.toFixed(1)).join(" – ") + " cm" : "-"}</td>`;
            }).join("")}</tr>`).join("")}
          </tbody>
        </table>
      </details>
    `;
  } else {
    chartPreview = `<p class="status">No size chart was parsed from the page. Using brand defaults.</p>`;
  }

  const irregularities = (p.irregularities || []).map(n => `<div class="chip warn">⚠ ${escapeHtml(n)}</div>`).join("");
  const fitNotes = (p.fit_notes || []).map(n => `<div class="chip">${escapeHtml(n)}</div>`).join("");

  pcard.innerHTML = `
    <h3>Product details</h3>
    <p>
      <strong>Brand:</strong> ${escapeHtml(p.brand || "-")}
      &nbsp;·&nbsp; <strong>Category:</strong> ${escapeHtml(p.category || "-")}
      &nbsp;·&nbsp; <strong>Source:</strong> ${escapeHtml(p.source || "-")}
    </p>
    ${p.title ? `<p><em>${escapeHtml(p.title)}</em></p>` : ""}
    <div class="chip-row">${fitNotes}${irregularities}</div>
    ${chartPreview}
  `;
  out.appendChild(pcard);

  // Recommendation
  if (data.type === "shoes") {
    out.appendChild(renderShoeCard(data.recommendation));
  } else if (data.type === "underwear") {
    if (data.recommendation.panty) out.appendChild(renderRecommendationCard(data.recommendation.panty, "panties"));
    if (data.recommendation.bra && !data.recommendation.bra.error) out.appendChild(renderBraCard(data.recommendation.bra));
  } else {
    out.appendChild(renderRecommendationCard(data.recommendation, p.category || "item"));
  }
}

// ------------------------------------------------------ utils

function escapeHtml(s) {
  return String(s ?? "").replace(/[&<>"']/g, c => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));
}
function capitalize(s) { return s.charAt(0).toUpperCase() + s.slice(1); }

// ------------------------------------------------------ boot

document.addEventListener("DOMContentLoaded", async () => {
  await loadGuide();
  await loadProfileList();

  $("#profile-form").addEventListener("submit", saveProfile);
  $("#profile-load").addEventListener("click", loadProfileIntoForm);
  $("#profile-delete").addEventListener("click", deleteCurrentProfile);
  $("#recommend-form").addEventListener("submit", runRecommendAll);
  $("#product-form").addEventListener("submit", runProductAnalyze);
});
