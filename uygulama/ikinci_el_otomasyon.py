import tkinter as tk
from tkinter import ttk, messagebox
import pyodbc

# SQL Server Bağlantı Ayarları (KADER\SQLEXPRESS - IkinciElDB)
CONN_STR = (
    r"DRIVER={ODBC Driver 17 for SQL Server};"
    r"SERVER=KADER\SQLEXPRESS;"
    r"DATABASE=IkinciElDB;"
    r"Trusted_Connection=yes;"
    r"TrustServerCertificate=yes;"
)

def get_conn():
    try:
        return pyodbc.connect(CONN_STR)
    except Exception:
        fallback_str = CONN_STR.replace("ODBC Driver 17 for SQL Server", "SQL Server")
        return pyodbc.connect(fallback_str)


class IkinciElApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Furkan Mobilya — İkinci El Alım-Satım ve Stok Takip Sistemi (IkinciElDB)")
        self.geometry("1240x730")
        self.minsize(1100, 660)
        self.configure(bg="#F1F5F9")

        self.aktif_kullanici_id = 1
        self.stok_alis_map = {}
        self.nav_buttons = {}
        self.pages = {}

        self._setup_styles()
        self._build_layout()
        self.show_page("rapor")
        self.tumunu_yenile()

    def _setup_styles(self):
        style = ttk.Style(self)
        style.theme_use("clam")

        style.configure(
            "Treeview",
            font=("Segoe UI", 10),
            rowheight=32,
            background="#FFFFFF",
            fieldbackground="#FFFFFF",
            borderwidth=0,
            relief="flat",
        )
        style.configure(
            "Treeview.Heading",
            font=("Segoe UI", 10, "bold"),
            background="#1E293B",
            foreground="#F8FAFC",
            padding=[10, 8],
            relief="flat",
        )
        style.map("Treeview.Heading", background=[("active", "#334155")])
        style.map(
            "Treeview",
            background=[("selected", "#DBEAFE")],
            foreground=[("selected", "#1E3A8A")],
        )
        style.configure("TCombobox", padding=6, font=("Segoe UI", 10))
        style.configure("TEntry", padding=6, font=("Segoe UI", 10))

    def _build_layout(self):
        # -------- SOL SIDEBAR --------
        sidebar = tk.Frame(self, bg="#0F172A", width=250)
        sidebar.pack(side="left", fill="y")
        sidebar.pack_propagate(False)

        brand = tk.Frame(sidebar, bg="#0F172A", pady=24, padx=20)
        brand.pack(fill="x")
        tk.Label(
            brand, text="FURKAN MOBİLYA", font=("Segoe UI", 14, "bold"),
            bg="#0F172A", fg="#FFFFFF"
        ).pack(anchor="w")
        tk.Label(
            brand, text="Stok & Alım-Satım Otomasyonu", font=("Segoe UI", 9),
            bg="#0F172A", fg="#94A3B8"
        ).pack(anchor="w", pady=(2, 0))

        tk.Frame(sidebar, bg="#1E293B", height=1).pack(fill="x", padx=16, pady=(0, 16))

        menu_items = [
            ("rapor", "📊   Genel Bakış & Kâr"),
            ("stok", "📦   Stok & Ürünler"),
            ("alim", "📥   Yeni Ürün Alımı"),
            ("satis", "💳   Ürün Satışı"),
            ("musteri", "👥   Müşteri Yönetimi"),
        ]
        for key, label in menu_items:
            btn = tk.Button(
                sidebar,
                text=label,
                font=("Segoe UI", 10, "bold"),
                bg="#0F172A",
                fg="#CBD5E1",
                activebackground="#1E293B",
                activeforeground="#FFFFFF",
                relief="flat",
                anchor="w",
                padx=22,
                pady=12,
                cursor="hand2",
                command=lambda k=key: self.show_page(k),
            )
            btn.pack(fill="x", padx=10, pady=3)
            self.nav_buttons[key] = btn

        # Alt Bilgi Kartı (Kullanıcı & Bağlantı)
        footer = tk.Frame(sidebar, bg="#1E293B", padx=16, pady=14)
        footer.pack(side="bottom", fill="x", padx=12, pady=14)
        tk.Label(
            footer, text="● SQL Server Bağlı", font=("Segoe UI", 9, "bold"),
            bg="#1E293B", fg="#4ADE80"
        ).pack(anchor="w")
        tk.Label(
            footer, text="KADER\\SQLEXPRESS • IkinciElDB", font=("Segoe UI", 8),
            bg="#1E293B", fg="#94A3B8"
        ).pack(anchor="w", pady=(2, 8))
        tk.Label(
            footer, text="Aktif Kullanıcı: Murat DİMEN (Sahip)", font=("Segoe UI", 9),
            bg="#1E293B", fg="#E2E8F0"
        ).pack(anchor="w")

        # -------- SAĞ ANA ALAN --------
        right_area = tk.Frame(self, bg="#F1F5F9")
        right_area.pack(side="right", fill="both", expand=True)

        # Üst Başlık Çubuğu
        topbar = tk.Frame(right_area, bg="#FFFFFF", height=64, padx=24)
        topbar.pack(fill="x")
        topbar.pack_propagate(False)
        tk.Frame(right_area, bg="#E2E8F0", height=1).pack(fill="x")

        self.lbl_page_title = tk.Label(
            topbar, text="Genel Bakış & Kâr Analizi", font=("Segoe UI", 14, "bold"),
            bg="#FFFFFF", fg="#0F172A"
        )
        self.lbl_page_title.pack(side="left", pady=18)

        tk.Button(
            topbar,
            text="↻ Verileri Yenile",
            font=("Segoe UI", 9, "bold"),
            bg="#2563EB",
            fg="#FFFFFF",
            activebackground="#1D4ED8",
            activeforeground="#FFFFFF",
            relief="flat",
            padx=14,
            pady=6,
            cursor="hand2",
            command=self.tumunu_yenile,
        ).pack(side="right", pady=16)

        # İçerik Alanı
        self.content = tk.Frame(right_area, bg="#F1F5F9")
        self.content.pack(fill="both", expand=True, padx=22, pady=18)

        for key in ["rapor", "stok", "alim", "satis", "musteri"]:
            frm = tk.Frame(self.content, bg="#F1F5F9")
            self.pages[key] = frm

        self._init_rapor_page()
        self._init_stok_page()
        self._init_alim_page()
        self._init_satis_page()
        self._init_musteri_page()

    def show_page(self, key):
        titles = {
            "rapor": "Genel Bakış, Kasa Özeti & Kâr Analizi",
            "stok": "Stok ve Ürün Envanteri",
            "alim": "Dükkâna Yeni Ürün Alım Kaydı",
            "satis": "Stoktaki Ürünün Satış İşlemi",
            "musteri": "Müşteri Portföyü ve Yeni Kayıt",
        }
        self.lbl_page_title.config(text=titles[key])
        for k, btn in self.nav_buttons.items():
            if k == key:
                btn.config(bg="#2563EB", fg="#FFFFFF")
            else:
                btn.config(bg="#0F172A", fg="#CBD5E1")
        for k, page in self.pages.items():
            page.pack_forget()
        self.pages[key].pack(fill="both", expand=True)

    # ---------------- 1. GENEL BAKIŞ & KÂR ----------------
    def _init_rapor_page(self):
        page = self.pages["rapor"]

        cards = tk.Frame(page, bg="#F1F5F9")
        cards.pack(fill="x", pady=(0, 16))

        self.lbl_giris = self._make_kpi_card(cards, "TOPLAM KASA GİRİŞİ", "0.00 ₺", "#16A34A", "#DCFCE7")
        self.lbl_cikis = self._make_kpi_card(cards, "TOPLAM KASA ÇIKIŞI", "0.00 ₺", "#DC2626", "#FEE2E2")
        self.lbl_net_kasa = self._make_kpi_card(cards, "NET KASA BAKİYESİ", "0.00 ₺", "#0F172A", "#E2E8F0")
        self.lbl_stok_deger = self._make_kpi_card(cards, "MEVCUT STOK MALİYETİ", "0.00 ₺", "#D97706", "#FEF3C7")
        self.lbl_net_kar = self._make_kpi_card(cards, "SATIŞLARDAN NET KÂR", "0.00 ₺", "#7C3AED", "#EDE9FE")

        card_tbl = tk.Frame(page, bg="#FFFFFF", bd=1, relief="solid", highlightbackground="#E2E8F0")
        card_tbl.pack(fill="both", expand=True)

        hdr = tk.Frame(card_tbl, bg="#FFFFFF", padx=16, pady=12)
        hdr.pack(fill="x")
        tk.Label(
            hdr, text="Satılan Ürünler ve Ürün Bazlı Kâr / Zarar Raporu (R3)",
            font=("Segoe UI", 11, "bold"), bg="#FFFFFF", fg="#0F172A"
        ).pack(side="left")

        cols = ("urun", "satici", "alici", "odeme", "alis", "satis", "kar", "tarih")
        self.tree_kar = ttk.Treeview(card_tbl, columns=cols, show="headings")
        headers = ["Ürün Adı", "Satıcı Müşteri", "Alıcı Müşteri", "Ödeme", "Alış (₺)", "Satış (₺)", "Net Kâr (₺)", "Satış Tarihi"]
        widths = [210, 140, 140, 85, 105, 105, 110, 105]
        for c, h, w in zip(cols, headers, widths):
            self.tree_kar.heading(c, text=h)
            anc = "e" if c in ("alis", "satis", "kar") else ("center" if c in ("odeme", "tarih") else "w")
            self.tree_kar.column(c, width=w, anchor=anc)

        self.tree_kar.tag_configure("odd", background="#F8FAFC")
        self.tree_kar.tag_configure("even", background="#FFFFFF")
        self.tree_kar.tag_configure("loss", background="#FEF2F2", foreground="#B91C1C")
        self.tree_kar.pack(fill="both", expand=True, padx=14, pady=(0, 14))

    def _make_kpi_card(self, parent, title, val, accent_color, badge_bg):
        box = tk.Frame(parent, bg="#FFFFFF", bd=1, relief="solid", padx=14, pady=12)
        box.pack(side="left", fill="x", expand=True, padx=5)
        tk.Frame(box, bg=accent_color, height=4).pack(fill="x", pady=(0, 8))
        tk.Label(box, text=title, font=("Segoe UI", 8, "bold"), bg="#FFFFFF", fg="#64748B").pack(anchor="w")
        lbl = tk.Label(box, text=val, font=("Segoe UI", 14, "bold"), bg="#FFFFFF", fg=accent_color)
        lbl.pack(anchor="w", pady=(4, 0))
        return lbl

    # ---------------- 2. STOK & ÜRÜNLER ----------------
    def _init_stok_page(self):
        page = self.pages["stok"]
        card = tk.Frame(page, bg="#FFFFFF", bd=1, relief="solid")
        card.pack(fill="both", expand=True)

        top = tk.Frame(card, bg="#FFFFFF", pady=14, padx=16)
        top.pack(fill="x")

        tk.Label(top, text="Stok Durumu:", bg="#FFFFFF", font=("Segoe UI", 10, "bold"), fg="#334155").pack(side="left")
        self.cmb_stok_filtre = ttk.Combobox(top, values=["Tümü", "Stokta", "Satıldı"], state="readonly", width=13)
        self.cmb_stok_filtre.set("Tümü")
        self.cmb_stok_filtre.pack(side="left", padx=(8, 20))
        self.cmb_stok_filtre.bind("<<ComboboxSelected>>", lambda e: self.yukle_urunler())

        tk.Label(top, text="Marka / Model / Seri No Ara:", bg="#FFFFFF", font=("Segoe UI", 10, "bold"), fg="#334155").pack(side="left")
        self.ent_urun_ara = ttk.Entry(top, width=28)
        self.ent_urun_ara.pack(side="left", padx=8)
        self.ent_urun_ara.bind("<KeyRelease>", lambda e: self.yukle_urunler())

        self.lbl_stok_sayac = tk.Label(top, text="0 kayıt", bg="#EFF6FF", fg="#1D4ED8", font=("Segoe UI", 9, "bold"), padx=10, pady=4)
        self.lbl_stok_sayac.pack(side="right")

        cols = ("id", "kategori", "marka", "model", "seri_no", "durum", "alis_fiyati", "stok_durumu")
        self.tree_urun = ttk.Treeview(card, columns=cols, show="headings")
        headers = ["ID", "Kategori", "Marka", "Model", "Seri No", "Kozmetik", "Alış Fiyatı (₺)", "Stok Durumu"]
        widths = [55, 140, 130, 170, 120, 95, 120, 110]
        for c, h, w in zip(cols, headers, widths):
            self.tree_urun.heading(c, text=h)
            anc = "e" if c == "alis_fiyati" else ("center" if c in ("id", "durum", "stok_durumu") else "w")
            self.tree_urun.column(c, width=w, anchor=anc)

        self.tree_urun.tag_configure("stokta", background="#F0FDF4", foreground="#166534")
        self.tree_urun.tag_configure("satildi", background="#F8FAFC", foreground="#64748B")
        self.tree_urun.pack(fill="both", expand=True, padx=14, pady=(0, 14))

    def yukle_urunler(self):
        for i in self.tree_urun.get_children():
            self.tree_urun.delete(i)
        durum_filtre = self.cmb_stok_filtre.get()
        arama = self.ent_urun_ara.get().strip()

        sql = """
            SELECT u.urun_id, k.kategori_adi, ISNULL(u.marka, '-'), ISNULL(u.model, '-'),
                   ISNULL(u.seri_no, '-'), ISNULL(u.durum, '-'), ISNULL(a.alis_fiyati, 0), u.stok_durumu
            FROM Urun u
            JOIN Kategori k ON k.kategori_id = u.kategori_id
            LEFT JOIN Alim a ON a.urun_id = u.urun_id
            WHERE 1=1
        """
        params = []
        if durum_filtre != "Tümü":
            sql += " AND u.stok_durumu = ?"
            params.append(durum_filtre)
        if arama:
            sql += " AND (u.marka LIKE ? OR u.model LIKE ? OR u.seri_no LIKE ?)"
            params.extend([f"%{arama}%", f"%{arama}%", f"%{arama}%"])
        sql += " ORDER BY u.urun_id DESC"

        sayac = 0
        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(sql, params)
            for row in cur.fetchall():
                sayac += 1
                vals = list(row)
                vals[6] = f"{vals[6]:,.2f}"
                tag = "stokta" if vals[7] == "Stokta" else "satildi"
                self.tree_urun.insert("", "end", values=vals, tags=(tag,))
        self.lbl_stok_sayac.config(text=f"{sayac} ürün listeleniyor")

    # ---------------- 3. YENİ ÜRÜN ALIMI ----------------
    def _init_alim_page(self):
        page = self.pages["alim"]
        frm = tk.Frame(page, bg="#FFFFFF", bd=1, relief="solid", padx=28, pady=24)
        frm.pack(anchor="nw")

        tk.Label(frm, text="Ürün ve Alım Bilgileri", font=("Segoe UI", 12, "bold"), bg="#FFFFFF", fg="#0F172A").grid(row=0, column=0, columnspan=2, pady=(0, 14), sticky="w")

        labels = [
            "Kategori *:", "Marka:", "Model:", "Seri No:",
            "Kozmetik Durum:", "Açıklama / Aksesuar:", "Satıcı Müşteri *:", "Alış Fiyatı (₺) *:", "Alım Notu:"
        ]
        for idx, text in enumerate(labels, start=1):
            tk.Label(frm, text=text, font=("Segoe UI", 10, "bold"), bg="#FFFFFF", fg="#334155").grid(row=idx, column=0, sticky="w", pady=7, padx=(0, 20))

        self.cmb_alim_kat = ttk.Combobox(frm, state="readonly", width=38)
        self.ent_alim_marka = ttk.Entry(frm, width=41)
        self.ent_alim_model = ttk.Entry(frm, width=41)
        self.ent_alim_seri = ttk.Entry(frm, width=41)
        self.cmb_alim_durum = ttk.Combobox(frm, values=["Çok İyi", "İyi", "Orta"], state="readonly", width=38)
        self.cmb_alim_durum.set("İyi")
        self.ent_alim_aciklama = ttk.Entry(frm, width=41)
        self.cmb_alim_satici = ttk.Combobox(frm, state="readonly", width=38)
        self.ent_alim_fiyat = ttk.Entry(frm, width=41)
        self.ent_alim_not = ttk.Entry(frm, width=41)

        widgets = [
            self.cmb_alim_kat, self.ent_alim_marka, self.ent_alim_model, self.ent_alim_seri,
            self.cmb_alim_durum, self.ent_alim_aciklama, self.cmb_alim_satici, self.ent_alim_fiyat, self.ent_alim_not
        ]
        for idx, w in enumerate(widgets, start=1):
            w.grid(row=idx, column=1, pady=7, sticky="w")

        tk.Button(
            frm, text="✔ Alımı Kaydet ve Kasadan Çıkış Yap", font=("Segoe UI", 10, "bold"),
            bg="#16A34A", fg="#FFFFFF", activebackground="#15803D", activeforeground="#FFFFFF",
            relief="flat", padx=18, pady=10, cursor="hand2",
            command=self.kaydet_alim
        ).grid(row=10, column=1, pady=(16, 0), sticky="e")

    def kaydet_alim(self):
        if not self.cmb_alim_kat.get() or not self.cmb_alim_satici.get() or not self.ent_alim_fiyat.get().strip():
            messagebox.showwarning("Eksik Bilgi", "Kategori, Satıcı Müşteri ve Alış Fiyatı zorunludur.")
            return
        try:
            fiyat = float(self.ent_alim_fiyat.get().replace(",", "."))
            if fiyat <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Hata", "Geçerli ve sıfırdan büyük bir alış fiyatı girin.")
            return

        kat_id = int(self.cmb_alim_kat.get().split(" - ")[0])
        satici_id = int(self.cmb_alim_satici.get().split(" - ")[0])

        conn = get_conn()
        try:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO Urun (kategori_id, marka, model, seri_no, durum, aciklama, stok_durumu)
                OUTPUT INSERTED.urun_id
                VALUES (?, ?, ?, ?, ?, ?, N'Stokta')
            """, (
                kat_id,
                self.ent_alim_marka.get().strip() or None,
                self.ent_alim_model.get().strip() or None,
                self.ent_alim_seri.get().strip() or None,
                self.cmb_alim_durum.get(),
                self.ent_alim_aciklama.get().strip() or None
            ))
            yeni_urun_id = cur.fetchone()[0]

            cur.execute("""
                INSERT INTO Alim (urun_id, satici_musteri_id, kaydeden_kullanici_id, alis_fiyati, alis_tarihi, notlar)
                OUTPUT INSERTED.alim_id
                VALUES (?, ?, ?, ?, CAST(GETDATE() AS DATE), ?)
            """, (yeni_urun_id, satici_id, self.aktif_kullanici_id, fiyat, self.ent_alim_not.get().strip() or None))
            yeni_alim_id = cur.fetchone()[0]

            cur.execute("""
                INSERT INTO KasaHareketi (tarih, tutar, yon, alim_id)
                VALUES (CAST(GETDATE() AS DATE), ?, N'Çıkış', ?)
            """, (fiyat, yeni_alim_id))

            conn.commit()
            messagebox.showinfo("Başarılı", f"Ürün (ID: {yeni_urun_id}) stoğa eklendi ve kasadan {fiyat:,.2f} ₺ çıkış yapıldı.")
            for e in (self.ent_alim_marka, self.ent_alim_model, self.ent_alim_seri, self.ent_alim_aciklama, self.ent_alim_fiyat, self.ent_alim_not):
                e.delete(0, "end")
            self.tumunu_yenile()
        except Exception as ex:
            conn.rollback()
            messagebox.showerror("Veritabanı Hatası", str(ex))
        finally:
            conn.close()

    # ---------------- 4. ÜRÜN SATIŞI ----------------
    def _init_satis_page(self):
        page = self.pages["satis"]
        frm = tk.Frame(page, bg="#FFFFFF", bd=1, relief="solid", padx=28, pady=24)
        frm.pack(anchor="nw")

        tk.Label(frm, text="Satış ve Tahsilat Bilgileri", font=("Segoe UI", 12, "bold"), bg="#FFFFFF", fg="#0F172A").grid(row=0, column=0, columnspan=2, pady=(0, 14), sticky="w")

        labels = ["Satılacak Ürün (Stokta) *:", "Alıcı Müşteri *:", "Satış Fiyatı (₺) *:", "Ödeme Şekli *:", "Tahmini Kâr / Zarar:"]
        for idx, text in enumerate(labels, start=1):
            tk.Label(frm, text=text, font=("Segoe UI", 10, "bold"), bg="#FFFFFF", fg="#334155").grid(row=idx, column=0, sticky="w", pady=9, padx=(0, 20))

        self.cmb_satis_urun = ttk.Combobox(frm, state="readonly", width=46)
        self.cmb_satis_alici = ttk.Combobox(frm, state="readonly", width=46)
        self.ent_satis_fiyat = ttk.Entry(frm, width=49)
        self.cmb_satis_odeme = ttk.Combobox(frm, values=["Nakit", "Kart", "Havale"], state="readonly", width=46)
        self.cmb_satis_odeme.set("Nakit")
        self.lbl_tahmini_kar = tk.Label(frm, text="Ürün ve satış fiyatı girildiğinde hesaplanır", font=("Segoe UI", 10, "bold"), bg="#F8FAFC", fg="#64748B", padx=10, pady=6)

        self.cmb_satis_urun.bind("<<ComboboxSelected>>", lambda e: self._hesapla_tahmini_kar())
        self.ent_satis_fiyat.bind("<KeyRelease>", lambda e: self._hesapla_tahmini_kar())

        for idx, w in enumerate([self.cmb_satis_urun, self.cmb_satis_alici, self.ent_satis_fiyat, self.cmb_satis_odeme, self.lbl_tahmini_kar], start=1):
            w.grid(row=idx, column=1, pady=9, sticky="w")

        tk.Button(
            frm, text="✔ Satışı Tamamla ve Kasaya Giriş Yap", font=("Segoe UI", 10, "bold"),
            bg="#2563EB", fg="#FFFFFF", activebackground="#1D4ED8", activeforeground="#FFFFFF",
            relief="flat", padx=18, pady=10, cursor="hand2",
            command=self.kaydet_satis
        ).grid(row=6, column=1, pady=(16, 0), sticky="e")

    def _hesapla_tahmini_kar(self):
        secili = self.cmb_satis_urun.get()
        if not secili:
            return
        urun_id = int(secili.split(" - ")[0])
        alis = self.stok_alis_map.get(urun_id, 0.0)
        try:
            satis = float(self.ent_satis_fiyat.get().replace(",", "."))
            fark = satis - alis
            if fark >= 0:
                self.lbl_tahmini_kar.config(text=f"+{fark:,.2f} ₺ Kâr (Alış: {alis:,.2f} ₺)", bg="#DCFCE7", fg="#166534")
            else:
                self.lbl_tahmini_kar.config(text=f"{fark:,.2f} ₺ Zarar (Alış: {alis:,.2f} ₺)", bg="#FEE2E2", fg="#B91C1C")
        except ValueError:
            self.lbl_tahmini_kar.config(text=f"Alış Maliyeti: {alis:,.2f} ₺", bg="#F8FAFC", fg="#475569")

    def kaydet_satis(self):
        if not self.cmb_satis_urun.get() or not self.cmb_satis_alici.get() or not self.ent_satis_fiyat.get().strip():
            messagebox.showwarning("Eksik Bilgi", "Ürün, Alıcı Müşteri ve Satış Fiyatı zorunludur.")
            return
        try:
            fiyat = float(self.ent_satis_fiyat.get().replace(",", "."))
            if fiyat <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Hata", "Geçerli ve sıfırdan büyük bir satış fiyatı girin.")
            return

        urun_id = int(self.cmb_satis_urun.get().split(" - ")[0])
        alici_id = int(self.cmb_satis_alici.get().split(" - ")[0])

        conn = get_conn()
        try:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO Satis (urun_id, alici_musteri_id, kaydeden_kullanici_id, satis_fiyati, satis_tarihi, odeme_sekli)
                OUTPUT INSERTED.satis_id
                VALUES (?, ?, ?, ?, CAST(GETDATE() AS DATE), ?)
            """, (urun_id, alici_id, self.aktif_kullanici_id, fiyat, self.cmb_satis_odeme.get()))
            yeni_satis_id = cur.fetchone()[0]

            cur.execute("""
                INSERT INTO KasaHareketi (tarih, tutar, yon, satis_id)
                VALUES (CAST(GETDATE() AS DATE), ?, N'Giriş', ?)
            """, (fiyat, yeni_satis_id))

            cur.execute("UPDATE Urun SET stok_durumu = N'Satıldı' WHERE urun_id = ?", (urun_id,))

            conn.commit()
            messagebox.showinfo("Başarılı", f"Satış kaydedildi, ürün 'Satıldı' olarak güncellendi ve kasaya {fiyat:,.2f} ₺ giriş yapıldı.")
            self.ent_satis_fiyat.delete(0, "end")
            self.lbl_tahmini_kar.config(text="Ürün ve satış fiyatı girildiğinde hesaplanır", bg="#F8FAFC", fg="#64748B")
            self.tumunu_yenile()
        except Exception as ex:
            conn.rollback()
            messagebox.showerror("Veritabanı Hatası", str(ex))
        finally:
            conn.close()

    # ---------------- 5. MÜŞTERİ YÖNETİMİ ----------------
    def _init_musteri_page(self):
        page = self.pages["musteri"]

        left = tk.Frame(page, bg="#FFFFFF", bd=1, relief="solid", padx=20, pady=20)
        left.pack(side="left", fill="y", padx=(0, 14))

        tk.Label(left, text="Yeni Müşteri Kaydı", font=("Segoe UI", 12, "bold"), bg="#FFFFFF", fg="#0F172A").pack(anchor="w", pady=(0, 12))
        tk.Label(left, text="Ad Soyad *:", bg="#FFFFFF", font=("Segoe UI", 10, "bold"), fg="#334155").pack(anchor="w")
        self.ent_m_ad = ttk.Entry(left, width=30)
        self.ent_m_ad.pack(pady=(3, 10))

        tk.Label(left, text="Telefon *:", bg="#FFFFFF", font=("Segoe UI", 10, "bold"), fg="#334155").pack(anchor="w")
        self.ent_m_tel = ttk.Entry(left, width=30)
        self.ent_m_tel.pack(pady=(3, 10))

        tk.Label(left, text="Adres:", bg="#FFFFFF", font=("Segoe UI", 10, "bold"), fg="#334155").pack(anchor="w")
        self.ent_m_adres = ttk.Entry(left, width=30)
        self.ent_m_adres.pack(pady=(3, 16))

        tk.Button(
            left, text="+ Müşteriyi Kaydet", font=("Segoe UI", 10, "bold"),
            bg="#0F172A", fg="#FFFFFF", activebackground="#1E293B", activeforeground="#FFFFFF",
            relief="flat", padx=14, pady=8, cursor="hand2",
            command=self.kaydet_musteri
        ).pack(fill="x")

        right = tk.Frame(page, bg="#FFFFFF", bd=1, relief="solid")
        right.pack(side="right", fill="both", expand=True)

        search_bar = tk.Frame(right, bg="#FFFFFF", padx=14, pady=12)
        search_bar.pack(fill="x")
        tk.Label(search_bar, text="Müşteri Ara (Ad / Telefon):", bg="#FFFFFF", font=("Segoe UI", 10, "bold"), fg="#334155").pack(side="left")
        self.ent_musteri_ara = ttk.Entry(search_bar, width=28)
        self.ent_musteri_ara.pack(side="left", padx=8)
        self.ent_musteri_ara.bind("<KeyRelease>", lambda e: self.yukle_musteriler())

        cols = ("id", "ad", "tel", "adres")
        self.tree_musteri = ttk.Treeview(right, columns=cols, show="headings")
        for c, h, w in zip(cols, ["ID", "Ad Soyad", "Telefon", "Adres"], [55, 190, 140, 290]):
            self.tree_musteri.heading(c, text=h)
            self.tree_musteri.column(c, width=w, anchor="center" if c == "id" else "w")
        self.tree_musteri.tag_configure("odd", background="#F8FAFC")
        self.tree_musteri.tag_configure("even", background="#FFFFFF")
        self.tree_musteri.pack(fill="both", expand=True, padx=14, pady=(0, 14))

    def yukle_musteriler(self):
        for i in self.tree_musteri.get_children():
            self.tree_musteri.delete(i)
        ara = self.ent_musteri_ara.get().strip()
        sql = "SELECT musteri_id, ad_soyad, telefon, ISNULL(adres, '-') FROM Musteri WHERE 1=1"
        params = []
        if ara:
            sql += " AND (ad_soyad LIKE ? OR telefon LIKE ?)"
            params.extend([f"%{ara}%", f"%{ara}%"])
        sql += " ORDER BY musteri_id DESC"

        with get_conn() as conn:
            cur = conn.cursor()
            cur.execute(sql, params)
            for idx, r in enumerate(cur.fetchall()):
                tag = "odd" if idx % 2 == 1 else "even"
                self.tree_musteri.insert("", "end", values=list(r), tags=(tag,))

    def kaydet_musteri(self):
        ad = self.ent_m_ad.get().strip()
        tel = self.ent_m_tel.get().strip()
        adres = self.ent_m_adres.get().strip() or None
        if not ad or not tel:
            messagebox.showwarning("Eksik Bilgi", "Müşteri adı ve telefon numarası zorunludur (İK-6).")
            return
        try:
            with get_conn() as conn:
                cur = conn.cursor()
                cur.execute("INSERT INTO Musteri (ad_soyad, telefon, adres) VALUES (?, ?, ?)", (ad, tel, adres))
                conn.commit()
            messagebox.showinfo("Başarılı", "Müşteri kaydı eklendi.")
            for e in (self.ent_m_ad, self.ent_m_tel, self.ent_m_adres):
                e.delete(0, "end")
            self.tumunu_yenile()
        except Exception as ex:
            messagebox.showerror("Hata", str(ex))

    # ---------------- GENEL VERİ YENİLEME ----------------
    def tumunu_yenile(self):
        try:
            self.yukle_urunler()
            self.yukle_musteriler()
            with get_conn() as conn:
                cur = conn.cursor()

                cur.execute("SELECT kategori_id, kategori_adi FROM Kategori ORDER BY kategori_adi")
                self.cmb_alim_kat["values"] = [f"{r[0]} - {r[1]}" for r in cur.fetchall()]

                cur.execute("SELECT musteri_id, ad_soyad, telefon FROM Musteri ORDER BY musteri_id DESC")
                m_list = [f"{r[0]} - {r[1]} ({r[2]})" for r in cur.fetchall()]
                self.cmb_alim_satici["values"] = m_list
                self.cmb_satis_alici["values"] = m_list

                cur.execute("""
                    SELECT u.urun_id, LTRIM(RTRIM(ISNULL(u.marka,'') + ' ' + ISNULL(u.model,''))), a.alis_fiyati
                    FROM Urun u JOIN Alim a ON a.urun_id = u.urun_id
                    WHERE u.stok_durumu = N'Stokta' ORDER BY u.urun_id DESC
                """)
                self.stok_alis_map.clear()
                stok_urun_list = []
                for r in cur.fetchall():
                    self.stok_alis_map[r[0]] = float(r[2])
                    stok_urun_list.append(f"{r[0]} - {r[1]} (Alış: {r[2]:,.2f} ₺)")
                self.cmb_satis_urun["values"] = stok_urun_list

                # Kasa Özeti
                cur.execute("""
                    SELECT ISNULL(SUM(CASE WHEN yon = N'Giriş' THEN tutar ELSE 0 END), 0),
                           ISNULL(SUM(CASE WHEN yon = N'Çıkış' THEN tutar ELSE 0 END), 0),
                           ISNULL(SUM(CASE WHEN yon = N'Giriş' THEN tutar ELSE -tutar END), 0)
                    FROM KasaHareketi
                """)
                giris, cikis, net_kasa = cur.fetchone()
                self.lbl_giris.config(text=f"{giris:,.2f} ₺")
                self.lbl_cikis.config(text=f"{cikis:,.2f} ₺")
                self.lbl_net_kasa.config(text=f"{net_kasa:,.2f} ₺")

                # Mevcut Stok Maliyeti
                cur.execute("""
                    SELECT ISNULL(SUM(a.alis_fiyati), 0)
                    FROM Urun u JOIN Alim a ON a.urun_id = u.urun_id
                    WHERE u.stok_durumu = N'Stokta'
                """)
                stok_deger = cur.fetchone()[0]
                self.lbl_stok_deger.config(text=f"{stok_deger:,.2f} ₺")

                # Kâr Tablosu
                for i in self.tree_kar.get_children():
                    self.tree_kar.delete(i)
                cur.execute("""
                    SELECT LTRIM(RTRIM(ISNULL(u.marka,'') + ' ' + ISNULL(u.model,''))),
                           ms.ad_soyad, ma.ad_soyad, s.odeme_sekli,
                           a.alis_fiyati, s.satis_fiyati, (s.satis_fiyati - a.alis_fiyati) AS kar,
                           CONVERT(VARCHAR(10), s.satis_tarihi, 120)
                    FROM Satis s
                    JOIN Urun u ON u.urun_id = s.urun_id
                    JOIN Alim a ON a.urun_id = u.urun_id
                    JOIN Musteri ms ON ms.musteri_id = a.satici_musteri_id
                    JOIN Musteri ma ON ma.musteri_id = s.alici_musteri_id
                    ORDER BY s.satis_tarihi DESC, s.satis_id DESC
                """)
                toplam_kar = 0
                for idx, r in enumerate(cur.fetchall()):
                    kar_val = float(r[6])
                    toplam_kar += kar_val
                    tag = "loss" if kar_val < 0 else ("odd" if idx % 2 == 1 else "even")
                    kar_str = f"+{kar_val:,.2f}" if kar_val >= 0 else f"{kar_val:,.2f}"
                    self.tree_kar.insert("", "end", values=[
                        r[0], r[1], r[2], r[3], f"{r[4]:,.2f}", f"{r[5]:,.2f}", kar_str, r[7]
                    ], tags=(tag,))
                self.lbl_net_kar.config(text=f"{toplam_kar:,.2f} ₺")

        except Exception as ex:
            messagebox.showerror("Bağlantı Hatası", f"SQL Server'a bağlanılamadı:\n{ex}")


if __name__ == "__main__":
    app = IkinciElApp()
    app.mainloop()