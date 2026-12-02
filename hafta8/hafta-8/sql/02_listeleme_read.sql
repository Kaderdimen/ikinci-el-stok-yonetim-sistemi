-- 8. Hafta - CRUD: R (Read / Listeleme)
-- Salt okuma sorgulari; veriyi degistirmez. 01_ekleme_create.sql'den sonra calistirilirsa demo kayitlar da gorunur.

USE IkinciElDB;

-- R-1: Tum urunler (kategori adiyla) - son eklenen en ustte
SELECT u.urun_id, k.kategori_adi, u.marka, u.model, u.seri_no, u.durum, u.stok_durumu
FROM Urun u
JOIN Kategori k ON k.kategori_id = u.kategori_id
ORDER BY u.urun_id DESC;

-- R-2: Stoktaki urunler ve alis fiyatlari
SELECT u.urun_id, k.kategori_adi, u.marka, u.model, a.alis_fiyati, a.alis_tarihi
FROM Urun u
JOIN Kategori k ON k.kategori_id = u.kategori_id
JOIN Alim a ON a.urun_id = u.urun_id
WHERE u.stok_durumu = N'Stokta'
ORDER BY a.alis_tarihi;

-- R-3: Satilan urunler: kim satti, kim aldi, kar ne kadar
SELECT u.marka, u.model,
       ms.ad_soyad AS satici, ma.ad_soyad AS alici,
       a.alis_fiyati, s.satis_fiyati, (s.satis_fiyati - a.alis_fiyati) AS kar, s.satis_tarihi
FROM Satis s
JOIN Urun u    ON u.urun_id = s.urun_id
JOIN Alim a    ON a.urun_id = u.urun_id
JOIN Musteri ms ON ms.musteri_id = a.satici_musteri_id
JOIN Musteri ma ON ma.musteri_id = s.alici_musteri_id
ORDER BY s.satis_tarihi DESC, s.satis_id DESC;

-- R-4: Musteri arama (ad veya telefonun bir parcasi ile)
SELECT musteri_id, ad_soyad, telefon, adres
FROM Musteri
WHERE ad_soyad LIKE N'%Demo%' OR telefon LIKE N'%99900%';

-- R-5: Marka/model arama (ornek: Samsung)
SELECT urun_id, marka, model, seri_no, stok_durumu
FROM Urun
WHERE marka = N'Samsung';

-- R-6: Son 10 kasa hareketi
SELECT TOP 10 hareket_id, tarih, yon, tutar, alim_id, satis_id
FROM KasaHareketi
ORDER BY hareket_id DESC;

-- R-7: Kasa ozeti (toplam giris, cikis, net)
SELECT SUM(CASE WHEN yon = N'Giriş' THEN tutar ELSE 0 END) AS toplam_giris,
       SUM(CASE WHEN yon = N'Çıkış' THEN tutar ELSE 0 END) AS toplam_cikis,
       SUM(CASE WHEN yon = N'Giriş' THEN tutar ELSE -tutar END) AS net_kasa
FROM KasaHareketi;
