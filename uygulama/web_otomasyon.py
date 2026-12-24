import os
import re
import sqlite3
import hashlib
from functools import wraps
from flask import Flask, request, redirect, url_for, session, render_template_string, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "degistir_bunu_env_ile_2026_x9k2")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "ikinci_el.db")

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def hash_pw(pw: str) -> str:
    return hashlib.sha256(pw.encode("utf-8")).hexdigest()

def check_password_policy(pw: str):
    if len(pw) < 8:
        return False, "Şifre en az 8 karakter olmalıdır."
    if not re.search(r"[A-ZÇĞİÖŞÜ]", pw):
        return False, "Şifre en az 1 büyük harf içermelidir."
    if not re.search(r"[a-zçğıöşü]", pw):
        return False, "Şifre en az 1 küçük harf içermelidir."
    if not re.search(r"\d", pw):
        return False, "Şifre en az 1 rakam içermelidir."
    if not re.search(r"[^A-Za-zÇĞİÖŞÜçğıöşü0-9]", pw):
        return False, "Şifre en az 1 özel karakter (!, @, #, *, ., _ vb.) içermelidir."
    return True, ""

def validate_phone(raw_phone: str):
    raw = raw_phone.strip()
    if re.search(r"[A-Za-zÇĞİÖŞÜçğıöşü]", raw):
        return False, "Telefon numarasında harf bulunamaz. Sadece rakam giriniz."
    digits = re.sub(r"\D", "", raw)
    if not (10 <= len(digits) <= 11):
        return False, "Telefon numarası 10 veya 11 haneli olmalıdır (Örn: 0555 123 45 67)."
    return True, digits

def validate_address(raw_addr: str):
    addr = raw_addr.strip()
    if not addr:
        return True, None
    if len(addr) < 5:
        return False, "Adres en az 5 karakter olmalıdır (Örn: Edremit, Van)."
    if re.fullmatch(r"[\d\s\W]+", addr):
        return False, "Adres sadece rakam veya sembollerden oluşamaz."
    return True, addr

def init_db():
    with get_conn() as conn:
        cur = conn.cursor()
        cur.executescript("""
            CREATE TABLE IF NOT EXISTS Kullanici (
                kullanici_id INTEGER PRIMARY KEY AUTOINCREMENT,
                kullanici_adi TEXT NOT NULL UNIQUE,
                ad_soyad TEXT NOT NULL,
                rol TEXT NOT NULL CHECK (rol IN ('Sahip', 'Personel')),
                eposta TEXT UNIQUE,
                parola_hash TEXT
            );

            CREATE TABLE IF NOT EXISTS Kategori (
                kategori_id INTEGER PRIMARY KEY AUTOINCREMENT,
                kategori_adi TEXT NOT NULL UNIQUE
            );

            CREATE TABLE IF NOT EXISTS Musteri (
                musteri_id INTEGER PRIMARY KEY AUTOINCREMENT,
                ad_soyad TEXT NOT NULL,
                telefon TEXT NOT NULL,
                adres TEXT
            );

            CREATE TABLE IF NOT EXISTS Urun (
                urun_id INTEGER PRIMARY KEY AUTOINCREMENT,
                kategori_id INTEGER NOT NULL,
                marka TEXT,
                model TEXT,
                seri_no TEXT,
                durum TEXT,
                stok_durumu TEXT NOT NULL DEFAULT 'Stokta',
                FOREIGN KEY (kategori_id) REFERENCES Kategori(kategori_id)
            );

            CREATE TABLE IF NOT EXISTS Alim (
                alim_id INTEGER PRIMARY KEY AUTOINCREMENT,
                urun_id INTEGER NOT NULL,
                satici_musteri_id INTEGER NOT NULL,
                kaydeden_kullanici_id INTEGER NOT NULL,
                alis_fiyati REAL NOT NULL,
                alis_tarihi TEXT NOT NULL,
                notlar TEXT,
                FOREIGN KEY (urun_id) REFERENCES Urun(urun_id),
                FOREIGN KEY (satici_musteri_id) REFERENCES Musteri(musteri_id),
                FOREIGN KEY (kaydeden_kullanici_id) REFERENCES Kullanici(kullanici_id)
            );

            CREATE TABLE IF NOT EXISTS Satis (
                satis_id INTEGER PRIMARY KEY AUTOINCREMENT,
                urun_id INTEGER NOT NULL,
                alici_musteri_id INTEGER NOT NULL,
                kaydeden_kullanici_id INTEGER NOT NULL,
                satis_fiyati REAL NOT NULL,
                satis_tarihi TEXT NOT NULL,
                odeme_sekli TEXT NOT NULL,
                FOREIGN KEY (urun_id) REFERENCES Urun(urun_id),
                FOREIGN KEY (alici_musteri_id) REFERENCES Musteri(musteri_id),
                FOREIGN KEY (kaydeden_kullanici_id) REFERENCES Kullanici(kullanici_id)
            );

            CREATE TABLE IF NOT EXISTS KasaHareketi (
                hareket_id INTEGER PRIMARY KEY AUTOINCREMENT,
                tarih TEXT NOT NULL,
                tutar REAL NOT NULL,
                yon TEXT NOT NULL CHECK (yon IN ('Giriş', 'Çıkış')),
                alim_id INTEGER,
                satis_id INTEGER,
                FOREIGN KEY (alim_id) REFERENCES Alim(alim_id),
                FOREIGN KEY (satis_id) REFERENCES Satis(satis_id)
            );
        """)

        # İlk kurulumda örnek verileri ekle
        cur.execute("SELECT COUNT(*) FROM Kullanici")
        if cur.fetchone()[0] == 0:
            cur.execute(
                "INSERT INTO Kullanici (kullanici_adi, ad_soyad, rol, eposta, parola_hash) VALUES (?, ?, ?, ?, ?)",
                ("sahip", "Sistem Yöneticisi", "Sahip", "yonetici@ornekspot.com", hash_pw("Ornek123!"))
            )
            cur.execute(
                "INSERT INTO Kullanici (kullanici_adi, ad_soyad, rol, eposta, parola_hash) VALUES (?, ?, ?, ?, ?)",
                ("personel1", "Örnek Personel", "Personel", "personel@ornekspot.com", hash_pw("Personel123!"))
            )

        cur.execute("SELECT COUNT(*) FROM Kategori")
        if cur.fetchone()[0] == 0:
            cur.executemany("INSERT INTO Kategori (kategori_adi) VALUES (?)", [
                ("Cep Telefonu",), ("Bilgisayar",), ("Beyaz Eşya",), ("Televizyon",), ("Mobilya",)
            ])

        cur.execute("SELECT COUNT(*) FROM Musteri")
        if cur.fetchone()[0] == 0:
            cur.executemany("INSERT INTO Musteri (ad_soyad, telefon, adres) VALUES (?, ?, ?)", [
                ("Ahmet Yılmaz", "05551112233", "Edremit, Van"),
                ("Ayşe Kaya", "05552223344", "İpekyolu, Van"),
                ("Mehmet Demir", "05553334455", "Tuşba, Van"),
                ("Elif Yıldız", "05554445566", "Çankaya, Ankara")
            ])

        cur.execute("SELECT COUNT(*) FROM Urun")
        if cur.fetchone()[0] == 0:
            # Örnek stoktaki ürünler
            cur.execute("INSERT INTO Urun (kategori_id, marka, model, seri_no, durum, stok_durumu) VALUES (1, 'Apple', 'iPhone 13 128GB', 'SN1001', 'Çok İyi', 'Stokta')")
            u1 = cur.lastrowid
            cur.execute("INSERT INTO Alim (urun_id, satici_musteri_id, kaydeden_kullanici_id, alis_fiyati, alis_tarihi, notlar) VALUES (?, 1, 1, 22000, date('now', '-5 days'), 'Kutulu')", (u1,))
            a1 = cur.lastrowid
            cur.execute("INSERT INTO KasaHareketi (tarih, tutar, yon, alim_id) VALUES (date('now', '-5 days'), 22000, 'Çıkış', ?)", (a1,))

            cur.execute("INSERT INTO Urun (kategori_id, marka, model, seri_no, durum, stok_durumu) VALUES (2, 'Lenovo', 'ThinkPad E15', 'SN2002', 'İyi', 'Stokta')")
            u2 = cur.lastrowid
            cur.execute("INSERT INTO Alim (urun_id, satici_musteri_id, kaydeden_kullanici_id, alis_fiyati, alis_tarihi, notlar) VALUES (?, 2, 1, 14500, date('now', '-3 days'), 'Şarj aleti var')", (u2,))
            a2 = cur.lastrowid
            cur.execute("INSERT INTO KasaHareketi (tarih, tutar, yon, alim_id) VALUES (date('now', '-3 days'), 14500, 'Çıkış', ?)", (a2,))

            # Örnek satılmış ürün
            cur.execute("INSERT INTO Urun (kategori_id, marka, model, seri_no, durum, stok_durumu) VALUES (3, 'Arçelik', 'Çamaşır Makinesi 9kg', 'SN3003', 'İyi', 'Satıldı')")
            u3 = cur.lastrowid
            cur.execute("INSERT INTO Alim (urun_id, satici_musteri_id, kaydeden_kullanici_id, alis_fiyati, alis_tarihi, notlar) VALUES (?, 3, 1, 8000, date('now', '-10 days'), 'Sorunsuz')", (u3,))
            a3 = cur.lastrowid
            cur.execute("INSERT INTO KasaHareketi (tarih, tutar, yon, alim_id) VALUES (date('now', '-10 days'), 8000, 'Çıkış', ?)", (a3,))
            cur.execute("INSERT INTO Satis (urun_id, alici_musteri_id, kaydeden_kullanici_id, satis_fiyati, satis_tarihi, odeme_sekli) VALUES (?, 4, 1, 11500, date('now', '-2 days'), 'Havale')", (u3,))
            s3 = cur.lastrowid
            cur.execute("INSERT INTO KasaHareketi (tarih, tutar, yon, satis_id) VALUES (date('now', '-2 days'), 11500, 'Giriş', ?)", (s3,))

        conn.commit()

