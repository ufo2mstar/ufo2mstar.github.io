/* In-browser editor for `make preview`. Served by tools/preview_admin.py. */
(function () {
  if (window.__previewAdmin) return;
  window.__previewAdmin = true;

  var meta = document.querySelector('meta[name="preview-admin"]');
  if (!meta) return;
  var base = meta.content.replace(/\/$/, "");
  var fileMeta = document.querySelector('meta[name="preview-file"]');
  var file = fileMeta ? fileMeta.content : "";

  var style = document.createElement("style");
  style.textContent = [
    ".pv-bar{position:fixed;right:16px;bottom:16px;z-index:80;display:flex;gap:8px}",
    ".pv-btn,.pv-save{border:0;border-radius:999px;padding:8px 14px;font:600 14px/1.2 system-ui,sans-serif;cursor:pointer}",
    ".pv-btn{background:#111;color:#fff}",
    "html.dark .pv-btn{background:#f4f4f5;color:#111}",
    ".pv-panel{position:fixed;top:0;right:0;z-index:90;width:min(720px,100vw);height:100vh;",
    "display:flex;flex-direction:column;background:#fff;color:#111;",
    "box-shadow:-12px 0 40px rgba(0,0,0,.18)}",
    "html.dark .pv-panel{background:#18181b;color:#f4f4f5}",
    ".pv-head,.pv-foot{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 14px}",
    ".pv-path{font:12px/1.4 ui-monospace,monospace;opacity:.7;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}",
    ".pv-text{flex:1;width:100%;border:0;resize:none;padding:0 14px 14px;",
    "font:15px/1.5 ui-monospace,monospace;background:transparent;color:inherit}",
    ".pv-text:focus{outline:none}",
    ".pv-save{background:#2563eb;color:#fff}",
    ".pv-save:disabled{opacity:.5;cursor:default}",
    ".pv-note{font:13px/1.3 system-ui,sans-serif;opacity:.75}",
    ".pv-toast{position:fixed;left:16px;bottom:16px;z-index:80;background:#111;color:#fff;",
    "padding:8px 12px;border-radius:8px;font:14px/1.3 system-ui,sans-serif}",
    "@media print{.pv-bar,.pv-panel,.pv-toast{display:none!important}}",
  ].join("");
  document.head.appendChild(style);

  var saved = sessionStorage.getItem("pv-toast");
  if (saved) {
    sessionStorage.removeItem("pv-toast");
    var toast = document.createElement("div");
    toast.className = "pv-toast";
    toast.textContent = saved;
    document.body.appendChild(toast);
    setTimeout(function () { toast.remove(); }, 2500);
  }

  if (!file) return;

  var bar = document.createElement("div");
  bar.className = "pv-bar";
  var edit = document.createElement("button");
  edit.type = "button";
  edit.className = "pv-btn";
  edit.textContent = "Edit";
  bar.appendChild(edit);
  document.body.appendChild(bar);

  var panel = null;
  var dirty = false;

  function headers() {
    return { "Content-Type": "application/json", "X-Blog-Preview": "1" };
  }

  function closePanel() {
    if (panel) panel.remove();
    panel = null;
    dirty = false;
  }

  async function openEditor() {
    if (panel) return;
    edit.disabled = true;
    var res;
    try {
      res = await fetch(base + "/api/file?path=" + encodeURIComponent(file), { headers: headers() });
    } catch (err) {
      edit.disabled = false;
      window.alert("Preview helper is not running. Start it with make preview.");
      return;
    }
    edit.disabled = false;
    var data = await res.json();
    if (!res.ok) {
      window.alert(data.error || "Could not open the file.");
      return;
    }

    panel = document.createElement("div");
    panel.className = "pv-panel";
    panel.innerHTML =
      '<div class="pv-head"><span class="pv-path"></span><button type="button" class="pv-btn">Close</button></div>' +
      '<textarea class="pv-text" spellcheck="true"></textarea>' +
      '<div class="pv-foot"><span class="pv-note">Saves the markdown file. The page reloads when Hugo rebuilds.</span>' +
      '<button type="button" class="pv-save">Save</button></div>';
    panel.querySelector(".pv-path").textContent = "content/" + file;
    var area = panel.querySelector("textarea");
    area.value = data.text;
    var note = panel.querySelector(".pv-note");
    var save = panel.querySelector(".pv-save");
    document.body.appendChild(panel);
    area.focus();

    area.addEventListener("input", function () { dirty = area.value !== data.text; });
    panel.querySelector(".pv-head .pv-btn").addEventListener("click", function () {
      if (dirty && !window.confirm("Close without saving?")) return;
      closePanel();
    });

    async function saveFile() {
      if (!area.value.trim() && !window.confirm("Save an empty file?")) return;
      save.disabled = true;
      note.textContent = "Saving…";
      var write;
      try {
        write = await fetch(base + "/api/file", {
          method: "POST",
          headers: headers(),
          body: JSON.stringify({ path: file, text: area.value }),
        });
      } catch (err) {
        save.disabled = false;
        note.textContent = "Preview helper is not running.";
        return;
      }
      var body = await write.json();
      if (!write.ok) {
        save.disabled = false;
        note.textContent = body.error || "Save failed.";
        return;
      }
      dirty = false;
      sessionStorage.setItem("pv-toast", "Saved content/" + file);
      note.textContent = "Saved. Waiting for Hugo to reload.";
    }

    save.addEventListener("click", saveFile);
    area.addEventListener("keydown", function (event) {
      if ((event.metaKey || event.ctrlKey) && event.key === "s") {
        event.preventDefault();
        saveFile();
      }
    });
  }

  edit.addEventListener("click", openEditor);
  window.addEventListener("beforeunload", function (event) {
    if (!dirty) return;
    event.preventDefault();
    event.returnValue = "";
  });
})();
