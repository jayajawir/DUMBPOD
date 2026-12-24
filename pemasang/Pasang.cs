// Pemasang DUMBPOD satu jendela. Isinya zip DUMBPOD (sumber daya "paket"); pekerjaannya tetap PASANG.bat, jendela ini menampilkan kemajuannya.
// Dirakit di Windows dengan csc bawaan .NET Framework (C# 5). Mode tes: Pasang-DUMBPOD.exe /otomatis FOLDER_FOTO
using System; using System.Diagnostics; using System.Drawing; using System.Drawing.Drawing2D; using System.Drawing.Imaging; using System.Globalization; using System.IO; using System.IO.Compression; using System.Reflection; using System.Text; using System.Text.RegularExpressions; using System.Threading; using System.Windows.Forms;
[assembly: AssemblyTitle("Pasang DUMBPOD")] [assembly: AssemblyProduct("DUMBPOD")] [assembly: AssemblyVersion("0.2.0.0")]
class Batang : Control {
  public double Nilai; public Batang() { DoubleBuffered = true; }
  protected override void OnPaint(PaintEventArgs e) { e.Graphics.Clear(Color.FromArgb(44, 44, 44)); using (var b = new SolidBrush(Jendela.Kuning)) e.Graphics.FillRectangle(b, 0, 0, (float)(Width * Math.Min(1, Nilai / 100)), Height); }
}
class Jendela : Form {
  public static Color Kuning = Color.FromArgb(255, 214, 10), Hitam = Color.FromArgb(18, 18, 18), Terang = Color.FromArgb(245, 243, 234), Redup = Color.FromArgb(181, 177, 162);
  string DATA = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "DUMBPOD"), PANEL = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData), @"Adobe\CEP\extensions\com.masjaya.dumbpod");
  Label judul = new Label(), isi = new Label(), ket = new Label(); Batang batang = new Batang(); Button utama = new Button(), kedua = new Button(); System.Windows.Forms.Timer jam = new System.Windows.Forms.Timer();
  Process p; bool jalan, batal; double dasar, rentang; double persen = -1; DateTime mulaiTahap; string pesan = "", akhir = ""; string foto; public int Kode = 1; Action klikUtama, klikKedua; float K;
  int S(int x) { return (int)(x * K); }
  public Jendela(string foto) {
    this.foto = foto; using (var g = CreateGraphics()) K = g.DpiX / 96f;
    Text = "Pasang DUMBPOD"; BackColor = Hitam; ForeColor = Terang; Font = new Font("Segoe UI", 10.5f); FormBorderStyle = FormBorderStyle.FixedSingle; MaximizeBox = false; StartPosition = FormStartPosition.CenterScreen; ClientSize = new Size(S(460), S(350)); try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }
    var merek = new Label { Text = "DUMBPOD", Font = new Font("Segoe UI", 25f, FontStyle.Bold), ForeColor = Kuning, Location = new Point(S(24), S(18)), Size = new Size(S(412), S(52)) };
    judul.Font = new Font("Segoe UI", 13f, FontStyle.Bold); Taruh(judul, 24, 82, 412, 30); Taruh(isi, 26, 116, 410, 100); isi.ForeColor = Redup; Taruh(batang, 28, 222, 404, 10); Taruh(ket, 26, 238, 410, 26); ket.ForeColor = Redup;
    Tombol(utama, Kuning, Hitam); Taruh(utama, 28, 284, 250, 44); Tombol(kedua, Color.FromArgb(44, 44, 44), Terang); Taruh(kedua, 288, 284, 144, 44); Controls.Add(merek);
    utama.Click += delegate { klikUtama(); }; kedua.Click += delegate { klikKedua(); }; AcceptButton = utama;
    jam.Interval = 200; jam.Tick += delegate { Gerak(); }; Awal();
    FormClosing += delegate(object s, FormClosingEventArgs e) { if (!jalan) return; if (MessageBox.Show(this, "Pemasangan belum selesai. Berhenti sekarang? Yang sudah terunduh tidak diulang nanti.", "DUMBPOD", MessageBoxButtons.YesNo) == DialogResult.Yes) Matikan(); else e.Cancel = true; };
    if (foto != null) Shown += delegate { Foto("1-awal"); Mulai(); };
  }
  void Taruh(Control c, int x, int y, int w, int h) { c.Location = new Point(S(x), S(y)); c.Size = new Size(S(w), S(h)); Controls.Add(c); }
  void Tombol(Button b, Color latar, Color tulisan) { b.FlatStyle = FlatStyle.Flat; b.FlatAppearance.BorderSize = 0; b.BackColor = latar; b.ForeColor = tulisan; b.Font = new Font("Segoe UI", 10.5f, FontStyle.Bold); b.Cursor = Cursors.Hand; }
  void Tampil(string j, string i, string k, bool bt, string u, Action ku, string d, Action kd) { judul.Text = j; isi.Text = i; ket.Text = k; batang.Visible = bt; utama.Visible = u != null; utama.Text = u; klikUtama = ku; kedua.Visible = d != null; kedua.Text = d; klikKedua = kd; }
  bool Terpasang() { return Directory.Exists(PANEL); }
  void Awal() {
    bool ada = Terpasang();
    Tampil(ada ? "DUMBPOD sudah terpasang" : "Satu klik, semuanya dipasang", (ada ? "Klik Pasang ulang untuk memperbarui. AI yang sudah ada tidak diunduh lagi." : "Panel Premiere, ffmpeg, dan semua AI-nya masuk sekaligus. Sekali saja, setelah itu bisa dipakai tanpa internet.") + "\n\nButuh internet sekitar 3 GB dan ruang kosong 8 GB di drive C.", "", false, ada ? "Pasang ulang" : "Pasang", Mulai, ada ? "Copot" : null, Copot);
  }
  void Mulai() {
    if (Process.GetProcessesByName("Adobe Premiere Pro").Length > 0) { Tampil("Tutup Premiere dulu", "Simpan pekerjaanmu, tutup Premiere, lalu klik Lanjut.", "", false, "Lanjut", Mulai, "Batal", Awal); return; }
    jalan = true; batal = false; pesan = akhir = ""; batang.Nilai = 0; Tahap(0, 2, "Menyiapkan"); Tampil("Sedang memasang", "Boleh ditinggal kerja yang lain. Jangan matikan laptop atau tutup jendela ini.", "Menyiapkan", true, null, null, "Berhenti", Close); jam.Start();
    new Thread(Kerja) { IsBackground = true }.Start();
  }
  void Kerja() {
    int kode = 1; string log = Path.Combine(DATA, "pasang.txt");
    try {
      string paket = Path.Combine(DATA, "paket"); Directory.CreateDirectory(DATA); if (Directory.Exists(paket)) Directory.Delete(paket, true); Directory.CreateDirectory(paket);
      using (var z = new ZipArchive(Assembly.GetExecutingAssembly().GetManifestResourceStream("paket"))) z.ExtractToDirectory(paket);
      var i = new ProcessStartInfo("cmd.exe", "/d /c \"call PASANG.bat 2>&1\"") { WorkingDirectory = Path.Combine(paket, "DUMBPOD"), UseShellExecute = false, CreateNoWindow = true, RedirectStandardOutput = true, StandardOutputEncoding = new UTF8Encoding(false) };
      i.EnvironmentVariables["DUMBPOD_OTOMATIS"] = "1"; i.EnvironmentVariables["DUMBPOD_JENDELA"] = "1";
      using (var w = new StreamWriter(log, false, new UTF8Encoding(false))) {
        w.AutoFlush = true; p = Process.Start(i); var b = new StringBuilder(); int c;
        while ((c = p.StandardOutput.Read()) >= 0) { if (c == '\r' || c == '\n') { if (b.Length > 0) { Baris(b.ToString(), w); b.Clear(); } } else b.Append((char)c); }
        if (b.Length > 0) Baris(b.ToString(), w); p.WaitForExit(); kode = p.ExitCode;
      }
    } catch (Exception e) { pesan = e.Message; }
    if (!batal && !IsDisposed) try { BeginInvoke((Action)delegate { Selesai(kode); }); } catch { }
  }
  void Baris(string s, StreamWriter w) {
    Match m = Regex.Match(s, @"^@@lapor (\d+) (\d+) (.+)$"); if (m.Success) { w.WriteLine(s); string t = m.Groups[3].Value.Trim(); double a = double.Parse(m.Groups[1].Value), r = double.Parse(m.Groups[2].Value); BeginInvoke((Action)delegate { Tahap(a, r, t); }); return; }
    m = Regex.Match(s, @"^[#=O\-\s]*?(\d{1,3}\.\d)%\s*$"); if (m.Success) { persen = double.Parse(m.Groups[1].Value, CultureInfo.InvariantCulture); return; }      // kemajuan curl
    if (Regex.IsMatch(s, @"^[#=O\-\s]+$")) return; w.WriteLine(s); s = s.Trim(); int k = s.IndexOf("BELUM BERHASIL:"); if (k >= 0) pesan = s.Substring(k + 15).Trim(); else if (s.Length > 0) akhir = s;
  }
  void Tahap(double a, double r, string t) { dasar = a; rentang = r; persen = -1; mulaiTahap = DateTime.Now; ket.Text = t; }
  void Gerak() {
    double f = persen >= 0 ? persen / 100 : 1 - Math.Exp(-(DateTime.Now - mulaiTahap).TotalSeconds / 90), t = dasar + rentang * f; batang.Nilai = Math.Max(batang.Nilai, batang.Nilai + (t - batang.Nilai) * .3); batang.Invalidate();
    if (foto != null) { if (persen > 40 && ket.Text.Contains("telinga")) Foto("2-jalan"); }
  }
  void Selesai(int kode) {
    jalan = false; jam.Stop(); Kode = kode;
    if (kode == 0) { batang.Nilai = 100; batang.Invalidate(); Tampil("Selesai, DUMBPOD siap dipakai", "Buka Premiere, lalu pilih menu\nWindow > Extensions > DUMBPOD.", "Semua AI sudah dites di laptop ini.", true, "Tutup", Close, null, null); }
    else Tampil("Belum berhasil", (pesan != "" ? pesan : akhir != "" ? akhir : "Pemasangannya berhenti di tengah jalan.").Replace("Buka PASANG.bat sekali lagi", "Klik Coba lagi").Replace("lalu buka PASANG.bat lagi", "lalu klik Coba lagi") + "\n\nKalau tetap gagal, kirim catatannya ke Mas Jaya.", "", false, "Coba lagi", Mulai, "Lihat catatan", delegate { Process.Start("notepad.exe", "\"" + Path.Combine(DATA, "pasang.txt") + "\""); });
    if (foto != null) { Foto(kode == 0 ? "3-selesai" : "3-gagal"); Close(); }
  }
  void Matikan() { batal = true; jalan = false; try { Diam("taskkill", "/PID " + p.Id + " /T /F"); } catch { } }
  static void Diam(string f, string a) { using (var q = Process.Start(new ProcessStartInfo(f, a) { UseShellExecute = false, CreateNoWindow = true })) q.WaitForExit(); }
  void Copot() {
    if (Process.GetProcessesByName("Adobe Premiere Pro").Length > 0) { Tampil("Tutup Premiere dulu", "Simpan pekerjaanmu, tutup Premiere, lalu klik Lanjut.", "", false, "Lanjut", Copot, "Batal", Awal); return; }
    if (MessageBox.Show(this, "Hapus panel DUMBPOD dan semua AI-nya dari laptop ini? Video, project, dan hasil di folder podcast tidak dihapus.", "Copot DUMBPOD", MessageBoxButtons.YesNo) != DialogResult.Yes) return;
    foreach (string d in new[] { DATA, PANEL }) if (Directory.Exists(d)) Diam("cmd.exe", "/d /c rmdir /s /q \"" + d + "\"");
    if (Directory.Exists(DATA) || Directory.Exists(PANEL)) Tampil("Belum tercopot semua", "Masih ada file yang dipakai. Tutup Premiere, lalu klik Coba lagi.", "", false, "Coba lagi", Copot, "Tutup", Close); else Tampil("DUMBPOD sudah dicopot", "Video, project, dan hasilnya tetap ada.", "", false, "Tutup", Close, null, null);
  }
  void Foto(string n) { string f = Path.Combine(foto, n + ".png"); if (File.Exists(f)) return; Refresh(); using (var b = new Bitmap(Width, Height)) { DrawToBitmap(b, new Rectangle(0, 0, Width, Height)); b.Save(f, ImageFormat.Png); } }
  [System.Runtime.InteropServices.DllImport("user32.dll")] static extern bool SetProcessDPIAware();
  [STAThread] static int Main(string[] a) {
    SetProcessDPIAware(); Application.EnableVisualStyles(); Application.SetCompatibleTextRenderingDefault(false); string f = a.Length > 1 && a[0] == "/otomatis" ? a[1] : null; if (f != null) Directory.CreateDirectory(f);
    var j = new Jendela(f); Application.Run(j); return j.Kode;
  }
}
