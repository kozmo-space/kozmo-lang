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
