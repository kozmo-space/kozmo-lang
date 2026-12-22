import sys
import os
import re
import math
import time
import socket
import zipapp
import subprocess
import shutil
import tempfile

# ==========================================================
# KOZMOLANG v2.5 - Aerospace, Telemetry & 2D Graphics Engine
# Gelistirici: kozmonot20 (Kozmo Space)
# ==========================================================

TOKEN_KURALLARI = [
    ("YORUM",       r"//.*"),
    ("METIN",       r'"[^"]*"'),
    ("SAYI",        r"\d+(\.\d+)?"),
    ("ANAHTAR",     r"\b(gorev|degisken|eger|degilse|dongu|dondur|dogru|yanlis|ve|veya)\b"),
    ("ISIM",        r"[a-zA-Z_çğıöşüÇĞİÖŞÜ][a-zA-Z0-9_çğıöşüÇĞİÖŞÜ]*"),
    ("KARSILASTIR", r"(==|!=|>=|<=|>|<)"),
    ("ATAMA",       r"="),
    ("ARTI_EKSI",   r"[\+\-]"),
    ("CARP_BOL",    r"[\*/%]"),
    ("PARANTEZ_AC", r"\("),
    ("PARANTEZ_KP", r"\)"),
    ("BLOK_AC",     r"\{"),
    ("BLOK_KP",     r"\}"),
    ("KOSELI_AC",   r"\["),
    ("KOSELI_KP",   r"\]"),
    ("VIRGUL",      r","),
    ("BOSLUK",      r"[ \t\r\n]+"),
]


class DonusSinyali(Exception):
    def __init__(self, deger):
        self.deger = deger


def lexer(kod):
    tokens = []
    pos = 0
    satir = 1
    while pos < len(kod):
        eslesti = False
        for tip, desen in TOKEN_KURALLARI:
            m = re.compile(desen).match(kod, pos)
            if m:
                deger = m.group(0)
                satir += deger.count("\n")
                if tip not in ("BOSLUK", "YORUM"):
                    if tip == "METIN":
                        deger = deger[1:-1]
                    elif tip == "SAYI":
                        deger = float(deger) if "." in deger else int(deger)
                    tokens.append((tip, deger, satir))
                pos = m.end()
                eslesti = True
                break
        if not eslesti:
            raise SyntaxError(f"[Satir {satir}] Beklenmeyen karakter: '{kod[pos]}'")
    return tokens


