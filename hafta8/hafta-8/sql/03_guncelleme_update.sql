-- 8. Hafta - CRUD: U (Update / Guncelleme)
-- Once 01_ekleme_create.sql calistirilmis olmalidir. Her guncellemenin oncesi ve sonrasi gosterilir.

USE IkinciElDB;

IF NOT EXISTS (SELECT 1 FROM Musteri WHERE telefon = N'5559990001' OR telefon = N'5559990099')
BEGIN
    PRINT N'Demo kayit bulunamadi. Once 01_ekleme_create.sql calistirin.';
    RETURN;
END;

-- U-1: Musteri bilgisi guncelleme (telefon ve adres degisti)
SELECT musteri_id, ad_soyad, telefon, adres FROM Musteri WHERE telefon IN (N'5559990001', N'5559990099');

UPDATE Musteri
SET telefon = N'5559990099', adres = N'Yenimahalle, Ankara'
WHERE telefon = N'5559990001';

SELECT musteri_id, ad_soyad, telefon, adres FROM Musteri WHERE telefon = N'5559990099';

-- U-2: Urun aciklamasi ve durumu guncelleme
UPDATE Urun
SET durum = N'Çok İyi', aciklama = N'Demo ürün, kutulu, ekran koruyuculu'
WHERE seri_no = N'DEMO-0001';

SELECT urun_id, marka, model, durum, aciklama, stok_durumu FROM Urun WHERE seri_no = N'DEMO-0001';

-- U-3: Satis fiyati duzeltme: 9500 -> 9300.
-- Satis fiyati ile kasa girisi tutarinin tutarli kalmasi icin ikisi birlikte (transaction icinde) guncellenir.
BEGIN TRY
    BEGIN TRAN;

    UPDATE Satis SET satis_fiyati = 9300
    WHERE urun_id = (SELECT urun_id FROM Urun WHERE seri_no = N'DEMO-0001');

    UPDATE KasaHareketi SET tutar = 9300
    WHERE satis_id = (SELECT s.satis_id FROM Satis s JOIN Urun u ON u.urun_id = s.urun_id
                      WHERE u.seri_no = N'DEMO-0001');

    COMMIT TRAN;
    PRINT N'Satis fiyati ve kasa tutari 9300 olarak guncellendi.';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRAN;
    PRINT N'HATA, islem geri alindi: ' + ERROR_MESSAGE();
END CATCH;

SELECT s.satis_id, s.satis_fiyati, k.tutar AS kasa_tutari
FROM Satis s
JOIN KasaHareketi k ON k.satis_id = s.satis_id
JOIN Urun u ON u.urun_id = s.urun_id
WHERE u.seri_no = N'DEMO-0001';
