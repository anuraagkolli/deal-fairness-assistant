// apps/extension/src/overlay.ts
(function () {
  const panelId = "dfa-overlay-panel";

  function ensurePanel() {
    if (document.getElementById(panelId)) return;
    const host = document.createElement("div");
    host.id = panelId;
    host.style.position = "fixed";
    host.style.right = "16px";
    host.style.bottom = "16px";
    host.style.zIndex = "999999";
    host.style.fontFamily = "Inter, system-ui, -apple-system, Segoe UI, Roboto, Arial, sans-serif";
    document.body.appendChild(host);

    const shadow = host.attachShadow({ mode: "open" });
    const wrap = document.createElement("div");
    wrap.style.minWidth = "280px";
    wrap.style.maxWidth = "360px";
    wrap.style.background = "rgba(15, 17, 23, 0.95)";
    wrap.style.color = "white";
    wrap.style.borderRadius = "14px";
    wrap.style.boxShadow = "0 10px 30px rgba(0,0,0,0.35)";
    wrap.style.padding = "14px";
    wrap.style.border = "1px solid rgba(255,255,255,0.08)";
    wrap.style.backdropFilter = "blur(10px)";
    shadow.appendChild(wrap);

    const header = document.createElement("div");
    header.textContent = "Deal Fairness";
    header.style.fontWeight = "700";
    header.style.fontSize = "14px";
    header.style.marginBottom = "8px";
    wrap.appendChild(header);

    const score = document.createElement("div");
    score.id = "dfa-score";
    score.style.fontSize = "28px";
    score.style.fontWeight = "800";
    score.style.marginBottom = "6px";
    wrap.appendChild(score);

    const explain = document.createElement("div");
    explain.id = "dfa-explain";
    explain.style.fontSize = "12px";
    explain.style.opacity = "0.9";
    explain.style.marginBottom = "10px";
    wrap.appendChild(explain);

    // Details toggle button
    const detailsToggle = document.createElement("button");
    detailsToggle.id = "dfa-details-toggle";
    detailsToggle.textContent = "Why this score?";
    detailsToggle.style.background = "rgba(255,255,255,0.1)";
    detailsToggle.style.border = "1px solid rgba(255,255,255,0.2)";
    detailsToggle.style.color = "white";
    detailsToggle.style.padding = "6px 12px";
    detailsToggle.style.borderRadius = "6px";
    detailsToggle.style.fontSize = "11px";
    detailsToggle.style.cursor = "pointer";
    detailsToggle.style.marginBottom = "10px";
    detailsToggle.style.transition = "all 0.2s ease";
    wrap.appendChild(detailsToggle);

    // Details panel (initially hidden)
    const detailsPanel = document.createElement("div");
    detailsPanel.id = "dfa-details";
    detailsPanel.style.display = "none";
    detailsPanel.style.fontSize = "11px";
    detailsPanel.style.opacity = "0.9";
    detailsPanel.style.marginBottom = "10px";
    detailsPanel.style.padding = "8px";
    detailsPanel.style.background = "rgba(255,255,255,0.05)";
    detailsPanel.style.borderRadius = "6px";
    detailsPanel.style.border = "1px solid rgba(255,255,255,0.1)";
    wrap.appendChild(detailsPanel);

    // Price trend sparkline container
    const trendContainer = document.createElement("div");
    trendContainer.id = "dfa-trend";
    trendContainer.style.marginBottom = "8px";
    detailsPanel.appendChild(trendContainer);

    // Comp details
    const compDetails = document.createElement("div");
    compDetails.id = "dfa-comp-details";
    compDetails.style.marginBottom = "8px";
    detailsPanel.appendChild(compDetails);

    // Policy section
    const policySection = document.createElement("div");
    policySection.id = "dfa-policy";
    policySection.style.marginBottom = "8px";
    detailsPanel.appendChild(policySection);

    const alts = document.createElement("div");
    alts.id = "dfa-alts";
    alts.style.display = "grid";
    alts.style.gap = "6px";
    wrap.appendChild(alts);

    const footer = document.createElement("div");
    footer.style.marginTop = "10px";
    footer.style.fontSize = "11px";
    footer.style.opacity = "0.8";
    footer.textContent = "Prototype — verify policies on merchant site.";
    wrap.appendChild(footer);

    // Toggle details panel
    let detailsExpanded = false;
    detailsToggle.addEventListener("click", () => {
      detailsExpanded = !detailsExpanded;
      detailsPanel.style.display = detailsExpanded ? "block" : "none";
      detailsToggle.textContent = detailsExpanded ? "Hide details" : "Why this score?";
      detailsToggle.style.background = detailsExpanded ? "rgba(255,255,255,0.2)" : "rgba(255,255,255,0.1)";
    });

    const dragHandle = document.createElement("div");
    dragHandle.style.position = "absolute";
    dragHandle.style.top = "0";
    dragHandle.style.right = "0";
    dragHandle.style.width = "16px";
    dragHandle.style.height = "16px";
    dragHandle.style.cursor = "grab";
    dragHandle.style.background = "rgba(255,255,255,0.1)";
    dragHandle.style.borderRadius = "0 14px 0 6px";
    shadow.appendChild(dragHandle);

    // Simple drag
    let dragging = false, sx = 0, sy = 0, ox = 0, oy = 0;
    dragHandle.addEventListener("mousedown", (e) => {
      dragging = true; sx = e.clientX; sy = e.clientY;
      const rect = host.getBoundingClientRect(); ox = rect.right; oy = rect.bottom;
      e.preventDefault();
    });
    window.addEventListener("mousemove", (e) => {
      if (!dragging) return;
      const dx = e.clientX - sx; const dy = e.clientY - sy;
      host.style.right = Math.max(8, (window.innerWidth - ox) - dx) + "px";
      host.style.bottom = Math.max(8, (window.innerHeight - oy) - dy) + "px";
    });
    window.addEventListener("mouseup", () => dragging = false);
  }

  function createSparkline(prices: number[], width = 60, height = 20): string {
    if (prices.length < 2) return "";
    
    const min = Math.min(...prices);
    const max = Math.max(...prices);
    const range = max - min || 1;
    
    const points = prices.map((price, i) => {
      const x = (i / (prices.length - 1)) * width;
      const y = height - ((price - min) / range) * height;
      return `${x},${y}`;
    }).join(" ");
    
    return `<svg width="${width}" height="${height}" style="display: block;">
      <polyline points="${points}" fill="none" stroke="#60a5fa" stroke-width="1.5"/>
    </svg>`;
  }

  function setData(data: any) {
    const host = document.getElementById(panelId);
    if (!host) return;
    const shadow = (host as any).shadowRoot as ShadowRoot;
    const score = shadow.getElementById("dfa-score")!;
    const explain = shadow.getElementById("dfa-explain")!;
    const alts = shadow.getElementById("dfa-alts")!;
    const detailsPanel = shadow.getElementById("dfa-details")!;
    const trendContainer = shadow.getElementById("dfa-trend")!;
    const compDetails = shadow.getElementById("dfa-comp-details")!;
    const policySection = shadow.getElementById("dfa-policy")!;

    const s = data?.fairness?.score ?? 50;
    score.textContent = `${s}/100`;
    score.style.color = s >= 80 ? "#22c55e" : s >= 60 ? "#f59e0b" : "#ef4444";

    const exp = data?.fairness?.explain;
    if (exp) {
      explain.textContent = `vs min: $${(exp.p_min/100).toFixed(0)}, median: $${(exp.p_median/100).toFixed(0)}; over min: ${exp.over_min_pct}%`;
    }

    // Details panel content
    if (exp) {
      // Comp details
      compDetails.innerHTML = `
        <div style="margin-bottom: 4px;"><strong>Comparison Details:</strong></div>
        <div>• Min price: $${(exp.p_min/100).toFixed(2)}</div>
        <div>• Median price: $${(exp.p_median/100).toFixed(2)}</div>
        <div>• Over min: ${exp.over_min_pct}%</div>
        <div>• Over median: ${exp.over_median_pct}%</div>
        <div>• Comp count: ${exp.comp_count || 'N/A'}</div>
      `;

      // Price trend (mock data for now)
      const mockTrend = [exp.p_min, exp.p_median, exp.effective_price].filter(p => p);
      if (mockTrend.length > 1) {
        trendContainer.innerHTML = `
          <div style="margin-bottom: 4px;"><strong>Price Trend:</strong></div>
          ${createSparkline(mockTrend)}
        `;
      }
    }

    // Policy section
    if (data?.policy && data.policy.length > 0) {
      policySection.innerHTML = `
        <div style="margin-bottom: 4px;"><strong>Policy Summary:</strong></div>
        ${data.policy.map((p: string) => `<div>• ${p}</div>`).join('')}
      `;
    }

    alts.innerHTML = "";
    for (const a of (data?.alternatives || []).slice(0,3)) {
      const link = document.createElement("a");
      link.href = a.url;
      link.textContent = `${a.merchant}: $${(a.priceCents/100).toFixed(0)}`;
      link.target = "_blank";
      link.style.color = "#60a5fa";
      link.style.textDecoration = "none";
      link.style.fontSize = "12px";
      link.style.display = "block";
      link.style.padding = "2px 0";
      alts.appendChild(link);
    }
  }

  window.addEventListener("DFA_DATA" as any, (e: any) => {
    try {
      console.log("DFA: Overlay received DFA_DATA event", e.detail);
      ensurePanel();
      setData(e.detail);
      console.log("DFA: Overlay panel created and data set");
    } catch (error) {
      console.error("DFA: Error in overlay", error);
    }
  }, { once: false });
})();
