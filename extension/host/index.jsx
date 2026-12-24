// DUMBPOD - bagian di dalam Premiere (ExtendScript ES3). Hanya MENAMBAH sequence baru, tidak menyentuh yang sudah ada.
var DUMBPOD = (function () {
  var K = {};
  function esc(s) { return '"' + String(s).replace(/[\\"\u0000-\u001f\u007f-\uffff]/g, function (c) { if (c === '"' || c === "\\") return "\\" + c; return "\\u" + ("0000" + c.charCodeAt(0).toString(16)).slice(-4); }) + '"'; }
  function jawab(ok, d) { return '{"ok":' + (ok ? "true" : "false") + ',"data":' + esc(d) + "}"; }
  function ids() { var r = {}, S = app.project.sequences; for (var i = 0; i < S.numSequences; i++) r[S[i].sequenceID] = S[i].name; return r; }
  K.project = function () { return jawab(true, app.project && app.project.path ? app.project.path : ""); };
  K.masukkan = function (path, nama) {
    try {
      if (!app.project || !app.project.path) return jawab(false, "Buka dulu project Premiere-nya, lalu klik Masukkan ke timeline.");
      var f = new File(path); if (!f.exists) return jawab(false, "File timeline-nya nggak ketemu: " + path);
      var lama = ids(), id = "", k; app.project.importFiles([f.fsName], true, app.project.rootItem, false);
      var baru = ids(); for (k in baru) if (baru.hasOwnProperty(k) && !lama[k] && (!id || baru[k] === nama)) id = k;
      if (!id) return jawab(false, "Premiere belum berhasil memasukkan timeline. Coba klik sekali lagi.");
      app.project.openSequence(id); return jawab(true, baru[id]);
    } catch (e) { return jawab(false, "Premiere menolak: " + e); }
  };
  return K;
})();
