-- 8. Hafta - CRUD: C (Create / Ekleme)
-- Once 6. haftadaki 00-03 numarali dosyalar calistirilmis olmalidir (veritabani + tablolar + ornek veri).
-- Bu dosya DEMO kayitlari ekler: musteri telefonu 5559990001 / 5559990002, urun seri no DEMO-0001.
-- Dosya birden fazla kez calistirilirsa ikinci kez veri eklemez (en basta kontrol eder).

USE IkinciElDB;

IF EXISTS (SELECT 1 FROM Musteri WHERE telefon = N'5559990001')
BEGIN
    PRINT N'Demo kayitlar zaten var. Once 04_silme_delete.sql ile temizleyin.';
    RETURN;
END;

BEGIN TRY
    BEGIN TRAN;

    -- 1) Yeni musteriler: biri satici (dukkana urun satan), biri alici
    INSERT INTO Musteri (ad_soyad, telefon, adres, kimlik_no)
    VALUES (N'Demo Satıcı', N'5559990001', N'Çankaya, Ankara', NULL);

    INSERT INTO Musteri (ad_soyad, telefon, adres, kimlik_no)
    VALUES (N'Demo Alıcı', N'5559990002', N'Keçiören, Ankara', NULL);

    -- 2) Yeni urun (stok_durumu belirtilmezse varsayilan 'Stokta' olur)
    INSERT INTO Urun (kategori_id, marka, model, seri_no, durum, aciklama)
    SELECT kategori_id, N'Samsung', N'Galaxy A54', N'DEMO-0001', N'İyi', N'Demo ürün, kutulu'
    FROM Kategori WHERE kategori_adi = N'Telefon';

    -- 3) Alim kaydi (kaydeden: 'personel' kullanicisi)
    INSERT INTO Alim (urun_id, satici_musteri_id, kaydeden_kullanici_id, alis_fiyati, alis_tarihi, notlar)
    SELECT u.urun_id, m.musteri_id, k.kullanici_id, 8000, '2026-12-01', N'Demo alım'
    FROM Urun u, Musteri m, Kullanici k
    WHERE u.seri_no = N'DEMO-0001' AND m.telefon = N'5559990001' AND k.kullanici_adi = N'personel';

    -- 4) Alim icin kasa cikisi
    INSERT INTO KasaHareketi (tarih, tutar, yon, alim_id)
    SELECT '2026-12-01', a.alis_fiyati, N'Çıkış', a.alim_id
    FROM Alim a JOIN Urun u ON u.urun_id = a.urun_id
    WHERE u.seri_no = N'DEMO-0001';

    -- 5) Satis kaydi
    INSERT INTO Satis (urun_id, alici_musteri_id, kaydeden_kullanici_id, satis_fiyati, satis_tarihi, odeme_sekli)
    SELECT u.urun_id, m.musteri_id, k.kullanici_id, 9500, '2026-12-02', N'Nakit'
    FROM Urun u, Musteri m, Kullanici k
    WHERE u.seri_no = N'DEMO-0001' AND m.telefon = N'5559990002' AND k.kullanici_adi = N'personel';

    -- 6) Satis icin kasa girisi
    INSERT INTO KasaHareketi (tarih, tutar, yon, satis_id)
    SELECT '2026-12-02', s.satis_fiyati, N'Giriş', s.satis_id
    FROM Satis s JOIN Urun u ON u.urun_id = s.urun_id
    WHERE u.seri_no = N'DEMO-0001';

    -- 7) Urun satildigi icin stok durumu guncellenir (10. haftada bu islem trigger'a devredilecek)
    UPDATE Urun SET stok_durumu = N'Satıldı' WHERE seri_no = N'DEMO-0001';

    COMMIT TRAN;
    PRINT N'Ekleme islemleri basarili: 2 musteri, 1 urun, 1 alim, 1 satis, 2 kasa hareketi.';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRAN;
    PRINT N'HATA, islem geri alindi: ' + ERROR_MESSAGE();
END CATCH;
