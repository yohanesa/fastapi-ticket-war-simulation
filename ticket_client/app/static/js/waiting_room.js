const statusEl = document.getElementById("status");
const positionEl = document.getElementById("position");
const detailEl = document.getElementById("detail");
let source = null,
  claiming = false;

async function joinQueue() {
  if (source) source.close();
  claiming = false;
  statusEl.textContent = "Joining shared FIFO queue…";
  positionEl.textContent = "—";
  const joined = await fetch("/api/join", { method: "POST" });
  if (!joined.ok) {
    statusEl.textContent = "Could not join queue";
    return;
  }
  source = new EventSource("/api/events");
  source.addEventListener("queue_update", async (event) => {
    const state = JSON.parse(event.data);
    console.log("queue_update ", state);
    if (state.status === "WAITING") {
      statusEl.textContent = "Waiting in shared FIFO queue";
      positionEl.textContent = `#${state.position}`;
      detailEl.textContent = "Position is assigned by the server.";
    } else if (state.status === "ADMITTED" && !claiming) {
      claiming = true;
      source.close();
      statusEl.textContent = "Your turn — claiming admission";
      positionEl.textContent = "GO";
      detailEl.textContent = `Claim window: ${state.claim_seconds_remaining}s`;
      const response = await fetch("/api/claim", { method: "POST" });
      if (!response.ok) {
        const error = await response.json();
        statusEl.textContent = "Claim failed";
        detailEl.textContent = error.detail || "Please retry";
        claiming = false;
        return;
      }
      window.location.assign("/checkout");
    } else if (state.status === "TOKEN_ISSUED") {
      statusEl.textContent = "Admission active";
      positionEl.textContent = "✓";
      detailEl.textContent = `Checkout token expires in ${state.checkout_seconds_remaining}s`;
    } else if (state.status === "EXPIRED") {
      statusEl.textContent = "Admission expired";
      positionEl.textContent = "×";
    }
  });
  source.onerror = () => {
    statusEl.textContent = "Connection interrupted — EventSource may retry";
  };
}
document.getElementById("newQueue").addEventListener("click", joinQueue);
joinQueue();
