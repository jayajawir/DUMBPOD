// Menjalankan panel.js ASLI dengan Premiere tiruan: klik pilih folder -> mesin hidup -> pesan sampai -> tombol Berhenti mematikan mesin.
const fs = require('fs'), os = require('os'), path = require('path'), cp = require('child_process'), WIN = process.platform === 'win32';
const EXT = WIN ? path.join(process.env.APPDATA, 'Adobe/CEP/extensions/com.masjaya.dumbpod') : path.join(os.homedir(), 'Library/Application Support/Adobe/CEP/extensions/com.masjaya.dumbpod');
const T = fs.mkdtempSync(path.join(os.tmpdir(), 'dumbpod tes ')), E = {}, el = i => E[i] = E[i] || { id: i, style: {}, hidden: false, children: [], appendChild() {}, setAttribute() {}, getAttribute: () => '', textContent: '' };
const radio = { value: 'calm', checked: true, parentNode: {}, getAttribute: () => 'x' };
global.window = { cep: { fs: { showOpenDialogEx: (a, b, c, awal) => { if (!fs.existsSync(awal)) throw Error('folder awal salah: ' + awal); return { data: [T.replace(/\\/g, '/')] }; } } } };
global.document = { getElementById: el, querySelector: () => radio, querySelectorAll: () => [radio], createElement: () => el('x' + Math.random()), createTextNode: () => ({}), body: { addEventListener() {} } };
global.localStorage = { getItem: () => null, setItem() {} }; global.SystemPath = { EXTENSION: 'e' };
global.CSInterface = function () { this.getSystemPath = () => EXT.replace(/\\/g, '/'); this.evalScript = (s, f) => setTimeout(() => f(JSON.stringify({ ok: true, data: WIN ? '\\\\?\\' + path.join(T, 'a.prproj') : path.join(T, 'a.prproj') })), 5); };
const tidur = ms => new Promise(r => setTimeout(r, ms)), gagal = m => { console.error('GAGAL:', m, '|', el('sj').textContent, '|', el('st').textContent); process.exit(1); };
const DATA = WIN ? path.join(process.env.LOCALAPPDATA, 'DUMBPOD') : path.join(os.homedir(), 'Library/Application Support/DUMBPOD'), ST = path.join(DATA, 'panel.json'), LOG = path.join(DATA, 'catatan.txt');
const lama = [ST, LOG].map(f => fs.existsSync(f) ? fs.readFileSync(f) : null), hidup = p => { try { process.kill(p, 0); return true; } catch (e) { return false; } };
(async () => {
  global.require = require; (0, eval)(fs.readFileSync(path.join(EXT, 'client/panel.js'), 'utf8'));
  // 1. folder kosong: pesan yang benar harus sampai ke layar
  el('taruh').onclick(); for (let n = 0; n < 120 && !/nggak nemu video/.test(el('st').textContent); n++) await tidur(500);
  if (!/nggak nemu video/.test(el('st').textContent)) gagal('pesan folder kosong tidak sampai'); console.log('pesan sampai:', el('st').textContent);
  // 2. video panjang tanpa suara cocok: mesin bekerja, lalu dihentikan
  const py = path.join(DATA, WIN ? 'venv/Scripts/python.exe' : 'venv/bin/python'), ff = cp.execFileSync(py, ['-c', 'import sys;sys.path.insert(0,sys.argv[1]);import alat;print(alat.FF)', path.join(EXT, 'mesin')]).toString().trim();
  for (const n of ['A', 'B', 'C']) cp.execFileSync(ff, ['-v', 'error', '-f', 'lavfi', '-i', 'color=gray:s=320x180:r=25', '-f', 'lavfi', '-i', 'anoisesrc=a=0.1:seed=' + n.charCodeAt(0), '-t', '900', '-c:v', 'libx264', '-preset', 'ultrafast', '-c:a', 'aac', path.join(T, n + '.mp4')]);
  for (const n of ['1', '2']) cp.execFileSync(ff, ['-v', 'error', '-f', 'lavfi', '-i', 'anoisesrc=a=0.1:r=48000:seed=9' + n, '-t', '900', path.join(T, 'TRACK0' + n + '.wav')]);
  el('ulang').onclick(); let pid = 0; for (let n = 0; n < 100 && !pid; n++) { await tidur(30); try { pid = JSON.parse(fs.readFileSync(ST)).pid; } catch (e) {} }
  if (!pid || !hidup(pid)) gagal('mesin tidak hidup'); await tidur(700); if (!hidup(pid)) gagal('mesin mati terlalu cepat');
  el('stop').onclick(); await tidur(1500); if (hidup(pid)) gagal('tombol Berhenti tidak mematikan mesin'); console.log('Berhenti: mesin', pid, 'mati'); 
  if (WIN && /dumbpod\.py/.test(cp.execSync('powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \\"Name like \'python%\'\\" | ForEach-Object CommandLine"').toString())) gagal('masih ada python tertinggal');
  [ST, LOG].forEach((f, i) => lama[i] ? fs.writeFileSync(f, lama[i]) : fs.rmSync(f, { force: true })); fs.rmSync(T, { recursive: true, force: true, maxRetries: 5, retryDelay: 300 }); console.log('LOLOS'); process.exit(0);
})().catch(e => gagal(e.stack));
