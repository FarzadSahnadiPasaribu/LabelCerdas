/* LabelCerdas Interactive Result Viewer & Summary Copy (Step I3: A5 & A8).
 * Pure vanilla JS, zero external network requests, strict textContent & SVG namespace DOM.
 */
(function (global) {
  "use strict";

  if (typeof document === "undefined") return;
  const SVG_NS = "http://www.w3.org/2000/svg";
  const $all = (el, sel) => Array.from(el.querySelectorAll(sel));
  const mk = (tag, cls, txt) => {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (txt !== undefined) el.textContent = txt;
    return el;
  };

  function mountAll() {
    $all(document, "[data-lc-viewer]").forEach(mountViewer);
    $all(document, "[data-lc-copy-btn]").forEach(mountCopyButton);
  }

  function mountCopyButton(btn) {
    if (btn.dataset.lcBound === "1") return;
    btn.dataset.lcBound = "1";
    btn.addEventListener("click", () => {
      const summary = btn.dataset.lcSummary || "";
      const statusId = btn.dataset.lcCopyStatus || "";
      const statusEl = statusId ? document.getElementById(statusId) : null;
      const done = () => {
        if (statusEl) {
          statusEl.hidden = false;
          statusEl.textContent = "Ringkasan tersalin ke papan klip.";
        }
      };
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(summary).then(done).catch(() => fallbackCopy(summary, done));
      } else {
        fallbackCopy(summary, done);
      }
    });
  }

  function fallbackCopy(text, onDone) {
    const ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); } catch (_) {}
    document.body.removeChild(ta);
    onDone();
  }

  function mountViewer(root) {
    if (root.dataset.lcMounted === "1") return;
    root.dataset.lcMounted = "1";

    let data;
    try {
      data = JSON.parse(root.dataset.lcViewer || "{}");
    } catch (_) {
      return;
    }
    if (!data || !data.findings) return;

    const reduceMotion = Boolean(global.matchMedia && global.matchMedia("(prefers-reduced-motion: reduce)").matches);
    const stageWrap = root.querySelector(".lc-v-canvas-wrap");
    const transformBox = root.querySelector(".lc-v-transform");
    const baseImg = root.querySelector(".lc-v-img");
    const svgHost = root.querySelector(".lc-v-svg-host");
    const drawer = root.querySelector(".lc-v-drawer");
    const chips = $all(root, "[data-v-chip]");
    const rows = $all(root, "[data-v-row]");
    const layerBtns = $all(root, "[data-v-layer]");
    const zoomInBtn = root.querySelector("[data-v-zoom='in']");
    const zoomOutBtn = root.querySelector("[data-v-zoom='out']");
    const zoomResetBtn = root.querySelector("[data-v-zoom='reset']");
    const zoomReadout = root.querySelector("[data-v-zoom-label]");
    const prevBtn = root.querySelector("[data-v-nav='prev']");
    const nextBtn = root.querySelector("[data-v-nav='next']");
    const navCounter = root.querySelector("[data-v-counter]");

    if (baseImg && data.cleanImageUri) {
      baseImg.src = data.cleanImageUri;
    }

    const imgW = Number(data.width || 800);
    const imgH = Number(data.height || 400);
    const findings = data.findings || [];
    const ocrBoxes = data.ocrBoxes || [];

    const state = {
      activeIdx: findings.length > 0 ? 0 : -1,
      activeCat: findings.length > 0 ? findings[0].category : null,
      layer: "allergens",
      scale: 1.0,
      tx: 0.0,
      ty: 0.0
    };

    const svg = document.createElementNS(SVG_NS, "svg");
    svg.setAttribute("viewBox", `0 0 ${imgW} ${imgH}`);
    svg.setAttribute("class", "lc-v-svg");
    svg.setAttribute("aria-label", "Kotak penanda interaktif pada foto label");
    if (svgHost) {
      svgHost.textContent = "";
      svgHost.appendChild(svg);
    }

    function applyTransform() {
      if (!transformBox) return;
      transformBox.style.transform = `translate(${state.tx.toFixed(1)}px, ${state.ty.toFixed(1)}px) scale(${state.scale.toFixed(3)})`;
      if (zoomReadout) zoomReadout.textContent = `${Math.round(state.scale * 100)}%`;
    }

    function setZoom(nextScale, centerOnBox) {
      state.scale = Math.min(3.5, Math.max(1.0, nextScale));
      if (state.scale <= 1.01) {
        state.scale = 1.0;
        state.tx = 0;
        state.ty = 0;
      } else if (centerOnBox && stageWrap) {
        const rect = stageWrap.getBoundingClientRect();
        const cx = (centerOnBox[0][0] + centerOnBox[2][0]) / 2 / imgW;
        const cy = (centerOnBox[0][1] + centerOnBox[2][1]) / 2 / imgH;
        const targetX = (0.5 - cx) * rect.width * state.scale;
        const targetY = (0.5 - cy) * rect.height * state.scale;
        const maxPanX = (rect.width * (state.scale - 1)) / 2;
        const maxPanY = (rect.height * (state.scale - 1)) / 2;
        state.tx = Math.max(-maxPanX, Math.min(maxPanX, targetX));
        state.ty = Math.max(-maxPanY, Math.min(maxPanY, targetY));
      }
      applyTransform();
    }

    function drawOverlay() {
      while (svg.firstChild) svg.removeChild(svg.firstChild);

      if (state.layer === "all") {
        ocrBoxes.forEach((ob) => {
          if (!ob.box || ob.box.length < 3) return;
          const poly = document.createElementNS(SVG_NS, "polygon");
          poly.setAttribute("points", ob.box.map((p) => `${p[0]},${p[1]}`).join(" "));
          poly.setAttribute("fill", "rgba(35, 64, 199, 0.06)");
          poly.setAttribute("stroke", "#2340C7");
          poly.setAttribute("stroke-width", "1.6");
          poly.setAttribute("stroke-dasharray", "4 3");
          const title = document.createElementNS(SVG_NS, "title");
          title.textContent = `OCR (${ob.confPct}): ${ob.text}`;
          poly.appendChild(title);
          svg.appendChild(poly);
        });
      }

      findings.forEach((f, idx) => {
        if (!f.box || f.box.length < 3) return;
        const isSelected = idx === state.activeIdx || (state.activeCat && f.category === state.activeCat && state.activeIdx === -1);
        const isDet = f.tier === "DETECTED";
        const g = document.createElementNS(SVG_NS, "g");
        g.setAttribute("class", "lc-v-box-group");
        g.setAttribute("tabindex", "0");
        g.setAttribute("role", "button");
        g.setAttribute("aria-label", `${f.catDisplay}: ${f.matchedText} (${f.tierLabel})`);
        g.setAttribute("aria-pressed", idx === state.activeIdx ? "true" : "false");

        const poly = document.createElementNS(SVG_NS, "polygon");
        poly.setAttribute("points", f.box.map((p) => `${p[0]},${p[1]}`).join(" "));
        poly.setAttribute(
          "fill",
          isSelected
            ? (isDet ? "rgba(179, 38, 26, 0.28)" : "rgba(255, 210, 63, 0.38)")
            : (isDet ? "rgba(179, 38, 26, 0.12)" : "rgba(255, 210, 63, 0.18)")
        );
        poly.setAttribute("stroke", isDet ? "#B3261A" : "#7A4F00");
        poly.setAttribute("stroke-width", isSelected ? "4" : "2.4");
        if (!isDet) poly.setAttribute("stroke-dasharray", "7 4");
        g.appendChild(poly);

        if (isSelected) {
          const halo = document.createElementNS(SVG_NS, "polygon");
          halo.setAttribute("points", f.box.map((p) => `${p[0]},${p[1]}`).join(" "));
          halo.setAttribute("fill", "none");
          halo.setAttribute("stroke", "#2340C7");
          halo.setAttribute("stroke-width", "2");
          g.appendChild(halo);
        }

        g.addEventListener("click", (ev) => {
          ev.stopPropagation();
          selectFinding(idx, false);
        });
        g.addEventListener("keydown", (ev) => {
          if (ev.key === "Enter" || ev.key === " ") {
            ev.preventDefault();
            selectFinding(idx, false);
          }
        });
        svg.appendChild(g);
      });
    }

    function renderDrawer() {
      if (!drawer) return;
      drawer.textContent = "";
      if (!findings.length) {
        drawer.appendChild(
          mk("p", "lc-v-drawer-empty", "Tidak ada kotak temuan alergen pada foto ini. Anda tetap dapat mengaktifkan lapisan “Semua kotak teks OCR” untuk memeriksa pembacaan teks.")
        );
        if (navCounter) navCounter.textContent = "0 / 0";
        return;
      }

      const f = findings[Math.max(0, state.activeIdx)];
      if (navCounter) navCounter.textContent = `${state.activeIdx + 1} / ${findings.length}`;

      const top = mk("div", "lc-v-drawer-head");
      const badgeCls = f.tier === "DETECTED" ? "lc-badge lc-badge-detected" : "lc-badge lc-badge-review";
      const titleSpan = mk("strong", "lc-v-drawer-title", f.catDisplay);
      const badgeSpan = mk("span", badgeCls, f.tierLabel);
      top.append(titleSpan, badgeSpan);
      drawer.appendChild(top);

      const grid = mk("dl", "lc-v-drawer-grid");
      const pairs = [
        ["Kata terbaca", f.matchedText, true],
        ["Istilah kamus", f.lexiconTerm, true],
        ["Kemiripan", f.similarityLabel, false],
        ["Jenis kecocokan", f.methodLabel, false],
        ["Pernyataan label", f.statementLabel, false],
        ["Keyakinan OCR", f.ocrConfLabel, false]
      ];
      pairs.forEach(([dtTxt, ddTxt, isMono]) => {
        const cell = mk("div", "lc-v-drawer-cell");
        cell.appendChild(mk("dt", "", dtTxt));
        const dd = mk("dd", "");
        if (isMono) dd.appendChild(mk("code", "lc-code", ddTxt));
        else dd.textContent = ddTxt;
        cell.appendChild(dd);
        grid.appendChild(cell);
      });
      drawer.appendChild(grid);
    }

    function syncSelectionUI() {
      const cat = state.activeIdx >= 0 && findings[state.activeIdx]
        ? findings[state.activeIdx].category
        : state.activeCat;

      chips.forEach((c) => {
        const on = Boolean(cat && c.dataset.vChip === cat);
        c.classList.toggle("is-active", on);
        c.setAttribute("aria-pressed", on ? "true" : "false");
      });
      rows.forEach((r) => {
        const on = Boolean(cat && r.dataset.vRow === cat);
        r.classList.toggle("is-active", on);
      });
      drawOverlay();
      renderDrawer();
    }

    function selectFinding(idx, zoomToBox) {
      if (!findings.length) return;
      state.activeIdx = (idx + findings.length) % findings.length;
      const f = findings[state.activeIdx];
      state.activeCat = f.category;
      if (zoomToBox && f.box && f.box.length >= 3 && !reduceMotion) {
        setZoom(Math.max(state.scale, 1.35), f.box);
      }
      syncSelectionUI();
    }

    function selectCategory(catKey) {
      const idx = findings.findIndex((f) => f.category === catKey);
      if (idx !== -1) {
        selectFinding(idx, true);
      } else {
        state.activeCat = catKey;
        syncSelectionUI();
      }
    }

    chips.forEach((chip, cIdx) => {
      chip.addEventListener("click", () => selectCategory(chip.dataset.vChip || ""));
      chip.addEventListener("keydown", (ev) => {
        if (ev.key === "ArrowRight") {
          ev.preventDefault();
          const nxt = chips[(cIdx + 1) % chips.length];
          nxt.focus();
          selectCategory(nxt.dataset.vChip || "");
        } else if (ev.key === "ArrowLeft") {
          ev.preventDefault();
          const prv = chips[(cIdx - 1 + chips.length) % chips.length];
          prv.focus();
          selectCategory(prv.dataset.vChip || "");
        }
      });
    });

    rows.forEach((row) => {
      if (!row.dataset.vHasEv) return;
      row.tabIndex = 0;
      row.addEventListener("click", () => selectCategory(row.dataset.vRow || ""));
      row.addEventListener("keydown", (ev) => {
        if (ev.key === "Enter" || ev.key === " ") {
          ev.preventDefault();
          selectCategory(row.dataset.vRow || "");
        }
      });
    });

    layerBtns.forEach((btn) => {
      btn.addEventListener("click", () => {
        state.layer = btn.dataset.vLayer || "allergens";
        layerBtns.forEach((b) => {
          const on = b === btn;
          b.classList.toggle("is-active", on);
          b.setAttribute("aria-pressed", on ? "true" : "false");
        });
        drawOverlay();
      });
    });

    if (zoomInBtn) zoomInBtn.addEventListener("click", () => setZoom(state.scale + 0.35, findings[state.activeIdx] && findings[state.activeIdx].box));
    if (zoomOutBtn) zoomOutBtn.addEventListener("click", () => setZoom(state.scale - 0.35, null));
    if (zoomResetBtn) zoomResetBtn.addEventListener("click", () => setZoom(1.0, null));
    if (prevBtn) prevBtn.addEventListener("click", () => selectFinding(state.activeIdx - 1, true));
    if (nextBtn) nextBtn.addEventListener("click", () => selectFinding(state.activeIdx + 1, true));

    if (stageWrap) {
      stageWrap.addEventListener("keydown", (ev) => {
        if (ev.key === "+" || ev.key === "=") { ev.preventDefault(); setZoom(state.scale + 0.35, null); }
        else if (ev.key === "-") { ev.preventDefault(); setZoom(state.scale - 0.35, null); }
        else if (ev.key === "0") { ev.preventDefault(); setZoom(1.0, null); }
        else if (ev.key === "ArrowRight") { ev.preventDefault(); selectFinding(state.activeIdx + 1, true); }
        else if (ev.key === "ArrowLeft") { ev.preventDefault(); selectFinding(state.activeIdx - 1, true); }
      });

      let dragging = false;
      let startX = 0;
      let startY = 0;
      let origTx = 0;
      let origTy = 0;

      stageWrap.addEventListener("pointerdown", (ev) => {
        if (state.scale <= 1.01 || ev.target.closest("g.lc-v-box-group")) return;
        dragging = true;
        startX = ev.clientX;
        startY = ev.clientY;
        origTx = state.tx;
        origTy = state.ty;
        stageWrap.setPointerCapture(ev.pointerId);
      });
      stageWrap.addEventListener("pointermove", (ev) => {
        if (!dragging) return;
        const rect = stageWrap.getBoundingClientRect();
        const maxX = (rect.width * (state.scale - 1)) / 2;
        const maxY = (rect.height * (state.scale - 1)) / 2;
        state.tx = Math.max(-maxX, Math.min(maxX, origTx + (ev.clientX - startX)));
        state.ty = Math.max(-maxY, Math.min(maxY, origTy + (ev.clientY - startY)));
        applyTransform();
      });
      const stopDrag = () => { dragging = false; };
      stageWrap.addEventListener("pointerup", stopDrag);
      stageWrap.addEventListener("pointercancel", stopDrag);

      let pinchDist = 0;
      stageWrap.addEventListener("touchstart", (ev) => {
        if (ev.touches.length === 2) {
          const dx = ev.touches[0].clientX - ev.touches[1].clientX;
          const dy = ev.touches[0].clientY - ev.touches[1].clientY;
          pinchDist = Math.hypot(dx, dy);
        }
      }, { passive: true });
      stageWrap.addEventListener("touchmove", (ev) => {
        if (ev.touches.length === 2 && pinchDist > 10) {
          ev.preventDefault();
          const dx = ev.touches[0].clientX - ev.touches[1].clientX;
          const dy = ev.touches[0].clientY - ev.touches[1].clientY;
          const d = Math.hypot(dx, dy);
          setZoom(state.scale * (d / pinchDist), null);
          pinchDist = d;
        }
      }, { passive: false });
    }

    syncSelectionUI();
    applyTransform();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", mountAll);
  else mountAll();
})(typeof globalThis !== "undefined" ? globalThis : window);
