// apps/extension/src/content.ts
const API_URL = (window as any).__DFA_API__ || "http://localhost:8000";
const API_KEY = "dev-key-change-me";

function injectButton() {
  // Only show button on eBay product pages, not homepage or category pages
  const isProductPage = location.href.includes('/itm/') || location.href.includes('/p/');
  if (!isProductPage) {
    console.log("Deal Judge: Not on a product page, skipping button injection");
    return;
  }

  const btn = document.createElement("button");
  btn.textContent = "Check deal";
  Object.assign(btn.style, {
    position: "fixed", right: "16px", bottom: "16px", zIndex: "999999",
    padding: "10px 14px", borderRadius: "999px", border: "none",
    background: "#111827", color: "white", fontWeight: "600", cursor: "pointer",
    boxShadow: "0 8px 20px rgba(0,0,0,0.35)", fontSize: "14px"
  });
  btn.addEventListener("click", async () => {
    btn.disabled = true; btn.textContent = "Checking…";
    try {
      // Get more HTML content and ensure we capture the product area
      const html = document.documentElement.innerHTML.slice(0, 300000); // Increased from 150k
      console.log("Deal Judge: Sending HTML length:", html.length);
      console.log("Deal Judge: Current URL:", location.href);
      
      const body = {
        pageUrl: location.href,
        pageHtml: html
      };
      const resp = await fetch(`${API_URL}/judge`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "x-api-key": API_KEY },
        body: JSON.stringify(body)
      });
      const data = await resp.json();
      console.log("Deal Judge: Received response:", data);
      showOverlay(data);
    } catch (e) { 
      console.warn("Deal Judge error", e);
      showErrorOverlay("Failed to analyze deal. Please try again.");
    }
    finally { btn.disabled = false; btn.textContent = "Check deal"; }
  });
  document.documentElement.appendChild(btn);
}

function showOverlay(data: any) {
  const host = document.createElement("div");
  host.id = "deal-judge-overlay";
  host.style.position = "fixed"; host.style.right = "16px"; host.style.bottom = "64px";
  host.style.zIndex = "999999";
  const shadow = host.attachShadow({ mode: "open" });

  const wrap = document.createElement("div");
  wrap.style.minWidth = "320px"; wrap.style.maxWidth = "400px";
  wrap.style.background = "rgba(15,17,23,0.96)"; wrap.style.color = "white";
  wrap.style.borderRadius = "14px"; wrap.style.padding = "16px";
  wrap.style.boxShadow = "0 10px 30px rgba(0,0,0,0.35)";
  shadow.appendChild(wrap);

  const row = document.createElement("div");
  row.style.display = "flex"; row.style.justifyContent = "space-between"; row.style.alignItems = "center";
  const title = document.createElement("div"); title.textContent = "Deal Judge";
  title.style.fontWeight = "700"; title.style.fontSize = "16px";
  
  const buttonRow = document.createElement("div");
  buttonRow.style.display = "flex"; buttonRow.style.gap = "8px";
  
  const refreshBtn = document.createElement("button");
  refreshBtn.textContent = "🔄";
  refreshBtn.title = "Refresh analysis";
  Object.assign(refreshBtn.style, { 
    background: "rgba(255,255,255,0.1)", color: "#fff", border: "none", 
    cursor: "pointer", fontSize: "14px", padding: "4px 8px", borderRadius: "6px"
  });
  refreshBtn.onclick = () => {
    host.remove();
    // Trigger a new analysis by clicking the main button
    setTimeout(() => {
      const checkBtn = document.querySelector('button[style*="position: fixed"]') as HTMLButtonElement;
      if (checkBtn) {
        checkBtn.click();
      }
    }, 100);
  };
  
  const close = document.createElement("button"); close.textContent = "×";
  Object.assign(close.style, { background:"transparent", color:"#fff", border:"none", cursor:"pointer", fontSize:"18px", padding: "4px 8px" });
  close.onclick = () => host.remove();
  
  buttonRow.appendChild(refreshBtn);
  buttonRow.appendChild(close);
  row.appendChild(title); row.appendChild(buttonRow);
  wrap.appendChild(row);

  const verdict = (data?.verdict || "FAIR").toUpperCase();
  const badge = document.createElement("div");
  badge.textContent = verdict;
  badge.style.fontSize = "24px"; badge.style.fontWeight = "800"; badge.style.margin = "12px 0";
  badge.style.color = verdict === "GOOD" ? "#22c55e" : verdict === "FAIR" ? "#f59e0b" : "#ef4444";
  wrap.appendChild(badge);

  const ul = document.createElement("ul");
  ul.style.margin = "0"; ul.style.paddingLeft = "16px";
  (data?.rationale_bullets || []).slice(0,4).forEach((t: string) => {
    const li = document.createElement("li");
    li.textContent = t; li.style.fontSize = "13px"; li.style.opacity = "0.9"; li.style.marginBottom = "4px";
    ul.appendChild(li);
  });
  wrap.appendChild(ul);

  const st = data?.stats;
  if (st) {
    const stats = document.createElement("div");
    stats.style.fontSize = "12px"; stats.style.opacity = "0.85"; stats.style.marginTop = "12px";
    stats.style.padding = "8px"; stats.style.background = "rgba(255,255,255,0.05)"; stats.style.borderRadius = "6px";
    const fmt = (c:number) => "$" + (c/100).toFixed(0);
    stats.innerHTML = `
      <div style="margin-bottom: 4px;"><strong>Price Analysis:</strong></div>
      <div>Your price: ${fmt(st.effective_price)}</div>
      <div>Market min: ${fmt(st.comp_min)}</div>
      <div>Market median: ${fmt(st.comp_median)}</div>
      <div>Based on ${st.comp_count} comparisons</div>
    `;
    wrap.appendChild(stats);
  }

  document.documentElement.appendChild(host);
}

function showErrorOverlay(message: string) {
  const host = document.createElement("div");
  host.id = "deal-judge-error";
  host.style.position = "fixed"; host.style.right = "16px"; host.style.bottom = "64px";
  host.style.zIndex = "999999";
  const shadow = host.attachShadow({ mode: "open" });

  const wrap = document.createElement("div");
  wrap.style.minWidth = "280px"; wrap.style.maxWidth = "360px";
  wrap.style.background = "rgba(239,68,68,0.95)"; wrap.style.color = "white";
  wrap.style.borderRadius = "14px"; wrap.style.padding = "16px";
  wrap.style.boxShadow = "0 10px 30px rgba(0,0,0,0.35)";
  shadow.appendChild(wrap);

  const row = document.createElement("div");
  row.style.display = "flex"; row.style.justifyContent = "space-between"; row.style.alignItems = "center";
  const title = document.createElement("div"); title.textContent = "Deal Judge Error";
  title.style.fontWeight = "700"; title.style.fontSize = "14px";
  const close = document.createElement("button"); close.textContent = "×";
  Object.assign(close.style, { background:"transparent", color:"#fff", border:"none", cursor:"pointer", fontSize:"16px" });
  close.onclick = () => host.remove();
  row.appendChild(title); row.appendChild(close);
  wrap.appendChild(row);

  const messageDiv = document.createElement("div");
  messageDiv.textContent = message;
  messageDiv.style.fontSize = "12px"; messageDiv.style.opacity = "0.9"; messageDiv.style.marginTop = "8px";
  wrap.appendChild(messageDiv);

  document.documentElement.appendChild(host);
  
  // Auto-remove after 5 seconds
  setTimeout(() => host.remove(), 5000);
}

injectButton();