def unique_username(cur, eposta: str) -> str:
    base = eposta.split("@")[0][:40]
    candidate = base
    i = 1
    while True:
        cur.execute("SELECT 1 FROM Kullanici WHERE LOWER(kullanici_adi) = ?", (candidate.lower(),))
        if not cur.fetchone():
            return candidate
        i += 1
        candidate = f"{base}{i}"

# ---------------- YETKİ DECORATORLARI ----------------
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return decorated

def owner_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        if session.get("user_role") != "Sahip":
            flash("Bu işlem veya sayfa için 'Sahip' yetkisi gereklidir.", "error")
            return redirect(url_for("index", tab="stok"))
        return f(*args, **kwargs)
    return decorated

# ---------------- HTML ŞABLONLARI ----------------
LOGIN_HTML = r"""
<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8">
  <title>Giriş Yap — Örnek Spot & İkinci El</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-900 min-h-screen flex items-center justify-center p-4">
  <div class="bg-white rounded-2xl shadow-2xl w-full max-w-md overflow-hidden">
    <div class="bg-slate-950 p-6 text-center border-b border-slate-800">
      <h1 class="text-2xl font-bold text-white tracking-wide">ÖRNEK SPOT</h1>
      <p class="text-slate-400 text-sm mt-1">İkinci El Alım-Satım & Stok Yönetim Sistemi</p>
      <p class="text-[11px] text-emerald-400 mt-2">Personel ve Yönetici Giriş Paneli</p>
    </div>

    {% with messages = get_flashed_messages(with_categories=true) %}
      {% if messages %}
        <div class="px-6 pt-4 space-y-2">
          {% for cat, msg in messages %}
            <div class="p-3 rounded-lg text-sm font-medium {{ 'bg-red-50 text-red-700 border border-red-200' if cat=='error' else 'bg-emerald-50 text-emerald-700 border border-emerald-200' }}">
              {{ msg }}
            </div>
          {% endfor %}
        </div>
      {% endif %}
    {% endwith %}

    <div class="p-6">
      <div class="flex border-b border-slate-200 mb-6 text-sm">
        <button type="button" onclick="showTab('login')" id="btn-login" class="w-1/2 pb-3 font-bold border-b-2 border-blue-600 text-blue-600">Üye Girişi</button>
        <button type="button" onclick="showTab('register')" id="btn-register" class="w-1/2 pb-3 font-bold border-b-2 border-transparent text-slate-400 hover:text-slate-600">Yeni Üye (Personel)</button>
      </div>

      <form id="form-login" method="POST" action="/login" class="space-y-4">
        <div>
          <label class="block text-xs font-bold text-slate-700 uppercase mb-1">E-Posta Adresi</label>
          <input type="email" name="eposta" required placeholder="ornek@alanadi.com"
                 class="w-full px-3.5 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:border-blue-600">
        </div>
        <div>
          <label class="block text-xs font-bold text-slate-700 uppercase mb-1">Şifre</label>
          <input type="password" name="sifre" required placeholder="••••••"
                 class="w-full px-3.5 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:border-blue-600">
        </div>
        <button type="submit" class="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-2.5 rounded-lg text-sm transition shadow">
          Sisteme Giriş Yap →
        </button>
        <div class="p-3 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-600 text-center mt-2">
          <b>Şifrenizi mi unuttunuz?</b><br>
          Personel şifre sıfırlamak için yöneticiye (Sahip) ulaşabilir:<br>
          <span class="font-semibold text-slate-800">yonetici@ornekspot.com</span> • <span class="font-semibold text-slate-800">0555 000 00 00</span>
        </div>
      </form>

      <form id="form-register" method="POST" action="/register" class="space-y-4 hidden">
        <div class="p-3 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-600">
          Yeni kayıtlar güvenlik gereği <b>Personel</b> yetkisiyle oluşturulur. Yetki değişikliği sadece Sahip tarafından yapılır.
        </div>
        <div>
          <label class="block text-xs font-bold text-slate-700 uppercase mb-1">Ad Soyad</label>
          <input type="text" name="ad_soyad" required placeholder="Adınız Soyadınız"
                 class="w-full px-3.5 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:border-blue-600">
        </div>
        <div>
          <label class="block text-xs font-bold text-slate-700 uppercase mb-1">E-Posta Adresi</label>
          <input type="email" name="eposta" required placeholder="ornek@alanadi.com"
                 class="w-full px-3.5 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:border-blue-600">
        </div>
        <div>
          <label class="block text-xs font-bold text-slate-700 uppercase mb-1">Şifre Belirle</label>
          <input type="password" name="sifre" required minlength="8"
                 placeholder="Örn: Ornek123!"
                 class="w-full px-3.5 py-2.5 border border-slate-300 rounded-lg text-sm focus:outline-none focus:border-blue-600">
          <p class="text-[11px] text-slate-500 mt-1">
            En az 8 karakter, 1 büyük harf, 1 küçük harf, 1 rakam ve 1 özel karakter (!, @, #, *, .) içermelidir.
          </p>
        </div>
        <button type="submit" class="w-full bg-emerald-600 hover:bg-emerald-700 text-white font-bold py-2.5 rounded-lg text-sm transition shadow">
          + Üye Ol ve Kaydet
        </button>
      </form>
    </div>
  </div>
  <script>
    function showTab(t) {
      document.getElementById('form-login').classList.toggle('hidden', t !== 'login');
      document.getElementById('form-register').classList.toggle('hidden', t !== 'register');
      document.getElementById('btn-login').className = t === 'login'
        ? 'w-1/2 pb-3 font-bold border-b-2 border-blue-600 text-blue-600'
        : 'w-1/2 pb-3 font-bold border-b-2 border-transparent text-slate-400';
      document.getElementById('btn-register').className = t === 'register'
        ? 'w-1/2 pb-3 font-bold border-b-2 border-blue-600 text-blue-600'
        : 'w-1/2 pb-3 font-bold border-b-2 border-transparent text-slate-400';
    }
  </script>
</body>
</html>
"""