class KozmoRuntime:
    def __init__(self):
        self.kapsamlar = [{
            "PI": math.pi,
            "YERCEKIMI": 9.80665,
            "ISIK_HIZI": 299792458,
            "SURUM": "KozmoLang v2.5"
        }]
        self.kullanici_gorevleri = {}
        self.pencere = None
        self.tuval = None
        self.yerlesik_fonksiyonlar = {
            "yazdir": lambda *args: print("[KOZMO]", *args),
            "girdi": lambda mesaj="": input(str(mesaj)),
            "bekle_ms": lambda ms: time.sleep(ms / 1000.0),
            "zaman_damgasi": lambda: round(time.time(), 3),
            "irtifa_hesapla": self.fn_irtifa_hesapla,
            "mesafe_3d": self.fn_mesafe_3d,
            "hiz_vektoru": lambda vx, vy, vz: round(math.sqrt(vx**2 + vy**2 + vz**2), 3),
            "udp_gonder": self.fn_udp_gonder,
            "dosya_yaz": self.fn_dosya_yaz,
            "dosya_oku": self.fn_dosya_oku,
            "uzunluk": lambda x: len(x),
            "ekle": self.fn_ekle,
            "metin": lambda x: str(x),
            "sayi": lambda x: float(x) if "." in str(x) else int(x),
            "karekok": lambda x: math.sqrt(x),
            "sinus": lambda x: math.sin(math.radians(x)),
            "kosinus": lambda x: math.cos(math.radians(x)),
            "pencere_ac": self.fn_pencere_ac,
            "ekran_temizle": self.fn_ekran_temizle,
            "daire_ciz": self.fn_daire_ciz,
            "cizgi_ciz": self.fn_cizgi_ciz,
            "yazi_ciz": self.fn_yazi_ciz,
            "ekran_guncelle": self.fn_ekran_guncelle,
            "projeksiyon_3d": self.fn_projeksiyon_3d,
            "cizgi_3d": self.fn_cizgi_3d,
            "mars_inis_gorevi": self.fn_mars_inis_gorevi,
            "mars_ucus_gorevi": self.fn_mars_ucus_gorevi,
            "mars_mekik_gorevi": self.fn_mars_mekik_gorevi,
            "siber_arena_gorevi": self.fn_siber_arena_gorevi,
        }

    def degisken_al(self, isim, satir):
        for kapsam in reversed(self.kapsamlar):
            if isim in kapsam:
                return kapsam[isim]
        raise NameError(f"[Satir {satir}] Tanimsiz degisken: '{isim}'")

    def degisken_ata(self, isim, deger, yeni=False):
        if yeni:
            self.kapsamlar[-1][isim] = deger
            return
        for kapsam in reversed(self.kapsamlar):
            if isim in kapsam:
                kapsam[isim] = deger
                return
        self.kapsamlar[-1][isim] = deger

    def fn_irtifa_hesapla(self, basinc_hpa, deniz_seviyesi=1013.25):
        return round(44330.0 * (1.0 - ((basinc_hpa / deniz_seviyesi) ** 0.1903)), 2)

    def fn_mesafe_3d(self, x1, y1, z1, x2, y2, z2):
        return round(math.sqrt((x2 - x1)**2 + (y2 - y1)**2 + (z2 - z1)**2), 3)

    def fn_udp_gonder(self, ip, port, veri):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            sock.sendto(str(veri).encode("utf-8"), (str(ip), int(port)))
            sock.close()
            return True
        except Exception as e:
            print(f"[UDP HATA] {e}")
            return False

    def fn_dosya_yaz(self, yol, icerik):
        with open(str(yol), "w", encoding="utf-8") as f:
            f.write(str(icerik))
        return True

    def fn_dosya_oku(self, yol):
        with open(str(yol), "r", encoding="utf-8") as f:
            return f.read()

    def fn_ekle(self, liste, eleman):
        if not isinstance(liste, list):
            raise TypeError("ekle() yalnizca listelerle kullanilabilir.")
        liste.append(eleman)
        return liste

    def fn_projeksiyon_3d(self, px, py, pz, cam_x=0, cam_y=15, cam_z=-45, fov=500):
        import math
        rx = px - cam_x
        ry = py - cam_y
        rz = pz - cam_z
        aci = math.radians(15)
        ry_rot = ry * math.cos(aci) - rz * math.sin(aci)
        rz_rot = ry * math.sin(aci) + rz * math.cos(aci)
        if rz_rot <= 1.0:
            return [-1000, -1000]
        olcek = fov / rz_rot
        w = int(self.tuval["width"]) if hasattr(self, "tuval") else 800
        h = int(self.tuval["height"]) if hasattr(self, "tuval") else 600
        return [w / 2 + rx * olcek, h / 2 - ry_rot * olcek]

    def fn_cizgi_3d(self, x1, y1, z1, x2, y2, z2, renk="#00ffcc", kalinlik=1):
        if not hasattr(self, "tuval"):
            return
        cam = getattr(self, "cam_3d", (0, 15, -45))
        p1 = self.fn_projeksiyon_3d(x1, y1, z1, cam[0], cam[1], cam[2])
        p2 = self.fn_projeksiyon_3d(x2, y2, z2, cam[0], cam[1], cam[2])
        if p1[0] > -500 and p2[0] > -500:
            self.tuval.create_line(p1[0], p1[1], p2[0], p2[1], fill=str(renk), width=int(kalinlik))

    def fn_mars_inis_gorevi(self, baslangic_irtifa=160.0, yercekimi=3.72, yakit=100.0, udp_port=5005):
        from kozmo_3d_motor import baslat_mars_edl
        return baslat_mars_edl(baslangic_irtifa, yercekimi, yakit, udp_port)

    def fn_mars_ucus_gorevi(self, baslangic_irtifa=40.0, yercekimi=3.72, batarya=100.0, udp_port=5005):
        from kozmo_3d_motor import baslat_mars_ucus
        return baslat_mars_ucus(baslangic_irtifa, yercekimi, batarya, udp_port)

    def fn_mars_mekik_gorevi(self, baslangic_irtifa=180.0, yercekimi=3.72, yakit=100.0, udp_port=5005):
        from kozmo_3d_motor import baslat_mars_mekik
        return baslat_mars_mekik(baslangic_irtifa, yercekimi, yakit, udp_port)

    def fn_siber_arena_gorevi(self, zorluk=1, udp_port=5005):
        from kozmo_3d_motor import baslat_siber_arena
        return baslat_siber_arena(zorluk, udp_port)

    def fn_pencere_ac(self, baslik="KozmoLang 2D", genislik=600, yukseklik=400, arkaplan="#0b0f19"):
        import tkinter as tk
        self.pencere = tk.Tk()
        self.pencere.title(str(baslik))
        self.tuval = tk.Canvas(
            self.pencere,
            width=int(genislik),
            height=int(yukseklik),
            bg=str(arkaplan),
            highlightthickness=0
        )
        self.tuval.pack()
        self.pencere.update()
        return True

    def fn_ekran_temizle(self):
        if self.tuval:
            self.tuval.delete("all")

    def fn_daire_ciz(self, x, y, yaricap, renk="#00ffcc"):
        if self.tuval:
            self.tuval.create_oval(
                x - yaricap, y - yaricap,
                x + yaricap, y + yaricap,
                fill=str(renk), outline=""
            )

    def fn_cizgi_ciz(self, x1, y1, x2, y2, renk="#38bdf8", kalinlik=2):
        if self.tuval:
            self.tuval.create_line(x1, y1, x2, y2, fill=str(renk), width=int(kalinlik))

    def fn_yazi_ciz(self, x, y, icerik, renk="#ffffff", boyut=12):
        if self.tuval:
            self.tuval.create_text(
                x, y,
                text=str(icerik),
                fill=str(renk),
                font=("Consolas", int(boyut), "bold"),
                anchor="w"
            )

    def fn_ekran_guncelle(self):
        if self.pencere:
            self.pencere.update_idletasks()
            self.pencere.update()


