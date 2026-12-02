-- 8. Hafta - CRUD: D (Delete / Silme)
-- Once 01 (ve istenirse 03) calistirilmis olmalidir. Yalnizca DEMO kayitlari silinir; ana ornek veri korunur.

USE IkinciElDB;

IF NOT EXISTS (SELECT 1 FROM Urun WHERE seri_no = N'DEMO-0001')
BEGIN
    PRINT N'Demo kayit bulunamadi. Once 01_ekleme_create.sql calistirin.';
    RETURN;
END;

-- D-1: Yanlis sirayla silme denemesi: urune bagli alim/satis varken urun silinemez (FK NO ACTION).
-- Hata beklenir; bu bir hata degil, veri butunlugunun korundugunu gosterir.
BEGIN TRY
    DELETE FROM Urun WHERE seri_no = N'DEMO-0001';
    PRINT N'BEKLENMEDIK: silme basarili oldu.';
END TRY
BEGIN CATCH
    PRINT N'Beklenen sonuc - silme reddedildi: ' + ERROR_MESSAGE();
END CATCH;

-- D-2: Dogru sirayla silme (bagimli kayitlardan baslanir): kasa -> satis -> alim -> urun -> musteri
BEGIN TRY
    BEGIN TRAN;

    DELETE FROM KasaHareketi
    WHERE satis_id IN (SELECT s.satis_id FROM Satis s JOIN Urun u ON u.urun_id = s.urun_id WHERE u.seri_no = N'DEMO-0001')
       OR alim_id  IN (SELECT a.alim_id  FROM Alim a  JOIN Urun u ON u.urun_id = a.urun_id  WHERE u.seri_no = N'DEMO-0001');

    DELETE FROM Satis WHERE urun_id IN (SELECT urun_id FROM Urun WHERE seri_no = N'DEMO-0001');
    DELETE FROM Alim  WHERE urun_id IN (SELECT urun_id FROM Urun WHERE seri_no = N'DEMO-0001');
    DELETE FROM Urun  WHERE seri_no = N'DEMO-0001';

    -- Demo musteriler (telefon guncelleme yapildiysa 5559990099, yapilmadiysa 5559990001)
    DELETE FROM Musteri WHERE telefon IN (N'5559990001', N'5559990099', N'5559990002');

    COMMIT TRAN;
    PRINT N'Silme basarili: demo kayitlarin tamami temizlendi.';
END TRY
BEGIN CATCH
    IF @@TRANCOUNT > 0 ROLLBACK TRAN;
    PRINT N'HATA, islem geri alindi: ' + ERROR_MESSAGE();
END CATCH;

-- D-3: Kontrol - hepsi 0 donmelidir
SELECT (SELECT COUNT(*) FROM Urun WHERE seri_no = N'DEMO-0001')                     AS demo_urun,
       (SELECT COUNT(*) FROM Musteri WHERE telefon LIKE N'55599900%')               AS demo_musteri,
       (SELECT COUNT(*) FROM Alim  WHERE notlar = N'Demo alım')                     AS demo_alim;
