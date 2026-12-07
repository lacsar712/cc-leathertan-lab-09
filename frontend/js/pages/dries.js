/* 皮革鞣制台 · 干燥定型 */
(function () {
  const api = "/api/dries";
  const title = "干燥定型";
  async function refresh() {
    const rows = await LT.get(api);
    LT.renderTable(document.getElementById("data-table"), rows.items || [], ["id", "status", "note"]);
    const sum = await LT.get(api + "/summary");
    document.getElementById("summary-box").textContent = JSON.stringify(sum, null, 2);
    await refreshLocks();
  }
  async function refreshLocks() {
    const out = await LT.get("/api/gate/scrap-locks");
    const box = document.getElementById("scrap-locks");
    if (!box) return;
    if (!out.items || !out.items.length) {
      box.innerHTML = '<span class="chip ok">无作废锁</span>';
      return;
    }
    box.innerHTML = `<p class="muted">含水探针栏 · 作废锁 ${out.count} 席</p><ul>` +
      out.items.map(i => `<li><span class="chip scrap">${i.label}</span> ${i.dry_no} · ${i.drum_no} · 含水 ${i.moisture_pct}% · ${i.reason || ""}</li>`).join("") +
      "</ul>";
  }
  function bind() {
    LT.wireChrome();
    document.getElementById("btn-refresh").onclick = () => refresh().catch((e) => LT.flash(e, true));
    document.getElementById("action-form").onsubmit = async (e) => {
      e.preventDefault();
      try {
        const fd = new FormData(e.target);
        const body = {};
        fd.forEach((v, k) => { body[k] = v; });
        await LT.post(api, body);
        LT.flash(title + "已写入", false);
        e.target.reset();
        await refresh();
      } catch (ex) { LT.flash(ex, true); }
    };
    const scr = document.getElementById("scrap-form");
    if (scr) {
      scr.onsubmit = async (e) => {
        e.preventDefault();
        try {
          const fd = new FormData(e.target);
          const body = {};
          fd.forEach((v, k) => { body[k] = v; });
          await LT.post("/api/gate/scrap", body);
          LT.flash("作废纹已打", false);
          e.target.reset();
          await refresh();
        } catch (ex) { LT.flash(ex, true); }
      };
    }
    document.getElementById("btn-cross").onclick = async () => {
      try {
        const ref = document.getElementById("cross-ref").value.trim();
        const out = await LT.get("/api/gate/snapshot?ref=" + encodeURIComponent(ref));
        document.getElementById("cross-out").textContent = JSON.stringify(out, null, 2);
        LT.renderReadiness(document.getElementById("readiness-box"), out.readiness);
      } catch (ex) { LT.flash(ex, true); }
    };
  }
  function start() {
    bind();
    setTimeout(async () => {
      try { await LT.boot(title); await refresh(); }
      catch (e) { LT.flash(e, true); }
    }, 50);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