class Parser:
    def __init__(self, tokens, runtime):
        self.tokens = tokens
        self.pos = 0
        self.rt = runtime

    def bak(self, offset=0):
        if self.pos + offset < len(self.tokens):
            return self.tokens[self.pos + offset]
        return ("EOF", None, -1)

    def tuket(self, beklenen_tip=None, beklenen_deger=None):
        tok = self.bak()
        if beklenen_tip and tok[0] != beklenen_tip:
            raise SyntaxError(f"[Satir {tok[2]}] Beklenen {beklenen_tip}, bulunan {tok[0]} ('{tok[1]}')")
        if beklenen_deger and tok[1] != beklenen_deger:
            raise SyntaxError(f"[Satir {tok[2]}] Beklenen '{beklenen_deger}', bulunan '{tok[1]}'")
        self.pos += 1
        return tok

    def calistir(self):
        while self.bak()[0] != "EOF":
            self.komut_isle()

    def blok_atla(self):
        self.tuket("BLOK_AC")
        derinlik = 1
        while derinlik > 0 and self.bak()[0] != "EOF":
            t = self.tuket()
            if t[0] == "BLOK_AC":
                derinlik += 1
            elif t[0] == "BLOK_KP":
                derinlik -= 1

    def komut_isle(self):
        tok = self.bak()

        if tok[0] == "ANAHTAR" and tok[1] == "gorev":
            self.tuket("ANAHTAR", "gorev")
            gorev_adi = self.tuket("ISIM")[1]
            self.tuket("PARANTEZ_AC")
            parametreler = []
            while self.bak()[0] != "PARANTEZ_KP":
                parametreler.append(self.tuket("ISIM")[1])
                if self.bak()[0] == "VIRGUL":
                    self.tuket("VIRGUL")
            self.tuket("PARANTEZ_KP")
            govde_baslangic = self.pos
            self.blok_atla()
            self.rt.kullanici_gorevleri[gorev_adi] = (parametreler, govde_baslangic)

        elif tok[0] == "ANAHTAR" and tok[1] == "dondur":
            self.tuket("ANAHTAR", "dondur")
            deger = self.ifade_coz()
            raise DonusSinyali(deger)

        elif tok[0] == "ANAHTAR" and tok[1] == "degisken":
            self.tuket("ANAHTAR", "degisken")
            isim = self.tuket("ISIM")[1]
            self.tuket("ATAMA")
            deger = self.ifade_coz()
            self.rt.degisken_ata(isim, deger, yeni=True)

        elif tok[0] == "ISIM" and self.bak(1)[0] == "KOSELI_AC":
            isim = self.tuket("ISIM")[1]
            liste = self.rt.degisken_al(isim, tok[2])
            self.tuket("KOSELI_AC")
            indeks = int(self.ifade_coz())
            self.tuket("KOSELI_KP")
            self.tuket("ATAMA")
            liste[indeks] = self.ifade_coz()

        elif tok[0] == "ISIM" and self.bak(1)[0] == "ATAMA":
            isim = self.tuket("ISIM")[1]
            self.tuket("ATAMA")
            deger = self.ifade_coz()
            self.rt.degisken_ata(isim, deger, yeni=False)

        elif tok[0] == "ISIM" and self.bak(1)[0] == "PARANTEZ_AC":
            self.fonksiyon_cagir()

        elif tok[0] == "ANAHTAR" and tok[1] == "eger":
            self.tuket("ANAHTAR", "eger")
            self.tuket("PARANTEZ_AC")
            kosul = self.ifade_coz()
            self.tuket("PARANTEZ_KP")
            if kosul:
                self.tuket("BLOK_AC")
                while self.bak()[0] != "BLOK_KP" and self.bak()[0] != "EOF":
                    self.komut_isle()
                self.tuket("BLOK_KP")
                if self.bak()[0] == "ANAHTAR" and self.bak()[1] == "degilse":
                    self.tuket("ANAHTAR", "degilse")
                    self.blok_atla()
            else:
                self.blok_atla()
                if self.bak()[0] == "ANAHTAR" and self.bak()[1] == "degilse":
                    self.tuket("ANAHTAR", "degilse")
                    self.tuket("BLOK_AC")
                    while self.bak()[0] != "BLOK_KP" and self.bak()[0] != "EOF":
                        self.komut_isle()
                    self.tuket("BLOK_KP")

        elif tok[0] == "ANAHTAR" and tok[1] == "dongu":
            self.tuket("ANAHTAR", "dongu")
            self.tuket("PARANTEZ_AC")
            kosul_baslangic = self.pos
            kosul = self.ifade_coz()
            self.tuket("PARANTEZ_KP")
            blok_baslangic = self.pos
            while kosul:
                self.pos = blok_baslangic
                self.tuket("BLOK_AC")
                while self.bak()[0] != "BLOK_KP" and self.bak()[0] != "EOF":
                    self.komut_isle()
                self.tuket("BLOK_KP")
                bitis_pos = self.pos
                self.pos = kosul_baslangic
                kosul = self.ifade_coz()
                self.tuket("PARANTEZ_KP")
                if not kosul:
                    self.pos = bitis_pos
                    break
            else:
                self.pos = blok_baslangic
                self.blok_atla()
        else:
            raise SyntaxError(f"[Satir {tok[2]}] Anlasilamayan komut: '{tok[1]}'")

    def fonksiyon_cagir(self):
        tok = self.tuket("ISIM")
        isim = tok[1]
        self.tuket("PARANTEZ_AC")
        args = []
        while self.bak()[0] != "PARANTEZ_KP":
            args.append(self.ifade_coz())
            if self.bak()[0] == "VIRGUL":
                self.tuket("VIRGUL")
        self.tuket("PARANTEZ_KP")

        if isim in self.rt.yerlesik_fonksiyonlar:
            return self.rt.yerlesik_fonksiyonlar[isim](*args)

        if isim in self.rt.kullanici_gorevleri:
            parametreler, govde_pos = self.rt.kullanici_gorevleri[isim]
            if len(args) != len(parametreler):
                raise TypeError(
                    f"[Satir {tok[2]}] '{isim}' gorevi {len(parametreler)} arguman bekliyor, {len(args)} verildi."
                )
            yeni_kapsam = dict(zip(parametreler, args))
            self.rt.kapsamlar.append(yeni_kapsam)
            eski_pos = self.pos
            self.pos = govde_pos
            donus_degeri = None
            try:
                self.tuket("BLOK_AC")
                while self.bak()[0] != "BLOK_KP" and self.bak()[0] != "EOF":
                    self.komut_isle()
                self.tuket("BLOK_KP")
            except DonusSinyali as s:
                donus_degeri = s.deger
            finally:
                self.rt.kapsamlar.pop()
                self.pos = eski_pos
            return donus_degeri

        raise NameError(f"[Satir {tok[2]}] Tanimsiz gorev/fonksiyon: '{isim}'")

    def ifade_coz(self):
        sol = self.karsilastirma_coz()
        while self.bak()[0] == "ANAHTAR" and self.bak()[1] in ("ve", "veya"):
            op = self.tuket()[1]
            sag = self.karsilastirma_coz()
            sol = (bool(sol) and bool(sag)) if op == "ve" else (bool(sol) or bool(sag))
        return sol

    def karsilastirma_coz(self):
        sol = self.toplama_coz()
        while self.bak()[0] == "KARSILASTIR":
            op = self.tuket()[1]
            sag = self.toplama_coz()
            if op == "==":
                sol = (sol == sag)
            elif op == "!=":
                sol = (sol != sag)
            elif op == ">":
                sol = (sol > sag)
            elif op == "<":
                sol = (sol < sag)
            elif op == ">=":
                sol = (sol >= sag)
            elif op == "<=":
                sol = (sol <= sag)
        return sol

    def toplama_coz(self):
        sol = self.carpma_coz()
        while self.bak()[0] == "ARTI_EKSI":
            op = self.tuket()[1]
            sag = self.carpma_coz()
            if op == "+":
                sol = str(sol) + str(sag) if isinstance(sol, str) or isinstance(sag, str) else sol + sag
            else:
                sol = sol - sag
        return sol

    def carpma_coz(self):
        sol = self.temel_coz()
        while self.bak()[0] == "CARP_BOL":
            op = self.tuket()[1]
            sag = self.temel_coz()
            if op == "*":
                sol = sol * sag
            elif op == "/":
                sol = sol / sag
            elif op == "%":
                sol = sol % sag
        return sol

    def temel_coz(self):
        tok = self.bak()
        if tok[0] == "ARTI_EKSI" and tok[1] in ("+", "-"):
            op = self.tuket()[1]
            deger = self.temel_coz()
            return -deger if op == "-" else deger
        if tok[0] in ("SAYI", "METIN"):
            return self.tuket()[1]
        elif tok[0] == "ANAHTAR" and tok[1] in ("dogru", "yanlis"):
            return self.tuket()[1] == "dogru"
        elif tok[0] == "KOSELI_AC":
            self.tuket("KOSELI_AC")
            elemanlar = []
            while self.bak()[0] != "KOSELI_KP":
                elemanlar.append(self.ifade_coz())
                if self.bak()[0] == "VIRGUL":
                    self.tuket("VIRGUL")
            self.tuket("KOSELI_KP")
            return elemanlar
        elif tok[0] == "ISIM":
            if self.bak(1)[0] == "PARANTEZ_AC":
                return self.fonksiyon_cagir()
            isim = self.tuket("ISIM")[1]
            deger = self.rt.degisken_al(isim, tok[2])
            if self.bak()[0] == "KOSELI_AC":
                self.tuket("KOSELI_AC")
                indeks = int(self.ifade_coz())
                self.tuket("KOSELI_KP")
                return deger[indeks]
            return deger
        elif tok[0] == "PARANTEZ_AC":
            self.tuket("PARANTEZ_AC")
            deger = self.ifade_coz()
            self.tuket("PARANTEZ_KP")
            return deger
        raise SyntaxError(f"[Satir {tok[2]}] Gecersiz ifade: '{tok[1]}'")


