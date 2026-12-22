import tkinter as tk
import math, time, socket, json, random

def baslat_mars_edl(baslangic_irtifa=160.0, yercekimi=3.72, yakit=100.0, udp_port=5005):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    GENISLIK, YUKSEKLIK = 1152, 800
    FOV = 560

    root = tk.Tk()
    root.title("KozmoLang v2.6 - Mars 3D EDL Simulasyonu [Kozmo Space]")
    canvas = tk.Canvas(root, width=GENISLIK, height=YUKSEKLIK, bg="#160704", highlightthickness=0)
    canvas.pack()

    yildizlar = [(random.randint(0, GENISLIK), random.randint(0, 260), random.choice(["#ffffff", "#ffd2a6", "#a6d8ff"])) for _ in range(70)]
    kraterler = []
    for _ in range(25):
        kx, kz = random.uniform(-180, 180), random.uniform(-180, 180)
        if abs(kx) > 25 or abs(kz) > 25:
            kraterler.append((kx, kz, random.uniform(6, 18)))

    durum = {
        "x": 18.0, "y": float(baslangic_irtifa), "z": -15.0,
        "vx": -2.5, "vy": -15.0, "vz": 2.0,
        "pitch": 0.0, "roll": 0.0,
        "yakit": float(yakit), "parasut": False,
        "itki": False, "otopilot": False, "bitti": False,
        "basari": False, "mesaj": "", "parcaciklar": []
    }
    tuslar = set()

    def tus_bas(e):
        k = e.keysym.lower()
        tuslar.add(k)
        if k == "o" and not durum["bitti"]:
            durum["otopilot"] = not durum["otopilot"]

    root.bind("<KeyPress>", tus_bas)
    root.bind("<KeyRelease>", lambda e: tuslar.discard(e.keysym.lower()))

    def nokta_dondur(px, py, pz, pitch_deg, roll_deg):
        p, r = math.radians(pitch_deg), math.radians(roll_deg)
        x1 = px * math.cos(r) - py * math.sin(r)
        y1 = px * math.sin(r) + py * math.cos(r)
        y2 = y1 * math.cos(p) - pz * math.sin(p)
        z2 = y1 * math.sin(p) + pz * math.cos(p)
        return (x1, y2, z2)

    def proj(px, py, pz, cx, cy, cz):
        rx, ry, rz = px - cx, py - cy, pz - cz
        aci = math.radians(-22)
        ry_r = ry * math.cos(aci) - rz * math.sin(aci)
        rz_r = ry * math.sin(aci) + rz * math.cos(aci)
        if rz_r <= 1.5:
            return None
        olcek = FOV / rz_r
        return (GENISLIK / 2 + rx * olcek, YUKSEKLIK / 2 - ry_r * olcek, rz_r)

    def cizgi(p1, p2, cam, renk="#ff6b3d", kalin=1):
        s1, s2 = proj(*p1, *cam), proj(*p2, *cam)
        if s1 and s2:
            canvas.create_line(s1[0], s1[1], s2[0], s2[1], fill=renk, width=kalin)
    zaman = [time.time()]

    def dongu():
        simdi = time.time()
        dt = min(0.05, simdi - zaman[0])
        zaman[0] = simdi

        if durum["bitti"]:
            if "r" in tuslar:
                durum.update({
                    "x": 18.0, "y": float(baslangic_irtifa), "z": -15.0,
                    "vx": -2.5, "vy": -15.0, "vz": 2.0,
                    "pitch": 0.0, "roll": 0.0,
                    "yakit": float(yakit), "parasut": False,
                    "itki": False, "otopilot": False, "bitti": False,
                    "basari": False, "mesaj": "", "parcaciklar": []
                })
        else:
            itki_komutu = False
            hedef_pitch, hedef_roll = 0.0, 0.0

            if durum["otopilot"]:
                if not durum["parasut"] and 45 < durum["y"] < 120 and durum["vy"] < -10:
                    durum["parasut"] = True
                ax_cmd = -0.35 * durum["x"] - 0.85 * durum["vx"]
                az_cmd = -0.35 * durum["z"] - 0.85 * durum["vz"]
                durum["vx"] += max(-7.0, min(7.0, ax_cmd)) * dt
                durum["vz"] += max(-7.0, min(7.0, az_cmd)) * dt
                hedef_roll = max(-18.0, min(18.0, -ax_cmd * 2.5))
                hedef_pitch = max(-18.0, min(18.0, az_cmd * 2.5))
                hedef_vy = -2.2 if durum["y"] < 18 else -max(3.5, durum["y"] * 0.22)
                if durum["vy"] < hedef_vy and durum["yakit"] > 0:
                    itki_komutu = True
            else:
                if "p" in tuslar and not durum["parasut"] and durum["y"] < 125:
                    durum["parasut"] = True
                if "space" in tuslar and durum["yakit"] > 0:
                    itki_komutu = True
                if "w" in tuslar:
                    durum["vz"] += 9.0 * dt; hedef_pitch = 14.0
                if "s" in tuslar:
                    durum["vz"] -= 9.0 * dt; hedef_pitch = -14.0
                if "a" in tuslar:
                    durum["vx"] -= 9.0 * dt; hedef_roll = 14.0
                if "d" in tuslar:
                    durum["vx"] += 9.0 * dt; hedef_roll = -14.0

            durum["pitch"] += (hedef_pitch - durum["pitch"]) * min(1.0, 8.0 * dt)
            durum["roll"] += (hedef_roll - durum["roll"]) * min(1.0, 8.0 * dt)

            suruklenme = 0.72 if durum["parasut"] else 0.05
            durum["vy"] -= float(yercekimi) * dt
            durum["vy"] -= durum["vy"] * suruklenme * dt

            if itki_komutu and durum["yakit"] > 0:
                durum["vy"] += 15.0 * dt
                durum["yakit"] = max(0.0, durum["yakit"] - 11.5 * dt)
                durum["itki"] = True
                if durum["parasut"]:
                    durum["parasut"] = False
                for _ in range(3):
                    durum["parcaciklar"].append([
                        durum["x"] + random.uniform(-0.8, 0.8), max(0.2, durum["y"] - 0.5), durum["z"] + random.uniform(-0.8, 0.8),
                        random.uniform(-3, 3), random.uniform(-12, -4), random.uniform(-3, 3),
                        0.35, random.choice(["#ff9100", "#ffea00", "#ff3d00"])
                    ])
                if durum["y"] < 28:
                    for _ in range(3):
                        durum["parcaciklar"].append([
                            durum["x"] + random.uniform(-3, 3), 0.3, durum["z"] + random.uniform(-3, 3),
                            random.uniform(-14, 14), random.uniform(1, 5), random.uniform(-14, 14),
                            0.6, "#c96a44"
                        ])
            else:
                durum["itki"] = False

            yeni_p = []
            for p in durum["parcaciklar"]:
                p[0] += p[3] * dt; p[1] = max(0.1, p[1] + p[4] * dt); p[2] += p[5] * dt; p[6] -= dt
                if p[6] > 0:
                    yeni_p.append(p)
            durum["parcaciklar"] = yeni_p

            durum["x"] += durum["vx"] * dt
            durum["y"] += durum["vy"] * dt
            durum["z"] += durum["vz"] * dt

            if durum["y"] <= 0.0:
                durum["y"] = 0.0
                durum["itki"] = False
                durum["bitti"] = True
                pistte = abs(durum["x"]) <= 16 and abs(durum["z"]) <= 16
                hiz = abs(durum["vy"])
                egim_ok = abs(durum["pitch"]) < 12 and abs(durum["roll"]) < 12
                if hiz <= 4.8 and pistte and egim_ok:
                    durum["basari"] = True
                    durum["mesaj"] = f"GOREV BASARILI! Mars Pistine Kusursuz Inis ({hiz:.1f} m/s) | [R] Tekrar"
                elif hiz <= 4.8 and not egim_ok:
                    durum["mesaj"] = f"ARAC DEVRILDI! Egim Cok Yuksek (P:{durum['pitch']:.0f} R:{durum['roll']:.0f}) | [R] Tekrar"
                elif hiz <= 4.8:
                    durum["mesaj"] = f"GUVENLI INIS AMA PIST DISI! ({hiz:.1f} m/s) | [R] Tekrar"
                else:
                    durum["mesaj"] = f"KRITIK CARPISMA! Dikey Hiz: {hiz:.1f} m/s | [R] Tekrar"

        try:
            paket = json.dumps({"irtifa": round(durum["y"], 1), "vy": round(durum["vy"], 1), "yakit": round(durum["yakit"], 1), "otopilot": durum["otopilot"]})
            sock.sendto(paket.encode(), ("127.0.0.1", int(udp_port)))
        except Exception:
            pass
        canvas.delete("all")
        x, y, z = durum["x"], durum["y"], durum["z"]
        cam = (x, y + 24, z - 58)

        canvas.create_rectangle(0, 0, GENISLIK, 270, fill="#1a0905", outline="")
        canvas.create_rectangle(0, 270, GENISLIK, 380, fill="#3b160c", outline="")
        canvas.create_rectangle(0, 380, GENISLIK, YUKSEKLIK, fill="#260e07", outline="")
        for sx, sy, sc in yildizlar:
            canvas.create_oval(sx, sy, sx+2, sy+2, fill=sc, outline="")

        for i in range(-225, 226, 25):
            renk_izgara = "#8c381f" if i == 0 else "#572111"
            cizgi((i, 0, -225), (i, 0, 225), cam, renk_izgara, 1)
            cizgi((-225, 0, i), (225, 0, i), cam, renk_izgara, 1)

        for kx, kz, kr in kraterler:
            halka = []
            for aci_k in range(0, 360, 45):
                sp = proj(kx + kr * math.cos(math.radians(aci_k)), 0.05, kz + kr * math.sin(math.radians(aci_k)), *cam)
                if sp:
                    halka.extend([sp[0], sp[1]])
            if len(halka) >= 8:
                canvas.create_polygon(halka, fill="#331309", outline="#78301a")

        pist_pts = [(-16, 0.1, -16), (16, 0.1, -16), (16, 0.1, 16), (-16, 0.1, 16)]
        ic_pist = [(-7, 0.15, -7), (7, 0.15, -7), (7, 0.15, 7), (-7, 0.15, 7)]
        for pts, d_renk, k_renk in [(pist_pts, "#163822", "#00ff66"), (ic_pist, "#235936", "#aaff00")]:
            ekr = [proj(*p, *cam) for p in pts]
            if all(ekr):
                canvas.create_polygon([c for p in ekr for c in p[:2]], fill=d_renk, outline=k_renk, width=2)

        for bx in [-16, 16]:
            for bz in [-16, 16]:
                cizgi((bx, 0, bz), (bx, 3.5, bz), cam, "#00ff66", 2)

        golge_r = max(1.2, 3.2 - y * 0.015)
        golge_pts = [(x-golge_r, 0.2, z-golge_r), (x+golge_r, 0.2, z-golge_r), (x+golge_r, 0.2, z+golge_r), (x-golge_r, 0.2, z+golge_r)]
        g_ekr = [proj(*p, *cam) for p in golge_pts]
        if all(g_ekr):
            canvas.create_polygon([c for p in g_ekr for c in p[:2]], fill="#0d0402", outline="#ff5500")

        def yerel_nokta(lx, ly, lz):
            dx, dy, dz = nokta_dondur(lx, ly, lz, durum["pitch"], durum["roll"])
            return (x + dx, y + dy, z + dz)

        taban = [yerel_nokta(-1.6, 1.2, -1.6), yerel_nokta(1.6, 1.2, -1.6), yerel_nokta(1.6, 1.2, 1.6), yerel_nokta(-1.6, 1.2, 1.6)]
        tepe = [yerel_nokta(-0.9, 5.2, -0.9), yerel_nokta(0.9, 5.2, -0.9), yerel_nokta(0.9, 5.2, 0.9), yerel_nokta(-0.9, 5.2, 0.9)]
        burun = yerel_nokta(0.0, 6.6, 0.0)
        ayak_ucu = [yerel_nokta(-2.7, 0.0, -2.7), yerel_nokta(2.7, 0.0, -2.7), yerel_nokta(2.7, 0.0, 2.7), yerel_nokta(-2.7, 0.0, 2.7)]
        for i in range(4):
            cizgi(taban[i], ayak_ucu[i], cam, "#b0bec5", 3)

        yuzeyler = []
        for i in range(4):
            j = (i + 1) % 4
            yuzeyler.append(([taban[i], taban[j], tepe[j], tepe[i]], "#eceff1", "#37474f"))
            yuzeyler.append(([tepe[i], tepe[j], burun], "#ff5722", "#bf360c"))

        if durum["itki"]:
            alev_uc = yerel_nokta(0.0, -3.5 - random.uniform(0, 1.5), 0.0)
            for i in range(4):
                j = (i + 1) % 4
                yuzeyler.append(([taban[i], taban[j], alev_uc], "#ff9800", "#ffeb3b"))

        cizilecekler = []
        for poly, dolgu, kenar in yuzeyler:
            p_proj = [proj(*p, *cam) for p in poly]
            if all(p_proj):
                ort_z = sum(pt[2] for pt in p_proj) / len(p_proj)
                cizilecekler.append((ort_z, [c for pt in p_proj for c in pt[:2]], dolgu, kenar))

        cizilecekler.sort(key=lambda item: item[0], reverse=True)
        for _, pts, dolgu, kenar in cizilecekler:
            canvas.create_polygon(pts, fill=dolgu, outline=kenar, width=1)

        if durum["parasut"]:
            pk = [yerel_nokta(-4.5, 11.5, -4.5), yerel_nokta(4.5, 11.5, -4.5), yerel_nokta(4.5, 11.5, 4.5), yerel_nokta(-4.5, 11.5, 4.5)]
            for p in pk:
                cizgi(burun, p, cam, "#00e5ff", 1)
            pk_proj = [proj(*p, *cam) for p in pk]
            if all(pk_proj):
                canvas.create_polygon([c for pt in pk_proj for c in pt[:2]], fill="#00acc1", outline="#e0f7fa", width=2)

        for px, py, pz, _, _, _, _, pren in durum["parcaciklar"]:
            sp = proj(px, py, pz, *cam)
            if sp:
                r_p = max(2, int(220 / sp[2]))
                canvas.create_oval(sp[0]-r_p, sp[1]-r_p, sp[0]+r_p, sp[1]+r_p, fill=pren, outline="")

        canvas.create_rectangle(15, 15, 390, 200, fill="#120603", outline="#ff5722", width=2)
        ai_durum = "AKTIF (MATRIS AI)" if durum["otopilot"] else "MANUEL [O: AI]"
        hud = (
            f"KOZMOLANG 3D TELEMETRI [MARS EDL]\n"
            f"--------------------------------------\n"
            f"IRTIFA    : {y:6.1f} m\n"
            f"DIKEY HIZ : {durum['vy']:6.1f} m/s\n"
            f"PIST SAPMA: X:{x:5.1f}m | Z:{z:5.1f}m\n"
            f"EGIM      : P:{durum['pitch']:4.0f}  | R:{durum['roll']:4.0f}\n"
            f"YAKIT     : %{durum['yakit']:5.1f}\n"
            f"KONTROL   : {ai_durum}"
        )
        canvas.create_text(25, 23, anchor="nw", text=hud, fill="#00ffcc", font=("monospace", 11, "bold"))
        canvas.create_text(25, 175, anchor="nw", text="[SPACE] Itki | [P] Parasut | [WASD] Yon | [O] AI", fill="#ffca28", font=("monospace", 9, "bold"))

        rx_c, rz_c = GENISLIK - 95, 95
        canvas.create_oval(rx_c-75, rz_c-75, rx_c+75, rz_c+75, fill="#0d1f14", outline="#00e676", width=2)
        canvas.create_rectangle(rx_c-12, rz_c-12, rx_c+12, rz_c+12, outline="#aaff00", width=1)
        dot_x = max(rx_c-65, min(rx_c+65, rx_c + x * 0.7))
        dot_z = max(rz_c-65, min(rz_c+65, rz_c - z * 0.7))
        canvas.create_oval(dot_x-4, dot_z-4, dot_x+4, dot_z+4, fill="#ff3d00", outline="#ffffff")
        canvas.create_text(rx_c, rz_c+85, text="PIST RADARI", fill="#00e676", font=("monospace", 9, "bold"))

        if durum["mesaj"]:
            kutu_renk = "#00e676" if durum["basari"] else "#ff1744"
            canvas.create_rectangle(170, 360, GENISLIK-170, 440, fill="#0a0402", outline=kutu_renk, width=3)
            canvas.create_text(GENISLIK/2, 400, text=durum["mesaj"], fill=kutu_renk, font=("monospace", 14, "bold"))

        root.after(16, dongu)

    dongu()
    root.mainloop()
    return True


