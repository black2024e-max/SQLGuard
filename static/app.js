const $ = (id) => document.getElementById(id);
let busy = false;
async function loadStatus() {
  try { const r = await fetch("/api/status"); const s = await r.json();
    setStatus("sqlmap-status", s.sqlmap_installed, "Installed", "Missing");
    setStatus("docker-status", s.docker_installed, "Installed", "Missing");
    setStatus("dvwa-status", s.dvwa_container, "Running", "Not detected");
  } catch { $("sqlmap-status").textContent = "Unavailable"; $("docker-status").textContent = "Unavailable"; $("dvwa-status").textContent = "Unavailable"; }
}
function setStatus(id, ok, yes, no) { const el = $(id); el.textContent = ok ? yes : no; el.style.color = ok ? "#16865f" : "#c04d58"; }
async function runAction(action, label) {
  if (busy) return; const sid = $("session").value.trim();
  if (!sid) { alert("Paste your DVWA PHPSESSID cookie value first."); $("session").focus(); return; }
  if (!confirm("Run " + label + " against the fixed local DVWA target 127.0.0.1:8080?")) return;
  busy = true; document.querySelectorAll("[data-action]").forEach(b => b.disabled = true);
  $("progress").classList.remove("hidden"); $("output-title").textContent = label;
  $("result-meta").textContent = "SQLMap is running…"; $("output").textContent = "Please wait. The scan is limited by a server-side timeout.";
  try {
    const response = await fetch("/api/scan", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({action:action, session_id:sid})});
    const result = await response.json();
    if (result.ok) { $("result-meta").textContent = result.status + " · " + result.duration + "s · exit code " + result.returncode; $("output").textContent = result.output; }
    else { $("result-meta").textContent = "Test did not complete"; $("output").textContent = result.error || "Unknown error"; }
    loadHistory();
  } catch (e) { $("result-meta").textContent = "Request error"; $("output").textContent = String(e); }
  finally { busy = false; document.querySelectorAll("[data-action]").forEach(b => b.disabled = false); $("progress").classList.add("hidden"); }
}
document.querySelectorAll("[data-action]").forEach(button => button.addEventListener("click", () => runAction(button.dataset.action, button.textContent.trim())));
async function loadHistory() {
  const container = $("history-list");
  try { const r = await fetch("/api/history"); const items = await r.json();
    if (!items.length) { container.innerHTML = '<div class="empty">No scans recorded in this session.</div>'; return; }
    container.replaceChildren(); items.forEach(item => { const row = document.createElement("div"); row.className = "history-row";
      const time = document.createElement("span"); time.textContent = item.time; const status = document.createElement("span");
      status.textContent = item.status; status.className = item.status === "Completed" ? "status-ok" : "status-bad";
      const summary = document.createElement("span"); summary.textContent = item.kind.toUpperCase() + " — " + item.summary; row.append(time, status, summary); container.append(row);
    });
  } catch { container.textContent = "Could not load history."; }
}
$("refresh-history").addEventListener("click", loadHistory);
$("copy-output").addEventListener("click", async () => { try { await navigator.clipboard.writeText($("output").textContent); $("copy-output").textContent = "Copied"; } catch { alert("Clipboard access was blocked by the browser."); } });
loadStatus(); loadHistory();
