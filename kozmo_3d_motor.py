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


def baslat_siber_arena(zorluk=1, udp_port=5005):
    """Standart kutuphanelerle calisan retro 3D lazer-tag arenasini baslatir."""
    GENISLIK, YUKSEKLIK = 960, 600
    ISIN_SAYISI = 180
    FOV = math.radians(66)
    HARITA = [
        "#################",
        "#.......#.......#",
        "#.###...#...###.#",
        "#...C.......C...#",
        "#...#..###..#...#",
        "#......#........#",
        "###.#..#..#.#####",
        "#...#.....#.....#",
        "#..C...#...C....#",
        "#...#.....#.....#",
        "#####.#..#.######",
        "#......#........#",
        "#...#..###..#...#",
        "#...C.......C...#",
        "#.###...#...###.#",
        "#.......#.......#",
        "#################",
    ]
    UST_KAT_HUCRELERI = {
        (3, 5), (4, 5),
        (10, 5), (11, 5), (13, 5), (14, 5), (15, 5),
    }
    RAMPA_HUCRELERI = {(2, 5), (5, 5), (9, 5)}
    FOKUS = GENISLIK / (2 * math.tan(FOV / 2))
    zorluk = max(1, min(10, int(zorluk)))
    udp_port = int(udp_port)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    root = tk.Tk()
    root.title("KozmoLang - Siber Lazer-Tag Arena")
    canvas = tk.Canvas(
        root, width=GENISLIK, height=YUKSEKLIK, bg="#101722",
        highlightthickness=0, cursor="none"
    )
    canvas.pack()
    canvas.focus_set()

    tuslar = set()
    fare_kilitli = [True]
    fare_merkezleme = [False]
    ates_tuslu = [False]
    zaman = [time.time()]
    udp_hata_gosterildi = [False]
    durum = {}

    def hucre(x, z):
        ix, iz = int(x), int(z)
        if iz < 0 or iz >= len(HARITA) or ix < 0 or ix >= len(HARITA[iz]):
            return "#"
        return HARITA[iz][ix]

    def duvar_mi(x, z):
        return hucre(x, z) in ("#", "C")

    def hucre_yuksekligi(ix, iz):
        if (ix, iz) in UST_KAT_HUCRELERI:
            return 1.0
        if (ix, iz) in RAMPA_HUCRELERI:
            return 0.5
        return 0.0

    def zemin_yuksekligi(x, z):
        return hucre_yuksekligi(int(x), int(z))

    def adim_uygun_mu(x, z, yeni_x, yeni_z):
        if duvar_mi(yeni_x, yeni_z):
            return False
        return abs(zemin_yuksekligi(yeni_x, yeni_z) - zemin_yuksekligi(x, z)) <= 0.51

    def sinirla(deger, alt, ust):
        return max(alt, min(ust, deger))

    def gorus_hatti(x1, z1, x2, z2, yukseklik1=None, yukseklik2=None):
        dx, dz = x2 - x1, z2 - z1
        if yukseklik1 is None:
            yukseklik1 = zemin_yuksekligi(x1, z1) + 1.0
        if yukseklik2 is None:
            yukseklik2 = zemin_yuksekligi(x2, z2) + 1.0
        adim = max(1, int(math.hypot(dx, dz) * 12))
        for i in range(1, adim):
            t = i / adim
            px, pz = x1 + dx * t, z1 + dz * t
            if duvar_mi(px, pz):
                ix, iz = int(px), int(pz)
                duvar_tabani = max(
                    hucre_yuksekligi(ix + ox, iz + oz)
                    for ox, oz in ((1, 0), (-1, 0), (0, 1), (0, -1))
                )
                gorus_y = yukseklik1 + (yukseklik2 - yukseklik1) * t
                if gorus_y < duvar_tabani + 1.8:
                    return False
            gorus_y = yukseklik1 + (yukseklik2 - yukseklik1) * t
            if zemin_yuksekligi(px, pz) > gorus_y + 0.12:
                return False
        return True

    def acik_noktalar():
        return [
            (x + 0.5, z + 0.5)
            for z, satir in enumerate(HARITA)
            for x, karakter in enumerate(satir)
            if karakter == "."
        ]

    def guvenli_nokta(merkez=None, uzaklik=4.0):
        noktalar = acik_noktalar()
        if merkez:
            uygun = [
                p for p in noktalar
                if math.hypot(p[0] - merkez[0], p[1] - merkez[1]) >= uzaklik
            ]
            if uygun:
                noktalar = uygun
        return random.choice(noktalar)

    def raundu_baslat(yeni_oyuncu=False):
        if yeni_oyuncu:
            durum.update({
                "x": 1.5, "z": 1.5, "oyuncu_z": 0.0, "zip_hiz": 0.0,
                "aci": 0.0, "aci_hedef": 0.0, "pitch": 0.0, "pitch_hedef": 0.0,
                "aci_hiz": 0.0, "vx": 0.0, "vz": 0.0,
                "kalkan": 100.0, "enerji": 100.0, "puan": 0,
                "raunt": 1, "lazer_modu": 1, "geri_tepm": 0.0,
                "vuruldu": 0.0, "hasar_flasti": 0.0, "isigin_atesi": 0.0,
                "lazerler": [], "bitti": False, "mesaj": "",
            })
        else:
            durum["raunt"] += 1
            durum["enerji"] = min(100.0, durum["enerji"] + 30.0)
            durum["mesaj"] = f"RAUNT {durum['raunt']} - DRONLAR GELIYOR"
        adet = min(18, 2 + zorluk + durum["raunt"] - 1)
        durum["botlar"] = []
        for _ in range(adet):
            bx, bz = guvenli_nokta((durum["x"], durum["z"]), 7.0)
            durum["botlar"].append({
                "x": bx, "z": bz, "can": 100.0, "yan": random.choice((-1, 1)),
                "ates_suresi": random.uniform(0.5, 1.8),
                "devriye": random.uniform(0, math.tau), "adim_fazi": random.random() * math.tau,
                "y": zemin_yuksekligi(bx, bz),
            })
        durum["kupeler"] = []
        for _ in range(3):
            px, pz = guvenli_nokta((durum["x"], durum["z"]), 3.0)
            durum["kupeler"].append({
                "x": px, "z": pz, "tip": random.choice(("enerji", "kalkan")),
                "faz": random.random() * math.tau, "y": zemin_yuksekligi(px, pz),
            })

    raundu_baslat(yeni_oyuncu=True)

    def fareyi_kilitle():
        if not fare_kilitli[0]:
            return
        fare_merkezleme[0] = True
        try:
            canvas.event_generate(
                "<Motion>", warp=True, x=GENISLIK // 2, y=YUKSEKLIK // 2
            )
        finally:
            root.after_idle(lambda: fare_merkezleme.__setitem__(0, False))

    def fare_hareketi(event):
        if fare_merkezleme[0] or not fare_kilitli[0]:
            return
        dx = event.x - GENISLIK // 2
        dy = event.y - YUKSEKLIK // 2
        if dx or dy:
            durum["aci_hedef"] = (durum["aci_hedef"] + dx * 0.0075) % math.tau
            durum["pitch_hedef"] = sinirla(durum["pitch_hedef"] - dy * 0.0075, -0.75, 0.75)
            fareyi_kilitle()

    def fare_kilidi_degistir():
        fare_kilitli[0] = not fare_kilitli[0]
        canvas.config(cursor="none" if fare_kilitli[0] else "")
        if fare_kilitli[0]:
            fareyi_kilitle()

    def tus_bas(event):
        tus = event.keysym.lower()
        if tus == "escape":
            fare_kilidi_degistir()
            return
        if tus in ("1", "2"):
            durum["lazer_modu"] = int(tus)
        elif tus == "r":
            raundu_baslat(yeni_oyuncu=True)
        elif tus in ("space", "z"):
            if durum["oyuncu_z"] <= zemin_yuksekligi(durum["x"], durum["z"]) + 0.02:
                durum["zip_hiz"] = 4.2
            if tus == "space":
                ates_tuslu[0] = True
        tuslar.add(tus)

    def tus_birak(event):
        tus = event.keysym.lower()
        tuslar.discard(tus)
        if tus == "space":
            ates_tuslu[0] = False

    def sol_tik(_event):
        ates_tuslu[0] = True

    def sol_tik_birak(_event):
        ates_tuslu[0] = False

    def sag_tik(_event):
        durum["lazer_modu"] = 2 if durum["lazer_modu"] == 1 else 1

    root.bind("<KeyPress>", tus_bas)
    root.bind("<KeyRelease>", tus_birak)
    canvas.bind("<Motion>", fare_hareketi)
    canvas.bind("<Button-1>", sol_tik)
    canvas.bind("<ButtonRelease-1>", sol_tik_birak)
    canvas.bind("<Button-3>", sag_tik)
    root.bind("<FocusIn>", lambda _e: fareyi_kilitle() if fare_kilitli[0] else None)

    def ates_et():
        if durum["bitti"] or durum["enerji"] < (3 if durum["lazer_modu"] == 1 else 18):
            return
        mod = durum["lazer_modu"]
        durum["enerji"] -= 3 if mod == 1 else 18
        durum["geri_tepm"] = 1.0 if mod == 1 else 2.8
        durum["isigin_atesi"] = 0.12 if mod == 1 else 0.24
        menzil = math.inf
        hedef_bot = None
        for bot in durum["botlar"]:
            dx, dz = bot["x"] - durum["x"], bot["z"] - durum["z"]
            uzaklik = math.hypot(dx, dz)
            fark = (math.atan2(dx, dz) - durum["aci"] + math.pi) % math.tau - math.pi
            tolerans = max(0.025, math.atan2(0.34, uzaklik))
            kamera_y = durum["oyuncu_z"] + 0.62
            hedef_y = bot["y"] + 1.0
            dikey_fark = math.atan2(hedef_y - kamera_y, uzaklik) - durum["pitch"]
            dikey_tolerans = max(0.025, math.atan2(0.34, uzaklik))
            if uzaklik < menzil and abs(fark) < tolerans and abs(dikey_fark) < dikey_tolerans and gorus_hatti(
                durum["x"], durum["z"], bot["x"], bot["z"], kamera_y, hedef_y
            ):
                menzil, hedef_bot = uzaklik, bot
        if hedef_bot:
            hedef_bot["can"] -= 30 if mod == 1 else 100
            durum["vuruldu"] = 0.18
            if hedef_bot["can"] <= 0:
                durum["botlar"].remove(hedef_bot)
                durum["puan"] += 100 if mod == 1 else 160
                durum["mesaj"] = "DRON ETKISIZ - +PUAN"

    def isin_mesafesi(aci):
        dx, dz = math.sin(aci), math.cos(aci)
        hucre_x, hucre_z = int(durum["x"]), int(durum["z"])
        onceki_yukseklik = hucre_yuksekligi(hucre_x, hucre_z)
        delta_x = abs(1.0 / dx) if abs(dx) > 1e-12 else 1e30
        delta_z = abs(1.0 / dz) if abs(dz) > 1e-12 else 1e30
        adim_x = 1 if dx >= 0 else -1
        adim_z = 1 if dz >= 0 else -1
        yan_x = (hucre_x + 1 - durum["x"]) * delta_x if dx >= 0 else (durum["x"] - hucre_x) * delta_x
        yan_z = (hucre_z + 1 - durum["z"]) * delta_z if dz >= 0 else (durum["z"] - hucre_z) * delta_z
        x_yuzu = False
        for _ in range(64):
            if yan_x < yan_z:
                uzaklik = yan_x
                yan_x += delta_x
                hucre_x += adim_x
                x_yuzu = True
            else:
                uzaklik = yan_z
                yan_z += delta_z
                hucre_z += adim_z
                x_yuzu = False
            tip = hucre(hucre_x, hucre_z)
            if tip in ("#", "C"):
                return uzaklik, tip, x_yuzu, onceki_yukseklik, onceki_yukseklik + 1.8
            yeni_yukseklik = hucre_yuksekligi(hucre_x, hucre_z)
            if abs(yeni_yukseklik - onceki_yukseklik) > 0.01:
                return (
                    uzaklik, "R" if (hucre_x, hucre_z) in RAMPA_HUCRELERI else "U",
                    x_yuzu, min(yeni_yukseklik, onceki_yukseklik),
                    max(yeni_yukseklik, onceki_yukseklik),
                )
            onceki_yukseklik = yeni_yukseklik
        return 64.0, "#", False, 0.0, 1.8

    def projekte_et(px, pz, yukseklik, ufuk_y, kamera_y):
        dx, dz = px - durum["x"], pz - durum["z"]
        ileri = dx * math.sin(durum["aci"]) + dz * math.cos(durum["aci"])
        yan = dx * math.cos(durum["aci"]) - dz * math.sin(durum["aci"])
        if ileri <= 0.1:
            return None
        return (
            GENISLIK / 2 + yan * FOKUS / ileri,
            ufuk_y - (yukseklik - kamera_y) * FOKUS / ileri,
            ileri,
        )

    def dunya_objelerini_ciz(derinlikler, duvar_dikeyleri, ufuk_y, kamera_y):
        nesneler = []
        for bot in durum["botlar"]:
            nesneler.append((bot["x"], bot["z"], "bot", bot))
        for kupe in durum["kupeler"]:
            nesneler.append((kupe["x"], kupe["z"], kupe["tip"], kupe))
        nesneler.sort(
            key=lambda n: (n[0] - durum["x"]) ** 2 + (n[1] - durum["z"]) ** 2,
            reverse=True
        )
        for ox, oz, tip, nesne in nesneler:
            dx, dz = ox - durum["x"], oz - durum["z"]
            ileri = dx * math.sin(durum["aci"]) + dz * math.cos(durum["aci"])
            if ileri <= 0.15:
                continue
            yan = dx * math.cos(durum["aci"]) - dz * math.sin(durum["aci"])
            ekran_x = GENISLIK / 2 + yan * FOKUS / ileri
            if ekran_x < -70 or ekran_x > GENISLIK + 70:
                continue
            kolon = max(0, min(ISIN_SAYISI - 1, int(ekran_x / GENISLIK * ISIN_SAYISI)))
            if tip == "bot":
                taban = nesne["y"]
                if not gorus_hatti(
                    durum["x"], durum["z"], ox, oz,
                    kamera_y, taban + 1.57,
                ):
                    continue
                bot_ayak = projekte_et(ox, oz, taban, ufuk_y, kamera_y)
                bot_tepe = projekte_et(ox, oz, taban + 1.57, ufuk_y, kamera_y)
                duvar_ust, duvar_alt = duvar_dikeyleri[kolon]
                if ileri > derinlikler[kolon] and max(min(bot_tepe[1], bot_ayak[1]), duvar_ust) < min(max(bot_tepe[1], bot_ayak[1]), duvar_alt):
                    continue
                olcek = sinirla(FOKUS / ileri, 5, 220)
                faz = nesne["adim_fazi"]

                def blok(sol_ofset, alt, sag_ofset, ust, renk, kenar="#17232b"):
                    alt_nokta = projekte_et(ox, oz, taban + alt, ufuk_y, kamera_y)
                    ust_nokta = projekte_et(ox, oz, taban + ust, ufuk_y, kamera_y)
                    if alt_nokta and ust_nokta:
                        w = max(2, olcek * (sag_ofset - sol_ofset))
                        x_merkez = ekran_x + olcek * (sol_ofset + sag_ofset) / 2
                        canvas.create_rectangle(
                            x_merkez - w / 2, ust_nokta[1],
                            x_merkez + w / 2, alt_nokta[1],
                            fill=renk, outline=kenar,
                            width=max(1, int(olcek * 0.025))
                        )

                renk = "#ff365c" if nesne["can"] > 30 else "#ff9f43"
                swing = math.sin(faz) * 0.09
                blok(-0.19 + swing, 0.02, -0.02 + swing, 0.62, "#33434d")
                blok(0.02 - swing, 0.02, 0.19 - swing, 0.62, "#283943")
                blok(-0.23, 0.62, 0.23, 1.22, "#334b58", renk)
                blok(-0.32 - swing, 0.58, -0.22 - swing, 1.19, "#566b75")
                blok(0.22 + swing, 0.58, 0.32 + swing, 1.19, "#566b75")
                blok(-0.17, 1.22, 0.17, 1.57, "#4c5c64", renk)
                blok(-0.17, 1.32, 0.17, 1.43, "#ff3158", "#ffd9df")
                blok(-0.12, 0.82, 0.12, 1.02, "#ffbd4a", "#ffe4a3")
                # Sag eldeki 3D blok lazer isaretleyici.
                el = projekte_et(ox, oz, taban + 1.03, ufuk_y, kamera_y)
                if el:
                    gx = ekran_x + olcek * 0.35
                    canvas.create_rectangle(
                        gx - olcek * 0.15, el[1] - olcek * 0.08,
                        gx + olcek * 0.17, el[1] + olcek * 0.08,
                        fill="#1c252b", outline="#ff2a55"
                    )
                    canvas.create_rectangle(
                        gx + olcek * 0.1, el[1] - olcek * 0.045,
                        gx + olcek * 0.28, el[1] + olcek * 0.045,
                        fill="#ff2a55", outline="#ffdce3"
                    )
                canvas.create_line(
                    ekran_x - olcek * 0.13, ufuk_y - (taban + 0.93 - kamera_y) * FOKUS / ileri,
                    ekran_x + olcek * 0.13, ufuk_y - (taban + 0.93 - kamera_y) * FOKUS / ileri,
                    fill="#ffe082", width=max(1, int(olcek * 0.045))
                )
            else:
                renk = "#32e6ff" if tip == "enerji" else "#8cff7a"
                if not gorus_hatti(
                    durum["x"], durum["z"], ox, oz,
                    kamera_y, nesne["y"] + 0.35,
                ):
                    continue
                merkez = projekte_et(ox, oz, nesne["y"] + 0.35 + math.sin(nesne["faz"]) * 0.08, ufuk_y, kamera_y)
                if not merkez:
                    continue
                duvar_ust, duvar_alt = duvar_dikeyleri[kolon]
                yaricap = max(3, FOKUS * 0.12 / ileri)
                if ileri > derinlikler[kolon] and max(merkez[1] - yaricap, duvar_ust) < min(merkez[1] + yaricap, duvar_alt):
                    continue
                y = merkez[1]
                canvas.create_oval(
                    ekran_x - yaricap, y - yaricap, ekran_x + yaricap, y + yaricap,
                    fill=renk, outline="#ffffff", width=2
                )
                canvas.create_line(ekran_x - yaricap * 1.5, y, ekran_x + yaricap * 1.5, y, fill="#ffffff")

    def radar_ciz():
        merkez_x, merkez_y, yari = GENISLIK - 100, 100, 76
        canvas.create_oval(
            merkez_x - yari, merkez_y - yari, merkez_x + yari, merkez_y + yari,
            fill="#07151b", outline="#36e6c2", width=2
        )
        olcek = yari / 8.5
        for z, satir in enumerate(HARITA):
            for x, karakter in enumerate(satir):
                if karakter in ("#", "C"):
                    rx = merkez_x + (x + 0.5 - durum["x"]) * olcek
                    rz = merkez_y + (z + 0.5 - durum["z"]) * olcek
                    if abs(rx - merkez_x) < yari and abs(rz - merkez_y) < yari:
                        renk = "#ff923d" if karakter == "C" else "#41616b"
                        canvas.create_rectangle(rx - 1.5, rz - 1.5, rx + 1.5, rz + 1.5, fill=renk, outline="")
        for x, z in UST_KAT_HUCRELERI | RAMPA_HUCRELERI:
            rx = merkez_x + (x + 0.5 - durum["x"]) * olcek
            rz = merkez_y + (z + 0.5 - durum["z"]) * olcek
            if abs(rx - merkez_x) < yari and abs(rz - merkez_y) < yari:
                renk = "#d49b58" if (x, z) in RAMPA_HUCRELERI else "#87aebc"
                canvas.create_rectangle(rx - 2, rz - 2, rx + 2, rz + 2, fill=renk, outline="")
        for bot in durum["botlar"]:
            rx = merkez_x + (bot["x"] - durum["x"]) * olcek
            rz = merkez_y + (bot["z"] - durum["z"]) * olcek
            if abs(rx - merkez_x) < yari and abs(rz - merkez_y) < yari:
                renk = "#ff365c" if abs(bot["y"] - zemin_yuksekligi(durum["x"], durum["z"])) < 0.4 else "#ffb52e"
                canvas.create_oval(rx - 3, rz - 3, rx + 3, rz + 3, fill=renk, outline="")
        for kupe in durum["kupeler"]:
            rx = merkez_x + (kupe["x"] - durum["x"]) * olcek
            rz = merkez_y + (kupe["z"] - durum["z"]) * olcek
            canvas.create_rectangle(rx - 2, rz - 2, rx + 2, rz + 2, fill="#32e6ff", outline="")
        dx, dz = math.sin(durum["aci"]), math.cos(durum["aci"])
        canvas.create_line(
            merkez_x, merkez_y, merkez_x + dx * 18, merkez_y + dz * 18,
            fill="#f3ff83", width=2, arrow=tk.LAST
        )
        canvas.create_text(merkez_x, merkez_y + yari + 12, text="ARENA RADARI", fill="#36e6c2", font=("monospace", 8, "bold"))

    dongu_cagirma = [None]

    def pencere_yok_edilir(event):
        if event.widget is root:
            if dongu_cagirma[0] is not None:
                root.after_cancel(dongu_cagirma[0])
                dongu_cagirma[0] = None
            sock.close()

    root.bind("<Destroy>", pencere_yok_edilir, add="+")

    def dongu():
        simdi = time.time()
        dt = max(0.001, min(0.05, simdi - zaman[0]))
        zaman[0] = simdi
        aktif_lazerler = []
        for lazer in durum["lazerler"]:
            lazer["omur"] -= dt
            if lazer["omur"] > 0:
                aktif_lazerler.append(lazer)
        durum["lazerler"] = aktif_lazerler
        if durum["bitti"]:
            pass
        else:
            if "q" in tuslar or "left" in tuslar:
                durum["aci_hedef"] = (durum["aci_hedef"] - 1.8 * dt) % math.tau
            if "e" in tuslar or "right" in tuslar:
                durum["aci_hedef"] = (durum["aci_hedef"] + 1.8 * dt) % math.tau

            aci_hatasi = (durum["aci_hedef"] - durum["aci"] + math.pi) % math.tau - math.pi
            aci_ivmesi = sinirla(aci_hatasi * 38.0 - durum["aci_hiz"] * 11.0, -22.0, 22.0)
            durum["aci_hiz"] = sinirla(durum["aci_hiz"] + aci_ivmesi * dt, -7.0, 7.0)
            durum["aci"] = (durum["aci"] + durum["aci_hiz"] * dt) % math.tau
            pitch_hatasi = durum["pitch_hedef"] - durum["pitch"]
            pitch_ivmesi = sinirla(pitch_hatasi * 32.0 - durum.get("pitch_hiz", 0.0) * 10.0, -18.0, 18.0)
            durum["pitch_hiz"] = sinirla(durum.get("pitch_hiz", 0.0) + pitch_ivmesi * dt, -5.0, 5.0)
            durum["pitch"] = sinirla(durum["pitch"] + durum["pitch_hiz"] * dt, -0.75, 0.75)

            ileri_girdi = int("w" in tuslar) - int("s" in tuslar)
            yan_girdi = int("d" in tuslar) - int("a" in tuslar)
            uzunluk = math.hypot(ileri_girdi, yan_girdi)
            if uzunluk:
                ileri_girdi, yan_girdi = ileri_girdi / uzunluk, yan_girdi / uzunluk
            sin_a, cos_a = math.sin(durum["aci"]), math.cos(durum["aci"])
            hedef_vx = (sin_a * ileri_girdi + cos_a * yan_girdi) * 4.4
            hedef_vz = (cos_a * ileri_girdi - sin_a * yan_girdi) * 4.4
            hizlanma = min(1.0, 12.0 * dt)
            durum["vx"] += (hedef_vx - durum["vx"]) * hizlanma
            durum["vz"] += (hedef_vz - durum["vz"]) * hizlanma
            yeni_x = durum["x"] + durum["vx"] * dt
            yeni_z = durum["z"] + durum["vz"] * dt
            if adim_uygun_mu(durum["x"], durum["z"], yeni_x, durum["z"]) and not any(duvar_mi(yeni_x + ox, durum["z"] + oz) for ox, oz in ((-0.18, -0.18), (0.18, -0.18), (-0.18, 0.18), (0.18, 0.18))):
                durum["x"] = yeni_x
            else:
                durum["vx"] = 0.0
            if adim_uygun_mu(durum["x"], durum["z"], durum["x"], yeni_z) and not any(duvar_mi(durum["x"] + ox, yeni_z + oz) for ox, oz in ((-0.18, -0.18), (0.18, -0.18), (-0.18, 0.18), (0.18, 0.18))):
                durum["z"] = yeni_z
            else:
                durum["vz"] = 0.0
            oyuncu_zemin = zemin_yuksekligi(durum["x"], durum["z"])
            if durum["zip_hiz"] or durum["oyuncu_z"] > oyuncu_zemin + 0.02:
                durum["zip_hiz"] -= 10.5 * dt
                durum["oyuncu_z"] += durum["zip_hiz"] * dt
                if durum["oyuncu_z"] <= oyuncu_zemin:
                    durum["oyuncu_z"], durum["zip_hiz"] = oyuncu_zemin, 0.0
            else:
                durum["oyuncu_z"] = oyuncu_zemin

            if ates_tuslu[0] and simdi - durum.get("son_atis", 0) >= (0.18 if durum["lazer_modu"] == 1 else 0.75):
                durum["son_atis"] = simdi
                ates_et()
            durum["enerji"] = min(100.0, durum["enerji"] + 1.1 * dt)
            durum["geri_tepm"] = max(0.0, durum["geri_tepm"] - 5.5 * dt)
            durum["vuruldu"] = max(0.0, durum["vuruldu"] - dt)
            durum["hasar_flasti"] = max(0.0, durum["hasar_flasti"] - dt)
            durum["isigin_atesi"] = max(0.0, durum["isigin_atesi"] - dt)

            for bot in durum["botlar"]:
                dx, dz = durum["x"] - bot["x"], durum["z"] - bot["z"]
                uzaklik = math.hypot(dx, dz)
                hedef_aci = math.atan2(dx, dz)
                goruyor = uzaklik < 13 and gorus_hatti(
                    bot["x"], bot["z"], durum["x"], durum["z"],
                    bot["y"] + 1.0, durum["oyuncu_z"] + 0.62,
                )
                if goruyor:
                    bot["devriye"] = math.atan2(dz, dx)
                    hiz = 0.7 + min(1.3, durum["raunt"] * 0.055) + zorluk * 0.035
                    bot["ates_suresi"] -= dt
                    yan_x, yan_z = math.cos(hedef_aci), -math.sin(hedef_aci)
                    yana = bot["yan"] * hiz * (0.72 if uzaklik < 5 else 1.0)
                    yaklas = hiz * 0.22 if uzaklik > 6 else -hiz * 0.08
                    nx = bot["x"] + (math.sin(hedef_aci) * yaklas + yan_x * yana) * dt
                    nz = bot["z"] + (math.cos(hedef_aci) * yaklas + yan_z * yana) * dt
                    if adim_uygun_mu(bot["x"], bot["z"], nx, nz):
                        bot["x"], bot["z"] = nx, nz
                        bot["y"] = zemin_yuksekligi(nx, nz)
                    else:
                        bot["yan"] *= -1
                    bot["adim_fazi"] += hiz * dt * 7
                    if bot["ates_suresi"] <= 0:
                        bot["ates_suresi"] = random.uniform(1.0, 1.7) / (1 + durum["raunt"] * 0.035)
                        durum["lazerler"].append({
                            "x1": bot["x"], "z1": bot["z"],
                            "y1": bot["y"] + 1.02, "x2": durum["x"], "z2": durum["z"],
                            "y2": durum["oyuncu_z"] + 0.62, "omur": 0.16,
                        })
                        if random.random() < 0.24 + min(0.2, zorluk * 0.025):
                            durum["kalkan"] = max(0.0, durum["kalkan"] - random.uniform(7, 12))
                            durum["hasar_flasti"] = 0.25
                            durum["mesaj"] = "DRON ISABETI - SIPERE GEC"
                            if durum["kalkan"] <= 0:
                                durum["bitti"] = True
                else:
                    bot["devriye"] += random.uniform(-0.15, 0.15) * dt
                    if random.random() < 0.012:
                        bot["yan"] *= -1
                    px = bot["x"] + math.sin(bot["devriye"]) * bot["yan"] * 0.45 * dt
                    pz = bot["z"] + math.cos(bot["devriye"]) * bot["yan"] * 0.45 * dt
                    if adim_uygun_mu(bot["x"], bot["z"], px, pz):
                        bot["x"], bot["z"] = px, pz
                        bot["y"] = zemin_yuksekligi(px, pz)
                        bot["adim_fazi"] += 0.45 * dt
                    else:
                        bot["devriye"] += math.pi * 0.7

            for kupe in durum["kupeler"][:]:
                if (
                    math.hypot(kupe["x"] - durum["x"], kupe["z"] - durum["z"]) < 0.55
                    and abs(kupe["y"] - oyuncu_zemin) < 0.6
                ):
                    if kupe["tip"] == "enerji":
                        durum["enerji"] = min(100.0, durum["enerji"] + 38.0)
                        durum["mesaj"] = "ENERJI KURESI TOPLANDI"
                    else:
                        durum["kalkan"] = min(100.0, durum["kalkan"] + 32.0)
                        durum["mesaj"] = "KALKAN KURESI TOPLANDI"
                    durum["puan"] += 25
                    durum["kupeler"].remove(kupe)
                    px, pz = guvenli_nokta((durum["x"], durum["z"]), 5.0)
                    durum["kupeler"].append({
                        "x": px, "z": pz, "tip": random.choice(("enerji", "kalkan")),
                        "faz": random.random() * math.tau, "y": zemin_yuksekligi(px, pz),
                    })
            if not durum["botlar"] and not durum["bitti"]:
                raundu_baslat()

        try:
            paket = json.dumps({
                "mod": "SIBER_ARENA",
                "raunt": durum["raunt"],
                "puan": durum["puan"],
                "kalkan": round(durum["kalkan"], 1),
                "enerji": round(durum["enerji"], 1),
                "bot_kalan": len(durum["botlar"]),
                "x": round(durum["x"], 2),
                "yatay_z": round(durum["z"], 2),
                "oyuncu_z": round(durum["oyuncu_z"], 2),
                "kat": round(zemin_yuksekligi(durum["x"], durum["z"]), 1),
            })
            sock.sendto(paket.encode("utf-8"), ("127.0.0.1", udp_port))
        except OSError as e:
            if not udp_hata_gosterildi[0]:
                print(f"[UDP HATA] Siber Arena telemetrisi gonderilemedi: {e}")
                udp_hata_gosterildi[0] = True

        canvas.delete("all")
        kamera_y = durum["oyuncu_z"] + 0.62
        ufuk_y = YUKSEKLIK / 2 + durum["pitch"] * FOKUS + durum["geri_tepm"] * 5
        canvas.create_rectangle(0, 0, GENISLIK, ufuk_y, fill="#101722", outline="")
        canvas.create_rectangle(0, ufuk_y, GENISLIK, YUKSEKLIK, fill="#171c24", outline="")
        for i in range(1, 12):
            y = ufuk_y + (YUKSEKLIK - ufuk_y) * (i / 12) ** 1.7
            canvas.create_line(0, y, GENISLIK, y, fill="#252c32", width=1)

        kat_cizimleri = []
        for hucre_x, hucre_z in UST_KAT_HUCRELERI | RAMPA_HUCRELERI:
            yukseklik = hucre_yuksekligi(hucre_x, hucre_z)
            merkez = projekte_et(hucre_x + 0.5, hucre_z + 0.5, yukseklik, ufuk_y, kamera_y)
            if not merkez or merkez[2] > 18:
                continue
            kose = [
                projekte_et(px, pz, yukseklik, ufuk_y, kamera_y)
                for px, pz in (
                    (hucre_x, hucre_z), (hucre_x + 1, hucre_z),
                    (hucre_x + 1, hucre_z + 1), (hucre_x, hucre_z + 1),
                )
            ]
            if all(kose):
                kat_cizimleri.append((merkez[2], kose, (hucre_x, hucre_z) in RAMPA_HUCRELERI))
        for _, kose, rampa in sorted(kat_cizimleri, key=lambda parca: parca[0], reverse=True):
            canvas.create_polygon(
                [koordinat for nokta in kose for koordinat in nokta[:2]],
                fill="#70583f" if rampa else "#35474f",
                outline="#d49b58" if rampa else "#5e7b87",
                width=2,
            )
        for hucre_x, hucre_z in RAMPA_HUCRELERI:
            for oran in (0.25, 0.5, 0.75):
                bas = projekte_et(hucre_x + oran, hucre_z, 0.5, ufuk_y, kamera_y)
                son = projekte_et(hucre_x + oran, hucre_z + 1, 0.5, ufuk_y, kamera_y)
                if bas and son:
                    canvas.create_line(bas[0], bas[1], son[0], son[1], fill="#e1ae6d", width=2)

        derinlikler = []
        duvar_dikeyleri = []
        kolon_genisligi = GENISLIK / ISIN_SAYISI
        for i in range(ISIN_SAYISI):
            kamera = (i + 0.5) / ISIN_SAYISI
            isin_aci = durum["aci"] + (kamera - 0.5) * FOV
            mesafe, tip, x_yuzu, duvar_alti, duvar_ustu = isin_mesafesi(isin_aci)
            mesafe = max(0.08, mesafe * math.cos(isin_aci - durum["aci"]))
            derinlikler.append(mesafe)
            ust = ufuk_y - (duvar_ustu - kamera_y) * FOKUS / mesafe
            alt = ufuk_y - (duvar_alti - kamera_y) * FOKUS / mesafe
            duvar_dikeyleri.append((min(ust, alt), max(ust, alt)))
            parlaklik = max(35, int(220 / (1 + mesafe * 0.16)))
            if x_yuzu:
                parlaklik = int(parlaklik * 0.72)
            if tip in ("C", "R"):
                renk = f"#{parlaklik:02x}{int(parlaklik * 0.48):02x}{int(parlaklik * 0.12):02x}"
            elif tip == "U":
                renk = f"#{int(parlaklik * 0.50):02x}{int(parlaklik * 0.70):02x}{int(parlaklik * 0.78):02x}"
            else:
                renk = f"#{int(parlaklik * 0.42):02x}{int(parlaklik * 0.62):02x}{int(parlaklik * 0.72):02x}"
            x1 = i * kolon_genisligi
            canvas.create_rectangle(x1, ust, x1 + kolon_genisligi + 1, alt, fill=renk, outline="")
            if mesafe < 5:
                canvas.create_line(x1, ust, x1 + kolon_genisligi, ust, fill="#b9f5ff", width=1)

        dunya_objelerini_ciz(derinlikler, duvar_dikeyleri, ufuk_y, kamera_y)
        for lazer in durum["lazerler"]:
            if not gorus_hatti(
                lazer["x1"], lazer["z1"], lazer["x2"], lazer["z2"],
                lazer["y1"], lazer["y2"],
            ):
                continue
            baslangic = projekte_et(lazer["x1"], lazer["z1"], lazer["y1"], ufuk_y, kamera_y)
            if not baslangic:
                continue
            kolon = int(baslangic[0] / GENISLIK * ISIN_SAYISI)
            if not 0 <= kolon < ISIN_SAYISI or baslangic[2] > derinlikler[kolon] + 0.1:
                continue
            bitis = (GENISLIK / 2, ufuk_y)
            canvas.create_line(
                baslangic[0], baslangic[1], bitis[0], bitis[1],
                fill="#7a102d", width=9
            )
            canvas.create_line(
                baslangic[0], baslangic[1], bitis[0], bitis[1],
                fill="#ff2a55", width=4
            )
            canvas.create_line(
                baslangic[0], baslangic[1], bitis[0], bitis[1],
                fill="#ffdce3", width=1
            )
        if durum["isigin_atesi"] > 0:
            canvas.create_line(
                GENISLIK / 2, ufuk_y, GENISLIK / 2, ufuk_y - 330,
                fill="#fff176", width=3
            )
            canvas.create_line(
                GENISLIK / 2 - 8, ufuk_y - 4, GENISLIK / 2 + 8, ufuk_y - 4,
                fill="#ff5722", width=2
            )

        # Retro nişangah ve isabet bildirimi.
        n_x, n_y = GENISLIK / 2, ufuk_y
        bosluk = 8 + durum["geri_tepm"] * 7
        kol = 6 + durum["geri_tepm"] * 2
        nisangah_renk = "#ffef9f" if durum["vuruldu"] <= 0 else "#65ff9a"
        for yon_x, yon_y in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            canvas.create_line(
                n_x + yon_x * bosluk, n_y + yon_y * bosluk,
                n_x + yon_x * (bosluk + kol), n_y + yon_y * (bosluk + kol),
                fill=nisangah_renk, width=2
            )
        if durum["vuruldu"] > 0:
            canvas.create_line(n_x - 8, n_y - 8, n_x - 3, n_y - 3, fill="#65ff9a", width=3)
            canvas.create_line(n_x + 8, n_y - 8, n_x + 3, n_y - 3, fill="#65ff9a", width=3)
            canvas.create_line(n_x - 8, n_y + 8, n_x - 3, n_y + 3, fill="#65ff9a", width=3)
            canvas.create_line(n_x + 8, n_y + 8, n_x + 3, n_y + 3, fill="#65ff9a", width=3)

        canvas.create_rectangle(16, 16, 260, 145, fill="#07121a", outline="#32e6c2", width=2)
        hud = (
            f"SIBER ARENA | RAUNT {durum['raunt']}\n"
            f"PUAN       : {durum['puan']}\n"
            f"BOT KALAN  : {len(durum['botlar'])}\n"
            f"KAT        : {'UST' if zemin_yuksekligi(durum['x'], durum['z']) >= 0.75 else ('RAMPA' if zemin_yuksekligi(durum['x'], durum['z']) > 0 else 'ZEMIN')} | PITCH {math.degrees(durum['pitch']):+.0f}\n"
            f"LAZER MODU : {durum['lazer_modu']} "
            f"({'DARBE' if durum['lazer_modu'] == 1 else 'KESKIN NISANCI'})"
        )
        canvas.create_text(28, 27, anchor="nw", text=hud, fill="#8affdf", font=("monospace", 11, "bold"))
        radar_ciz()
        canvas.create_text(
            20, YUKSEKLIK - 75,
            text=f"KALKAN  %{durum['kalkan']:05.1f}",
            fill="#7eeaff", anchor="w", font=("monospace", 10, "bold")
        )
        canvas.create_rectangle(20, YUKSEKLIK - 57, 220, YUKSEKLIK - 44, fill="#273740", outline="")
        canvas.create_rectangle(20, YUKSEKLIK - 57, 20 + 2 * durum["kalkan"], YUKSEKLIK - 44, fill="#22d3ee", outline="")
        canvas.create_text(
            20, YUKSEKLIK - 35,
            text=f"ENERJI  %{durum['enerji']:05.1f}",
            fill="#ffe17a", anchor="w", font=("monospace", 10, "bold")
        )
        canvas.create_rectangle(20, YUKSEKLIK - 17, 220, YUKSEKLIK - 5, fill="#3b3426", outline="")
        canvas.create_rectangle(20, YUKSEKLIK - 17, 20 + 2 * durum["enerji"], YUKSEKLIK - 5, fill="#ffc857", outline="")

        bob = math.sin(simdi * 7) * min(5, math.hypot(durum["vx"], durum["vz"]))
        silah_x, silah_y = GENISLIK - 112, YUKSEKLIK - 20 + bob + durum["geri_tepm"] * 10
        canvas.create_polygon(
            silah_x - 36, silah_y, silah_x - 25, silah_y - 96,
            silah_x + 25, silah_y - 96, silah_x + 47, silah_y,
            fill="#263944", outline="#7be8ff", width=2
        )
        canvas.create_rectangle(
            silah_x - 12, silah_y - 120, silah_x + 12, silah_y - 82,
            fill="#ff8b38", outline="#ffe082", width=2
        )
        canvas.create_line(silah_x, silah_y - 118, silah_x, silah_y - 135, fill="#ffef9f", width=3)
        canvas.create_text(
            silah_x + 3, silah_y - 67, text=str(durum["lazer_modu"]),
            fill="#ffffff", font=("monospace", 13, "bold")
        )

        canvas.create_text(
            GENISLIK / 2, YUKSEKLIK - 18,
            text="[WASD] HAREKET [SPACE/Z] ZIPLA [Q/E] DONUS [SOL TIK/SPACE] ATES [1/2] MOD [ESC] FARE [R] SIFIRLA",
            fill="#c8d6df", font=("monospace", 8, "bold")
        )
        if durum["mesaj"]:
            canvas.create_text(
                GENISLIK / 2, 185, text=durum["mesaj"],
                fill="#ffe082", font=("monospace", 14, "bold")
            )
            durum["mesaj"] = ""
        if durum["hasar_flasti"] > 0:
            parlama = durum["hasar_flasti"] / 0.25
            renkler = ("#4d1020", "#86132d", "#c51f3b", "#ff2a55")
            for katman, renk in enumerate(renkler):
                canvas.create_rectangle(
                    2 + katman * 5, 2 + katman * 5,
                    GENISLIK - 2 - katman * 5, YUKSEKLIK - 2 - katman * 5,
                    outline=renk, width=max(2, int((5 - katman) * parlama))
                )
        if durum["bitti"]:
            canvas.create_rectangle(
                230, 230, GENISLIK - 230, 335,
                fill="#101722", outline="#ff365c", width=3
            )
            canvas.create_text(
                GENISLIK / 2, 265, text="KALKAN TUKENDI - RAUNT SONU",
                fill="#ff6680", font=("monospace", 15, "bold")
            )
            canvas.create_text(
                GENISLIK / 2, 302, text="[R] YENIDEN BASLAT",
                fill="#ffffff", font=("monospace", 12, "bold")
            )
        dongu_cagirma[0] = root.after(12, dongu)

    dongu()
    root.mainloop()
    sock.close()
    return True