def baslat_mars_ucus(baslangic_irtifa=40.0, yercekimi=3.72, batarya=100.0, udp_port=5005):
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    GENISLIK, YUKSEKLIK = 1152, 800
    FOV = 560
    yercekimi = max(0.1, float(yercekimi))
    baslangic_irtifa = max(5.0, float(baslangic_irtifa))
    baslangic_batarya = max(0.0, min(100.0, float(batarya)))
    udp_port = int(udp_port)

    root = tk.Tk()
    root.title("KozmoLang - Mars 2 Ucus ve Kesif [Ingenuity]")
    canvas = tk.Canvas(root, width=GENISLIK, height=YUKSEKLIK, bg="#160704", highlightthickness=0)
    canvas.pack()

    yildizlar = [
        (random.randint(0, GENISLIK), random.randint(0, 250),
         random.choice(["#ffffff", "#ffd2a6", "#a6d8ff"]))
        for _ in range(70)
    ]
    kraterler = [
        (random.uniform(-180, 180), random.uniform(-180, 180), random.uniform(6, 18))
        for _ in range(25)
    ]
    hedefler = [
        (22.0, baslangic_irtifa + 2.0, 34.0),
        (-22.0, baslangic_irtifa + 3.0, 72.0),
        (-48.0, baslangic_irtifa + 1.0, 108.0),
        (8.0, baslangic_irtifa + 2.0, 145.0),
        (54.0, baslangic_irtifa + 3.0, 176.0),
        (12.0, baslangic_irtifa + 1.0, 215.0),
    ]

    durum = {}

    def gorevi_sifirla():
        durum.update({
            "x": 0.0, "y": baslangic_irtifa, "z": 0.0,
            "vx": 0.0, "vy": 0.0, "vz": 0.0,
            "pitch": 0.0, "roll": 0.0, "yaw": 0.0,
            "rotor": 0.5, "batarya": baslangic_batarya,
            "otopilot": False, "hedef_indeksi": 0, "veri": 0,
            "itki": True, "mesaj": "",
        })

    gorevi_sifirla()
    tuslar = set()
    zaman = [time.time()]
    udp_hata_gosterildi = [False]

    def tus_bas(e):
        k = e.keysym.lower()
        tuslar.add(k)
        if k == "o":
            durum["otopilot"] = not durum["otopilot"]
        elif k == "r":
            gorevi_sifirla()

    root.bind("<KeyPress>", tus_bas)
    root.bind("<KeyRelease>", lambda e: tuslar.discard(e.keysym.lower()))

    def nokta_dondur(px, py, pz, pitch_deg, roll_deg):
        p, r = math.radians(pitch_deg), math.radians(roll_deg)
        x1 = px * math.cos(r) - py * math.sin(r)
        y1 = px * math.sin(r) + py * math.cos(r)
        y2 = y1 * math.cos(p) - pz * math.sin(p)
        z2 = y1 * math.sin(p) + pz * math.cos(p)
        return (x1, y2, z2)

    def proj(px, py, pz, cx, cy, cz):
        rx, ry, rz = px - cx, py - cy, pz - cz
        aci = math.radians(-22)
        ry_r = ry * math.cos(aci) - rz * math.sin(aci)
        rz_r = ry * math.sin(aci) + rz * math.cos(aci)
        if rz_r <= 1.5:
            return None
        olcek = FOV / rz_r
        return (GENISLIK / 2 + rx * olcek, YUKSEKLIK / 2 - ry_r * olcek, rz_r)

    def cizgi(p1, p2, cam, renk="#ff6b3d", kalin=1):
        s1, s2 = proj(*p1, *cam), proj(*p2, *cam)
        if s1 and s2:
            canvas.create_line(s1[0], s1[1], s2[0], s2[1], fill=renk, width=kalin)

    def sinirla(deger, alt, ust):
        return max(alt, min(ust, deger))

    def aci_farki(hedef, mevcut):
        return (hedef - mevcut + 180.0) % 360.0 - 180.0

    def dongu():
        simdi = time.time()
        dt = max(0.001, min(0.05, simdi - zaman[0]))
        zaman[0] = simdi
        hedef_pitch = 0.0
        hedef_roll = 0.0
        yaw_hizi = 0.0
        x, y, z = durum["x"], durum["y"], durum["z"]

        if durum["otopilot"] and durum["hedef_indeksi"] < len(hedefler):
            hx, hy, hz = hedefler[durum["hedef_indeksi"]]
            dx, dz = hx - x, hz - z
            mesafe_yatay = math.hypot(dx, dz)
            hedef_yaw = math.degrees(math.atan2(dx, dz))
            yaw_hatasi = aci_farki(hedef_yaw, durum["yaw"])
            yaw_hizi = sinirla(yaw_hatasi * 1.8, -75.0, 75.0)

            istenen_hiz = min(8.0, mesafe_yatay * 0.55)
            if abs(yaw_hatasi) > 65.0:
                istenen_hiz *= 0.25
            if mesafe_yatay > 0.1:
                istenen_vx = dx / mesafe_yatay * istenen_hiz
                istenen_vz = dz / mesafe_yatay * istenen_hiz
            else:
                istenen_vx, istenen_vz = 0.0, 0.0
            ax_komut = (istenen_vx - durum["vx"]) * 0.8
            az_komut = (istenen_vz - durum["vz"]) * 0.8
            yaw = math.radians(durum["yaw"])
            ileri_komut = ax_komut * math.sin(yaw) + az_komut * math.cos(yaw)
            yan_komut = ax_komut * math.cos(yaw) - az_komut * math.sin(yaw)
            hedef_pitch = sinirla(math.degrees(math.asin(sinirla(ileri_komut / 5.0, -0.5, 0.5))), -30, 30)
            hedef_roll = sinirla(math.degrees(math.asin(sinirla(yan_komut / 5.0, -0.5, 0.5))), -30, 30)
        else:
            if "w" in tuslar:
                hedef_pitch = 18.0
            elif "s" in tuslar:
                hedef_pitch = -18.0
            if "a" in tuslar:
                hedef_roll = -18.0
            elif "d" in tuslar:
                hedef_roll = 18.0
            if "q" in tuslar:
                yaw_hizi = -65.0
            elif "e" in tuslar:
                yaw_hizi = 65.0

        if "space" in tuslar and not durum["otopilot"]:
            durum["rotor"] = min(1.0, durum["rotor"] + 0.75 * dt)
        if ("shift_l" in tuslar or "shift_r" in tuslar or "shift" in tuslar) and not durum["otopilot"]:
            durum["rotor"] = max(0.0, durum["rotor"] - 0.75 * dt)

        if durum["otopilot"]:
            hedef_y = baslangic_irtifa
            dikey_komut = yercekimi + (hedef_y - y) * 0.9 - durum["vy"] * 1.4
            durum["rotor"] = sinirla(dikey_komut / (2.0 * yercekimi), 0.0, 1.0)
        if durum["batarya"] <= 0.0:
            durum["rotor"] = 0.0

        durum["pitch"] += (hedef_pitch - durum["pitch"]) * min(1.0, 5.0 * dt)
        durum["roll"] += (hedef_roll - durum["roll"]) * min(1.0, 5.0 * dt)
        durum["yaw"] = (durum["yaw"] + yaw_hizi * dt) % 360.0

        yaw = math.radians(durum["yaw"])
        ileri_kuvvet = 5.0 * math.sin(math.radians(durum["pitch"]))
        yan_kuvvet = 5.0 * math.sin(math.radians(durum["roll"]))
        ax = ileri_kuvvet * math.sin(yaw) + yan_kuvvet * math.cos(yaw)
        az = ileri_kuvvet * math.cos(yaw) - yan_kuvvet * math.sin(yaw)
        durum["vx"] += (ax - durum["vx"] * 0.24) * dt
        durum["vz"] += (az - durum["vz"] * 0.24) * dt
        durum["vy"] += (durum["rotor"] * 2.0 * yercekimi - yercekimi - durum["vy"] * 0.85) * dt
        durum["batarya"] = max(
            0.0,
            durum["batarya"] - (0.025 + 0.22 * durum["rotor"] ** 2) * dt
        )
        durum["itki"] = durum["rotor"] > 0.53
        durum["x"] += durum["vx"] * dt
        durum["y"] += durum["vy"] * dt
        durum["z"] += durum["vz"] * dt

        if durum["y"] < 1.5:
            durum["y"] = 1.5
            durum["vy"] = max(0.0, durum["vy"])
            if durum["otopilot"]:
                durum["mesaj"] = "OTOPILOT: YERDEN KACINMA AKTIF"
        elif durum["y"] > 180.0:
            durum["y"] = 180.0
            durum["vy"] = min(0.0, durum["vy"])

        if durum["hedef_indeksi"] < len(hedefler):
            hx, hy, hz = hedefler[durum["hedef_indeksi"]]
            hedef_mesafesi = math.sqrt((x - hx) ** 2 + (y - hy) ** 2 + (z - hz) ** 2)
            if hedef_mesafesi <= 6.0:
                durum["veri"] += 1
                durum["hedef_indeksi"] += 1
                durum["mesaj"] = "VERI TOPLANDI - SONRAKI KESIF HEDEFI RADARDA"

        try:
            paket = json.dumps({
                "mod": "MARS_UCUS",
                "irtifa": round(durum["y"], 1),
                "hiz": round(math.sqrt(durum["vx"] ** 2 + durum["vz"] ** 2), 1),
                "yaw": round(durum["yaw"], 1),
                "batarya": round(durum["batarya"], 1),
                "hedef_kalan": len(hedefler) - durum["hedef_indeksi"],
                "otopilot": durum["otopilot"],
            })
            sock.sendto(paket.encode("utf-8"), ("127.0.0.1", udp_port))
        except OSError as e:
            if not udp_hata_gosterildi[0]:
                print(f"[UDP HATA] Mars ucus telemetrisi gonderilemedi: {e}")
                udp_hata_gosterildi[0] = True

        canvas.delete("all")
        x, y, z = durum["x"], durum["y"], durum["z"]
        yaw = math.radians(durum["yaw"])
        cam = (x - math.sin(yaw) * 52.0, y + 23.0, z - math.cos(yaw) * 52.0)

        canvas.create_rectangle(0, 0, GENISLIK, 270, fill="#1a0905", outline="")
        canvas.create_rectangle(0, 270, GENISLIK, 380, fill="#3b160c", outline="")
        canvas.create_rectangle(0, 380, GENISLIK, YUKSEKLIK, fill="#260e07", outline="")
        for sx, sy, sc in yildizlar:
            canvas.create_oval(sx, sy, sx + 2, sy + 2, fill=sc, outline="")

        for i in range(-225, 226, 25):
            renk_izgara = "#8c381f" if i == 0 else "#572111"
            cizgi((i, 0, -225), (i, 0, 225), cam, renk_izgara, 1)
            cizgi((-225, 0, i), (225, 0, i), cam, renk_izgara, 1)

        for kx, kz, kr in kraterler:
            halka = []
            for aci_k in range(0, 360, 30):
                sp = proj(
                    kx + kr * math.cos(math.radians(aci_k)), 0.05,
                    kz + kr * math.sin(math.radians(aci_k)), *cam
                )
                if sp:
                    halka.extend([sp[0], sp[1]])
            if len(halka) >= 8:
                canvas.create_polygon(halka, fill="#331309", outline="#78301a")

        golge_r = max(1.2, 3.2 - y * 0.015)
        golge_pts = [
            (x - golge_r, 0.2, z - golge_r), (x + golge_r, 0.2, z - golge_r),
            (x + golge_r, 0.2, z + golge_r), (x - golge_r, 0.2, z + golge_r),
        ]
        g_ekr = [proj(*p, *cam) for p in golge_pts]
        if all(g_ekr):
            canvas.create_polygon([c for p in g_ekr for c in p[:2]], fill="#0d0402", outline="#ff5500")

        for hedef_sira, (hx, hy, hz) in enumerate(hedefler):
            aktif = hedef_sira == durum["hedef_indeksi"]
            halka_renk = "#00ffcc" if aktif else "#796044"
            yatay_aci = math.atan2(hx - x, hz - z)
            yan_x, yan_z = math.cos(yatay_aci), -math.sin(yatay_aci)
            onceki = None
            for aci_h in range(0, 361, 15):
                a = math.radians(aci_h)
                nokta = (hx + yan_x * math.cos(a) * 5.0, hy + math.sin(a) * 5.0,
                         hz + yan_z * math.cos(a) * 5.0)
                if onceki:
                    cizgi(onceki, nokta, cam, halka_renk, 3 if aktif else 1)
                onceki = nokta
            if aktif:
                cizgi((hx, hy - 1.5, hz), (hx, hy + 1.5, hz), cam, "#ffca28", 2)

        def yerel_nokta(lx, ly, lz):
            dx, dy, dz = nokta_dondur(lx, ly, lz, durum["pitch"], durum["roll"])
            dx, dy, dz = (
                dx * math.cos(yaw) + dz * math.sin(yaw),
                dy,
                -dx * math.sin(yaw) + dz * math.cos(yaw),
            )
            return (x + dx, y + dy, z + dz)

        taban = [
            yerel_nokta(-1.7, 1.0, -2.0), yerel_nokta(1.7, 1.0, -2.0),
            yerel_nokta(1.7, 1.0, 2.0), yerel_nokta(-1.7, 1.0, 2.0),
        ]
        tepe = [
            yerel_nokta(-1.0, 3.6, -1.5), yerel_nokta(1.0, 3.6, -1.5),
            yerel_nokta(1.0, 3.6, 1.5), yerel_nokta(-1.0, 3.6, 1.5),
        ]
        burun = yerel_nokta(0.0, 3.0, 2.7)
        yuzeyler = []
        for i in range(4):
            j = (i + 1) % 4
            yuzeyler.append(([taban[i], taban[j], tepe[j], tepe[i]], "#cfd8dc", "#455a64"))
        yuzeyler.append(([tepe[0], tepe[1], burun], "#ff7043", "#bf360c"))
        yuzeyler.append(([tepe[1], tepe[2], burun], "#eceff1", "#607d8b"))
        yuzeyler.append(([tepe[2], tepe[3], burun], "#ff8a65", "#bf360c"))
        yuzeyler.append(([tepe[3], tepe[0], burun], "#eceff1", "#607d8b"))
        cizilecekler = []
        for poly, dolgu, kenar in yuzeyler:
            p_proj = [proj(*p, *cam) for p in poly]
            if all(p_proj):
                ort_z = sum(pt[2] for pt in p_proj) / len(p_proj)
                cizilecekler.append((ort_z, [c for pt in p_proj for c in pt[:2]], dolgu, kenar))
        cizilecekler.sort(key=lambda item: item[0], reverse=True)
        for _, pts, dolgu, kenar in cizilecekler:
            canvas.create_polygon(pts, fill=dolgu, outline=kenar, width=2)

        for sx in (-1.0, 1.0):
            skid_a = yerel_nokta(sx * 1.1, 0.5, -2.7)
            skid_b = yerel_nokta(sx * 1.1, 0.5, 2.7)
            cizgi(skid_a, skid_b, cam, "#b0bec5", 3)
            cizgi(yerel_nokta(sx * 1.2, 1.0, -1.5), skid_a, cam, "#90a4ae", 2)
            cizgi(yerel_nokta(sx * 1.2, 1.0, 1.5), skid_b, cam, "#90a4ae", 2)

        rotor_zamani = simdi * 38.0
        for rotor_y, yon in ((4.2, 1.0), (4.6, -1.0)):
            merkez = yerel_nokta(0.0, rotor_y, 0.0)
            for blade in range(4):
                aci = rotor_zamani * yon + blade * math.pi / 2
                uc = yerel_nokta(6.5 * math.cos(aci), rotor_y, 6.5 * math.sin(aci))
                cizgi(merkez, uc, cam, "#80deea" if blade % 2 == 0 else "#4dd0e1", 2)
            cizgi(
                yerel_nokta(-0.65, rotor_y, 0.0),
                yerel_nokta(0.65, rotor_y, 0.0), cam, "#ffca28", 3
            )

        canvas.create_rectangle(15, 15, 405, 205, fill="#120603", outline="#00bcd4", width=2)
        ai_durum = "AKTIF (MATRIS AI)" if durum["otopilot"] else "MANUEL [O: AI]"
        yatay_hiz = math.hypot(durum["vx"], durum["vz"])
        hud = (
            "KOZMOLANG 3D TELEMETRI [MARS UCUS]\n"
            "--------------------------------------\n"
            f"IRTIFA    : {y:6.1f} m\n"
            f"YATAY HIZ : {yatay_hiz:6.1f} m/s\n"
            f"DIKEY HIZ : {durum['vy']:6.1f} m/s\n"
            f"YON       : {durum['yaw']:6.1f} derece\n"
            f"BATARYA   : %{durum['batarya']:5.1f}\n"
            f"TOPLANAN  : {durum['veri']} / {len(hedefler)} Veri Noktasi\n"
            f"KONTROL   : {ai_durum}"
        )
        canvas.create_text(25, 23, anchor="nw", text=hud, fill="#00ffcc", font=("monospace", 10, "bold"))
        canvas.create_text(
            25, 215, anchor="nw",
            text="[W/S] Pitch [A/D] Roll [Q/E] Yaw [SPACE/SHIFT] Rotor [O] AI [R] Sifirla",
            fill="#ffca28", font=("monospace", 9, "bold")
        )

        rx_c, rz_c = GENISLIK - 105, 105
        radar_r = 76
        canvas.create_oval(
            rx_c - radar_r, rz_c - radar_r, rx_c + radar_r, rz_c + radar_r,
            fill="#0d1f14", outline="#00e676", width=2
        )
        canvas.create_oval(rx_c - 3, rz_c - 3, rx_c + 3, rz_c + 3, fill="#aaff00", outline="")
        if durum["hedef_indeksi"] < len(hedefler):
            hx, _, hz = hedefler[durum["hedef_indeksi"]]
            dx, dz = hx - x, hz - z
            radar_yaw = math.radians(durum["yaw"])
            rel_x = dx * math.cos(radar_yaw) - dz * math.sin(radar_yaw)
            rel_z = dx * math.sin(radar_yaw) + dz * math.cos(radar_yaw)
            radar_x = sinirla(rx_c + rel_x * 0.45, rx_c - radar_r + 8, rx_c + radar_r - 8)
            radar_z = sinirla(rz_c - rel_z * 0.45, rz_c - radar_r + 8, rz_c + radar_r - 8)
            canvas.create_oval(radar_x - 5, radar_z - 5, radar_x + 5, radar_z + 5, fill="#ffca28", outline="#ffffff")
            canvas.create_text(rx_c, rz_c + 91, text="SONRAKI HEDEF", fill="#00e676", font=("monospace", 9, "bold"))
        else:
            canvas.create_text(rx_c, rz_c + 91, text="KESIF TAMAMLANDI", fill="#00e676", font=("monospace", 9, "bold"))
        yon_x = rx_c + math.sin(yaw) * 22
        yon_z = rz_c - math.cos(yaw) * 22
        canvas.create_line(rx_c, rz_c, yon_x, yon_z, fill="#ff3d00", width=3, arrow=tk.LAST)
        canvas.create_text(rx_c, rz_c - 94, text="UCUS RADARI", fill="#00e676", font=("monospace", 9, "bold"))

        if durum["mesaj"]:
            canvas.create_text(
                GENISLIK / 2, YUKSEKLIK - 34, text=durum["mesaj"],
                fill="#00e676", font=("monospace", 12, "bold")
            )
        root.after(16, dongu)

    try:
        dongu()
        root.mainloop()
    finally:
        sock.close()
    return True
