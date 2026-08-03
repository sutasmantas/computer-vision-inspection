const state = {
  station: null,
  selected: null,
  result: null,
  mode: "original",
};

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

function toast(message, error = false) {
  const element = $("#statusToast");
  element.textContent = message;
  element.classList.toggle("error", error);
  element.hidden = false;
  window.clearTimeout(toast.timer);
  toast.timer = window.setTimeout(() => { element.hidden = true; }, 4800);
}

function percent(value, digits = 1) {
  return value == null ? "—" : `${(value * 100).toFixed(digits)}%`;
}

async function request(path, options = {}) {
  if (window.GAUGE_BROWSER_API && (location.hostname.endsWith("github.io") || new URLSearchParams(location.search).has("static"))) {
    return window.GAUGE_BROWSER_API(path, options);
  }
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) {
    const error = new Error(data?.error?.message || `Request failed (${response.status})`);
    error.code = data?.error?.code;
    error.retriable = data?.error?.retriable;
    throw error;
  }
  return data;
}

function renderFixtures(fixtures) {
  const rail = $("#fixtureRail");
  rail.innerHTML = "";
  fixtures.forEach((fixture, index) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "fixture";
    button.setAttribute("role", "listitem");
    button.dataset.fixtureId = fixture.id;
    button.innerHTML = `
      <span class="puck">${String(index + 1).padStart(2, "0")}</span>
      <strong>${fixture.id.replace("defective-", "")}</strong>
      <small>${fixture.defect_type} fixture</small>`;
    button.addEventListener("click", () => selectFixture(fixture));
    rail.append(button);
  });
}

function selectFixture(fixture) {
  state.selected = fixture;
  state.result = null;
  state.mode = "original";
  $$(".fixture").forEach((button) => button.classList.toggle("active", button.dataset.fixtureId === fixture.id));
  $("#inspectionImage").src = fixture.image_url;
  $("#partSerial").textContent = fixture.id;
  $("#stageTitle").textContent = `${fixture.defect_type} / awaiting inspection`;
  $("#imageDigest").textContent = "AWAITING INSPECTION";
  $("#probability").textContent = "—";
  $("#probabilityBar").style.width = "0";
  $("#regionCount").textContent = "—";
  $("#localizationMode").textContent = "—";
  $$("[data-lamp]").forEach((lamp) => lamp.classList.remove("active"));
  $$("[data-mode]").forEach((button) => {
    button.disabled = button.dataset.mode !== "original";
    button.classList.toggle("active", button.dataset.mode === "original");
  });
  setDispositionControls(null);
}

function setDispositionControls(result) {
  const needsReview = result?.review_required === true;
  $("#passButton").disabled = !needsReview;
  $("#rejectButton").disabled = !needsReview;
  $("#holdButton").disabled = !needsReview;
  $("#consoleHint").textContent = needsReview
    ? "Uncertain signal is in the human review pocket"
    : result
      ? `Machine disposition: ${result.decision}`
      : "Run the local inspection before disposition";
}

function renderResult(result) {
  state.result = result;
  state.mode = "overlay";
  $("#inspectionImage").src = result.images.overlay;
  $("#stageTitle").textContent = `${result.decision} / ${result.source_id}`;
  $("#probability").textContent = percent(result.defect_probability);
  $("#probabilityBar").style.width = percent(result.defect_probability, 2);
  $("#regionCount").textContent = String(result.region_count);
  $("#localizationMode").textContent = result.localization_mode.replace(" residual", "");
  $("#localizationThreshold").textContent = result.localization_threshold.toFixed(0);
  $("#imageDigest").textContent = `OVERLAY ${result.overlay_sha256.slice(0, 16)}`;
  $$("[data-lamp]").forEach((lamp) => lamp.classList.toggle("active", lamp.dataset.lamp === result.decision));
  $$("[data-mode]").forEach((button) => {
    button.disabled = false;
    button.classList.toggle("active", button.dataset.mode === "overlay");
  });
  setDispositionControls(result);
  if (result.review_item) {
    state.station.pending_reviews += 1;
    $("#reviewCount").textContent = String(state.station.pending_reviews);
  }
}

