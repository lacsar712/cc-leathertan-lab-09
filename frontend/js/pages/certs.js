/* 皮革鞣制台 · 出厂鞣制签 */
(function () {
  const api = "/api/certs";
  const title = "出厂鞣制签";
  async function refresh() {
    const rows = await LT.get(api);
    LT.renderTable(document.getElementById("data-table"), rows.items || [], ["id", "status", "note"]);
    const sum = await LT.get(api + "/summary");
    document.getElementById("summary-box").textContent = JSON.stringify(sum, null, 2);
    await refreshVoid();
  }
  async function refreshVoid() {
    const hist = await LT.get("/api/gate/void-history");
    const drawer = document.getElementById("void-drawer");
    const rec = document.getElementById("void-reconcile");
    if (drawer) {
      if (!hist.items || !hist.items.length) {
        drawer.innerHTML = '<span class="chip ok">无作废意图</span>';
      } else {
        drawer.innerHTML = `<p class="muted">作废意图沉只读历史层 · ${hist.count} 条</p><ul>` +
          hist.items.map(i => `<li><span class="chip scrap">作废</span> ${i.dry_no || i.cert_no} · ${i.drum_no} · ${i.reason || ""}</li>`).join("") +
          "</ul>";
      }
    }
    try {
      const r = await LT.get("/api/gate/reconcile");
      if (rec) {
        rec.innerHTML = `账实对账：${r.consistent ? "同源" : "泄漏"} · 作废纹卷 ${r.scrap_drums.length} · 主档命中 ${r.master_hits} · 旁路意图 ${r.void_intents}`;
      }
    } catch (_) {}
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