DASHBOARD_HTML = r"""
<!DOCTYPE html>
<html lang="tr">
<head>
  <meta charset="UTF-8">
  <title>Örnek Spot — Yönetim Paneli</title>
  <script src="https://cdn.tailwindcss.com"></script>
</head>
<body class="bg-slate-100 text-slate-800 flex min-h-screen">

  <aside class="w-64 bg-slate-950 text-slate-300 flex flex-col justify-between fixed h-full">
    <div>
      <div class="p-6 border-b border-slate-800">
        <h1 class="text-lg font-extrabold text-white tracking-wide">ÖRNEK SPOT</h1>
        <p class="text-xs text-slate-400 mt-0.5">Stok & Alım-Satım Otomasyonu</p>
      </div>
      <nav class="p-3 space-y-1 text-sm font-semibold">
        {% if user_role == 'Sahip' %}
        <a href="/?tab=rapor" class="flex items-center gap-3 px-4 py-3 rounded-xl {{ 'bg-blue-600 text-white' if tab=='rapor' else 'hover:bg-slate-900' }}">📊 Raporlar & Kâr</a>
        {% endif %}
        <a href="/?tab=stok" class="flex items-center gap-3 px-4 py-3 rounded-xl {{ 'bg-blue-600 text-white' if tab=='stok' else 'hover:bg-slate-900' }}">📦 Stok & Ürünler</a>
        <a href="/?tab=alim" class="flex items-center gap-3 px-4 py-3 rounded-xl {{ 'bg-blue-600 text-white' if tab=='alim' else 'hover:bg-slate-900' }}">📥 Yeni Ürün Alımı</a>
        <a href="/?tab=satis" class="flex items-center gap-3 px-4 py-3 rounded-xl {{ 'bg-blue-600 text-white' if tab=='satis' else 'hover:bg-slate-900' }}">💳 Ürün Satışı</a>
        <a href="/?tab=musteri" class="flex items-center gap-3 px-4 py-3 rounded-xl {{ 'bg-blue-600 text-white' if tab=='musteri' else 'hover:bg-slate-900' }}">👥 Müşteri Portföyü</a>
        {% if user_role == 'Sahip' %}
        <a href="/?tab=kasa" class="flex items-center gap-3 px-4 py-3 rounded-xl {{ 'bg-blue-600 text-white' if tab=='kasa' else 'hover:bg-slate-900' }}">💰 Kasa & Kategori</a>
        <a href="/?tab=kullanicilar" class="flex items-center gap-3 px-4 py-3 rounded-xl {{ 'bg-blue-600 text-white' if tab=='kullanicilar' else 'hover:bg-slate-900' }}">🔐 Kullanıcılar</a>
        {% endif %}
      </nav>
    </div>

    <div class="p-4 m-3 bg-slate-900 rounded-xl border border-slate-800 text-xs">
      <div class="text-emerald-400 font-bold">● Veritabanı Aktif</div>
      <div class="mt-2 pt-2 border-t border-slate-800 text-slate-200 font-semibold">{{ user_name }} ({{ user_role }})</div>
      <div class="text-slate-400 truncate">{{ user_email }}</div>
      <a href="/logout" class="mt-3 block text-center bg-red-500/10 hover:bg-red-500/20 text-red-400 font-bold py-1.5 rounded-lg border border-red-500/30">Çıkış Yap</a>
    </div>
  </aside>

  <main class="ml-64 flex-1 p-8">
    {% with messages = get_flashed_messages(with_categories=true) %}
      {% if messages %}
        <div class="mb-6 space-y-2">
          {% for cat, msg in messages %}
            <div class="p-4 rounded-xl text-sm font-semibold shadow-sm {{ 'bg-red-50 text-red-700 border border-red-200' if cat=='error' else 'bg-emerald-50 text-emerald-700 border border-emerald-200' }}">
              {{ msg }}
            </div>
          {% endfor %}
        </div>
      {% endif %}
    {% endwith %}

    {% if tab == 'rapor' and user_role == 'Sahip' %}
      <h2 class="text-2xl font-bold text-slate-900 mb-6">Genel Bakış, Kâr & Raporlar (R1, R3, R5, R6)</h2>
      <div class="grid grid-cols-5 gap-4 mb-6">
        <div class="bg-white p-5 rounded-2xl border border-slate-200 border-t-4 border-t-emerald-500">
          <div class="text-xs font-bold text-slate-400 uppercase">Kasa Girişi</div>
          <div class="text-xl font-extrabold text-emerald-600 mt-2">{{ "{:,.2f}".format(kpi.giris) }} ₺</div>
        </div>
        <div class="bg-white p-5 rounded-2xl border border-slate-200 border-t-4 border-t-rose-500">
          <div class="text-xs font-bold text-slate-400 uppercase">Kasa Çıkışı</div>
          <div class="text-xl font-extrabold text-rose-600 mt-2">{{ "{:,.2f}".format(kpi.cikis) }} ₺</div>
        </div>
        <div class="bg-white p-5 rounded-2xl border border-slate-200 border-t-4 border-t-slate-800">
          <div class="text-xs font-bold text-slate-400 uppercase">Net Kasa</div>
          <div class="text-xl font-extrabold text-slate-900 mt-2">{{ "{:,.2f}".format(kpi.net_kasa) }} ₺</div>
        </div>
        <div class="bg-white p-5 rounded-2xl border border-slate-200 border-t-4 border-t-amber-500">
          <div class="text-xs font-bold text-slate-400 uppercase">Stok Maliyeti</div>
          <div class="text-xl font-extrabold text-amber-600 mt-2">{{ "{:,.2f}".format(kpi.stok_maliyet) }} ₺</div>
        </div>
        <div class="bg-white p-5 rounded-2xl border border-slate-200 border-t-4 border-t-violet-600">
          <div class="text-xs font-bold text-slate-400 uppercase">Net Kâr</div>
          <div class="text-xl font-extrabold text-violet-600 mt-2">{{ "{:,.2f}".format(kpi.net_kar) }} ₺</div>
        </div>
      </div>

      <div class="grid grid-cols-3 gap-6 mb-6">
        <div class="bg-white p-5 rounded-2xl border border-slate-200">
          <h3 class="text-sm font-bold text-slate-800 mb-3">Aylık Özet (R1)</h3>
          <table class="w-full text-xs">
            <thead class="border-b text-slate-400"><tr><th class="py-1 text-left">Ay</th><th class="text-right">Giriş</th><th class="text-right">Çıkış</th></tr></thead>
            <tbody class="divide-y">
              {% for a in aylik_ozet %}
              <tr><td class="py-1.5 font-semibold">{{ a.ay }}</td><td class="text-right text-emerald-600">{{ "{:,.0f}".format(a.giris) }}</td><td class="text-right text-rose-600">{{ "{:,.0f}".format(a.cikis) }}</td></tr>
              {% endfor %}
            </tbody>
          </table>
        </div>
        <div class="bg-white p-5 rounded-2xl border border-slate-200">
          <h3 class="text-sm font-bold text-slate-800 mb-3">En Çok Ürün Alınan Müşteriler (R5)</h3>
          <ul class="text-xs divide-y">
            {% for m in top_saticilar %}
              <li class="py-1.5 flex justify-between"><span>{{ m.ad }}</span><span class="font-bold">{{ m.adet }} ürün ({{ "{:,.0f}".format(m.toplam) }} ₺)</span></li>
            {% endfor %}
          </ul>
        </div>
        <div class="bg-white p-5 rounded-2xl border border-slate-200">
          <h3 class="text-sm font-bold text-slate-800 mb-3">En Çok Satış Yapılan Müşteriler (R6)</h3>
          <ul class="text-xs divide-y">
            {% for m in top_alicilar %}
              <li class="py-1.5 flex justify-between"><span>{{ m.ad }}</span><span class="font-bold">{{ m.adet }} ürün ({{ "{:,.0f}".format(m.toplam) }} ₺)</span></li>
            {% endfor %}
          </ul>
        </div>
      </div>

      <div class="bg-white rounded-2xl border border-slate-200 overflow-hidden">
        <div class="p-4 border-b font-bold text-slate-900">Satılan Ürünler ve Kâr / Zarar Raporu (R3)</div>
        <table class="w-full text-sm text-left">
          <thead class="bg-slate-900 text-white text-xs uppercase">
            <tr>
              <th class="px-4 py-3">Ürün</th><th class="px-4 py-3">Satıcı</th><th class="px-4 py-3">Alıcı</th>
              <th class="px-4 py-3">Ödeme</th><th class="px-4 py-3 text-right">Alış</th><th class="px-4 py-3 text-right">Satış</th>
              <th class="px-4 py-3 text-right">Kâr</th><th class="px-4 py-3 text-center">Tarih</th><th class="px-4 py-3 text-center">İşlem</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            {% for r in kar_list %}
            <tr class="hover:bg-slate-50">
              <td class="px-4 py-3 font-semibold">{{ r.urun }}</td>
              <td class="px-4 py-3">{{ r.satici }}</td>
              <td class="px-4 py-3">{{ r.alici }}</td>
              <td class="px-4 py-3">{{ r.odeme }}</td>
              <td class="px-4 py-3 text-right">{{ "{:,.2f}".format(r.alis) }}</td>
              <td class="px-4 py-3 text-right">{{ "{:,.2f}".format(r.satis) }}</td>
              <td class="px-4 py-3 text-right font-bold {{ 'text-emerald-600' if r.kar >= 0 else 'text-rose-600' }}">{{ "{:+,.2f}".format(r.kar) }}</td>
              <td class="px-4 py-3 text-center text-slate-500">{{ r.tarih }}</td>
              <td class="px-4 py-3 text-center flex justify-center gap-1">
                <button type="button" onclick="openReceiptBtn(this)"
                        data-id="{{ r.satis_id }}" data-urun="{{ r.urun }}" data-alici="{{ r.alici }}"
                        data-odeme="{{ r.odeme }}" data-tutar="{{ '{:,.2f}'.format(r.satis) }}" data-tarih="{{ r.tarih }}"
                        class="px-2 py-1 bg-blue-50 text-blue-700 rounded text-xs font-bold">🧾 Fiş</button>
                <form method="POST" action="/satis_iptal/{{ r.satis_id }}" onsubmit="return confirm('Satış iptal edilip ürün tekrar stoğa alınsın mı?');">
                  <button type="submit" class="px-2 py-1 bg-rose-50 text-rose-700 rounded text-xs font-bold">İptal</button>
                </form>
              </td>
            </tr>
            {% endfor %}
          </tbody>
        </table>
      </div>
    {% endif %}

    {% if tab == 'stok' %}
      <h2 class="text-2xl font-bold text-slate-900 mb-6">Stok ve Ürün Envanteri ({{ urunler|length }} Ürün)</h2>
      <div class="bg-white rounded-2xl border border-slate-200 overflow-hidden">
        <table class="w-full text-sm text-left">
          <thead class="bg-slate-900 text-white text-xs uppercase">
            <tr>
              <th class="px-4 py-3">ID</th><th class="px-4 py-3">Kategori</th><th class="px-4 py-3">Marka / Model</th>
              <th class="px-4 py-3">Durum</th><th class="px-4 py-3 text-right">Alış (₺)</th><th class="px-4 py-3 text-center">Stok</th><th class="px-4 py-3 text-center">İşlem</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-100">
            {% for u in urunler %}
            <tr class="hover:bg-slate-50">
              <td class="px-4 py-3 font-bold">#{{ u.id }}</td>
              <td class="px-4 py-3">{{ u.kategori }}</td>
              <td class="px-4 py-3">
                <form method="POST" action="/urun_guncelle/{{ u.id }}" class="flex gap-1 items-center">
                  <input type="text" name="marka" value="{{ u.marka if u.marka!='-' else '' }}" class="w-24 px-2 py-1 border rounded text-xs">
                  <input type="text" name="model" value="{{ u.model if u.model!='-' else '' }}" class="w-28 px-2 py-1 border rounded text-xs">
                  <select name="durum" class="px-1 py-1 border rounded text-xs">
                    <option value="Çok İyi" {{ 'selected' if u.durum=='Çok İyi' }}>Çok İyi</option>
                    <option value="İyi" {{ 'selected' if u.durum=='İyi' }}>İyi</option>
                    <option value="Orta" {{ 'selected' if u.durum=='Orta' }}>Orta</option>
                  </select>
                  <button type="submit" class="px-2 py-1 bg-amber-100 text-amber-800 rounded text-xs font-bold">Kaydet</button>
                </form>
              </td>
              <td class="px-4 py-3">{{ u.durum }}</td>
              <td class="px-4 py-3 text-right">{{ "{:,.2f}".format(u.alis) }}</td>
              <td class="px-4 py-3 text-center">
                <span class="px-2 py-0.5 rounded-full text-xs font-bold {{ 'bg-emerald-100 text-emerald-700' if u.stok=='Stokta' else 'bg-slate-200 text-slate-600' }}">{{ u.stok }}</span>
              </td>
              <td class="px-4 py-3 text-center">
                {% if u.stok == 'Stokta' and user_role == 'Sahip' %}
                <form method="POST" action="/urun_sil/{{ u.id }}" onsubmit="return confirm('Bu ürünü silmek istediğinize emin misiniz?');">
                  <button type="submit" class="px-2 py-1 bg-rose-50 text-rose-600 rounded text-xs font-bold">Sil</button>
                </form>
                {% else %}
                  <span class="text-xs text-slate-400">—</span>
                {% endif %}
              </td>
            </tr>
            {% endfor %}
          </tbody>
        </table>
      </div>
    {% endif %}

    {% if tab == 'alim' %}
      <h2 class="text-2xl font-bold text-slate-900 mb-6">Yeni Ürün Alımı</h2>
      <div class="bg-white p-8 rounded-2xl border border-slate-200 max-w-2xl">
        <form method="POST" action="/alim_ekle" class="grid grid-cols-2 gap-4">
          <div><label class="text-xs font-bold">Kategori</label><select name="kategori_id" class="w-full px-3 py-2 border rounded-xl text-sm">{% for k in kategoriler %}<option value="{{ k.id }}">{{ k.ad }}</option>{% endfor %}</select></div>
          <div><label class="text-xs font-bold">Satıcı Müşteri</label><select name="satici_id" class="w-full px-3 py-2 border rounded-xl text-sm">{% for m in musteriler %}<option value="{{ m.id }}">{{ m.ad }}</option>{% endfor %}</select></div>
          <div><label class="text-xs font-bold">Marka</label><input type="text" name="marka" class="w-full px-3 py-2 border rounded-xl text-sm"></div>
          <div><label class="text-xs font-bold">Model</label><input type="text" name="model" class="w-full px-3 py-2 border rounded-xl text-sm"></div>
          <div><label class="text-xs font-bold">Seri No</label><input type="text" name="seri_no" class="w-full px-3 py-2 border rounded-xl text-sm"></div>
          <div><label class="text-xs font-bold">Durum</label><select name="durum" class="w-full px-3 py-2 border rounded-xl text-sm"><option>Çok İyi</option><option selected>İyi</option><option>Orta</option></select></div>
          <div><label class="text-xs font-bold">Alış Fiyatı (₺)</label><input type="number" step="0.01" min="1" name="alis_fiyati" required class="w-full px-3 py-2 border rounded-xl text-sm"></div>
          <div><label class="text-xs font-bold">Notlar</label><input type="text" name="notlar" class="w-full px-3 py-2 border rounded-xl text-sm"></div>
          <div class="col-span-2"><button type="submit" class="w-full bg-emerald-600 text-white font-bold py-3 rounded-xl text-sm">✔ Alımı Kaydet</button></div>
        </form>
      </div>
    {% endif %}

    {% if tab == 'satis' %}
      <h2 class="text-2xl font-bold text-slate-900 mb-6">Ürün Satışı</h2>
      <div class="bg-white p-8 rounded-2xl border border-slate-200 max-w-2xl">
        <form method="POST" action="/satis_ekle" class="space-y-4">
          <div>
            <label class="text-xs font-bold">Satılacak Ürün</label>
            <select name="urun_id" required class="w-full px-3 py-2 border rounded-xl text-sm">
              {% for u in stoktaki_urunler %}
                <option value="{{ u.id }}">#{{ u.id }} — {{ u.ad }} (Alış: {{ "{:,.2f}".format(u.alis) }} ₺)</option>
              {% endfor %}
            </select>
          </div>
          <div>
            <label class="text-xs font-bold">Alıcı Müşteri</label>
            <select name="alici_id" required class="w-full px-3 py-2 border rounded-xl text-sm">
              {% for m in musteriler %}<option value="{{ m.id }}">{{ m.ad }}</option>{% endfor %}
            </select>
          </div>
          <div class="grid grid-cols-2 gap-4">
            <div><label class="text-xs font-bold">Satış Fiyatı (₺)</label><input type="number" step="0.01" min="1" name="satis_fiyati" required class="w-full px-3 py-2 border rounded-xl text-sm"></div>
            <div><label class="text-xs font-bold">Ödeme Şekli</label><select name="odeme_sekli" class="w-full px-3 py-2 border rounded-xl text-sm"><option>Nakit</option><option>Kart</option><option>Havale</option></select></div>
          </div>
          {% if user_role == 'Sahip' %}
          <label class="flex items-center gap-2 text-xs font-semibold text-amber-800 bg-amber-50 p-3 rounded-lg border border-amber-200">
            <input type="checkbox" name="zarar_onay" value="1"> Alış fiyatının altında (zararına) satışa Sahip olarak onay veriyorum (İK8).
          </label>
          {% else %}
          <p class="text-xs text-slate-500">Not: Alış fiyatının altında satış için Sahip onayı gerekir (İK8).</p>
          {% endif %}
          <button type="submit" class="w-full bg-blue-600 text-white font-bold py-3 rounded-xl text-sm">✔ Satışı Tamamla</button>
        </form>
      </div>
    {% endif %}

    {% if tab == 'musteri' %}
      <h2 class="text-2xl font-bold text-slate-900 mb-6">Müşteri Portföyü (CRUD)</h2>
      <div class="grid grid-cols-3 gap-6">
        <div class="bg-white p-6 rounded-2xl border border-slate-200 h-fit">
          <h3 class="font-bold mb-4">Yeni Müşteri Ekle</h3>
          <form method="POST" action="/musteri_ekle" class="space-y-3">
            <div>
              <label class="block text-xs font-bold text-slate-600 mb-1">Ad Soyad *</label>
              <input type="text" name="ad_soyad" required placeholder="Örn: Ayşe Yılmaz" class="w-full px-3 py-2 border rounded-xl text-sm">
            </div>
            <div>
              <label class="block text-xs font-bold text-slate-600 mb-1">Telefon *</label>
              <input type="tel" name="telefon" required placeholder="0555 123 45 67" pattern="[0-9\s\-\+]+" title="Sadece rakam giriniz (10-11 hane)" class="w-full px-3 py-2 border rounded-xl text-sm">
            </div>
            <div>
              <label class="block text-xs font-bold text-slate-600 mb-1">Adres (İlçe, İl)</label>
              <input type="text" name="adres" placeholder="Örn: Edremit, Van" minlength="5" class="w-full px-3 py-2 border rounded-xl text-sm">
            </div>
            <button type="submit" class="w-full bg-slate-900 text-white font-bold py-2.5 rounded-xl text-sm">+ Kaydet</button>
          </form>
        </div>

        <div class="col-span-2 bg-white rounded-2xl border border-slate-200 overflow-hidden">
          <table class="w-full text-sm text-left">
            <thead class="bg-slate-900 text-white text-xs uppercase">
              <tr>
                <th class="px-3 py-3 w-12">ID</th>
                <th class="px-3 py-3 w-36">Ad Soyad</th>
                <th class="px-3 py-3 w-36">Telefon</th>
                <th class="px-3 py-3">Adres (İlçe, İl)</th>
                <th class="px-3 py-3 text-center w-20">Kaydet</th>
                <th class="px-3 py-3 text-center w-16">Sil</th>
              </tr>
            </thead>
            <tbody class="divide-y">
              {% for m in musteriler %}
              <tr>
                <td class="px-3 py-2 font-bold">#{{ m.id }}</td>
                <td colspan="4" class="px-3 py-2">
                  <form method="POST" action="/musteri_guncelle/{{ m.id }}" class="flex gap-2 items-center">
                    <input type="text" name="ad_soyad" value="{{ m.ad }}" placeholder="Ad Soyad" class="w-32 px-2 py-1 border rounded text-xs" required>
                    <input type="tel" name="telefon" value="{{ m.tel }}" placeholder="05551234567" pattern="[0-9\s\-\+]+" title="Sadece rakam giriniz (10-11 hane)" class="w-32 px-2 py-1 border rounded text-xs" required>
                    <input type="text" name="adres" value="{{ m.adres if m.adres!='-' else '' }}" placeholder="Örn: Edremit, Van" minlength="5" class="flex-1 px-2 py-1 border rounded text-xs">
                    <button type="submit" class="px-2.5 py-1 bg-amber-100 text-amber-800 rounded text-xs font-bold">Kaydet</button>
                  </form>
                </td>
                <td class="px-3 py-2 text-center">
                  {% if user_role == 'Sahip' %}
                  <form method="POST" action="/musteri_sil/{{ m.id }}" onsubmit="return confirm('Müşteri silinsin mi?');">
                    <button type="submit" class="px-2 py-1 bg-rose-50 text-rose-600 rounded text-xs font-bold">Sil</button>
                  </form>
                  {% else %}
                    <span class="text-[11px] text-slate-400" title="Sadece Sahip silebilir">Yetki Yok</span>
                  {% endif %}
                </td>
              </tr>
              {% endfor %}
            </tbody>
          </table>
        </div>
      </div>
    {% endif %}

    {% if tab == 'kasa' and user_role == 'Sahip' %}
      <h2 class="text-2xl font-bold text-slate-900 mb-6">Kasa Hareketleri & Kategori Yönetimi</h2>
      <div class="grid grid-cols-3 gap-6">
        <div class="col-span-2 bg-white rounded-2xl border border-slate-200 overflow-hidden">
          <table class="w-full text-sm text-left">
            <thead class="bg-slate-900 text-white text-xs uppercase"><tr><th class="px-4 py-3">ID</th><th class="px-4 py-3">Tarih</th><th class="px-4 py-3">Yön</th><th class="px-4 py-3">Ref</th><th class="px-4 py-3 text-right">Tutar</th></tr></thead>
            <tbody class="divide-y">
              {% for kh in kasa_list %}
              <tr><td class="px-4 py-2">#{{ kh.id }}</td><td class="px-4 py-2">{{ kh.tarih }}</td><td class="px-4 py-2">{{ kh.yon }}</td><td class="px-4 py-2">{{ kh.ref }}</td><td class="px-4 py-2 text-right font-bold">{{ "{:,.2f}".format(kh.tutar) }}</td></tr>
              {% endfor %}
            </tbody>
          </table>
        </div>
        <div class="bg-white p-6 rounded-2xl border border-slate-200 h-fit">
          <h3 class="font-bold mb-3">Yeni Kategori</h3>
          <form method="POST" action="/kategori_ekle" class="flex gap-2 mb-4">
            <input type="text" name="kategori_adi" required placeholder="Kategori adı" class="flex-1 px-3 py-2 border rounded-xl text-sm">
            <button type="submit" class="px-4 py-2 bg-blue-600 text-white font-bold rounded-xl text-sm">Ekle</button>
          </form>
          <ul class="divide-y text-sm">{% for k in kategoriler %}<li class="py-1.5">{{ k.ad }}</li>{% endfor %}</ul>
        </div>
      </div>
    {% endif %}

    {% if tab == 'kullanicilar' and user_role == 'Sahip' %}
      <h2 class="text-2xl font-bold text-slate-900 mb-6">Kullanıcı Yönetimi (Sahip)</h2>
      <div class="bg-white rounded-2xl border border-slate-200 overflow-hidden">
        <table class="w-full text-sm text-left">
          <thead class="bg-slate-900 text-white text-xs uppercase">
            <tr><th class="px-4 py-3">ID</th><th class="px-4 py-3">Ad Soyad</th><th class="px-4 py-3">E-Posta</th><th class="px-4 py-3">Rol</th><th class="px-4 py-3">Şifre Sıfırla</th><th class="px-4 py-3 text-center">Sil</th></tr>
          </thead>
          <tbody class="divide-y">
            {% for usr in kullanicilar %}
            <tr>
              <td class="px-4 py-3 font-bold">#{{ usr.id }}</td>
              <td class="px-4 py-3">{{ usr.ad }}</td>
              <td class="px-4 py-3">{{ usr.eposta }}</td>
              <td class="px-4 py-3">
                <form method="POST" action="/kullanici_rol/{{ usr.id }}" class="flex gap-1">
                  <select name="rol" class="px-2 py-1 border rounded text-xs">
                    <option value="Sahip" {{ 'selected' if usr.rol=='Sahip' }}>Sahip</option>
                    <option value="Personel" {{ 'selected' if usr.rol=='Personel' }}>Personel</option>
                  </select>
                  <button type="submit" class="px-2 py-1 bg-blue-100 text-blue-800 rounded text-xs font-bold">Güncelle</button>
                </form>
              </td>
              <td class="px-4 py-3">
                <form method="POST" action="/kullanici_sifre/{{ usr.id }}" class="flex gap-1">
                  <input type="password" name="yeni_sifre" placeholder="Örn: Sifre123!" minlength="8" required class="w-32 px-2 py-1 border rounded text-xs">
                  <button type="submit" class="px-2 py-1 bg-amber-100 text-amber-800 rounded text-xs font-bold">Sıfırla</button>
                </form>
              </td>
              <td class="px-4 py-3 text-center">
                {% if usr.id != user_id %}
                <form method="POST" action="/kullanici_sil/{{ usr.id }}" onsubmit="return confirm('Kullanıcı silinsin mi?');">
                  <button type="submit" class="px-2 py-1 bg-rose-50 text-rose-600 rounded text-xs font-bold">Sil</button>
                </form>
                {% else %}<span class="text-xs text-slate-400">Aktif</span>{% endif %}
              </td>
            </tr>
            {% endfor %}
          </tbody>
        </table>
      </div>
    {% endif %}
  </main>

  <div id="receiptModal" class="hidden fixed inset-0 bg-black/50 flex items-center justify-center z-50">
    <div class="bg-white rounded-2xl p-8 max-w-md w-full shadow-2xl">
      <div class="text-center border-b border-dashed pb-4 mb-4">
        <h3 class="text-xl font-extrabold">ÖRNEK SPOT</h3>
        <p class="text-xs text-slate-500">Satış Makbuzu</p>
      </div>
      <div class="space-y-2 text-sm mb-6">
        <div class="flex justify-between"><span>Fiş No:</span><span class="font-bold" id="recNo"></span></div>
        <div class="flex justify-between"><span>Tarih:</span><span class="font-bold" id="recDate"></span></div>
        <div class="flex justify-between"><span>Alıcı:</span><span class="font-bold" id="recBuyer"></span></div>
        <div class="flex justify-between"><span>Ürün:</span><span class="font-bold" id="recItem"></span></div>
        <div class="flex justify-between"><span>Ödeme:</span><span class="font-bold" id="recPay"></span></div>
        <div class="flex justify-between pt-3 border-t text-base font-bold"><span>Toplam:</span><span class="text-emerald-600" id="recTotal"></span></div>
      </div>
      <div class="flex gap-3">
        <button onclick="window.print()" class="flex-1 bg-slate-900 text-white py-2.5 rounded-xl text-sm font-bold">Yazdır</button>
        <button onclick="document.getElementById('receiptModal').classList.add('hidden')" class="flex-1 bg-slate-100 py-2.5 rounded-xl text-sm font-bold">Kapat</button>
      </div>
    </div>
  </div>

  <script>
    function openReceiptBtn(btn) {
      document.getElementById('recNo').innerText = '#SAT-' + btn.dataset.id;
      document.getElementById('recDate').innerText = btn.dataset.tarih;
      document.getElementById('recBuyer').innerText = btn.dataset.alici;
      document.getElementById('recItem').innerText = btn.dataset.urun;
      document.getElementById('recPay').innerText = btn.dataset.odeme;
      document.getElementById('recTotal').innerText = btn.dataset.tutar + ' ₺';
      document.getElementById('receiptModal').classList.remove('hidden');
    }
  </script>
</body>
</html>
"""

