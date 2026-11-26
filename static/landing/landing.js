/* LabelCerdas interactive landing script (Step I2: L1-L6, L8, L9).
 * Pure vanilla JS (<= 30 KB raw), zero external requests, zero raw scroll listeners,
 * strict textContent DOM construction, Node-testable similarity & tiering.
 */
(function (global) {
  "use strict";

  const SUB_COST = 0.5;
  const EDIT_COST = 1.0;
  const SUB_PAIRS = new Set([
    "o|0", "0|o", "o|u", "u|o", "c|e", "e|c", "i|l", "l|i",
    "i|1", "1|i", "l|1", "1|l", "s|5", "5|s", "b|8", "8|b",
    "g|9", "9|g", "z|2", "2|z", "n|u", "u|n", "h|b", "b|h",
    "a|o", "o|a"
  ]);
  const MULTI_PAIRS = [["rn", "m"], ["cl", "d"], ["vv", "w"]];
  const SEPARATORS = new Set([",", ";", ":", ".", "(", ")", "[", "]", "/", "&"]);
  const TOKEN_RE = /\d+(?:[.,]\d+)+|[\p{L}\p{N}]+|[,;:.()[\]/&]/gu;
  const TIER_ICONS = {
    DETECTED: "/app/static/icons/status-detected.svg",
    REVIEW: "/app/static/icons/status-review.svg",
    NOT_FOUND: "/app/static/icons/status-not-found.svg"
  };
  const TIER_META = {
    DETECTED: { text: "Terdeteksi", cls: "lp-status-det", card: "is-det", mark: "lp-mark-det" },
    REVIEW: { text: "Perlu dicek", cls: "lp-status-rev", card: "is-rev", mark: "lp-mark-rev" },
    NOT_FOUND: { text: "Tidak ditemukan", cls: "lp-status-nf", card: "is-nf", mark: "lp-mark-nf" }
  };

  function normTerm(raw) {
    if (!raw) return "";
    const matches = String(raw).normalize("NFKC").toLowerCase().match(TOKEN_RE);
    return matches ? matches.filter((t) => !SEPARATORS.has(t)).join(" ") : "";
  }

  function weightedDistance(a, b) {
    const n = a.length;
    const m = b.length;
    const dp = Array.from({ length: n + 1 }, () => new Float64Array(m + 1).fill(Infinity));
    dp[0][0] = 0.0;
    for (let r = 0; r <= n; r++) {
      for (let c = 0; c <= m; c++) {
        const cur = dp[r][c];
        if (cur === Infinity) continue;
        if (r < n && cur + EDIT_COST < dp[r + 1][c]) dp[r + 1][c] = cur + EDIT_COST;
        if (c < m && cur + EDIT_COST < dp[r][c + 1]) dp[r][c + 1] = cur + EDIT_COST;
        if (r < n && c < m) {
          const cost = a[r] === b[c] ? 0.0 : (SUB_PAIRS.has(a[r] + "|" + b[c]) ? SUB_COST : EDIT_COST);
          if (cur + cost < dp[r + 1][c + 1]) dp[r + 1][c + 1] = cur + cost;
        }
        for (const [two, one] of MULTI_PAIRS) {
          if (r + 2 <= n && c < m && a.slice(r, r + 2) === two && b[c] === one) {
            if (cur + SUB_COST < dp[r + 2][c + 1]) dp[r + 2][c + 1] = cur + SUB_COST;
          }
          if (r < n && c + 2 <= m && a[r] === one && b.slice(c, c + 2) === two) {
            if (cur + SUB_COST < dp[r + 1][c + 2]) dp[r + 1][c + 2] = cur + SUB_COST;
          }
        }
      }
    }
    return dp[n][m];
  }

  function weightedSimilarity(a, b) {
    const longest = Math.max(a.length, b.length);
    return longest === 0 ? 1.0 : 1.0 - weightedDistance(a, b) / longest;
  }

  const fmtId = (num, d = 2) => Number(num).toFixed(d).replace(".", ",");

  function sliderThresholds(sliderT, shortLen = 5, ocrConfLow = 0.60) {
    const s = Math.round(Number(sliderT) * 10000) / 10000;
    return {
      t: s,
      tShortWeighted: Math.min(0.98, Math.round((s + 0.05) * 10000) / 10000),
      tHigh: Math.min(0.99, Math.round((s + 0.10) * 10000) / 10000),
      shortLen,
      ocrConfLow
    };
  }

  function classifyDemoSpan(span, glareOn, sliderT, shortLen, ocrConfLow) {
    if (!span || !span.cat) return "NOT_FOUND";
    const cfg = sliderThresholds(sliderT, shortLen, ocrConfLow);
    const amb = Boolean(span.ambiguous);
    if (glareOn && span.has_glare) {
      const term = String(span.glare_lexicon_term || "");
      const sim = Number(span.sim_glare);
      const req = term.length < cfg.shortLen ? cfg.tShortWeighted : cfg.t;
      if (sim + 1e-9 < req) return "NOT_FOUND";
      return amb || Number(span.conf_glare) < cfg.ocrConfLow || sim < cfg.tHigh ? "REVIEW" : "DETECTED";
    }
    return amb || Number(span.conf_clean || 0.95) < cfg.ocrConfLow ? "REVIEW" : "DETECTED";
  }

  function lookupIngredient(rawQuery, lexData) {
    const q = normTerm(rawQuery);
    if (!q || !lexData) return null;
    const th = lexData.thresholds || { t: 0.80, t_short_weighted: 0.85, short_len: 5, fuzzy_min_len: 3 };
    if ((lexData.exclusions || []).includes(q)) {
      return {
        status: "NOT_FOUND",
        badge: "Pengecualian kamus",
        title: `“${q}” tercatat sebagai pengecualian di kamus LabelCerdas (bukan kelompok alergen wajib).`,
        detail: "Bukan berarti produk tanpa risiko lain — tetap baca daftar komposisi lengkap pada kemasan."
      };
    }
    const cats = lexData.categories || [];
    for (const cat of cats) {
      if ((cat.ambiguous || []).includes(q)) {
        const title = q === "lesitin" || q === "lecithin"
          ? `“${q}” bisa berasal dari kedelai atau sumber lain. Perlu dicek pada label.`
          : `“${q}” tergolong istilah ambigu terkait ${cat.display}. Perlu dicek pada label.`;
        return { status: "REVIEW", badge: "Perlu dicek", title, detail: `Kelompok terkait: ${cat.display}.` };
      }
    }
    for (const cat of cats) {
      if ((cat.terms || []).includes(q)) {
        const peers = cat.terms.filter((t) => t !== q).slice(0, 5);
        const extra = cat.note ? ` Catatan: ${cat.note}` : "";
        return {
          status: "DETECTED",
          badge: "Tercatat di kamus",
          title: `“${q}” termasuk kelompok ${cat.display}.`,
          detail: `Nama lain di kelompok ini: ${peers.join(", ")}.${extra}`
        };
      }
    }
    if (q.length >= (th.fuzzy_min_len || 3)) {
      let bestSim = 0;
      let bestTerm = "";
      let bestCat = null;
      for (const cat of cats) {
        for (const cand of [...(cat.terms || []), ...(cat.ambiguous || [])]) {
          if (Math.abs(cand.length - q.length) > 2) continue;
          const sim = weightedSimilarity(q, cand);
          const minReq = cand.length < (th.short_len || 5) ? (th.t_short_weighted || 0.85) : (th.t || 0.80);
          if (sim >= minReq && sim > bestSim + 1e-12) {
            bestSim = sim;
            bestTerm = cand;
            bestCat = cat;
          }
        }
      }
      if (bestCat) {
        return {
          status: "REVIEW",
          badge: "Perlu dicek",
          title: `Mirip “${bestTerm}” (kemiripan ${fmtId(bestSim)}). Perlu dicek.`,
          detail: `Kelompok terdekat: ${bestCat.display}. Periksa ejaan asli pada kemasan.`
        };
      }
    }
    return {
      status: "NOT_FOUND",
      badge: "Tidak ditemukan",
      title: "Tidak ditemukan di kamus LabelCerdas. Bukan berarti tidak ada.",
      detail: "Kamus awal belum mencakup moluska maupun istilah di luar daftar BPOM. Periksa label asli."
    };
  }

  global.LabelCerdasLanding = {
    normTerm,
    weightedDistance,
    weightedSimilarity,
    sliderThresholds,
    classifyDemoSpan,
    lookupIngredient
  };

  if (typeof document === "undefined") return;

  const $all = (el, sel) => Array.from(el.querySelectorAll(sel));
  const mk = (tag, cls, txt) => {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (txt !== undefined) el.textContent = txt;
    return el;
  };

  function initDom() {
    const root = document.getElementById("lc-landing-root");
    if (!root || root.dataset.lcMounted === "1") return;
    root.dataset.lcMounted = "1";
    root.classList.add("lc-js");

    const reduceMotion = Boolean(global.matchMedia && global.matchMedia("(prefers-reduced-motion: reduce)").matches);
    const scrollRoot = document.querySelector('[data-testid="stMain"]') || null;

    initNavigation(root, scrollRoot, reduceMotion);
    initScrollytelling(root, scrollRoot, reduceMotion);
    initPersonalizationAndTable(root);

    Promise.all([
      fetch("/app/static/landing/demo.json").then((r) => r.json()),
      fetch("/app/static/landing/lexicon.json").then((r) => r.json())
    ]).then(([demoData, lexData]) => {
      initHeroDemo(root, scrollRoot, reduceMotion, demoData);
      initLookup(root, lexData);
    }).catch(() => {});
  }

  function initNavigation(root, scrollRoot, reduceMotion) {
    const spyLinks = $all(root, "[data-spy-link]");
    $all(root, 'a[href^="#"]').forEach((a) => {
      a.addEventListener("click", (ev) => {
        const href = a.getAttribute("href");
        const target = href && href.length > 1 ? root.querySelector(href) : null;
        if (!target) return;
        ev.preventDefault();
        target.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "start" });
      });
    });

    if (!("IntersectionObserver" in global)) return;
    const secObs = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        spyLinks.forEach((lnk) => {
          if (lnk.dataset.spyLink === entry.target.id) lnk.setAttribute("aria-current", "location");
          else lnk.removeAttribute("aria-current");
        });
      });
    }, { root: scrollRoot, rootMargin: "-22% 0px -58% 0px", threshold: 0 });
    $all(root, ".lp-spy-sec").forEach((s) => secObs.observe(s));

    const passed = new Set();
    const progObs = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        const pct = Number(entry.target.dataset.scrollPct || "0");
        const top = entry.rootBounds ? entry.rootBounds.top : 0;
        if (entry.isIntersecting || entry.boundingClientRect.top <= top + 80) passed.add(pct);
        else passed.delete(pct);
      });
      const maxPct = passed.size ? Math.max(...passed) : 0;
      root.style.setProperty("--lp-progress", String(Math.min(1, maxPct / 100)));
    }, { root: scrollRoot, rootMargin: "0px 0px -80% 0px", threshold: 0 });
    $all(root, ".lp-scroll-sentinel").forEach((s) => progObs.observe(s));
  }

  function initScrollytelling(root, scrollRoot, reduceMotion) {
    const rows = $all(root, "[data-step-row]");
    const panels = $all(root, "[data-stage-panel]");
    const dots = $all(root, "[data-step-dot]");
    const kicker = root.querySelector("#lp-stage-kicker");
    const kickers = {
      "1": "LANGKAH 1 / 6 — FOTO MENTAH",
      "2": "LANGKAH 2 / 6 — RAPIKAN CITRA",
      "3": "LANGKAH 3 / 6 — BACA TEKS OCR",
      "4": "LANGKAH 4 / 6 — TEMUKAN KOMPOSISI",
      "5": "LANGKAH 5 / 6 — COCOKKAN KAMUS",
      "6": "LANGKAH 6 / 6 — TIGA STATUS"
    };

    const activate = (step) => {
      rows.forEach((r) => r.classList.toggle("is-active", r.dataset.stepRow === step));
      panels.forEach((p) => p.classList.toggle("is-active", p.dataset.stagePanel === step));
      dots.forEach((d) => {
        const on = d.dataset.stepDot === step;
        d.classList.toggle("is-active", on);
        if (on) d.setAttribute("aria-current", "step");
        else d.removeAttribute("aria-current");
      });
      if (kicker && kickers[step]) kicker.textContent = kickers[step];
    };

    dots.forEach((dot) => {
      dot.addEventListener("click", () => {
        const step = dot.dataset.stepDot || "1";
        activate(step);
        const row = root.querySelector("#langkah-" + step);
        if (row) {
          row.scrollIntoView({ behavior: reduceMotion ? "auto" : "smooth", block: "center" });
          const h3 = row.querySelector("h3");
          if (h3) h3.focus({ preventScroll: true });
        }
      });
    });

    if (!("IntersectionObserver" in global)) return;
    const obs = new IntersectionObserver((entries) => {
      entries.forEach((e) => { if (e.isIntersecting) activate(e.target.dataset.stepRow || "1"); });
    }, { root: scrollRoot, rootMargin: "-35% 0px -45% 0px", threshold: 0 });
    rows.forEach((r) => obs.observe(r));
  }

  function initPersonalizationAndTable(root) {
    const chips = $all(root, "[data-al-chip]");
    const clearBtn = root.querySelector("#lp-al-clear");
    const statusEl = root.querySelector("#lp-my-status");
    const tbody = root.querySelector("#lp-bpom-tbody");
    const rows = $all(root, "[data-al-row]");
    const appLinks = $all(root, ".lp-app-link");
    const sampleLinks = $all(root, ".lp-sample-link");
    let selected = [];

    const sync = () => {
      const hasAny = selected.length > 0;
      if (tbody) tbody.classList.toggle("has-selection", hasAny);
      if (clearBtn) clearBtn.hidden = !hasAny;
      const names = [];
      chips.forEach((c) => {
        const on = selected.includes(c.dataset.alChip || "");
        c.setAttribute("aria-pressed", on ? "true" : "false");
        if (on) names.push(c.textContent.trim());
      });
      rows.forEach((tr) => {
        const on = selected.includes(tr.dataset.alRow || "");
        tr.classList.toggle("is-mine", on);
        const badge = tr.querySelector(".lp-row-mine-badge");
        if (badge) badge.hidden = !on;
      });
      const q = encodeURIComponent(selected.join(","));
      appLinks.forEach((a) => a.setAttribute("href", hasAny ? `/pindai?alergen=${q}` : "/pindai"));
      sampleLinks.forEach((a) => a.setAttribute("href", hasAny ? `/pindai?contoh=1&alergen=${q}` : "/pindai?contoh=1"));
      if (statusEl) {
        statusEl.hidden = !hasAny;
        statusEl.textContent = hasAny
          ? `Dipilih: ${names.join(", ")}. Tombol Buka aplikasi akan membawa pilihan ini ke halaman pemindai.`
          : "";
      }
    };

    chips.forEach((c) => c.addEventListener("click", () => {
      const k = c.dataset.alChip || "";
      selected = selected.includes(k) ? selected.filter((x) => x !== k) : [...selected, k];
      sync();
    }));
    if (clearBtn) clearBtn.addEventListener("click", () => { selected = []; sync(); });

    rows.forEach((tr) => {
      const btn = tr.querySelector(".lp-row-toggle");
      if (btn) btn.addEventListener("click", () => {
        const open = tr.classList.toggle("is-open");
        btn.setAttribute("aria-expanded", open ? "true" : "false");
      });
    });
  }

  function initHeroDemo(root, scrollRoot, reduceMotion, demoData) {
    if (!demoData || !demoData.samples) return;
    const demoBox = root.querySelector("#lp-demo-box");
    const sheet = root.querySelector("#lp-demo-sheet");
    const metaEl = root.querySelector("#lp-sheet-meta-text");
    const bodyEl = root.querySelector("#lp-sheet-body");
    const resEl = root.querySelector("#lp-demo-results");
    const segBtns = $all(root, "[data-sample]");
    const glareBtn = root.querySelector("#lp-glare-switch");
    const glareLabel = root.querySelector("#lp-glare-label");
    const replayBtn = root.querySelector("#lp-replay-js");
    const slider = root.querySelector("#lp-sim-slider");
    const sliderOut = root.querySelector("#lp-sim-out");
    const resetBtn = root.querySelector("#lp-sim-reset");
    const eduNote = root.querySelector("#lp-slider-edu");

    const state = {
      sampleId: "wafer",
      glareOn: true,
      sliderT: Number(demoData.default_slider_t || 0.80),
      pinnedCat: null,
      scanAlt: false
    };

    const playBeam = () => {
      if (reduceMotion || !demoBox) return;
      demoBox.classList.remove("is-scanning", "is-scanning-alt");
      void demoBox.offsetWidth;
      state.scanAlt = !state.scanAlt;
      demoBox.classList.add(state.scanAlt ? "is-scanning" : "is-scanning-alt");
    };

    const applyHighlight = (cat) => {
      const active = cat || state.pinnedCat;
      $all(root, ".lp-mark-btn[data-cat], .lp-demo-row[data-cat]").forEach((el) => {
        const c = el.dataset.cat;
        el.classList.toggle("is-linked", Boolean(active && c === active));
        el.setAttribute("aria-pressed", state.pinnedCat === c ? "true" : "false");
      });
    };

    const bindLink = (el, cat) => {
      el.addEventListener("mouseenter", () => applyHighlight(cat));
      el.addEventListener("mouseleave", () => applyHighlight(null));
      el.addEventListener("focus", () => applyHighlight(cat));
      el.addEventListener("blur", () => applyHighlight(null));
      el.addEventListener("click", () => { state.pinnedCat = state.pinnedCat === cat ? null : cat; applyHighlight(null); });
      el.addEventListener("keydown", (ev) => {
        if (el.tagName !== "BUTTON" && (ev.key === "Enter" || ev.key === " ")) {
          ev.preventDefault();
          state.pinnedCat = state.pinnedCat === cat ? null : cat;
          applyHighlight(null);
        }
      });
    };

    function render(animateRows) {
      const sample = demoData.samples.find((s) => s.id === state.sampleId) || demoData.samples[0];
      const cfg = sliderThresholds(state.sliderT, demoData.short_len, demoData.ocr_conf_low);
      if (sheet) sheet.classList.toggle("lp-glare-off", !state.glareOn);
      if (metaEl) metaEl.textContent = sample.meta;

      const stdDiff = Math.abs(state.sliderT - 0.80) > 0.004;
      if (resetBtn) resetBtn.hidden = !stdDiff;
      const mode = !stdDiff ? "ambang LabelCerdas" : (state.sliderT < 0.80 ? "lebih peka" : "lebih ketat");
      if (sliderOut) sliderOut.textContent = `t = ${fmtId(state.sliderT)} (${mode})`;
      if (slider) slider.setAttribute("aria-valuetext", `${fmtId(state.sliderT)}, ${mode}`);
      if (!bodyEl || !resEl) return;

      bodyEl.textContent = "";
      resEl.textContent = "";
      const activeItems = [];
      let missedGlare = false;

      for (const seg of sample.segments) {
        if (seg.bold) { bodyEl.appendChild(mk("strong", "", seg.bold)); continue; }
        if (seg.text) { bodyEl.appendChild(document.createTextNode(seg.text)); continue; }
        const tier = classifyDemoSpan(seg, state.glareOn, state.sliderT, demoData.short_len, demoData.ocr_conf_low);
        if (seg.cat && state.glareOn && seg.has_glare && tier === "NOT_FOUND") missedGlare = true;

        let node;
        if (seg.cat) {
          node = mk("button", `lp-mark-btn ${TIER_META[tier].mark}`, seg.clean_text);
          node.type = "button";
          node.dataset.cat = seg.cat;
          node.setAttribute("aria-pressed", "false");
          bindLink(node, seg.cat);
          activeItems.push({ seg, tier });
        } else {
          node = mk("span", "", seg.clean_text);
        }

        if (seg.has_glare) {
          const wrap = mk("span", "lp-glare-wrap");
          const streak = mk("span", "lp-glare-streak");
          streak.setAttribute("aria-hidden", "true");
          wrap.append(node, streak);
          bodyEl.appendChild(wrap);
        } else {
          bodyEl.appendChild(node);
        }
      }
      if (eduNote) eduNote.hidden = !missedGlare;

      const rank = { DETECTED: 0, REVIEW: 1, NOT_FOUND: 2 };
      activeItems.sort((a, b) => rank[a.tier] - rank[b.tier]);

      const appendRow = (spec, idx) => {
        const row = mk("div", "lp-demo-row" + (animateRows && !reduceMotion ? " is-entering" : ""));
        if (animateRows && !reduceMotion) row.style.animationDelay = `${Math.min(idx * 90, 450)}ms`;
        row.setAttribute("role", "listitem");
        if (spec.cat) {
          row.dataset.cat = spec.cat;
          row.tabIndex = 0;
          row.setAttribute("aria-pressed", "false");
          bindLink(row, spec.cat);
        }
        const img = mk("img", "lp-demo-icon");
        img.src = TIER_ICONS[spec.tier];
        img.width = 20;
        img.height = 20;
        img.alt = "";
        const head = mk("div", "lp-demo-head");
        const meta = TIER_META[spec.tier];
        head.append(mk("span", "lp-disp lp-demo-cat", spec.title), mk("span", `lp-status-tag ${meta.cls}`, meta.text));
        const desc = mk("p", "lp-demo-desc");
        if (spec.code) {
          desc.append(document.createTextNode(spec.before), mk("code", "lp-mono", spec.code), document.createTextNode(spec.after));
        } else {
          desc.textContent = spec.desc;
        }
        row.append(img, head, desc);
        resEl.appendChild(row);
      };

      if (!activeItems.length) {
        appendRow({
          cat: null,
          tier: "NOT_FOUND",
          title: "Sembilan kelompok alergen",
          desc: "Tidak ada istilah alergen pada teks yang terbaca. Bukan jaminan — periksa langsung kemasan asli."
        }, 0);
        return;
      }

      activeItems.forEach(({ seg: s, tier }, idx) => {
        if (state.glareOn && s.has_glare) {
          const req = s.glare_lexicon_term.length < cfg.shortLen ? cfg.tShortWeighted : cfg.t;
          const after = tier === "NOT_FOUND"
            ? `”. Kemiripan ${fmtId(s.sim_glare)} di bawah ambang ${fmtId(req)} sehingga terlewat.`
            : (tier === "REVIEW"
              ? `”. Mirip “${s.glare_lexicon_term}” (kemiripan ${fmtId(s.sim_glare)}, batas pasti ${fmtId(cfg.tHigh)}).`
              : `”. Mirip “${s.glare_lexicon_term}” (kemiripan ${fmtId(s.sim_glare)} melewati batas pasti ${fmtId(cfg.tHigh)}).`);
          appendRow({ cat: s.cat, tier, title: s.cat_label, before: "Pantulan membuat kata terbaca “", code: s.glare_ocr, after }, idx);
        } else if (s.ambiguous) {
          appendRow({ cat: s.cat, tier, title: s.cat_label, desc: `Tertulis “${s.clean_text}” (istilah ambigu di kamus — selalu ditandai Perlu dicek).` }, idx);
        } else if (s.statement === "MAY_CONTAIN") {
          appendRow({ cat: s.cat, tier, title: s.cat_label, desc: `Disebut sebagai kemungkinan jejak (“${s.clean_text}”, kemiripan 1,00).` }, idx);
        } else {
          appendRow({ cat: s.cat, tier, title: s.cat_label, desc: `Tertulis jelas sebagai “${s.clean_text}” (kemiripan 1,00).` }, idx);
        }
      });

      const rem = (sample.total_groups || 9) - activeItems.length;
      const words = { 5: "Lima", 6: "Enam", 7: "Tujuh", 8: "Delapan", 9: "Sembilan" };
      if (rem > 0) {
        appendRow({
          cat: null,
          tier: "NOT_FOUND",
          title: `${words[rem] || rem} kelompok lain`,
          desc: "Tidak ada istilahnya pada teks yang terbaca. Ini bukan jaminan."
        }, activeItems.length);
      }
      applyHighlight(null);
    }

    const selectSample = (idx, focusBtn) => {
      const n = (idx + segBtns.length) % segBtns.length;
      segBtns.forEach((b, i) => {
        const on = i === n;
        b.classList.toggle("is-active", on);
        b.setAttribute("aria-checked", on ? "true" : "false");
        b.tabIndex = on ? 0 : -1;
        if (on) { state.sampleId = b.dataset.sample || "wafer"; if (focusBtn) b.focus(); }
      });
      state.pinnedCat = null;
      render(true);
    };

    segBtns.forEach((btn, idx) => {
      btn.addEventListener("click", () => selectSample(idx, false));
      btn.addEventListener("keydown", (ev) => {
        if (ev.key === "ArrowRight" || ev.key === "ArrowDown") { ev.preventDefault(); selectSample(idx + 1, true); }
        else if (ev.key === "ArrowLeft" || ev.key === "ArrowUp") { ev.preventDefault(); selectSample(idx - 1, true); }
        else if (ev.key === "Home") { ev.preventDefault(); selectSample(0, true); }
        else if (ev.key === "End") { ev.preventDefault(); selectSample(segBtns.length - 1, true); }
      });
    });

    if (glareBtn) glareBtn.addEventListener("click", () => {
      state.glareOn = !state.glareOn;
      glareBtn.setAttribute("aria-checked", state.glareOn ? "true" : "false");
      if (glareLabel) glareLabel.textContent = state.glareOn ? "Hidup" : "Mati";
      render(true);
    });
    if (slider) slider.addEventListener("input", () => { state.sliderT = Number(slider.value); render(false); });
    if (resetBtn && slider) resetBtn.addEventListener("click", () => { state.sliderT = 0.80; slider.value = "0.80"; render(true); });
    if (replayBtn) replayBtn.addEventListener("click", () => { playBeam(); render(true); });

    render(false);
    if ("IntersectionObserver" in global && demoBox) {
      let ran = false;
      const obs = new IntersectionObserver((entries) => {
        if (entries[0] && entries[0].isIntersecting && !ran) { ran = true; playBeam(); obs.disconnect(); }
      }, { root: scrollRoot, threshold: 0.25 });
      obs.observe(demoBox);
    }
  }

  function initLookup(root, lexData) {
    const input = root.querySelector("#lp-ing-input");
    const clearBtn = root.querySelector("#lp-ing-clear");
    const listbox = root.querySelector("#lp-ing-listbox");
    const resultBox = root.querySelector("#lp-ing-result");
    if (!input || !listbox || !resultBox || !lexData) return;

    const allEntries = [];
    for (const cat of lexData.categories || []) {
      (cat.terms || []).forEach((t) => allEntries.push({ term: t, catLabel: cat.short || cat.display }));
      (cat.ambiguous || []).forEach((t) => allEntries.push({ term: t, catLabel: `${cat.short} (ambigu)` }));
    }

    let activeIdx = -1;
    let currentOpts = [];

    const closeBox = () => {
      listbox.hidden = true;
      input.setAttribute("aria-expanded", "false");
      input.removeAttribute("aria-activedescendant");
      activeIdx = -1;
    };

    const showResult = (rawVal) => {
      const info = lookupIngredient(rawVal, lexData);
      resultBox.textContent = "";
      resultBox.classList.remove("is-det", "is-rev", "is-nf");
      if (!info) {
        resultBox.appendChild(mk("p", "lp-ing-placeholder", "Pilih salah satu contoh di atas atau ketik nama bahan untuk melihat pengelompokan dan kemiripannya."));
        return;
      }
      const meta = TIER_META[info.status];
      resultBox.classList.add(meta.card);
      const head = mk("div", "lp-ing-card-head");
      const icon = mk("img");
      icon.width = 20;
      icon.height = 20;
      icon.alt = "";
      icon.src = TIER_ICONS[info.status];
      head.append(icon, mk("span", `lp-status-tag ${meta.cls}`, info.badge));
      resultBox.append(head, mk("p", "lp-ing-card-body", info.title));
      if (info.detail) resultBox.appendChild(mk("p", "lp-ing-card-sub", info.detail));
    };

    const buildSuggestions = (rawVal) => {
      const q = normTerm(rawVal);
      if (!q) { closeBox(); return; }
      const pref = [];
      const sub = [];
      for (const e of allEntries) {
        if (e.term === q) continue;
        if (e.term.startsWith(q)) pref.push(e);
        else if (e.term.includes(q)) sub.push(e);
      }
      currentOpts = pref.concat(sub).slice(0, 6);
      if (!currentOpts.length) { closeBox(); return; }
      listbox.textContent = "";
      currentOpts.forEach((opt, idx) => {
        const li = mk("li", "lp-ing-option");
        li.id = `lp-ing-opt-${idx}`;
        li.setAttribute("role", "option");
        li.setAttribute("aria-selected", "false");
        li.append(mk("span", "", opt.term), mk("span", "lp-ing-option-cat", opt.catLabel));
        li.addEventListener("mousedown", (ev) => {
          ev.preventDefault();
          input.value = opt.term;
          if (clearBtn) clearBtn.hidden = false;
          closeBox();
          showResult(opt.term);
        });
        listbox.appendChild(li);
      });
      listbox.hidden = false;
      input.setAttribute("aria-expanded", "true");
      activeIdx = -1;
    };

    const highlightOpt = (newIdx) => {
      const items = $all(listbox, ".lp-ing-option");
      if (!items.length) return;
      activeIdx = (newIdx + items.length) % items.length;
      items.forEach((li, i) => {
        const on = i === activeIdx;
        li.classList.toggle("is-active", on);
        li.setAttribute("aria-selected", on ? "true" : "false");
        if (on) input.setAttribute("aria-activedescendant", li.id);
      });
    };

    input.addEventListener("input", () => {
      if (clearBtn) clearBtn.hidden = !input.value;
      buildSuggestions(input.value);
      showResult(input.value);
    });
    input.addEventListener("keydown", (ev) => {
      if (!listbox.hidden && (ev.key === "ArrowDown" || ev.key === "ArrowUp")) {
        ev.preventDefault();
        highlightOpt(ev.key === "ArrowDown" ? activeIdx + 1 : activeIdx - 1);
      } else if (ev.key === "Enter") {
        if (!listbox.hidden && activeIdx >= 0 && currentOpts[activeIdx]) {
          ev.preventDefault();
          input.value = currentOpts[activeIdx].term;
          closeBox();
          showResult(input.value);
        } else {
          closeBox();
          showResult(input.value);
        }
      } else if (ev.key === "Escape") {
        closeBox();
      }
    });
    input.addEventListener("blur", () => setTimeout(closeBox, 120));

    if (clearBtn) clearBtn.addEventListener("click", () => {
      input.value = "";
      clearBtn.hidden = true;
      closeBox();
      showResult("");
      input.focus();
    });

    $all(root, ".lp-quick-chip").forEach((chip) => chip.addEventListener("click", () => {
      const term = chip.dataset.ing || "";
      input.value = term;
      if (clearBtn) clearBtn.hidden = !term;
      closeBox();
      showResult(term);
    }));
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initDom);
  else initDom();
})(typeof globalThis !== "undefined" ? globalThis : window);