def baslat_mars_mekik(baslangic_irtifa=180.0, yercekimi=3.72, yakit=100.0, udp_port=5005):
    """Delta kanatli mekik icin suzulme ve pist inis simulasyonunu baslatir."""
    GENISLIK, YUKSEKLIK = 1152, 800
    FOV = 560
    yercekimi = max(0.1, float(yercekimi))
    baslangic_irtifa = max(20.0, float(baslangic_irtifa))
    baslangic_yakit = max(0.0, min(100.0, float(yakit)))
    udp_port = int(udp_port)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    root = tk.Tk()
    root.title("KozmoLang - Mars Delta Uzay Mekiği İnişi")
    canvas = tk.Canvas(
        root, width=GENISLIK, height=YUKSEKLIK,
        bg="#170a0b", highlightthickness=0
    )
    canvas.pack()
    canvas.focus_set()

    yildizlar = [
        (random.randint(0, GENISLIK), random.randint(0, 250),
         random.choice(("#ffffff", "#ffd2a6", "#a6d8ff")))
        for _ in range(75)
    ]
    kraterler = [
        (random.uniform(-180, 180), random.uniform(-280, 280), random.uniform(5, 18))
        for _ in range(35)
    ]
    tuslar = set()
    udp_hata_gosterildi = [False]
    zaman = [time.time()]
    durum = {}

    def sinirla(deger, alt, ust):
        return max(alt, min(ust, deger))

    def aci_farki(hedef, mevcut):
        return (hedef - mevcut + 180.0) % 360.0 - 180.0

    def gorevi_sifirla():
        durum.update({
            "x": -26.0, "y": baslangic_irtifa, "z": -1500.0,
            "hiz": 78.0, "vy": -8.0, "yaw": 0.0,
            "pitch": -5.0, "roll": 0.0,
            "yakit": baslangic_yakit, "otopilot": False,
            "iticiler": False, "paraşüt_kurulu": False,
            "paraşüt": False, "yerde": False, "bitti": False,
            "basari": False, "stall": False, "mesaj": "",
        })

    gorevi_sifirla()

    def tus_bas(event):
        tus = event.keysym.lower()
        tuslar.add(tus)
        if tus == "o" and not durum["yerde"]:
            durum["otopilot"] = not durum["otopilot"]
            durum["mesaj"] = (
                "MATRIS AI OTOMATIK INIS AKTIF"
                if durum["otopilot"] else "MANUEL UCUS KONTROLU"
            )
        elif tus == "r":
            gorevi_sifirla()
        elif tus == "p":
            if durum["yerde"]:
                durum["paraşüt"] = True
            else:
                durum["paraşüt_kurulu"] = True
                durum["mesaj"] = "FREN PARASUTU INIS ICIN KURULDU"

    def tus_birak(event):
        tuslar.discard(event.keysym.lower())

    root.bind("<KeyPress>", tus_bas)
    root.bind("<KeyRelease>", tus_birak)

    def nokta_dondur(px, py, pz, pitch_deg, roll_deg, yaw_deg):
        p, r, y = map(math.radians, (pitch_deg, roll_deg, yaw_deg))
        y1 = py * math.cos(p) + pz * math.sin(p)
        z1 = -py * math.sin(p) + pz * math.cos(p)
        x2 = px * math.cos(r) - y1 * math.sin(r)
        y2 = px * math.sin(r) + y1 * math.cos(r)
        return (
            durum["x"] + x2 * math.cos(y) + z1 * math.sin(y),
            durum["y"] + y2,
            durum["z"] - x2 * math.sin(y) + z1 * math.cos(y),
        )

    def proj(px, py, pz, cam):
        rx, ry, rz = px - cam[0], py - cam[1], pz - cam[2]
        aci = math.radians(-18)
        ry_r = ry * math.cos(aci) - rz * math.sin(aci)
        rz_r = ry * math.sin(aci) + rz * math.cos(aci)
        if rz_r <= 1.0:
            return None
        olcek = FOV / rz_r
        return (GENISLIK / 2 + rx * olcek, YUKSEKLIK / 2 - ry_r * olcek, rz_r)

    def cizgi(p1, p2, cam, renk="#ff6b3d", kalin=1, ok=None):
        s1, s2 = proj(*p1, cam), proj(*p2, cam)
        if s1 and s2:
            canvas.create_line(
                s1[0], s1[1], s2[0], s2[1],
                fill=renk, width=kalin, arrow=ok,
            )

    def yuzey(noktalar, cam, dolgu, kenar, kalin=1):
        ekran = [proj(*nokta, cam) for nokta in noktalar]
        if all(ekran):
            canvas.create_polygon(
                [koordinat for nokta in ekran for koordinat in nokta[:2]],
                fill=dolgu, outline=kenar, width=kalin,
            )

    def yerel_nokta(lx, ly, lz):
        return nokta_dondur(
            lx, ly, lz, durum["pitch"], durum["roll"], durum["yaw"]
        )

    def mekik_ciz(cam, simdi):
        govde_alt = [
            yerel_nokta(-1.0, 0.0, -5.0), yerel_nokta(1.0, 0.0, -5.0),
            yerel_nokta(1.0, 0.0, 3.4), yerel_nokta(-1.0, 0.0, 3.4),
        ]
        govde_ust = [
            yerel_nokta(-0.72, 0.85, -4.7), yerel_nokta(0.72, 0.85, -4.7),
            yerel_nokta(0.62, 0.72, 2.8), yerel_nokta(-0.62, 0.72, 2.8),
        ]
        burun = yerel_nokta(0.0, 0.5, 7.0)
        parcalar = [
            (govde_alt + [govde_ust[3], govde_ust[2]], "#9da8ad", "#e7eef0"),
            ([govde_alt[0], govde_alt[3], govde_ust[3], govde_ust[0]], "#66757d", "#c5d0d4"),
            ([govde_alt[1], govde_alt[2], govde_ust[2], govde_ust[1]], "#596870", "#c5d0d4"),
            ([govde_ust[0], govde_ust[1], burun], "#dbe2e4", "#ffffff"),
            ([govde_ust[1], govde_ust[2], burun], "#aab5ba", "#eaf0f2"),
            ([govde_ust[2], govde_ust[3], burun], "#e4e9eb", "#ffffff"),
            ([govde_ust[3], govde_ust[0], burun], "#b8c2c6", "#eaf0f2"),
        ]

        sol_kanat = [
            yerel_nokta(-0.8, 0.0, 1.0), yerel_nokta(-1.0, 0.0, -2.0),
            yerel_nokta(-12.0, -0.15, -7.0), yerel_nokta(-8.0, -0.05, 0.0),
        ]
        sag_kanat = [
            yerel_nokta(0.8, 0.0, 1.0), yerel_nokta(1.0, 0.0, -2.0),
            yerel_nokta(12.0, -0.15, -7.0), yerel_nokta(8.0, -0.05, 0.0),
        ]
        parcalar.extend([
            (sol_kanat, "#b8c3c7", "#f4f7f8"),
            (sag_kanat, "#aab6bb", "#f4f7f8"),
        ])
        for taraf in (-1, 1):
            parcalar.append((
                [
                    yerel_nokta(taraf * 0.72, 0.08, -3.2),
                    yerel_nokta(taraf * 3.0, 0.08, -3.4),
                    yerel_nokta(taraf * 8.8, 0.08, -6.2),
                    yerel_nokta(taraf * 4.1, 0.08, -2.1),
                ],
                "#b62f22", "#ff8a65",
            ))
            # Kanat ustu isiklari ve elevon cizgileri.
            cizgi(
                yerel_nokta(taraf * 2.5, 0.12, -2.6),
                yerel_nokta(taraf * 8.0, 0.12, -5.7),
                cam, "#ff6d43", 2,
            )
        parcalar.append((
            [
                yerel_nokta(-0.22, 0.0, -3.5), yerel_nokta(0.22, 0.0, -3.5),
                yerel_nokta(0.2, 4.0, -4.7), yerel_nokta(-0.2, 4.0, -4.7),
            ],
            "#8d9ba1", "#e8eff1",
        ))

        cizilecek = []
        for noktalar, dolgu, kenar in parcalar:
            ekran = [proj(*nokta, cam) for nokta in noktalar]
            if all(ekran):
                cizilecek.append((
                    sum(nokta[2] for nokta in ekran) / len(ekran),
                    [koordinat for nokta in ekran for koordinat in nokta[:2]],
                    dolgu, kenar,
                ))
        cizilecek.sort(key=lambda parca: parca[0], reverse=True)
        for _, koordinatlar, dolgu, kenar in cizilecek:
            canvas.create_polygon(koordinatlar, fill=dolgu, outline=kenar, width=2)

        kokpit = [
            yerel_nokta(-0.55, 0.82, 2.2), yerel_nokta(0.55, 0.82, 2.2),
            yerel_nokta(0.35, 1.18, 3.8), yerel_nokta(-0.35, 1.18, 3.8),
        ]
        yuzey(kokpit, cam, "#173d55", "#84dcff", 2)

        # Tekerlek dikmeleri ve uc teker takimi.
        for lx, lz in ((-1.6, -2.2), (1.6, -2.2), (0.0, 3.5)):
            govde = yerel_nokta(lx * 0.55, -0.12, lz)
            teker = yerel_nokta(lx, -1.0, lz)
            cizgi(govde, teker, cam, "#dce3e5", 3)
            nokta = proj(*teker, cam)
            if nokta:
                yaricap = max(2, min(9, FOV * 0.13 / nokta[2]))
                canvas.create_oval(
                    nokta[0] - yaricap, nokta[1] - yaricap,
                    nokta[0] + yaricap, nokta[1] + yaricap,
                    fill="#202327", outline="#d9e0e2", width=2,
                )

        if durum["paraşüt"]:
            kuyruk = yerel_nokta(0, 0.5, -8.0)
            kubbe = yerel_nokta(0, 8.0, -19.0)
            kubbe_ekran = proj(*kubbe, cam)
            for i in range(-4, 5):
                cizgi(
                    kuyruk,
                    yerel_nokta(i * 1.2, 7.0 + (4 - abs(i)) * 0.3, -18.0),
                    cam, "#ffb8a8", 1,
                )
            if kubbe_ekran:
                yaricap = max(4, min(48, FOV * 2.2 / kubbe_ekran[2]))
                canvas.create_arc(
                    kubbe_ekran[0] - yaricap, kubbe_ekran[1] - yaricap,
                    kubbe_ekran[0] + yaricap, kubbe_ekran[1] + yaricap,
                    start=0, extent=180, style=tk.PIESLICE,
                    fill="#ff7043", outline="#ffe0b2", width=2,
                )

    def pist_ve_yuzey_ciz(cam):
        for i in range(-12, 13, 3):
            for j in range(-5, 6):
                gx = durum["x"] + i * 18
                gz = durum["z"] + j * 24
                cizgi((gx, 0, gz), (gx + 18, 0, gz), cam, "#54291f", 1)
                cizgi((gx, 0, gz), (gx, 0, gz + 24), cam, "#54291f", 1)

        # Pist, esik cizgisi, merkez isaretleri ve yaklasma koridoru.
        for x in (-13, -10, 10, 13):
            cizgi((x, 0.2, -40), (x, 0.2, 290), cam, "#c8b47b", 2)
        cizgi((-13, 0.22, -40), (13, 0.22, -40), cam, "#fff3c4", 3)
        cizgi((0, 0.25, -40), (0, 0.25, 290), cam, "#d7d2b2", 1)
        for z in range(-20, 280, 28):
            for x in (-10.5, 10.5):
                cizgi((x, 0.35, z), (x, 0.35, z + 10), cam, "#ffcf57", 3)
            cizgi((-9, 0.25, z), (-5, 0.25, z), cam, "#f5f0d7", 2)
            cizgi((5, 0.25, z), (9, 0.25, z), cam, "#f5f0d7", 2)
        for x in (-24, 24):
            cizgi((x, 0.1, -220), (x * 0.55, 0.1, -40), cam, "#38e8ff", 2)
        for z in range(-210, -40, 35):
            for x in (-24, 24):
                sp = proj(x, 0.6, z, cam)
                if sp:
                    yaricap = max(2, min(8, FOV * 0.3 / sp[2]))
                    canvas.create_oval(
                        sp[0] - yaricap, sp[1] - yaricap,
                        sp[0] + yaricap, sp[1] + yaricap,
                        fill="#5cf1ff", outline="#d9ffff",
                    )

        for kx, kz, kr in kraterler:
            halka = []
            for aci in range(0, 360, 45):
                sp = proj(
                    durum["x"] + kx + kr * math.cos(math.radians(aci)),
                    0.08,
                    durum["z"] + kz + kr * math.sin(math.radians(aci)),
                    cam,
                )
                if sp:
                    halka.extend((sp[0], sp[1]))
            if len(halka) >= 8:
                canvas.create_polygon(halka, fill="#29120f", outline="#6b3123")

    def dongu():
        simdi = time.time()
        dt = max(0.001, min(0.05, simdi - zaman[0]))
        zaman[0] = simdi
        if not durum["bitti"]:
            if durum["yerde"]:
                if durum["paraşüt"]:
                    durum["hiz"] = max(0.0, durum["hiz"] - 13.0 * dt)
                else:
                    durum["hiz"] = max(0.0, durum["hiz"] - 2.0 * dt)
                durum["z"] += durum["hiz"] * dt
                if durum["hiz"] <= 0.8:
                    durum["hiz"] = 0.0
                    durum["bitti"] = True
                    durum["basari"] = True
                    durum["mesaj"] = "MARS PISTINE GUVENLI INIS - GOREV BASARILI"
                elif durum["z"] >= 285:
                    durum["bitti"] = True
                    durum["basari"] = False
                    durum["mesaj"] = "PIST SONU ASILDI - MEKIK HASAR ALDI"
            else:
                hedef_pitch = 0.0
                hedef_roll = 0.0
                if durum["otopilot"]:
                    mesafe_pist = max(35.0, -durum["z"])
                    hedef_yaw = math.degrees(math.atan2(-durum["x"], max(1.0, mesafe_pist)))
                    yaw_hatasi = aci_farki(hedef_yaw, durum["yaw"])
                    hedef_roll = sinirla(yaw_hatasi * 0.55, -28.0, 28.0)
                    hedef_dikey_hiz = -sinirla(
                        durum["y"] / mesafe_pist * max(20.0, durum["hiz"]),
                        2.0, 12.0,
                    )
                    hiz_orani = sinirla(durum["hiz"] / 55.0, 0.35, 1.35)
                    gerekli_kaldirma = (yercekimi + hedef_dikey_hiz * 0.28) / (
                        yercekimi * hiz_orani * max(0.45, math.cos(math.radians(durum["roll"])))
                    )
                    hedef_pitch = sinirla((gerekli_kaldirma - 0.58) / 0.035, -15.0, 16.0)
                    if durum["y"] < 24 and -45 < durum["z"] < 80:
                        hedef_pitch = sinirla(hedef_pitch, -4.0, 8.0)
                else:
                    if "w" in tuslar:
                        hedef_pitch = 15.0
                    elif "s" in tuslar:
                        hedef_pitch = -15.0
                    if "a" in tuslar:
                        hedef_roll = -25.0
                    elif "d" in tuslar:
                        hedef_roll = 25.0

                durum["pitch"] += (hedef_pitch - durum["pitch"]) * min(1.0, 2.8 * dt)
                durum["roll"] += (hedef_roll - durum["roll"]) * min(1.0, 2.2 * dt)
                durum["yaw"] = (
                    durum["yaw"] + durum["roll"] * 0.72 * dt
                ) % 360.0

                itici = "space" in tuslar and durum["yakit"] > 0
                durum["iticiler"] = itici
                if itici:
                    durum["hiz"] = min(105.0, durum["hiz"] + 4.2 * dt)
                    durum["yakit"] = max(0.0, durum["yakit"] - 3.5 * dt)
                else:
                    durum["hiz"] = max(18.0, durum["hiz"] - (0.00011 * durum["hiz"] ** 2) * dt)

                hiz_orani = sinirla(durum["hiz"] / 55.0, 0.25, 1.35)
                kaldirma_orani = sinirla(0.58 + durum["pitch"] * 0.035, 0.08, 1.12)
                durum["stall"] = (
                    durum["hiz"] < 27.0
                    or abs(durum["pitch"]) > 23.0
                )
                if durum["stall"]:
                    kaldirma_orani *= 0.32
                    durum["mesaj"] = "STALL - BURNU INDIRIP HIZ KAZAN"
                elif durum["mesaj"].startswith("STALL"):
                    durum["mesaj"] = ""
                kaldirma = (
                    yercekimi * kaldirma_orani * hiz_orani
                    * max(0.35, math.cos(math.radians(durum["roll"])))
                )
                durum["vy"] += (kaldirma - yercekimi - durum["vy"] * 0.28) * dt
                durum["y"] += durum["vy"] * dt
                durum["x"] += math.sin(math.radians(durum["yaw"])) * durum["hiz"] * dt
                durum["z"] += math.cos(math.radians(durum["yaw"])) * durum["hiz"] * dt

                if durum["y"] <= 0:
                    durum["y"] = 0.0
                    durum["yerde"] = True
                    pistte = abs(durum["x"]) <= 13 and -40 <= durum["z"] <= 280
                    hizli = abs(durum["vy"]) <= 5.2
                    duz = abs(durum["pitch"]) <= 14 and abs(durum["roll"]) <= 12
                    if pistte and hizli and duz:
                        durum["vy"] = 0.0
                        durum["paraşüt"] = True
                        durum["mesaj"] = "TEKERLEKLER PISTTE - FREN PARASUTU ACILDI"
                    else:
                        durum["bitti"] = True
                        durum["basari"] = False
                        if not pistte:
                            durum["mesaj"] = "PIST DISI INIS - MEKIK KAYBEDILDI"
                        elif not hizli:
                            durum["mesaj"] = "SERT DIKEY INIS - MEKIK HASAR ALDI"
                        else:
                            durum["mesaj"] = "MEKIK PISTE HATALI ACIYLA TEMAS ETTI"

        try:
            paket = json.dumps({
                "mod": "MARS_MEKIK",
                "irtifa": round(durum["y"], 1),
                "ileri_hiz": round(durum["hiz"], 1),
                "dikey_hiz": round(durum["vy"], 1),
                "pitch": round(durum["pitch"], 1),
                "roll": round(durum["roll"], 1),
                "yakit": round(durum["yakit"], 1),
                "pist_mesafesi": round(max(0.0, -durum["z"]), 1),
                "otopilot": durum["otopilot"],
                "paraşüt": durum["paraşüt"],
                "durum": "basarili" if durum["basari"] else ("bitti" if durum["bitti"] else "ucus"),
            }, ensure_ascii=False)
            sock.sendto(paket.encode("utf-8"), ("127.0.0.1", udp_port))
        except OSError as e:
            if not udp_hata_gosterildi[0]:
                print(f"[UDP HATA] Mars mekik telemetrisi gonderilemedi: {e}")
                udp_hata_gosterildi[0] = True

        canvas.delete("all")
        x, y, z = durum["x"], durum["y"], durum["z"]
        yaw = math.radians(durum["yaw"])
        cam = (x - math.sin(yaw) * 55, y + 22, z - math.cos(yaw) * 55)
        canvas.create_rectangle(0, 0, GENISLIK, 255, fill="#160b12", outline="")
        canvas.create_rectangle(0, 255, GENISLIK, 380, fill="#442016", outline="")
        canvas.create_rectangle(0, 380, GENISLIK, YUKSEKLIK, fill="#28130e", outline="")
        for sx, sy, sc in yildizlar:
            canvas.create_oval(sx, sy, sx + 2, sy + 2, fill=sc, outline="")

        pist_ve_yuzey_ciz(cam)

        if durum["iticiler"]:
            for taraf in (-1, 1):
                alev = yerel_nokta(taraf * 0.48, 0.1, -6.8)
                alev_uc = yerel_nokta(
                    taraf * 0.48 + random.uniform(-0.25, 0.25),
                    random.uniform(-0.1, 0.1), -10.0 - random.uniform(0, 2)
                )
                cizgi(alev, alev_uc, cam, "#ff9d32", random.randint(2, 4))

        mekik_ciz(cam, simdi)

        canvas.create_rectangle(15, 15, 410, 226, fill="#100b0b", outline="#ff7043", width=2)
        hiz_yatay = durum["hiz"] * math.cos(math.radians(durum["pitch"]))
        hud = (
            "MARS DELTA MEKIK | INIS TELEMETRISI\n"
            "--------------------------------------\n"
            f"IRTIFA       : {durum['y']:7.1f} m\n"
            f"ILERI HIZ    : {hiz_yatay:7.1f} m/s\n"
            f"DIKEY HIZ    : {durum['vy']:7.1f} m/s\n"
            f"BURUN PITCH  : {durum['pitch']:7.1f} derece\n"
            f"YATIS ROLL   : {durum['roll']:7.1f} derece\n"
            f"YAKIT        : %{durum['yakit']:6.1f}\n"
            f"PIST MESAFESI: {max(0.0, -durum['z']):7.1f} m"
        )
        canvas.create_text(
            25, 24, anchor="nw", text=hud,
            fill="#a8fff1", font=("monospace", 10, "bold")
        )
        durum_renk = "#00e676" if durum["otopilot"] else "#ffca28"
        canvas.create_text(
            25, 238,
            text=f"{'MATRIS AI' if durum['otopilot'] else 'MANUEL'} | "
                 f"{'STALL' if durum['stall'] else ('PARASUT ACIK' if durum['paraşüt'] else 'SÜZÜLME')}",
            fill=durum_renk, anchor="w", font=("monospace", 10, "bold")
        )

        rx, rz, radar_r = GENISLIK - 105, 105, 76
        canvas.create_oval(
            rx - radar_r, rz - radar_r, rx + radar_r, rz + radar_r,
            fill="#0b1a1b", outline="#42e8dc", width=2
        )
        canvas.create_line(rx, rz, rx, rz - 64, fill="#f3e7ae", width=3)
        canvas.create_oval(rx - 4, rz - 4, rx + 4, rz + 4, fill="#ff7043", outline="#ffffff")
        rad_x = sinirla(rx - x * 1.2, rx - radar_r + 8, rx + radar_r - 8)
        rad_z = sinirla(rz + (z + 40) * 0.045, rz - radar_r + 8, rz + radar_r - 8)
        canvas.create_oval(rad_x - 5, rad_z - 5, rad_x + 5, rad_z + 5, fill="#00ff99", outline="#ffffff")
        canvas.create_text(rx, rz + 91, text="PIST YAKLASMA RADARI", fill="#42e8dc", font=("monospace", 8, "bold"))
        canvas.create_text(rx, rz - 91, text=f"X {x:+.0f} | Z {z:.0f}", fill="#d4fff8", font=("monospace", 8))

        canvas.create_text(
            GENISLIK / 2, YUKSEKLIK - 20,
            text="[W/S] BURUN  [A/D] YATIS  [SPACE] ITICI  [P] FREN PARASUTU  [O] MATRİS AI  [R] SIFIRLA",
            fill="#ffe0b2", font=("monospace", 9, "bold")
        )
        if durum["mesaj"]:
            renk = "#00e676" if durum["basari"] else "#ffcc80"
            canvas.create_rectangle(230, 320, GENISLIK - 230, 385, fill="#100b0b", outline=renk, width=2)
            canvas.create_text(
                GENISLIK / 2, 352, text=durum["mesaj"],
                fill=renk, font=("monospace", 13, "bold")
            )
        root.after(16, dongu)

    try:
        dongu()
        root.mainloop()
    finally:
        sock.close()
    return True
