/* In-browser editor for `make preview`. Served by tools/preview_admin.py. */
(function () {
  if (window.__previewAdmin) return;
  window.__previewAdmin = true;

  var meta = document.querySelector('meta[name="preview-admin"]');
  if (!meta) return;
  var base = meta.content.replace(/\/$/, "");
  var sameOrigin = base === "";
  var loopback = location.hostname === "127.0.0.1" || location.hostname === "localhost";
  var publishMeta = document.querySelector('meta[name="preview-publish"]');
  var publishBase = base || (publishMeta ? publishMeta.content.replace(/\/$/, "") : "");
  var fileMeta = document.querySelector('meta[name="preview-file"]');
  var file = fileMeta ? fileMeta.content : "";

  var memoryToken = "";
  function remember(value) {
    memoryToken = value;
    try { localStorage.setItem("pv-token", value); } catch (err) {}
    return value;
  }
  function ensureToken() {
    var params = new URLSearchParams(location.hash.replace(/^#/, ""));
    var fromHash = params.get("preview-token");
    if (fromHash) {
      remember(fromHash);
      params.delete("preview-token");
      var next = params.toString();
      history.replaceState(null, "", location.pathname + location.search + (next ? "#" + next : ""));
    }
    if (memoryToken) return memoryToken;
    try {
      var saved = localStorage.getItem("pv-token");
      if (saved) return saved;
    } catch (err) {}
    var typed = window.prompt("Save token (PREVIEW_TOKEN on the laptop)");
    if (!typed) return "";
    return remember(typed.trim());
  }

  var style = document.createElement("style");
  style.textContent = [
    ".pv-bar{position:fixed;right:16px;bottom:16px;z-index:80;display:flex;gap:8px}",
    ".pv-btn,.pv-save{border:0;border-radius:999px;padding:8px 14px;font:600 14px/1.2 system-ui,sans-serif;cursor:pointer}",
    ".pv-btn{background:#111;color:#fff;text-decoration:none;display:inline-block}",
    "html.dark .pv-btn{background:#f4f4f5;color:#111}",
    ".pv-panel{position:fixed;top:0;right:0;z-index:90;width:min(720px,100vw);height:100vh;",
    "display:flex;flex-direction:column;background:#fff;color:#111;",
    "box-shadow:-12px 0 40px rgba(0,0,0,.18)}",
    "html.dark .pv-panel{background:#18181b;color:#f4f4f5}",
    ".pv-head,.pv-foot{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 14px}",
    ".pv-path{font:12px/1.4 ui-monospace,monospace;opacity:.7;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}",
    ".pv-text{flex:1;width:100%;border:0;resize:none;padding:0 14px 14px;",
    "font:16px/1.5 ui-monospace,monospace;background:transparent;color:inherit}",
    ".pv-text:focus{outline:none}",
    ".pv-save{background:#2563eb;color:#fff}",
    ".pv-btn:disabled,.pv-save:disabled{opacity:.5;cursor:default}",
    ".pv-note{font:13px/1.3 system-ui,sans-serif;opacity:.75}",
    ".pv-toast{position:fixed;left:16px;bottom:16px;z-index:80;background:#111;color:#fff;",
    "padding:8px 12px;border-radius:8px;font:14px/1.3 system-ui,sans-serif}",
    ".pv-pub{display:flex;flex-direction:column;gap:16px;margin-top:12px}",
    ".pv-card{border:1px solid #e4e4e7;border-radius:12px;padding:14px}",
    "html.dark .pv-card{border-color:#3f3f46}",
    ".pv-card h2,.pv-card summary{margin:0 0 8px;font:600 16px/1.3 system-ui,sans-serif;cursor:pointer}",
    ".pv-card p{margin:0 0 8px}",
    ".pv-muted{font:14px/1.45 system-ui,sans-serif;opacity:.75}",
    ".pv-sha{font:12px/1.4 ui-monospace,monospace}",
    ".pv-files{list-style:none;padding:0;margin:8px 0}",
    ".pv-files li{margin:4px 0;font:13px/1.4 ui-monospace,monospace}",
    ".pv-row{display:flex;flex-wrap:wrap;gap:8px;align-items:center}",
    ".pv-msg{flex:1;min-width:200px;padding:8px 10px;border-radius:8px;border:1px solid #d4d4d8;",
    "font:14px/1.3 system-ui,sans-serif;background:transparent;color:inherit}",
    ".pv-log{max-height:240px;overflow:auto;white-space:pre-wrap;font:12px/1.4 ui-monospace,monospace}",
    ".pv-runs{list-style:none;padding:0;margin:0}",
    ".pv-runs li{display:flex;flex-wrap:wrap;gap:8px;align-items:baseline;margin:8px 0;font:14px/1.4 system-ui,sans-serif}",
    ".pv-ok{color:#15803d}.pv-bad{color:#b91c1c}.pv-wait{color:#a16207}",
    ".pv-edit{min-height:44px}",
    "@media (max-width:800px){",
    ".pv-bar{left:12px;right:12px;bottom:calc(12px + env(safe-area-inset-bottom))}",
    ".pv-edit{min-height:48px;padding:14px 22px;font-size:17px}",
    ".pv-panel{left:0;width:100%;height:100dvh;box-shadow:none}",
    ".pv-head .pv-save,.pv-head .pv-btn{min-height:44px;padding:12px 16px;font-size:16px}",
    "}",
    "@media print{.pv-bar,.pv-panel,.pv-toast{display:none!important}}",
  ].join("");
  document.head.appendChild(style);

  var saved = null;
  try { saved = sessionStorage.getItem("pv-toast"); } catch (err) {}
  if (saved) {
    try { sessionStorage.removeItem("pv-toast"); } catch (err) {}
    var toast = document.createElement("div");
    toast.className = "pv-toast";
    toast.textContent = saved;
    document.body.appendChild(toast);
    setTimeout(function () { toast.remove(); }, 2500);
  }

  var bar = document.createElement("div");
  bar.className = "pv-bar";
  if (loopback && publishBase) {
    var publisher = document.createElement("a");
    publisher.className = "pv-btn";
    publisher.href = "/admin/";
    publisher.textContent = "Publish";
    bar.appendChild(publisher);
  }
  if (!file) {
    document.body.appendChild(bar);
    if (loopback && publishBase) mountPublisher(publishBase);
    return;
  }
  var edit = document.createElement("button");
  edit.type = "button";
  edit.className = "pv-btn pv-edit";
  edit.textContent = "Edit";
  bar.appendChild(edit);
  document.body.appendChild(bar);

  var panel = null;
  var dirty = false;

  function headers() {
    var h = { "Content-Type": "application/json", "X-Blog-Preview": "1" };
    if (sameOrigin) h["X-Preview-Token"] = ensureToken();
    return h;
  }

  function noteAuth(status) {
    if (!sameOrigin || status !== 403) return;
    memoryToken = "";
    try { localStorage.removeItem("pv-token"); } catch (err) {}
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
      noteAuth(res.status);
      window.alert(data.error || "Could not open the file.");
      return;
    }

    panel = document.createElement("div");
    panel.className = "pv-panel";
    panel.innerHTML =
      '<div class="pv-head"><span class="pv-path"></span><span class="pv-row">' +
      '<button type="button" class="pv-save">Save</button>' +
      '<button type="button" class="pv-btn">Close</button></span></div>' +
      '<textarea class="pv-text" spellcheck="true"></textarea>' +
      '<div class="pv-foot"><span class="pv-note">Saves the markdown file. The page reloads when Hugo rebuilds.</span></div>';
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
        noteAuth(write.status);
        save.disabled = false;
        note.textContent = body.error || "Save failed.";
        return;
      }
      dirty = false;
      try { sessionStorage.setItem("pv-toast", "Saved content/" + file); } catch (err) {}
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
  if (loopback && publishBase) mountPublisher(publishBase);
})();

function mountPublisher(base) {
  var root = document.getElementById("publish-root");
  if (!root) return;
  root.innerHTML =
    '<div class="pv-pub">' +
    '<section class="pv-card"><h2>Next</h2><p class="pv-sync">Loading…</p>' +
    '<p class="pv-sync-note pv-muted"></p></section>' +
    '<section class="pv-card"><h2>1. Commit saved files</h2>' +
    '<p class="pv-muted">Checked files go in the commit. Untracked files start unchecked, so a draft does not ship by accident.</p>' +
    '<ul class="pv-files"></ul>' +
    '<div class="pv-row"><input class="pv-msg" placeholder="post: my thought">' +
    '<button type="button" class="pv-btn pv-commit">Commit</button></div></section>' +
    '<section class="pv-card"><h2>2. Publish</h2>' +
    '<p class="pv-muted">Publish runs make check, then git push origin main. Update laptop only if GitHub is ahead and this tree is clean.</p>' +
    '<div class="pv-row"><button type="button" class="pv-btn pv-pull">Update laptop</button>' +
    '<button type="button" class="pv-save pv-push">Publish</button></div>' +
    '<pre class="pv-log" hidden></pre></section>' +
    '<section class="pv-card"><h2>3. Deploy</h2>' +
    '<p class="pv-muted">Green means the live site has this commit.</p>' +
    '<ul class="pv-runs"></ul></section>' +
    '<details class="pv-card"><summary>Where this laptop is</summary>' +
    '<p class="pv-sha pv-local"></p><p class="pv-sha pv-origin"></p>' +
    '<div class="pv-row"><button type="button" class="pv-btn pv-fetch">Check GitHub again</button></div></details></div>';

  var syncEl = root.querySelector(".pv-sync");
  var localEl = root.querySelector(".pv-local");
  var originEl = root.querySelector(".pv-origin");
  var filesEl = root.querySelector(".pv-files");
  var messageEl = root.querySelector(".pv-msg");
  var noteEl = root.querySelector(".pv-sync-note");
  var logEl = root.querySelector(".pv-log");
  var runsEl = root.querySelector(".pv-runs");
  var buttons = {
    fetch: root.querySelector(".pv-fetch"),
    commit: root.querySelector(".pv-commit"),
    pull: root.querySelector(".pv-pull"),
    push: root.querySelector(".pv-push"),
  };
  var state = null;
  var busy = false;

  function headers() {
    return { "Content-Type": "application/json", "X-Blog-Preview": "1" };
  }

  function short(sha) {
    return sha ? sha.slice(0, 7) : "";
  }

  function setBusy(on) {
    busy = on;
    Object.keys(buttons).forEach(function (key) { buttons[key].disabled = on; });
    if (!on && state) applyState(state);
  }

  function applyState(next) {
    state = next;
    var ahead = next.ahead || 0;
    var behind = next.behind || 0;
    if (!next.author_ok) {
      syncEl.textContent = "Git author is " + next.author + ". Run make setup before committing.";
    } else if (next.branch !== "main") {
      syncEl.textContent = "On " + (next.branch || "a detached commit") + ". This page only publishes main.";
    } else if (next.sync === "no_upstream") {
      syncEl.textContent = "No GitHub main yet. Check GitHub again, then commit.";
    } else if (next.sync === "diverged") {
      syncEl.textContent = "This laptop and the live site diverged. Fix that in a terminal. This page will not force-push.";
    } else if (next.dirty.length) {
      syncEl.textContent = "Commit the files you want to ship. Publish stays off until the working tree is clean.";
    } else if (behind && !ahead) {
      syncEl.textContent = "The live site has commits this laptop does not. Update the laptop, then publish if you still have something to send.";
    } else if (ahead) {
      syncEl.textContent = "Ready. Publish runs make check, then sends " + ahead + " commit" + (ahead === 1 ? "" : "s") + " to the live site.";
    } else {
      syncEl.textContent = "Nothing waiting. The live site already has this commit.";
    }
    localEl.textContent = "local " + short(next.head.sha) + "  " + next.head.subject;
    originEl.textContent = next.origin_main
      ? "origin/main " + short(next.origin_main.sha) + "  " + next.origin_main.subject
      : "origin/main unknown";
    filesEl.innerHTML = "";
    if (!next.dirty.length) {
      var empty = document.createElement("li");
      empty.textContent = "No files waiting to commit.";
      filesEl.appendChild(empty);
    }
    next.dirty.forEach(function (item) {
      var li = document.createElement("li");
      var box = document.createElement("input");
      box.type = "checkbox";
      box.checked = item.status !== "??";
      box.value = item.path;
      li.appendChild(box);
      li.appendChild(document.createTextNode(" " + item.status + " " + item.path));
      filesEl.appendChild(li);
    });
    var onMain = next.branch === "main";
    var clean = !next.dirty.length;
    buttons.commit.disabled = busy || !next.author_ok || !next.dirty.length;
    buttons.pull.disabled = busy || !onMain || !clean || !(behind > 0) || ahead > 0;
    buttons.push.disabled = busy || !onMain || !clean || !(ahead > 0) || behind > 0 || !next.origin_main;
    noteEl.textContent = "local " + short(next.head.sha) + " is " + ahead + " ahead and " + behind + " behind the live site.";
  }

  function showLog(text) {
    logEl.hidden = !text;
    logEl.textContent = text || "";
  }

  async function call(path, options) {
    var res = await fetch(base + path, options);
    var data = {};
    try { data = await res.json(); } catch (err) { data = { error: "bad response" }; }
    if (!res.ok) {
      var error = new Error(data.error || "request failed");
      error.log = data.log || "";
      throw error;
    }
    return data;
  }

  async function loadStatus() {
    applyState(await call("/api/status", { headers: headers() }));
  }

  async function loadActions() {
    try {
      var data = await call("/api/actions", { headers: headers() });
    } catch (err) {
      runsEl.innerHTML = "";
      var li = document.createElement("li");
      li.textContent = err.message;
      runsEl.appendChild(li);
      return;
    }
    runsEl.innerHTML = "";
    if (!data.runs.length) {
      var empty = document.createElement("li");
      empty.textContent = "No deploy runs found.";
      runsEl.appendChild(empty);
      return;
    }
    data.runs.forEach(function (run) {
      var li = document.createElement("li");
      var mark = document.createElement("span");
      var label = run.status === "completed" ? (run.conclusion || "completed") : run.status;
      mark.textContent = label;
      mark.className = label === "success" ? "pv-ok" : (label === "failure" ? "pv-bad" : "pv-wait");
      var link = document.createElement("a");
      link.href = run.url;
      link.textContent = run.displayTitle || short(run.headSha);
      link.target = "_blank";
      link.rel = "noopener";
      li.appendChild(mark);
      li.appendChild(link);
      li.appendChild(document.createTextNode(short(run.headSha) + "  " + (run.createdAt || "").replace("T", " ").slice(0, 16)));
      runsEl.appendChild(li);
    });
  }

  buttons.fetch.addEventListener("click", async function () {
    setBusy(true);
    showLog("");
    try {
      applyState(await call("/api/fetch", { method: "POST", headers: headers(), body: "{}" }));
    } catch (err) {
      syncEl.textContent = err.message;
    } finally {
      setBusy(false);
    }
  });

  buttons.commit.addEventListener("click", async function () {
    var paths = Array.prototype.map.call(filesEl.querySelectorAll("input:checked"), function (box) {
      return box.value;
    });
    setBusy(true);
    showLog("");
    try {
      applyState(await call("/api/commit", {
        method: "POST",
        headers: headers(),
        body: JSON.stringify({ message: messageEl.value, paths: paths }),
      }));
      messageEl.value = "";
    } catch (err) {
      noteEl.textContent = err.message;
    } finally {
      setBusy(false);
    }
  });

  buttons.push.addEventListener("click", async function () {
    setBusy(true);
    showLog("Running make check…");
    try {
      var data = await call("/api/push", { method: "POST", headers: headers(), body: "{}" });
      showLog((data.check || "") + (data.output || ""));
      if (data.status) applyState(data.status);
      loadActions();
    } catch (err) {
      showLog(err.log || err.message);
      noteEl.textContent = err.message;
    } finally {
      setBusy(false);
    }
  });

  buttons.pull.addEventListener("click", async function () {
    setBusy(true);
    showLog("");
    try {
      var data = await call("/api/pull", { method: "POST", headers: headers(), body: "{}" });
      showLog(data.output || "");
      if (data.status) applyState(data.status);
    } catch (err) {
      noteEl.textContent = err.message;
    } finally {
      setBusy(false);
    }
  });

  loadStatus().catch(function (err) { syncEl.textContent = err.message; });
  loadActions();
  call("/api/fetch", { method: "POST", headers: headers(), body: "{}" })
    .then(applyState)
    .catch(function (err) { originEl.textContent = err.message; });
  setInterval(loadActions, 20000);
}