async function runInspection(clearFault = false) {
  if (!state.selected) return;
  if (clearFault) $("#faultToggle").checked = false;
  const button = $("#runButton");
  const lens = $("#lensHousing");
  button.disabled = true;
  lens.classList.add("scanning");
  $("#retryButton").hidden = true;
  $("#systemState").className = "system-state";
  $("#systemState strong").textContent = "inspecting";
  try {
    const result = await request("/api/inspect", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        fixture_id: state.selected.id,
        simulate_failure: $("#faultToggle").checked,
      }),
    });
    renderResult(result);
    $("#systemState").className = "system-state ready";
    $("#systemState strong").textContent = "ready";
    toast(result.review_required
      ? `HOLD · ${percent(result.defect_probability)} signal routed to human review.`
      : `${result.decision} · deterministic overlay ${result.overlay_sha256.slice(0, 10)}.`);
  } catch (error) {
    $("#systemState").className = "system-state failed";
    $("#systemState strong").textContent = "fault";
    $("#stageTitle").textContent = "Inspection interrupted / no disposition";
    $("#retryButton").hidden = !error.retriable;
    toast(`${error.code || "ERROR"}: ${error.message}`, true);
  } finally {
    button.disabled = false;
    lens.classList.remove("scanning");
  }
}

function switchMode(mode) {
  if (!state.result && mode !== "original") return;
  state.mode = mode;
  $("#inspectionImage").src = mode === "original"
    ? state.selected.image_url
    : state.result.images[mode];
  $$("[data-mode]").forEach((button) => button.classList.toggle("active", button.dataset.mode === mode));
}

async function resolve(disposition) {
  if (!state.result?.review_required) return;
  const key = `gauge-${state.result.inspection_id}-${disposition.toLowerCase()}`;
  try {
    const response = await request("/api/reviews", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        inspection_id: state.result.inspection_id,
        disposition,
        note: "Operator disposition from Gauge inspection station",
        idempotency_key: key,
      }),
    });
    setDispositionControls(null);
    state.station.pending_reviews = Math.max(0, state.station.pending_reviews - 1);
    $("#reviewCount").textContent = String(state.station.pending_reviews);
    $("#consoleHint").textContent = `Human disposition recorded: ${response.item.disposition}`;
    toast(`Review ${response.item.inspection_id} resolved as ${response.item.disposition}.`);
  } catch (error) {
    toast(error.message, true);
  }
}

function bindControls() {
  $("#runButton").addEventListener("click", () => runInspection());
  $("#retryButton").addEventListener("click", () => runInspection(true));
  $$("[data-mode]").forEach((button) => button.addEventListener("click", () => switchMode(button.dataset.mode)));
  $("#passButton").addEventListener("click", () => resolve("PASS"));
  $("#rejectButton").addEventListener("click", () => resolve("REJECT"));
  $("#holdButton").addEventListener("click", () => toast("Inspection remains in the human review pocket."));
  document.addEventListener("keydown", (event) => {
    if (event.target.matches("input, textarea")) return;
    if (event.key.toLowerCase() === "p") resolve("PASS");
    if (event.key.toLowerCase() === "r") resolve("REJECT");
    if (event.key.toLowerCase() === "h" && state.result?.review_required) toast("Inspection remains on HOLD.");
  });
}

async function start() {
  bindControls();
  try {
    const data = await request("/api/state");
    state.station = data;
    $("#stationName").textContent = data.station;
    $("#systemState").className = "system-state ready";
    $("#systemState strong").textContent = "ready";
    $("#referenceCount").textContent = data.evaluation.reference_count;
    $("#localizationThreshold").textContent = data.evaluation.localization_threshold.toFixed(0);
    $("#policyRange").textContent = `PASS ≤ ${percent(data.policy.pass_max)} · REJECT ≥ ${percent(data.policy.reject_min)}`;
    $("#reviewCount").textContent = String(data.pending_reviews);
    $("#evalSamples").textContent = `${data.evaluation.samples} images`;
    $("#evalCoverage").textContent = percent(data.evaluation.auto_action_coverage);
    $("#evalAccuracy").textContent = percent(data.evaluation.auto_action_accuracy);
    $("#evalReview").textContent = percent(data.evaluation.review_rate);
    $("#boundaryText").textContent = "Held-out station results with policy-driven PASS, HOLD and REJECT routing.";
    renderFixtures(data.fixtures);
    if (data.fixtures.length) {
      const initial = data.fixtures.find((fixture) => fixture.id === "defective-color_016") || data.fixtures[0];
      selectFixture(initial);
      await runInspection();
    }
  } catch (error) {
    $("#systemState").className = "system-state failed";
    $("#systemState strong").textContent = "unavailable";
    toast(error.message, true);
  }
}

start();