# ---------------- ROTALAR ----------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        eposta = request.form.get("eposta", "").strip().lower()
        sifre = request.form.get("sifre", "")
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT kullanici_id, ad_soyad, rol, eposta, parola_hash FROM Kullanici WHERE LOWER(eposta) = ?", (eposta,))
            row = cur.fetchone()
            if not row or not row[4] or row[4].strip() != hash_pw(sifre):
                flash("E-posta veya şifre hatalı.", "error")
                return redirect(url_for("login"))
            session["user_id"] = row[0]
            session["user_name"] = row[1]
            session["user_role"] = row[2]
            session["user_email"] = row[3]
            hedef_tab = "rapor" if row[2] == "Sahip" else "stok"
            return redirect(url_for("index", tab=hedef_tab))
    return render_template_string(LOGIN_HTML)

@app.route("/register", methods=["POST"])
def register():
    ad = request.form.get("ad_soyad", "").strip()
    eposta = request.form.get("eposta", "").strip().lower()
    sifre = request.form.get("sifre", "")
    ok, err_msg = check_password_policy(sifre)
    if not ok:
        flash(err_msg, "error")
        return redirect(url_for("login"))
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("SELECT 1 FROM Kullanici WHERE LOWER(eposta) = ?", (eposta,))
            if cur.fetchone():
                flash("Bu e-posta adresi zaten kayıtlı.", "error")
                return redirect(url_for("login"))
            k_adi = unique_username(cur, eposta)
            cur.execute(
                "INSERT INTO Kullanici (kullanici_adi, ad_soyad, rol, eposta, parola_hash) VALUES (?, ?, 'Personel', ?, ?)",
                (k_adi, ad, eposta, hash_pw(sifre))
            )
            conn.commit()
        flash("Personel hesabı oluşturuldu. Şimdi giriş yapabilirsiniz.", "success")
    except Exception as ex:
        flash(f"Kayıt sırasında hata oluştu: {ex}", "error")
    return redirect(url_for("login"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/")
@login_required
def index():
    role = session["user_role"]
    tab = request.args.get("tab", "rapor" if role == "Sahip" else "stok")
    if role != "Sahip" and tab in ("rapor", "kasa", "kullanicilar"):
        flash("Bu bölüme erişim yetkiniz yok.", "error")
        return redirect(url_for("index", tab="stok"))

    kpi = {"giris": 0.0, "cikis": 0.0, "net_kasa": 0.0, "stok_maliyet": 0.0, "net_kar": 0.0}
    kar_list, aylik_ozet, top_saticilar, top_alicilar, kasa_list, kullanicilar = [], [], [], [], [], []

    with get_conn() as conn:
        cur = conn.cursor()
        if role == "Sahip":
            cur.execute("""
                SELECT COALESCE(SUM(CASE WHEN yon = 'Giriş' THEN tutar ELSE 0 END), 0),
                       COALESCE(SUM(CASE WHEN yon = 'Çıkış' THEN tutar ELSE 0 END), 0),
                       COALESCE(SUM(CASE WHEN yon = 'Giriş' THEN tutar ELSE -tutar END), 0)
                FROM KasaHareketi
            """)
            kpi["giris"], kpi["cikis"], kpi["net_kasa"] = [float(x) for x in cur.fetchone()]

            cur.execute("SELECT COALESCE(SUM(a.alis_fiyati), 0) FROM Urun u JOIN Alim a ON a.urun_id = u.urun_id WHERE u.stok_durumu = 'Stokta'")
            kpi["stok_maliyet"] = float(cur.fetchone()[0])

            cur.execute("""
                SELECT s.satis_id, TRIM(COALESCE(u.marka,'') || ' ' || COALESCE(u.model,'')),
                       ms.ad_soyad, ma.ad_soyad, s.odeme_sekli,
                       a.alis_fiyati, s.satis_fiyati, (s.satis_fiyati - a.alis_fiyati),
                       s.satis_tarihi
                FROM Satis s
                JOIN Urun u ON u.urun_id = s.urun_id
                JOIN Alim a ON a.urun_id = u.urun_id
                JOIN Musteri ms ON ms.musteri_id = a.satici_musteri_id
                JOIN Musteri ma ON ma.musteri_id = s.alici_musteri_id
                ORDER BY s.satis_tarihi DESC, s.satis_id DESC
            """)
            for r in cur.fetchall():
                k = float(r[7])
                kpi["net_kar"] += k
                kar_list.append({"satis_id": r[0], "urun": r[1], "satici": r[2], "alici": r[3], "odeme": r[4], "alis": float(r[5]), "satis": float(r[6]), "kar": k, "tarih": r[8]})

            cur.execute("""
                SELECT substr(tarih, 1, 7) AS ay,
                       SUM(CASE WHEN yon = 'Giriş' THEN tutar ELSE 0 END),
                       SUM(CASE WHEN yon = 'Çıkış' THEN tutar ELSE 0 END)
                FROM KasaHareketi GROUP BY substr(tarih, 1, 7) ORDER BY ay DESC
            """)
            aylik_ozet = [{"ay": r[0], "giris": float(r[1]), "cikis": float(r[2])} for r in cur.fetchall()]

            cur.execute("""
                SELECT m.ad_soyad, COUNT(a.alim_id), SUM(a.alis_fiyati)
                FROM Alim a JOIN Musteri m ON m.musteri_id = a.satici_musteri_id
                GROUP BY m.ad_soyad ORDER BY COUNT(a.alim_id) DESC LIMIT 5
            """)
            top_saticilar = [{"ad": r[0], "adet": r[1], "toplam": float(r[2])} for r in cur.fetchall()]

            cur.execute("""
                SELECT m.ad_soyad, COUNT(s.satis_id), SUM(s.satis_fiyati)
                FROM Satis s JOIN Musteri m ON m.musteri_id = s.alici_musteri_id
                GROUP BY m.ad_soyad ORDER BY COUNT(s.satis_id) DESC LIMIT 5
            """)
            top_alicilar = [{"ad": r[0], "adet": r[1], "toplam": float(r[2])} for r in cur.fetchall()]

            cur.execute("SELECT hareket_id, tarih, yon, tutar, alim_id, satis_id FROM KasaHareketi ORDER BY hareket_id DESC LIMIT 30")
            for r in cur.fetchall():
                ref = f"Alım #{r[4]}" if r[4] else (f"Satış #{r[5]}" if r[5] else "Genel")
                kasa_list.append({"id": r[0], "tarih": r[1], "yon": r[2], "tutar": float(r[3]), "ref": ref})

            cur.execute("SELECT kullanici_id, ad_soyad, COALESCE(eposta,'-'), rol FROM Kullanici ORDER BY kullanici_id")
            kullanicilar = [{"id": r[0], "ad": r[1], "eposta": r[2], "rol": r[3]} for r in cur.fetchall()]

        cur.execute("""
            SELECT u.urun_id, k.kategori_adi, COALESCE(u.marka,'-'), COALESCE(u.model,'-'),
                   COALESCE(u.seri_no,'-'), COALESCE(u.durum,'-'), COALESCE(a.alis_fiyati,0), u.stok_durumu
            FROM Urun u JOIN Kategori k ON k.kategori_id = u.kategori_id
            LEFT JOIN Alim a ON a.urun_id = u.urun_id ORDER BY u.urun_id DESC
        """)
        urunler = [{"id": r[0], "kategori": r[1], "marka": r[2], "model": r[3], "seri_no": r[4], "durum": r[5], "alis": float(r[6]), "stok": r[7]} for r in cur.fetchall()]
        stoktaki_urunler = [{"id": u["id"], "ad": f"{u['marka']} {u['model']}".replace("- ", ""), "alis": u["alis"]} for u in urunler if u["stok"] == "Stokta"]

        cur.execute("SELECT kategori_id, kategori_adi FROM Kategori ORDER BY kategori_adi")
        kategoriler = [{"id": r[0], "ad": r[1]} for r in cur.fetchall()]

        cur.execute("SELECT musteri_id, ad_soyad, telefon, COALESCE(adres,'-') FROM Musteri ORDER BY musteri_id DESC")
        musteriler = [{"id": r[0], "ad": r[1], "tel": r[2], "adres": r[3]} for r in cur.fetchall()]

    return render_template_string(
        DASHBOARD_HTML, tab=tab, kpi=kpi, kar_list=kar_list, urunler=urunler,
        stoktaki_urunler=stoktaki_urunler, kategoriler=kategoriler, musteriler=musteriler,
        kasa_list=kasa_list, aylik_ozet=aylik_ozet, top_saticilar=top_saticilar,
        top_alicilar=top_alicilar, kullanicilar=kullanicilar,
        user_id=session["user_id"], user_name=session["user_name"],
        user_role=session["user_role"], user_email=session["user_email"]
    )

@app.route("/alim_ekle", methods=["POST"])
@login_required
def alim_ekle():
    fiyat = float(request.form["alis_fiyati"])
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO Urun (kategori_id, marka, model, seri_no, durum, stok_durumu) VALUES (?, ?, ?, ?, ?, 'Stokta')",
            (int(request.form["kategori_id"]), request.form.get("marka", "").strip() or None, request.form.get("model", "").strip() or None, request.form.get("seri_no", "").strip() or None, request.form.get("durum", "İyi"))
        )
        urun_id = cur.lastrowid
        cur.execute(
            "INSERT INTO Alim (urun_id, satici_musteri_id, kaydeden_kullanici_id, alis_fiyati, alis_tarihi, notlar) VALUES (?, ?, ?, ?, date('now'), ?)",
            (urun_id, int(request.form["satici_id"]), session["user_id"], fiyat, request.form.get("notlar", "").strip() or None)
        )
        alim_id = cur.lastrowid
        cur.execute("INSERT INTO KasaHareketi (tarih, tutar, yon, alim_id) VALUES (date('now'), ?, 'Çıkış', ?)", (fiyat, alim_id))
        conn.commit()
        flash(f"Ürün (#{urun_id}) stoğa eklendi.", "success")
    except Exception as ex:
        conn.rollback()
        flash(f"Hata: {ex}", "error")
    finally:
        conn.close()
    return redirect(url_for("index", tab="stok"))

@app.route("/urun_guncelle/<int:urun_id>", methods=["POST"])
@login_required
def urun_guncelle(urun_id):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("UPDATE Urun SET marka=?, model=?, durum=? WHERE urun_id=?",
                    (request.form.get("marka", "").strip() or None, request.form.get("model", "").strip() or None, request.form.get("durum", "İyi"), urun_id))
        conn.commit()
    flash(f"Ürün (#{urun_id}) güncellendi.", "success")
    return redirect(url_for("index", tab="stok"))

@app.route("/urun_sil/<int:urun_id>", methods=["POST"])
@owner_required
def urun_sil(urun_id):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT stok_durumu FROM Urun WHERE urun_id = ?", (urun_id,))
        row = cur.fetchone()
        if not row or row[0] != "Stokta":
            conn.rollback()
            flash("Satılmış veya bulunamayan ürün silinemez!", "error")
            return redirect(url_for("index", tab="stok"))
        cur.execute("DELETE FROM KasaHareketi WHERE alim_id IN (SELECT alim_id FROM Alim WHERE urun_id = ?)", (urun_id,))
        cur.execute("DELETE FROM Alim WHERE urun_id = ?", (urun_id,))
        cur.execute("DELETE FROM Urun WHERE urun_id = ? AND stok_durumu = 'Stokta'", (urun_id,))
        conn.commit()
        flash(f"Ürün (#{urun_id}) silindi.", "success")
    except Exception as ex:
        conn.rollback()
        flash(f"Silme hatası: {ex}", "error")
    finally:
        conn.close()
    return redirect(url_for("index", tab="stok"))

@app.route("/satis_ekle", methods=["POST"])
@login_required
def satis_ekle():
    urun_id = int(request.form["urun_id"])
    fiyat = float(request.form["satis_fiyati"])
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT a.alis_fiyati, u.stok_durumu FROM Urun u JOIN Alim a ON a.urun_id = u.urun_id WHERE u.urun_id = ?", (urun_id,))
        row = cur.fetchone()
        if not row or row[1] != "Stokta":
            flash("Seçilen ürün stokta değil.", "error")
            return redirect(url_for("index", tab="satis"))
        alis_fiyati = float(row[0])
        if fiyat < alis_fiyati:
            if session.get("user_role") != "Sahip" or request.form.get("zarar_onay") != "1":
                flash(f"Alış fiyatının ({alis_fiyati:,.2f} ₺) altında satış için Sahip onayı gereklidir (İK8).", "error")
                return redirect(url_for("index", tab="satis"))
        cur.execute(
            "INSERT INTO Satis (urun_id, alici_musteri_id, kaydeden_kullanici_id, satis_fiyati, satis_tarihi, odeme_sekli) VALUES (?, ?, ?, ?, date('now'), ?)",
            (urun_id, int(request.form["alici_id"]), session["user_id"], fiyat, request.form["odeme_sekli"])
        )
        satis_id = cur.lastrowid
        cur.execute("INSERT INTO KasaHareketi (tarih, tutar, yon, satis_id) VALUES (date('now'), ?, 'Giriş', ?)", (fiyat, satis_id))
        cur.execute("UPDATE Urun SET stok_durumu = 'Satıldı' WHERE urun_id = ?", (urun_id,))
        conn.commit()
        flash("Satış tamamlandı.", "success")
    except Exception as ex:
        conn.rollback()
        flash(f"Hata: {ex}", "error")
    finally:
        conn.close()
    return redirect(url_for("index", tab="rapor" if session["user_role"] == "Sahip" else "stok"))

@app.route("/satis_iptal/<int:satis_id>", methods=["POST"])
@owner_required
def satis_iptal(satis_id):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute("SELECT urun_id FROM Satis WHERE satis_id = ?", (satis_id,))
        row = cur.fetchone()
        if not row:
            flash("Satış bulunamadı.", "error")
            return redirect(url_for("index", tab="rapor"))
        urun_id = row[0]
        cur.execute("DELETE FROM KasaHareketi WHERE satis_id = ?", (satis_id,))
        cur.execute("DELETE FROM Satis WHERE satis_id = ?", (satis_id,))
        cur.execute("UPDATE Urun SET stok_durumu = 'Stokta' WHERE urun_id = ?", (urun_id,))
        conn.commit()
        flash(f"Satış (#{satis_id}) iptal edildi ve ürün tekrar stoğa alındı.", "success")
    except Exception as ex:
        conn.rollback()
        flash(f"İptal hatası: {ex}", "error")
    finally:
        conn.close()
    return redirect(url_for("index", tab="rapor"))

@app.route("/musteri_ekle", methods=["POST"])
@login_required
def musteri_ekle():
    ok, tel_sonuc = validate_phone(request.form.get("telefon", ""))
    if not ok:
        flash(tel_sonuc, "error")
        return redirect(url_for("index", tab="musteri"))
    ok_adr, adr_sonuc = validate_address(request.form.get("adres", ""))
    if not ok_adr:
        flash(adr_sonuc, "error")
        return redirect(url_for("index", tab="musteri"))
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("INSERT INTO Musteri (ad_soyad, telefon, adres) VALUES (?, ?, ?)",
                    (request.form["ad_soyad"].strip(), tel_sonuc, adr_sonuc))
        conn.commit()
    flash("Yeni müşteri eklendi.", "success")
    return redirect(url_for("index", tab="musteri"))

@app.route("/musteri_guncelle/<int:musteri_id>", methods=["POST"])
@login_required
def musteri_guncelle(musteri_id):
    ok, tel_sonuc = validate_phone(request.form.get("telefon", ""))
    if not ok:
        flash(tel_sonuc, "error")
        return redirect(url_for("index", tab="musteri"))
    ok_adr, adr_sonuc = validate_address(request.form.get("adres", ""))
    if not ok_adr:
        flash(adr_sonuc, "error")
        return redirect(url_for("index", tab="musteri"))
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("UPDATE Musteri SET ad_soyad=?, telefon=?, adres=? WHERE musteri_id=?",
                    (request.form["ad_soyad"].strip(), tel_sonuc, adr_sonuc, musteri_id))
        conn.commit()
    flash("Müşteri güncellendi.", "success")
    return redirect(url_for("index", tab="musteri"))

@app.route("/musteri_sil/<int:musteri_id>", methods=["POST"])
@owner_required
def musteri_sil(musteri_id):
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM Musteri WHERE musteri_id = ?", (musteri_id,))
            conn.commit()
        flash("Müşteri silindi.", "success")
    except Exception:
        flash("Bu müşteriye bağlı alım/satım kaydı olduğu için silinemez.", "error")
    return redirect(url_for("index", tab="musteri"))

@app.route("/kategori_ekle", methods=["POST"])
@owner_required
def kategori_ekle():
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("INSERT INTO Kategori (kategori_adi) VALUES (?)", (request.form["kategori_adi"].strip(),))
        conn.commit()
    flash("Kategori eklendi.", "success")
    return redirect(url_for("index", tab="kasa"))

@app.route("/kullanici_rol/<int:uid>", methods=["POST"])
@owner_required
def kullanici_rol(uid):
    yeni_rol = request.form.get("rol", "Personel")
    if yeni_rol not in ("Sahip", "Personel"):
        flash("Geçersiz rol.", "error")
        return redirect(url_for("index", tab="kullanicilar"))
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("UPDATE Kullanici SET rol = ? WHERE kullanici_id = ?", (yeni_rol, uid))
        conn.commit()
    flash("Kullanıcı rolü güncellendi.", "success")
    return redirect(url_for("index", tab="kullanicilar"))

@app.route("/kullanici_sifre/<int:uid>", methods=["POST"])
@owner_required
def kullanici_sifre(uid):
    yeni_sifre = request.form.get("yeni_sifre", "")
    ok, err_msg = check_password_policy(yeni_sifre)
    if not ok:
        flash(err_msg, "error")
        return redirect(url_for("index", tab="kullanicilar"))
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("UPDATE Kullanici SET parola_hash = ? WHERE kullanici_id = ?", (hash_pw(yeni_sifre), uid))
        conn.commit()
    flash("Kullanıcı şifresi sıfırlandı.", "success")
    return redirect(url_for("index", tab="kullanicilar"))

@app.route("/kullanici_sil/<int:uid>", methods=["POST"])
@owner_required
def kullanici_sil(uid):
    if uid == session["user_id"]:
        flash("Kendi aktif hesabınızı silemezsiniz.", "error")
        return redirect(url_for("index", tab="kullanicilar"))
    try:
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM Kullanici WHERE kullanici_id = ?", (uid,))
            conn.commit()
        flash("Kullanıcı silindi.", "success")
    except Exception:
        flash("Bu kullanıcıya bağlı işlem kayıtları olduğu için silinemez.", "error")
    return redirect(url_for("index", tab="kullanicilar"))

# Uygulama Gunicorn / Render üzerinde import edildiğinde de DB'yi hazırla
init_db()

if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))