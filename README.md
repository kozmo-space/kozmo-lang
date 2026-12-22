# 🚀 KozmoLang (`.kozmo`) v2.5

**Aerospace, Telemetry & System Programming Language designed by [Kozmo Space](https://github.com/kozmo-space)**  
*Havacılık, Telemetri ve Sistem Programlama Dili*

---

## 🇹🇷 Türkçe Dokümantasyon

**KozmoLang**, roket sistemleri, model uydular (CanSat), yer istasyonları ve eğitim amaçlı simülasyonlar için sıfırdan tasarlanmış; **harici bağımlılık gerektirmeyen (zero-dependency)**, hem yorumlayıcı (interpreter) hem de bağımsız uygulama paketleyici (`paketle`) özelliklerine sahip Türkçe sözdizimli bir programlama dilidir.

### ✨ Öne Çıkan Özellikler
* **Sıfır Kurulum (Zero-Dependency):** Yalnızca standart Python 3 ile çalışır; harici kütüphane veya karmaşık derleyici kurulumu gerektirmez.
* **Yerleşik Havacılık & Fizik Motoru:** Barometrik basınçtan irtifa hesaplama (`irtifa_hesapla`), 3D öklid mesafesi (`mesafe_3d`) ve hız vektörü (`hiz_vektoru`) fonksiyonları dilin içine gömülüdür.
* **Gerçek Zamanlı UDP Telemetri:** Tek satırda yer istasyonlarına UDP paketi gönderebilen (`udp_gonder`) yerleşik ağ arayüzü.
* **2D Grafik & Telemetri Radar Penceresi:** Canlı roket yörüngesi ve sensör verilerini görselleştirmek için yerleşik çizim motoru (`pencere_ac`, `daire_ciz`, `cizgi_ciz`, `yazi_ciz`).
* **Tek Dosya Paketleme:** Yazılan `.kozmo` projelerini taşınabilir `.pyz` uygulamalarına dönüştürme.

### ⚡ Kurulum ve Kullanım

Repoyu bilgisayarınıza indirin ve terminalden doğrudan çalıştırın:

```bash
git clone https://github.com/kozmo-space/kozmo-lang
cd kozmo-lang

# Kodu anında çalıştırmak için:
python kozmo.py ornekler/roket_radar.kozmo

# Bağımsız çalıştırılabilir paket (.pyz) üretmek için:
python kozmo.py paketle ornekler/cansat_sim.kozmo

# Tek dosyalık Windows uygulaması (.exe) üretmek için (PyInstaller gerekir):
python kozmo.py exe_yap ornekler/mars_ucus_3d.kozmo
```

### 📖 Temel Sözdizimi (Syntax)

```text
// Değişken ve Liste Tanımlama
degisken roket = "KOZMO-X1"
degisken basinclar = [1013.25, 995.4, 980.1]

// Kullanıcı Tanımlı Görev (Fonksiyon)
gorev irtifa_raporu(basinc) {
    degisken h = irtifa_hesapla(basinc)
    dondur "Irtifa: " + metin(h) + " metre"
}

// Koşul ve Döngü Yapıları
degisken i = 0
dongu (i < uzunluk(basinclar)) {
    degisken mesaj = irtifa_raporu(basinclar[i])
    yazdir(mesaj)
    udp_gonder("127.0.0.1", 5005, mesaj)
    i = i + 1
}
```

### 🛠 Yerleşik Standart Kütüphane Fonksiyonları

| Kategori | Fonksiyonlar | Açıklama |
| :--- | :--- | :--- |
| **Sistem & G/Ç** | `yazdir()`, `girdi()`, `bekle_ms()`, `zaman_damgasi()` | Konsol çıktısı, kullanıcı girdisi ve milisaniye hassasiyetli zamanlama. |
| **Dosya & Veri** | `dosya_yaz()`, `dosya_oku()`, `uzunluk()`, `ekle()` | Uçuş kaydı (log) oluşturma ve liste/dizi yönetimi. |
| **Havacılık & Fizik** | `irtifa_hesapla()`, `mesafe_3d()`, `hiz_vektoru()` | Uluslararası barometrik formül ile irtifa ve 3D uzay matematiği. |
| **Ağ & Telemetri** | `udp_gonder(ip, port, veri)` | Yer istasyonu yazılımlarına doğrudan UDP veri paketi iletimi. |
| **2D Grafik & Radar** | `pencere_ac()`, `ekran_temizle()`, `daire_ciz()`, `cizgi_ciz()`, `yazi_ciz()`, `ekran_guncelle()` | Harici kütüphane olmadan canlı telemetri ekranı ve 2D simülasyon çizimi. |

---

## 🇬🇧 English Documentation

**KozmoLang (`.kozmo`)** is an open-source, Turkish-syntax programming language and lightweight runtime engine built from scratch by **[Kozmo Space](https://github.com/kozmo-space)** for aerospace simulations, CanSat telemetry, ground stations, and educational R&D.

### Quick Start
```bash
# Run a .kozmo script directly
python kozmo.py ornekler/roket_radar.kozmo

# Bundle into a standalone portable archive (.pyz)
python kozmo.py paketle ornekler/cansat_sim.kozmo
```

### 📂 Examples (`ornekler/`)
* **`roket_radar.kozmo`:** Real-time 2D rocket trajectory and gravity simulation window.
* **`cansat_sim.kozmo`:** CanSat telemetry packet generator with UDP transmission and flight log output.
* **`fizik_hesap.kozmo`:** 3D Euclidean distance, velocity vector, and kinetic energy calculator.

---

### 👨‍💻 Geliştirici / Author
* **Founder & Lead Developer:** [@kozmonot20](https://github.com) — **Kozmo Space**
* **License:** [MIT License](LICENSE)

---

## 🪐 v2.6 Güncellemesi: Sıfır Bağımlılıklı 3D Motor & Mars EDL Simülasyonu(https://kozmonot20.itch.io/mars-1)

KozmoLang artık harici hiçbir kütüphane gerektirmeden çalışan yerleşik bir **3D Perspektif Projeksiyon Motoru** ve **Mars İniş (EDL) Simülasyonu** içerir:

- `projeksiyon_3d(x, y, z, cam_x, cam_y, cam_z)`: 3D uzay koordinatlarını 2D ekran düzlemine dönüştürür.
- `cizgi_3d(x1, y1, z1, x2, y2, z2, renk, kalinlik)`: Doğrudan 3D uzayda vektör çizimi yapar.
- `mars_inis_gorevi(irtifa, yercekimi, yakit, udp_port)`: 3D Mars yüzeyi, paraşüt ve ters itki fiziği, pist radarı, canlı UDP telemetri yayını ve **Matris AI Otopilot (`[O]`)** içeren tam kapsamlı iniş görevini başlatır.

```bash
python3 kozmo.py ornekler/mars_3d.kozmo
```

### 🛸 Mars 2 Atmosferinde Uçuş ve Keşif

`mars_ucus_gorevi(irtifa, yercekimi, batarya, udp_port)` Ingenuity benzeri eşeksenli rotorcraft uçuşunu, 3D bilimsel hedefleri ve canlı UDP telemetrisini başlatır. `[W/S]` pitch, `[A/D]` roll, `[Q/E]` yaw kontrolüdür; `[SPACE/SHIFT]` rotor gücünü ayarlar, `[O]` Matris AI otopilotunu açıp kapatır ve `[R]` görevi sıfırlar.

```bash
python3 kozmo.py ornekler/mars_ucus_3d.kozmo
python3 kozmo.py paketle ornekler/mars_ucus_3d.kozmo
```
