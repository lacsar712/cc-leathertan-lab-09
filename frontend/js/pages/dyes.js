/* 皮革鞣制台 · 染色加脂 */
(function () {
  const api = "/api/dyes";
  const title = "染色加脂";
  async function refresh() {
    const rows = await LT.get(api);
    LT.renderTable(document.getElementById("data-table"), rows.items || [], ["id", "status", "note"]);
    const sum = await LT.get(api + "/summary");
    document.getElementById("summary-box").textContent = JSON.stringify(sum, null, 2);
    await refreshRollmix();
  }
  async function refreshRollmix() {
    const out = await LT.get("/api/gate/rollmix");
    const el = document.getElementById("rollmix-lamps");
    if (!el) return;
    if (!out.groups || !out.groups.length) {
      el.innerHTML = '<span class="muted">暂无拼卷</span>';
      return;
    }
    el.innerHTML = out.groups.map(g => {
      const cls = g.state === "可外发" ? "ok" : (g.state === "作废锁" ? "scrap" : "warn");
      const label = g.state === "可外发" ? "外发绿" : (g.state === "作废锁" ? "作废锁" : "待定");
      return `<div><span class="chip ${cls}">${label}</span> ${g.drum_no} · ${g.lot_count} 卷证链 · 可外发=${g.outbound_ok}</div>`;
    }).join("");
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
