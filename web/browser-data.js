(() => {
  let data;
  let pendingReviews = 0;
  async function load() {
    if (!data) data = await (await fetch("./data.json")).json();
    return data;
  }
  const clone = (value) => structuredClone(value);
  window.GAUGE_BROWSER_API = async (path, options = {}) => {
    const current = await load();
    await new Promise((resolve) => setTimeout(resolve, 90));
    if (path === "/api/state") {
      const state = clone(current.state);
      state.pending_reviews = pendingReviews;
      return state;
    }
    if (path === "/api/inspect" && options.method === "POST") {
      const payload = JSON.parse(options.body || "{}");
      if (payload.simulate_failure) {
        const error = new Error("Injected model-load fault; clear the fault and retry the same inspection");
        error.code = "MODEL_UNAVAILABLE";
        error.retriable = true;
        throw error;
      }
      const result = clone(current.runs[payload.fixture_id]);
      if (!result) throw new Error("Inspection fixture not found");
      if (result.review_required) pendingReviews += 1;
      return result;
    }
    if (path === "/api/reviews" && options.method === "POST") {
      const payload = JSON.parse(options.body || "{}");
      pendingReviews = Math.max(0, pendingReviews - 1);
      return { item: { inspection_id: payload.inspection_id, disposition: payload.disposition, status: "resolved" } };
    }
    throw new Error(`Unknown browser-workspace route: ${path}`);
  };
})();
