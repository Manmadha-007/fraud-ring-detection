/** @param {string} selector */
function element(selector) {
  const node = document.querySelector(selector);
  if (!(node instanceof HTMLElement)) throw new Error("Missing workspace element " + selector);
  return node;
}

const state = element("#state");
const summary = element("#summary");
const detail = element("#detail");
const retry = element("#retry");
if (!(retry instanceof HTMLButtonElement)) throw new Error("Missing connection button");

/** @param {unknown} data */
function isHealth(data) {
  return (
    typeof data === "object" &&
    data !== null &&
    "status" in data &&
    data.status === "ok" &&
    "scope" in data &&
    data.scope === "synthetic" &&
    Object.keys(data).length === 2
  );
}

const api = document.querySelector('meta[name="ring-api"]')?.getAttribute("content") ?? "";

async function checkConnection() {
  retry.setAttribute("disabled", "");
  state.dataset.kind = "pending";
  summary.textContent = "Checking connection…";
  detail.textContent = api
    ? "Starting the review service. This can take about a minute."
    : "Contacting the local review service.";
  try {
    const response = await fetch(api + "/v1/health", {
      cache: "no-store",
      signal: AbortSignal.timeout(api ? 90000 : 5000),
      redirect: "error",
    });
    if (!response.ok || !isHealth(await response.json())) {
      throw new Error("Invalid health response");
    }
    state.dataset.kind = "connected";
    summary.textContent = "Connected";
    detail.textContent =
      "No investigation is open. Detection is not available in this build. Explore the illustrated path to see how transfers connect.";
    element("#retryLabel").textContent = "Check again";
  } catch {
    state.dataset.kind = "error";
    summary.textContent = "Connection unavailable";
    detail.textContent =
      "Try again when the review service is available. The illustration remains available.";
    element("#retryLabel").textContent = "Retry connection";
  } finally {
    retry.removeAttribute("disabled");
  }
}

if (document.querySelector('meta[name="ring-preview"]')) {
  element("#home").hidden = false;
  summary.textContent = "Illustration preview";
  detail.textContent = "This preview has no API connection. Explore the example transfers below.";
  retry.hidden = true;
} else {
  retry.addEventListener("click", checkConnection);
  void checkConnection();
}
