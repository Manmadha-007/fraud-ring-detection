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

async function checkConnection() {
  retry.setAttribute("disabled", "");
  state.dataset.kind = "pending";
  summary.textContent = "Checking connection…";
  detail.textContent = "Contacting the local review service.";
  try {
    const response = await fetch("/v1/health", {
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
      redirect: "error",
    });
    if (!response.ok || !isHealth(await response.json())) {
      throw new Error("Invalid health response");
    }
    state.dataset.kind = "connected";
    summary.textContent = "Connected";
    detail.textContent =
      "No investigation is open. Detection is not available in this build. Explore the illustrated path to see how transfers connect.";
    retry.textContent = "Check again";
  } catch {
    state.dataset.kind = "error";
    summary.textContent = "Connection unavailable";
    detail.textContent =
      "Check that the local review service is running, then try again. The illustration remains available.";
    retry.textContent = "Retry connection";
  } finally {
    retry.removeAttribute("disabled");
  }
}

retry.addEventListener("click", checkConnection);
void checkConnection();
