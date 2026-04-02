import cv2
import os

# ---------------- AYARLAR ----------------
# Buraya yakaladığın büyük ekran görüntüsünün yolunu yaz
GIRIS_REsMI = "assets/items/unknown_winners/salad_20260321-133837_992.png"

# Kırpılan 60x60 resmin kaydedileceği yer ve isim
CIKIS_RESMI = "assets/items/result/res_salad.png"
# -----------------------------------------

# Resmi yükle
img = cv2.imread(GIRIS_REsMI)

if img is None:
    print(f"HATA: {GIRIS_REsMI} bulunamadı! Lütfen dosya yolunu kontrol et.")
    exit()

clone = img.copy()


def tiklama_ile_kirp(event, x, y, flags, param):
    # Eğer farenin sol tuşuna basılırsa
    if event == cv2.EVENT_LBUTTONDOWN:
        h, w = img.shape[:2]

        # Tıklanan noktayı merkez alarak 60x60 (sağdan/soldan 30px) hesapla
        x1, y1 = x - 35, y - 35
        x2, y2 = x + 35, y + 35

        # Eğer köşelere çok yakın tıklanırsa çerçevenin dışarı taşmasını engelle
        # (Tam 60x60 olmasını garantiye alır)
        if x1 < 0:
            x1, x2 = 0, 70
        if y1 < 0:
            y1, y2 = 0, 70
        if x2 > w:
            x1, x2 = w - 70, w
        if y2 > h:
            y1, y2 = h - 70, h

        # Resmi hesaplanan koordinatlara göre kırp
        kirpilan_bolge = img[y1:y2, x1:x2]

        # Kırpılan bölgeyi ayrı bir küçük pencerede göster
        cv2.imshow("Kirpilan Item (60x60)", kirpilan_bolge)

        # Kırpılan resmi kaydet
        cv2.imwrite(CIKIS_RESMI, kirpilan_bolge)
        print(
            f"✅ BAŞARILI: Tıkladığın nokta merkez alınarak 60x60 kırpıldı ve kaydedildi -> {CIKIS_RESMI}"
        )

        # Ana resim üzerinde nereyi kırptığını görmek için yeşil bir kare çiz
        gorsel_kopya = img.copy()
        cv2.rectangle(gorsel_kopya, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.imshow("Ana Ekran", gorsel_kopya)


# Pencereyi oluştur ve fare tıklamasını dinlemeye başla
cv2.namedWindow("Ana Ekran")
cv2.setMouseCallback("Ana Ekran", tiklama_ile_kirp)

print("🎯 KULLANIM:")
print("1. Açılan resimde Pizza/Salad ikonunun tam ortasına sol tıkla.")
print("2. Tıkladığın an 60x60 kırpılıp otomatik kaydedilecek.")
print("3. Beğenmezsen başka bir yere tekrar tıkla, üstüne yazar.")
print("4. İşin bitince çıkmak için klavyeden 'q' tuşuna bas.")
print("-" * 50)

# Döngüyü başlat
while True:
    cv2.imshow("Ana Ekran", clone)
    # 'q' tuşuna basılana kadar bekle
    key = cv2.waitKey(1) & 0xFF
    if key == ord("q"):
        break

cv2.destroyAllWindows()
