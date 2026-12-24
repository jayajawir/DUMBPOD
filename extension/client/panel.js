(function () {
  var fs = require('fs'), path = require('path'), os = require('os'), cp = require('child_process'), cs = new CSInterface();
  var WIN = process.platform === 'win32', PASANG = WIN ? 'PASANG.bat' : 'PASANG.command';
  var DATA = WIN ? path.join(process.env.LOCALAPPDATA || path.join(os.homedir(), 'AppData/Local'), 'DUMBPOD') : path.join(os.homedir(), 'Library/Application Support/DUMBPOD');
  var PY = path.join(DATA, WIN ? 'venv/Scripts/pythonw.exe' : 'venv/bin/python'), LOG = path.join(DATA, 'catatan.txt'), ST = path.join(DATA, 'panel.json');
  var MESIN = path.join(cs.getSystemPath(SystemPath.EXTENSION), 'mesin/dumbpod.py'), $ = function (i) { return document.getElementById(i); };
  var S = null, baca = 0, sisa = '', jam = null, hasil = null;
  function lihat(n) { ['siap', 'jalan', 'beres', 'ragu', 'salah'].forEach(function (x) { $(x).hidden = x !== n; }); }
  function simpan() { try { fs.writeFileSync(ST, JSON.stringify(S)); } catch (e) {} }
  function ps(fn, a) { return new Promise(function (ok) { cs.evalScript('DUMBPOD.' + fn + '(' + (a || []).map(function (x) { return JSON.stringify(x).replace(/[\u007f-\uffff]/g, function (c) { return '\\u' + ('0000' + c.charCodeAt(0).toString(16)).slice(-4); }); }).join(',') + ')', function (r) { try { ok(JSON.parse(r)); } catch (e) { ok({ ok: false, data: 'Premiere tidak menjawab. Coba sekali lagi.' }); } }); }); }
  function hidup(p) { try { process.kill(p, 0); return true; } catch (e) { return false; } }
  function salah(t, j) { berhentiPantau(); $('sj').textContent = j || 'Belum bisa disusun'; $('st').textContent = t; lihat('salah'); if (S) { S.pid = 0; simpan(); } }
  function kurang() {
    var P = [[PY, 'mesin'], [path.join(DATA, 'model/whisper', WIN ? 'model.bin' : 'weights.safetensors'), 'telinga (transkrip)'], [path.join(DATA, 'model/ast/model.safetensors'), 'pendeteksi ketawa'], [path.join(DATA, 'model/face_landmarker.task'), 'pengenal wajah']];
    return P.filter(function (x) { return !fs.existsSync(x[0]); }).map(function (x) { return x[1]; });
  }
  function mulai(folder, jawab) {
    var k = kurang(); if (k.length) return salah('Yang belum ada: ' + k.join(', ') + '. Buka file ' + PASANG + ' dulu, cukup sekali.', 'DUMBPOD belum selesai dipasang');
    var a = ['-u', MESIN, folder, '--gaya', document.querySelector('[name=gaya]:checked').value];
    if (jawab) { var f = path.join(DATA, 'jawab.json'); fs.writeFileSync(f, JSON.stringify(jawab)); a.push('--jawab', f); }
    ps('project').then(function (r) {
      var fd = fs.openSync(LOG, 'w'), env = {}, p;
      if (WIN) { Object.keys(process.env).forEach(function (k) { if (!/^PYTHON/i.test(k)) env[k] = process.env[k]; }); env.PYTHONUTF8 = '1'; p = cp.spawn(PY, a.concat('--catatan', LOG), { detached: true, stdio: 'ignore', windowsHide: true, env: env }); }      // pythonw = tanpa jendela hitam, catatan ditulis mesinnya sendiri
      else p = cp.spawn(PY, a, { detached: true, stdio: ['ignore', fd, fd], env: { HOME: os.homedir(), PATH: '/usr/bin:/bin:/usr/sbin:/sbin', LANG: 'en_US.UTF-8', TMPDIR: os.tmpdir() } });
      p.on('error', function (e) { salah('Mesinnya nggak bisa dijalankan. Buka ' + PASANG + ' sekali lagi. (' + e.message + ')'); });
      fs.closeSync(fd); p.unref(); S = { pid: p.pid, folder: folder, mulai: Date.now(), project: r.ok ? r.data : '', masuk: false }; simpan(); pantau();
    });
  }
  function berhentiPantau() { clearInterval(jam); jam = null; }
  function pantau() { berhentiPantau(); baca = 0; sisa = ''; hasil = null; $('lk').textContent = 'Mulai…'; $('isi').style.width = '0'; $('ket').textContent = ''; $('folder').textContent = path.basename(S.folder); lihat('jalan'); jam = setInterval(tik, 700); tik(); }
  function url(p) { return encodeURI((WIN ? 'file:///' : 'file://') + p.replace(/\\/g, '/')).replace(/#/g, '%23'); }
  function menit(ms) { var m = Math.max(1, Math.round(ms / 60000)); return m + ' menit'; }
  function tik() {
    var mati = !hidup(S.pid), b; try { var fd = fs.openSync(LOG, 'r'), n = fs.fstatSync(fd).size - baca; b = Buffer.alloc(Math.max(0, n)); if (n > 0) baca += fs.readSync(fd, b, 0, n, baca); fs.closeSync(fd); } catch (e) { b = Buffer.alloc(0); }
    var L = (sisa + b.toString('utf8')).split('\n'), akhir = null; sisa = L.pop();
    L.forEach(function (l) { if (l.slice(0, 2) !== '@@') return; var j; try { j = JSON.parse(l.slice(2)); } catch (e) { return; }
      if (j.langkah) { $('lk').textContent = j.teks; $('isi').style.width = j.persen + '%'; var t = Date.now() - S.mulai; $('ket').textContent = j.persen + '%, sudah ' + menit(t) + (j.persen > 14 ? ', kira-kira ' + menit(t * (100 - j.persen) / j.persen) + ' lagi' : ''); }
      if (j.selesai || j.masalah || j.tanya) akhir = j; });
    if (akhir) { berhentiPantau(); if (akhir.masalah) return salah(akhir.masalah); if (akhir.tanya) return ragu(akhir.tanya); return beres(akhir.selesai); }
    if (mati) salah('Prosesnya berhenti sebelum selesai. Klik Coba lagi, nanti lanjut dari langkah terakhir.');
  }
  function tc(s) { var m = Math.floor(s / 60), d = Math.floor(s % 60); return m + ':' + (d < 10 ? '0' : '') + d; }
  function beres(r) {
    hasil = r; S.pid = 0; simpan();
    $('ring').textContent = String(r.menit).replace('.', ',') + ' menit, ' + r.potongan + ' potongan. Wide ' + (r.persen.WIDE || 0) + '% dari video.';
    $('cekt').textContent = r.cek.length ? 'Tonton dulu bagian ini (ada marker CEK di timeline):' : 'Tetap tonton sekali sebelum upload.';
    var u = $('cek'); u.textContent = ''; r.cek.forEach(function (c) { var li = document.createElement('li'), b = document.createElement('b'); b.textContent = tc(c[0]); li.appendChild(b); li.appendChild(document.createTextNode(c[1])); u.appendChild(li); });
    lihat('beres'); tombol(S.masuk);
    if (!S.masuk) ps('project').then(function (p) { if (p.ok && p.data && p.data === S.project) masukkan(); });      // project masih sama -> langsung masuk timeline
  }
  function tombol(sudah) { $('masuk').textContent = sudah ? 'Masukkan sekali lagi' : 'Masukkan ke timeline'; $('masuk').className = sudah ? 'biasa' : 'utama'; }
  function masukkan() {
    $('masuk').disabled = true; $('masuk').textContent = 'Sedang dimasukkan…';
    return ps('masukkan', [hasil.xml, hasil.sequence]).then(function (r) { $('masuk').disabled = false; S.masuk = S.masuk || r.ok; simpan(); tombol(S.masuk); if (!r.ok) $('cekt').textContent = r.data; });
  }
  function ragu(T) {
    var q = $('tq'), pilih = {}; q.textContent = ''; S.pid = 0; simpan(); $('lanjut').disabled = true;
    T.mic.forEach(function (m, n) {
      var d = document.createElement('div'), a = document.createElement('audio'), g = document.createElement('div'); d.className = 'orang'; g.className = 'gb'; a.controls = true; a.style.width = '100%'; a.src = url(m.suara); a.setAttribute('aria-label', 'Suara ' + (n + 1));
      T.kamera.filter(function (k) { return !k.wide; }).forEach(function (k) { var b = document.createElement('button'), i = document.createElement('img'); i.src = url(k.gambar) + '?' + Date.now(); i.alt = 'Kamera ' + (k.id + 1); b.setAttribute('aria-pressed', 'false'); b.appendChild(i);
        b.onclick = function () { pilih[m.id] = k.id; [].forEach.call(g.children, function (x) { x.setAttribute('aria-pressed', String(x === b)); }); $('lanjut').disabled = Object.keys(pilih).length < T.mic.length; }; g.appendChild(b); });
      d.appendChild(a); d.appendChild(g); q.appendChild(d);
    });
    $('lanjut').onclick = function () { var P = {}; Object.keys(pilih).forEach(function (m) { (P[pilih[m]] = P[pilih[m]] || []).push(Number(m)); }); mulai(S.folder, { wide: T.wide, punya: P, yakin: 1 }); };
    lihat('ragu');
  }
  // jendela mulai dari: folder terakhir -> folder project Premiere -> hardisk luar -> rumah (jangan kosong: Premiere melemparnya ke Documents)
  function awalFolder(proj) {
    proj = (proj || '').replace(/^\\\\\?\\/, '');      // Premiere Windows: \\?\C:\...
    var L = [S && S.folder ? path.dirname(S.folder) : '', proj ? path.dirname(proj) : ''];
    if (!WIN) try { if (fs.readdirSync('/Volumes').some(function (v) { return v[0] !== '.' && !fs.lstatSync('/Volumes/' + v).isSymbolicLink(); })) L.push('/Volumes'); } catch (e) {}
    return L.concat(os.homedir()).filter(function (p) { return p && fs.existsSync(p); })[0];
  }
  function pilihFolder() {
    ps('project').then(function (p) {
      var r = window.cep.fs.showOpenDialogEx(false, true, 'Pilih folder podcast', awalFolder(p.ok ? p.data : '')), f = r && r.data && r.data[0]; if (!f) return;
      if (/^file:/.test(f)) f = decodeURIComponent(f.replace(WIN ? /^file:\/\/(localhost)?\// : /^file:\/\/(localhost)?/, '')); else if (!fs.existsSync(f)) { try { f = decodeURIComponent(f); } catch (e) {} }
      mulai(f);
    });
  }
  $('taruh').onclick = pilihFolder; $('ganti').onclick = function () { lihat('siap'); }; $('lagi').onclick = function () { lihat('siap'); }; $('masuk').onclick = masukkan;
  $('ulang').onclick = function () { if (S && S.folder) mulai(S.folder); else lihat('siap'); }; $('log').onclick = function () { if (WIN) cp.spawn('notepad.exe', [LOG]); else cp.spawn('/usr/bin/open', ['-a', 'TextEdit', LOG]); };
  $('stop').onclick = function () { berhentiPantau(); try { if (WIN) cp.spawnSync('taskkill', ['/PID', String(S.pid), '/T', '/F'], { windowsHide: true }); else process.kill(-S.pid, 'SIGTERM'); } catch (e) {} S.pid = 0; simpan(); lihat('siap'); };
  document.body.addEventListener('dragover', function (e) { e.preventDefault(); $('taruh').className = 'masuk'; }); document.body.addEventListener('dragleave', function () { $('taruh').className = ''; });
  document.body.addEventListener('drop', function (e) { e.preventDefault(); $('taruh').className = ''; var f = e.dataTransfer.files[0]; if ($('siap').hidden || !f) return; if (f.path && fs.existsSync(f.path) && fs.statSync(f.path).isDirectory()) mulai(f.path); });
  function arti() { [].forEach.call(document.querySelectorAll('[name=gaya]'), function (r) { r.parentNode.className = r.checked ? 'pilih' : ''; }); $('artigaya').textContent = document.querySelector('[name=gaya]:checked').getAttribute('data-arti'); }
  [].forEach.call(document.querySelectorAll('[name=gaya]'), function (r) { if (r.value === localStorage.getItem('gaya')) r.checked = true; r.onchange = function () { localStorage.setItem('gaya', r.value); arti(); }; }); arti();
  try { S = JSON.parse(fs.readFileSync(ST, 'utf8')); } catch (e) {}
  if (S && S.pid) pantau();           // panel ditutup di tengah jalan: sambung lagi
})();