def calistir_dosya(dosya_yolu):
    with open(dosya_yolu, "r", encoding="utf-8") as f:
        kod = f.read()
    rt = KozmoRuntime()
    tokens = lexer(kod)
    parser = Parser(tokens, rt)
    parser.calistir()


def exe_yap(dosya_yolu):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    exe_adi = os.path.splitext(os.path.basename(dosya_yolu))[0]
    with open(dosya_yolu, "r", encoding="utf-8") as f:
        kullanici_kodu = f.read()

    pyinstaller = subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--version"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    if pyinstaller.returncode != 0:
        print("[HATA] PyInstaller kurulu degil. Lutfen 'pip install pyinstaller' komutuyla kurun.")
        return False

    with open(__file__, "r", encoding="utf-8") as f:
        yorumlayici_kodu = f.read()
    ana_guard = '\nif __name__ == "__main__":\n'
    if ana_guard not in yorumlayici_kodu:
        raise RuntimeError("kozmo.py ana giris blogu bulunamadi; exe kaynagi olusturulamadi.")
    yorumlayici_kodu = yorumlayici_kodu.rsplit(ana_guard, 1)[0]

    motor_yolu = os.path.join(base_dir, "kozmo_3d_motor.py")
    with open(motor_yolu, "r", encoding="utf-8") as f:
        motor_kodu = f.read()

    grafik_fonksiyonlari = {
        "pencere_ac", "ekran_temizle", "daire_ciz", "cizgi_ciz",
        "yazi_ciz", "ekran_guncelle", "projeksiyon_3d",
        "cizgi_3d", "mars_inis_gorevi", "mars_ucus_gorevi",
        "mars_mekik_gorevi", "siber_arena_gorevi",
    }
    tokenlar = lexer(kullanici_kodu)
    grafik_kullaniliyor = any(
        tip == "ISIM" and deger in grafik_fonksiyonlari
        and i + 1 < len(tokenlar) and tokenlar[i + 1][0] == "PARANTEZ_AC"
        for i, (tip, deger, _) in enumerate(tokenlar)
    )

    gecici_kaynak = os.path.join(base_dir, "_kozmo_exe_build.py")
    gecici_dizin = tempfile.mkdtemp(prefix="_kozmo_exe_temp_", dir=base_dir)
    try:
        with open(gecici_kaynak, "w", encoding="utf-8") as f:
            f.write(
                yorumlayici_kodu
                + "\n\nimport types as _kozmo_types\n"
                + "_kozmo_motor_modulu = _kozmo_types.ModuleType('kozmo_3d_motor')\n"
                + "sys.modules['kozmo_3d_motor'] = _kozmo_motor_modulu\n"
                + f"exec({motor_kodu!r}, _kozmo_motor_modulu.__dict__)\n"
                + f"_kozmo_kullanici_kodu = {kullanici_kodu!r}\n"
                + "if __name__ == '__main__':\n"
                + "    rt = KozmoRuntime()\n"
                + "    Parser(lexer(_kozmo_kullanici_kodu), rt).calistir()\n"
            )

        komut = [
            sys.executable, "-m", "PyInstaller",
            "--onefile",
            "--name", exe_adi,
            "--workpath", os.path.join(gecici_dizin, "build"),
            "--distpath", os.path.join(gecici_dizin, "dist"),
            "--specpath", gecici_dizin,
            "--clean",
        ]
        if grafik_kullaniliyor:
            komut.append("--noconsole")
        komut.append(gecici_kaynak)
        subprocess.run(komut, cwd=base_dir, check=True)

        derlenen_exe = os.path.join(gecici_dizin, "dist", exe_adi + ".exe")
        if not os.path.isfile(derlenen_exe):
            raise FileNotFoundError(f"PyInstaller cikti dosyasi bulunamadi: {derlenen_exe}")
        cikti_yolu = os.path.join(base_dir, exe_adi + ".exe")
        os.replace(derlenen_exe, cikti_yolu)
        print(f"[BASARILI] Bagimsiz Windows uygulamasi olusturuldu: {cikti_yolu}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"[HATA] PyInstaller derlemesi basarisiz oldu (cikis kodu: {e.returncode}).")
        return False
    finally:
        if os.path.exists(gecici_kaynak):
            os.remove(gecici_kaynak)
        if os.path.exists(gecici_dizin):
            shutil.rmtree(gecici_dizin)


def main():
    if len(sys.argv) < 2:
        print("KozmoLang v2.5 - Kozmo Space")
        print("Kullanim:")
        print("  python kozmo.py <dosya.kozmo>          -> Kodu aninda calistirir")
        print("  python kozmo.py paketle <dosya.kozmo>  -> Bagimsiz .pyz uygulamasi uretir")
        print("  python kozmo.py exe_yap <dosya.kozmo>  -> Bagimsiz Windows .exe uygulamasi uretir")
        return

    if sys.argv[1] == "exe_yap":
        if len(sys.argv) < 3:
            print("[HATA] Kullanim: python kozmo.py exe_yap <dosya.kozmo>")
            return
        exe_yap(sys.argv[2])
        return

    if sys.argv[1] == "paketle" and len(sys.argv) >= 3:
        hedef = sys.argv[2]
        cikti = os.path.splitext(hedef)[0] + ".pyz"
        with open(__file__, "r", encoding="utf-8") as f:
            motor_kodu = f.read()
        with open(hedef, "r", encoding="utf-8") as f:
            kullanici_kodu = f.read()
        os.makedirs("_kozmo_build", exist_ok=True)
        with open("_kozmo_build/__main__.py", "w", encoding="utf-8") as f:
            f.write(
                motor_kodu
                + f"\n\nif __name__ == '__main__':\n    rt = KozmoRuntime()\n    Parser(lexer({repr(kullanici_kodu)}), rt).calistir()\n"
            )
        motor_yolu = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kozmo_3d_motor.py")
        with open(motor_yolu, "r", encoding="utf-8") as f:
            with open("_kozmo_build/kozmo_3d_motor.py", "w", encoding="utf-8") as motor_dosyasi:
                motor_dosyasi.write(f.read())
        zipapp.create_archive("_kozmo_build", cikti)
        print(f"[BASARILI] Bagimsiz paket olusturuldu: {cikti}")
        return

    calistir_dosya(sys.argv[1])


if __name__ == "__main__":
    main()
