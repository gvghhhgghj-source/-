import ctypes, datetime, json, math, os, random, subprocess, threading, tkinter as tk

DATA_FILE = "fittrack_data.json"
MUSIC_DIR = "musik"
BEEP_FILE = "das.mp2"
os.makedirs(MUSIC_DIR, exist_ok=True)
winmm = ctypes.windll.winmm


def mci(cmd: str):
    buf = ctypes.create_unicode_buffer(255)
    winmm.mciSendStringW(cmd, buf, 254, 0)
    return buf.value


def get_tracks():
    exts = (".mp3", ".wav", ".ogg", ".wma", ".m4a")
    try:
        return [os.path.abspath(os.path.join(MUSIC_DIR, f)) for f in os.listdir(MUSIC_DIR) if f.lower().endswith(exts)]
    except Exception:
        return []


def load_data():
    d = {"workouts": 0, "sets": 0, "seconds": 0, "week": list(bytes(7)), "schedule": {}, "vol": 35}
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
                if isinstance(raw.get("week"), list) and len(raw["week"]) == 7:
                    d.update(raw)
        except Exception:
            pass
    return d


def save_data(d):
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


root = tk.Tk()
root.title("FitTrack Pro")
root.geometry("390x780+150+20")
root.resizable(False, False)
root.attributes("-topmost", True)
root.after(400, lambda: root.attributes("-topmost", False))
THEMES = [
    {"ru": "Лайм Неон", "en": "Lime Neon", "dial": False, "bg": "#0B0D0F", "card": "#16191D", "pill": "#22262C", "fg": "#FFFFFF", "sub": "#7C828D", "work": "#C6F432", "rest": "#8B78FF", "done": "#38BDF8"},
    {"ru": "Apple Watch", "en": "Apple Watch", "dial": True, "bg": "#000000", "card": "#151517", "pill": "#242428", "fg": "#FFFFFF", "sub": "#8E8E93", "work": "#C6F432", "rest": "#0A84FF", "done": "#FF9F0A"},
    {"ru": "Океан", "en": "Ocean", "dial": False, "bg": "#090D16", "card": "#121A2B", "pill": "#1B2740", "fg": "#F8FAFC", "sub": "#64748B", "work": "#38BDF8", "rest": "#8B78FF", "done": "#C6F432"},
    {"ru": "Светлая iOS", "en": "iOS Light", "dial": True, "bg": "#F4F5F7", "card": "#FFFFFF", "pill": "#E5E7EB", "fg": "#111827", "sub": "#6B7280", "work": "#84CC16", "rest": "#7C3AED", "done": "#0284C7"},
]

TEXTS = {
    "ru": {"work": "ПОДХОД", "rest": "ОТДЫХ", "done": "ГОТОВО", "sets": "КРУГИ", "set_of": "Подход {} из {}", "plan_t": "План на сегодня", "no_pl": "План тренировки не назначен", "no_pl_s": "Нажмите +, чтобы расписать неделю", "t0": "Таймер", "t1": "План", "t2": "Прогресс", "t3": "Настройки", "sc_h": "План на неделю", "ch_p": "Выбор или своя программа:", "custom": "Своя", "nm_l": "Название:", "w_l": "Подход(с):", "r_l": "Отдых(с):", "s_l": "Круги:", "tm_l": "Время:", "add_b": "Назначить на день", "pr_h": "Аналитика", "sw": "Тренировок", "ss": "Подходов", "sm": "Минут", "wh": "Активность за неделю (подходы)", "days": ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"], "sh": "Настройки", "sth": "Тема", "slg": "Язык", "svc": "Сигналы и голос", "smus": "Музыка (musik)", "svol": "Громкость музыки", "srs": "Сбросить статистику", "on": "ВКЛ", "off": "ВЫКЛ", "go": "Let's go!", "rst": "Отдых", "dn": "Тренировка завершена!", "prs": [("Силовая", 45, 90, 4), ("Табата", 20, 10, 8), ("Кардио", 60, 30, 5)]},
    "en": {"work": "WORK", "rest": "REST", "done": "DONE", "sets": "SETS", "set_of": "Set {} of {}", "plan_t": "Today's plan", "no_pl": "Workout plan not assigned", "no_pl_s": "Tap + to schedule your week", "t0": "Timer", "t1": "Plan", "t2": "Progress", "t3": "Settings", "sc_h": "Weekly Plan", "ch_p": "Preset or custom:", "custom": "Custom", "nm_l": "Name:", "w_l": "Work(s):", "r_l": "Rest(s):", "s_l": "Sets:", "tm_l": "Time:", "add_b": "Assign to day", "pr_h": "Analytics", "sw": "Workouts", "ss": "Sets", "sm": "Minutes", "wh": "Weekly activity (sets)", "days": ["M", "T", "W", "T", "F", "S", "S"], "sh": "Settings", "sth": "Theme", "slg": "Language", "svc": "Alerts & Voice", "smus": "Music (musik)", "svol": "Music Volume", "srs": "Reset Stats", "on": "ON", "off": "OFF", "go": "Let's go!", "rst": "Rest", "dn": "Workout complete!", "prs": [("Strength", 45, 90, 4), ("Tabata", 20, 10, 8), ("Cardio", 60, 30, 5)]},
}

db = load_data()
st = {"work": 45, "rest": 30, "sets": 4, "cur": 1, "phase": "WORK", "rem": 45, "run": False, "voice": True, "music": True, "vol": db.get("vol", 35), "duck": False, "m_playing": False, "last_track": "", "t": 0, "lang": "ru", "tab": 0, "s_day": datetime.datetime.today().weekday(), "s_pr": 0, "ex": "Свободная тренировка"}
ui = {}


def apply_bgm_vol():
    if st["m_playing"]:
        eff = min(st["vol"], 12) if st["duck"] else st["vol"]
        mci(f"setaudio bgm volume to {int(eff * 10)}")


def duck_bgm(ms=1600):
    if not st["m_playing"]:
        return
    st["duck"] = True
    apply_bgm_vol()
    root.after(ms, lambda: (st.update({"duck": False}), apply_bgm_vol()))


def sync_music():
    should = st["run"] and st["phase"] == "WORK" and st["music"]
    if should and not st["m_playing"]:
        tracks = get_tracks()
        if not tracks:
            return
        choices = [x for x in tracks if x != st["last_track"]] or tracks
        track = random.choice(choices)
        st["last_track"] = track
        mci("close bgm")
        mci(f'open "{track}" alias bgm')
        st["m_playing"] = True
        apply_bgm_vol()
        mci("play bgm repeat")
    elif not should and st["m_playing"]:
        mci("stop bgm")
        mci("close bgm")
        st["m_playing"] = False


def play_das():
    if not st["voice"]:
        return
    duck_bgm(3200)
    if os.path.exists(BEEP_FILE):
        path = os.path.abspath(BEEP_FILE)
        mci("close sfx")
        mci(f'open "{path}" alias sfx')
        mci("setaudio sfx volume to 1000")
        mci("play sfx")
    else:
        speak("Three" if st["lang"] == "en" else "Три")


def speak(txt):
    if not st["voice"]:
        return
    duck_bgm(1800)
    def _r():
        ps = f'Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Volume = 100; $s.Speak("{txt}")'
        subprocess.Popen(["powershell", "-WindowStyle", "Hidden", "-Command", ps], creationflags=0x08000000)
    threading.Thread(target=_r, daemon=True).start()


tk_now = str(datetime.datetime.today().weekday())
if tk_now in db["schedule"]:
    it = db["schedule"][tk_now]
    st.update({"ex": it["name"], "work": it["work"], "rest": it["rest"], "sets": it["sets"], "rem": it["work"]})

top_bar = tk.Frame(root); top_bar.pack(fill="x", padx=18, pady=(12, 4))
content = tk.Frame(root); content.pack(fill="both", expand=True, padx=18)
nav_bar = tk.Frame(root); nav_bar.pack(fill="x", padx=14, pady=(6, 14))
def clear_f(f):
    for w in f.winfo_children():
        w.destroy()


def edit_val(parent, lbl, key, bg_c, fg_c):
    if getattr(lbl, "_ed", False):
        return
    lbl._ed = True
    btn_row = parent.winfo_children()[-1]
    lbl.pack_forget()
    var = tk.StringVar(value=str(st[key]))
    ent = tk.Entry(parent, textvariable=var, font=("Segoe UI", 15, "bold"), bg=bg_c, fg=fg_c, insertbackground=fg_c, bd=0, width=6, justify="center")
    ent.pack(pady=2, before=btn_row); ent.focus_set(); ent.select_range(0, tk.END)

    def ok(e=None):
        if not getattr(lbl, "_ed", False):
            return
        lbl._ed = False
        try:
            s = var.get().strip()
            if ":" in s and key != "sets":
                p = s.split(":")
                val = int(p) * 60 + int(p)
            else:
                val = int(s)
            if key == "sets":
                st["sets"] = max(1, min(99, val))
                if st["cur"] > st["sets"]:
                    st["cur"] = st["sets"]
            else:
                st[key] = max(1, min(3599, val))
                if not st["run"]:
                    st["rem"] = st["work"] if st["phase"] == "WORK" else st["rest"]
        except Exception:
            pass
        ent.destroy(); lbl.pack(pady=2, before=btn_row); upd_timer()

    ent.bind("<Return>", ok); ent.bind("<FocusOut>", ok)


def upd_timer():
    sync_music()
    if st["tab"] != 0 or "c" not in ui:
        return
    t, tx, c = THEMES[st["t"]], TEXTS[st["lang"]], ui["c"]
    c.delete("all")
    col = t["work"] if st["phase"] == "WORK" else (t["rest"] if st["phase"] == "REST" else t["done"])
    tot = max(1, st["work"] if st["phase"] == "WORK" else (st["rest"] if st["phase"] == "REST" else 1))
    rat = 1.0 if st["phase"] == "DONE" else st["rem"] / tot
    cx, cy = 115, 115
    if t["dial"]:
        for i in range(60):
            ang = math.radians(i * 6 - 90); maj = (i % 5 == 0); r1 = 94 if maj else 100
            c.create_line(cx + r1*math.cos(ang), cy + r1*math.sin(ang), cx + 108*math.cos(ang), cy + 108*math.sin(ang), fill=col if (i/60.0) <= rat else t["pill"], width=3 if maj else 1.5, capstyle="round")
        c.create_oval(30, 30, 200, 200, outline=t["pill"], width=8)
        if rat > 0:
            c.create_arc(30, 30, 200, 200, start=90, extent=-359.9*rat, style="arc", outline=col, width=8)
    else:
        c.create_oval(16, 16, 214, 214, outline=t["card"], width=16)
        c.create_oval(16, 16, 214, 214, outline=t["pill"], width=12)
        if rat > 0:
            c.create_arc(16, 16, 214, 214, start=90, extent=-359.9*rat, style="arc", outline=col, width=12)
    m, s = divmod(st["rem"], 60)
    c.create_text(cx, 72, text=tx["work"] if st["phase"] == "WORK" else (tx["rest"] if st["phase"] == "REST" else tx["done"]), font=("Segoe UI", 9, "bold"), fill=col)
    c.create_text(cx, 116, text=f"{m:02d}:{s:02d}", font=("Segoe UI", 34, "bold"), fill=t["fg"])
    c.create_text(cx, 158, text=tx["set_of"].format(st["cur"], st["sets"]), font=("Segoe UI", 9), fill=t["sub"])
    wm, ws = divmod(st["work"], 60); rm, rs = divmod(st["rest"], 60)
    ui["ex"].config(text=st["ex"]); ui["w"].config(text=f"{wm:02d}:{ws:02d}"); ui["r"].config(text=f"{rm:02d}:{rs:02d}"); ui["s"].config(text=f"{st['sets']:02d}")
    ui["btn"].config(text="⏸" if st["run"] else "▶", bg=t["done"] if st["run"] else t["work"])
def rebuild():
    ui.clear(); t, tx = THEMES[st["t"]], TEXTS[st["lang"]]
    bg, card, pill, fg, sub = t["bg"], t["card"], t["pill"], t["fg"], t["sub"]
    root.configure(bg=bg); top_bar.configure(bg=bg); content.configure(bg=bg); nav_bar.configure(bg=card)
    clear_f(top_bar)
    tk.Label(top_bar, text="FitTrack", font=("Segoe UI", 16, "bold"), bg=bg, fg=fg).pack(side="left")
    dots = tk.Frame(top_bar, bg=bg); dots.pack(side="left", expand=True)
    for i in range(len(THEMES)):
        tk.Button(dots, text="●", font=("Segoe UI", 9), bg=bg, fg=t["work"] if i == st["t"] else pill, activebackground=bg, relief="flat", bd=0, command=lambda idx=i: (st.update({"t": idx}), rebuild())).pack(side="left", padx=2)
    tk.Button(top_bar, text="🔊" if st["voice"] else "🔇", font=("Segoe UI", 10), bg=card, fg=fg, relief="flat", padx=8, pady=2, command=lambda: (st.update({"voice": not st["voice"]}), rebuild())).pack(side="right")

    clear_f(content)
    if st["tab"] == 0:
        tab_timer(t, tx)
    elif st["tab"] == 1:
        tab_plan(t, tx)
    elif st["tab"] == 2:
        tab_prog(t, tx)
    else:
        tab_set(t, tx)

    clear_f(nav_bar)
    for lbl, idx in [(tx["t0"], 0), (tx["t1"], 1), (tx["t2"], 2), (tx["t3"], 3)]:
        act = st["tab"] == idx
        tk.Button(nav_bar, text=lbl, font=("Segoe UI", 9, "bold"), bg=pill if act else card, fg=t["work"] if act else sub, activebackground=pill, relief="flat", pady=10, command=lambda i=idx: (st.update({"tab": i}), rebuild())).pack(side="left", expand=True, fill="x", padx=3, pady=4)


def tab_timer(t, tx):
    bg, card, pill, fg, sub = t["bg"], t["card"], t["pill"], t["fg"], t["sub"]
    ui["ex"] = tk.Label(content, text=st["ex"], font=("Segoe UI", 14, "bold"), bg=bg, fg=fg); ui["ex"].pack(pady=(2, 4))
    ui["c"] = tk.Canvas(content, width=230, height=230, bg=bg, highlightthickness=0); ui["c"].pack(pady=4)
    ctrl = tk.Frame(content, bg=bg); ctrl.pack(pady=8)
    tk.Button(ctrl, text="↺", font=("Segoe UI", 14, "bold"), bg=card, fg=fg, relief="flat", width=4, pady=6, command=reset).pack(side="left", padx=8)
    ui["btn"] = tk.Button(ctrl, text="▶", font=("Segoe UI", 15, "bold"), bg=t["work"], fg="#0B0D0F", relief="flat", width=8, pady=6, command=toggle); ui["btn"].pack(side="left", padx=8)
    tk.Button(ctrl, text="⏭", font=("Segoe UI", 14, "bold"), bg=card, fg=fg, relief="flat", width=4, pady=6, command=skip).pack(side="left", padx=8)

    rc = tk.Frame(content, bg=bg); rc.pack(fill="x", pady=8)
    for uk, tit, acc, fm, fp, sk in [("w", tx["work"], t["work"], lambda: adj("work", -1), lambda: adj("work", 1), "work"), ("r", tx["rest"], t["rest"], lambda: adj("rest", -1), lambda: adj("rest", 1), "rest"), ("s", tx["sets"], t["done"], lambda: adjs(-1), lambda: adjs(1), "sets")]:
        bx = tk.Frame(rc, bg=card, padx=8, pady=8); bx.pack(side="left", expand=True, fill="both", padx=4)
        tk.Label(bx, text=tit, font=("Segoe UI", 8, "bold"), bg=card, fg=acc).pack()
        lv = tk.Label(bx, text="00:00", font=("Segoe UI", 16, "bold"), bg=card, fg=fg, cursor="xterm"); lv.pack(pady=2)
        lv.bind("<Double-Button-1>", lambda e, p=bx, l=lv, k=sk: edit_val(p, l, k, pill, fg))
        lv.bind("<MouseWheel>", lambda e, k=sk: adj(k, 1 if e.delta > 0 else -1) if k != "sets" else adjs(1 if e.delta > 0 else -1))
        ui[uk] = lv
        bf = tk.Frame(bx, bg=card); bf.pack(fill="x", pady=(2, 0))
        tk.Button(bf, text="−", font=("Segoe UI", 11, "bold"), bg=pill, fg=fg, relief="flat", command=fm).pack(side="left", expand=True, fill="x", padx=(0, 2))
        tk.Button(bf, text="+", font=("Segoe UI", 11, "bold"), bg=pill, fg=fg, relief="flat", command=fp).pack(side="left", expand=True, fill="x", padx=(2, 0))

    tk.Label(content, text=tx["plan_t"], font=("Segoe UI", 11, "bold"), bg=bg, fg=fg).pack(anchor="w", pady=(8, 4))
    tk_d = str(datetime.datetime.today().weekday()); pc = tk.Frame(content, bg=card, padx=14, pady=12); pc.pack(fill="x")
    if tk_d in db["schedule"]:
        pl = db["schedule"][tk_d]; lf = tk.Frame(pc, bg=card); lf.pack(side="left", fill="x", expand=True)
        tk.Label(lf, text=f"⏰ {pl['time']}  •  {pl['name']}", font=("Segoe UI", 11, "bold"), bg=card, fg=fg).pack(anchor="w")
        tk.Label(lf, text=f"{pl['sets']} × {pl['work']}с / {pl['rest']}с", font=("Segoe UI", 9), bg=card, fg=sub).pack(anchor="w")
        tk.Button(pc, text="▶", font=("Segoe UI", 11, "bold"), bg=t["work"], fg="#0B0D0F", relief="flat", padx=12, pady=4, command=lambda p=pl: (st.update({"ex": p["name"], "work": p["work"], "rest": p["rest"], "sets": p["sets"]}), reset())).pack(side="right")
    else:
        lf = tk.Frame(pc, bg=card); lf.pack(side="left", fill="x", expand=True)
        tk.Label(lf, text=tx["no_pl"], font=("Segoe UI", 11, "bold"), bg=card, fg=fg).pack(anchor="w")
        tk.Label(lf, text=tx["no_pl_s"], font=("Segoe UI", 9), bg=card, fg=sub).pack(anchor="w")
        tk.Button(pc, text="+", font=("Segoe UI", 12, "bold"), bg=pill, fg=t["work"], relief="flat", padx=10, pady=2, command=lambda: (st.update({"tab": 1}), rebuild())).pack(side="right")
    upd_timer()
def tab_plan(t, tx):
    bg, card, pill, fg, sub = t["bg"], t["card"], t["pill"], t["fg"], t["sub"]
    tk.Label(content, text=tx["sc_h"], font=("Segoe UI", 18, "bold"), bg=bg, fg=fg).pack(anchor="w", pady=(4, 6))
    dr = tk.Frame(content, bg=bg); dr.pack(fill="x", pady=2)
    day_btns = []
    for i, dn in enumerate(tx["days"]):
        b = tk.Button(dr, text=dn, font=("Segoe UI", 9, "bold"), relief="flat", pady=5)
        b.pack(side="left", expand=True, fill="x", padx=2); day_btns.append(b)

    fm = tk.Frame(content, bg=card, padx=12, pady=8); fm.pack(fill="x", pady=6)
    tk.Label(fm, text=tx["ch_p"], font=("Segoe UI", 8, "bold"), bg=card, fg=sub).pack(anchor="w")
    pr = tk.Frame(fm, bg=card); pr.pack(fill="x", pady=3)

    v_nm = tk.StringVar(value=tx["prs"])
    v_w = tk.StringVar(value=str(tx["prs"]))
    v_r = tk.StringVar(value=str(tx["prs"]))
    v_s = tk.StringVar(value=str(tx["prs"]))
    v_tm = tk.StringVar(value="18:30")

    pr_btns = []
    all_opts = list(tx["prs"]) + [(tx["custom"], 40, 20, 4)]

    def sel_opt(idx):
        st["s_pr"] = idx
        nm, w, r, s = all_opts[idx]
        v_nm.set("" if idx == 3 else nm); v_w.set(str(w)); v_r.set(str(r)); v_s.set(str(s))
        for j, btn in enumerate(pr_btns):
            btn.config(bg=t["rest"] if j == idx else pill, fg="#FFF" if j == idx else fg)

    for idx, (nm, _, _, _) in enumerate(all_opts):
        b = tk.Button(pr, text=nm, font=("Segoe UI", 8, "bold"), relief="flat", padx=4, pady=4, command=lambda i=idx: sel_opt(i))
        b.pack(side="left", expand=True, fill="x", padx=2); pr_btns.append(b)

    r1 = tk.Frame(fm, bg=card); r1.pack(fill="x", pady=3)
    tk.Label(r1, text=tx["nm_l"], font=("Segoe UI", 8, "bold"), bg=card, fg=sub).pack(side="left")
    tk.Entry(r1, textvariable=v_nm, font=("Segoe UI", 10, "bold"), bg=pill, fg=fg, insertbackground=fg, bd=0, width=16).pack(side="left", padx=6, ipady=3)
    tk.Label(r1, text=tx["tm_l"], font=("Segoe UI", 8, "bold"), bg=card, fg=sub).pack(side="left", padx=(6, 0))
    tk.Entry(r1, textvariable=v_tm, font=("Segoe UI", 10, "bold"), bg=pill, fg=fg, insertbackground=fg, bd=0, width=6, justify="center").pack(side="left", padx=4, ipady=3)

    r2 = tk.Frame(fm, bg=card); r2.pack(fill="x", pady=3)
    for lb_t, vr in [(tx["w_l"], v_w), (tx["r_l"], v_r), (tx["s_l"], v_s)]:
        tk.Label(r2, text=lb_t, font=("Segoe UI", 8, "bold"), bg=card, fg=sub).pack(side="left")
        tk.Entry(r2, textvariable=vr, font=("Segoe UI", 10, "bold"), bg=pill, fg=fg, insertbackground=fg, bd=0, width=4, justify="center").pack(side="left", padx=(3, 8), ipady=3)

    def sel_day(idx):
        st["s_day"] = idx
        for j, b in enumerate(day_btns):
            b.config(bg=t["work"] if j == idx else card, fg="#0B0D0F" if j == idx else fg)

    for i, b in enumerate(day_btns):
        b.config(command=lambda idx=i: sel_day(idx))
    sel_day(st["s_day"]); sel_opt(st["s_pr"])

    def sv():
        nm = v_nm.get().strip() or tx["custom"]
        w = max(1, int(v_w.get() or 45)); r = max(1, int(v_r.get() or 30)); s = max(1, int(v_s.get() or 4))
        tm = v_tm.get().strip() or "18:00"
        db["schedule"][str(st["s_day"])] = {"name": nm, "time": tm, "work": w, "rest": r, "sets": s}; save_data(db)
        if st["s_day"] == datetime.datetime.today().weekday():
            st.update({"ex": nm, "work": w, "rest": r, "sets": s, "rem": w})
        rebuild()

    tk.Button(fm, text=tx["add_b"], font=("Segoe UI", 9, "bold"), bg=t["work"], fg="#0B0D0F", relief="flat", pady=6, command=sv).pack(fill="x", pady=(6, 0))
    for i, dn in enumerate(tx["days"]):
        k = str(i); rw = tk.Frame(content, bg=card, padx=10, pady=4); rw.pack(fill="x", pady=2)
        tk.Label(rw, text=dn, font=("Segoe UI", 9, "bold"), bg=card, fg=t["work"], width=3, anchor="w").pack(side="left")
        if k in db["schedule"]:
            pl = db["schedule"][k]
            tk.Label(rw, text=f"{pl['time']} — {pl['name']} ({pl['sets']}×{pl['work']}с)", font=("Segoe UI", 9, "bold"), bg=card, fg=fg).pack(side="left")
            tk.Button(rw, text="✕", font=("Segoe UI", 8, "bold"), bg=pill, fg="#EF4444", relief="flat", padx=5, command=lambda key=k: (db["schedule"].pop(key, None), save_data(db), rebuild())).pack(side="right")
        else:
            tk.Label(rw, text="—", font=("Segoe UI", 9), bg=card, fg=sub).pack(side="left")
def tab_prog(t, tx):
    bg, card, pill, fg, sub = t["bg"], t["card"], t["pill"], t["fg"], t["sub"]
    tk.Label(content, text=tx["pr_h"], font=("Segoe UI", 18, "bold"), bg=bg, fg=fg).pack(anchor="w", pady=(6, 10))
    tc = tk.Frame(content, bg=bg); tc.pack(fill="x")
    for val, cap, acc in [(str(db["workouts"]), tx["sw"], t["work"]), (str(db["sets"]), tx["ss"], t["rest"]), (str(round(db["seconds"]/60, 1)), tx["sm"], t["done"])]:
        bx = tk.Frame(tc, bg=card, padx=10, pady=12); bx.pack(side="left", expand=True, fill="both", padx=4)
        tk.Label(bx, text=val, font=("Segoe UI", 18, "bold"), bg=card, fg=acc).pack(anchor="w")
        tk.Label(bx, text=cap, font=("Segoe UI", 9), bg=card, fg=sub).pack(anchor="w")
    cc = tk.Frame(content, bg=card, padx=14, pady=14); cc.pack(fill="x", pady=14)
    tk.Label(cc, text=tx["wh"], font=("Segoe UI", 10, "bold"), bg=card, fg=fg).pack(anchor="w", pady=(0, 10))
    cv = tk.Canvas(cc, width=326, height=170, bg=card, highlightthickness=0); cv.pack()
    ti = datetime.datetime.today().weekday(); mv = max(1, max(db["week"]))
    for i, dl in enumerate(tx["days"]):
        v = db["week"][i]; h = 14 if v == 0 else max(22, int((v/mv)*115)); x = 14 + i*45
        cv.create_rectangle(x, 140-h, x+24, 140, fill=t["work"] if i == ti else (t["rest"] if v > 0 else pill), outline="")
        if v > 0:
            cv.create_text(x+12, 128-h, text=str(v), font=("Segoe UI", 8, "bold"), fill=fg)
        cv.create_text(x+12, 158, text=dl, font=("Segoe UI", 9, "bold"), fill=fg if i == ti else sub)


def tab_set(t, tx):
    bg, card, pill, fg, sub = t["bg"], t["card"], t["pill"], t["fg"], t["sub"]
    tk.Label(content, text=tx["sh"], font=("Segoe UI", 18, "bold"), bg=bg, fg=fg).pack(anchor="w", pady=(4, 6))
    tb = tk.Frame(content, bg=card, padx=14, pady=8); tb.pack(fill="x", pady=3)
    tk.Label(tb, text=tx["sth"], font=("Segoe UI", 9, "bold"), bg=card, fg=fg).pack(anchor="w", pady=(0, 3))
    for i, th in enumerate(THEMES):
        act = i == st["t"]
        tk.Button(tb, text=("●  " if act else "○  ") + th[st["lang"]], font=("Segoe UI", 9, "bold" if act else "normal"), bg=pill if act else card, fg=t["work"] if act else sub, relief="flat", anchor="w", padx=10, pady=3, command=lambda idx=i: (st.update({"t": idx}), rebuild())).pack(fill="x", pady=1)

    lb = tk.Frame(content, bg=card, padx=14, pady=8); lb.pack(fill="x", pady=3)
    tk.Label(lb, text=tx["slg"], font=("Segoe UI", 9, "bold"), bg=card, fg=fg).pack(side="left")
    for cd in ("en", "ru"):
        act = st["lang"] == cd
        tk.Button(lb, text=cd.upper(), font=("Segoe UI", 9, "bold"), bg=t["work"] if act else pill, fg="#0B0D0F" if act else fg, relief="flat", padx=12, pady=3, command=lambda c=cd: (st.update({"lang": c}), rebuild())).pack(side="right", padx=3)

    vb = tk.Frame(content, bg=card, padx=14, pady=8); vb.pack(fill="x", pady=3)
    tk.Label(vb, text=tx["svc"], font=("Segoe UI", 9, "bold"), bg=card, fg=fg).pack(side="left")
    tk.Button(vb, text=tx["on"] if st["voice"] else tx["off"], font=("Segoe UI", 9, "bold"), bg=t["work"] if st["voice"] else pill, fg="#0B0D0F" if st["voice"] else fg, relief="flat", padx=12, pady=3, command=lambda: (st.update({"voice": not st["voice"]}), rebuild())).pack(side="right")

    mb = tk.Frame(content, bg=card, padx=14, pady=8); mb.pack(fill="x", pady=3)
    top_m = tk.Frame(mb, bg=card); top_m.pack(fill="x")
    tk.Label(top_m, text=f"{tx['smus']} ({len(get_tracks())})", font=("Segoe UI", 9, "bold"), bg=card, fg=fg).pack(side="left")
    tk.Button(top_m, text=tx["on"] if st["music"] else tx["off"], font=("Segoe UI", 9, "bold"), bg=t["work"] if st["music"] else pill, fg="#0B0D0F" if st["music"] else fg, relief="flat", padx=12, pady=3, command=lambda: (st.update({"music": not st["music"]}), sync_music(), rebuild())).pack(side="right")

    if st["music"]:
        vol_row = tk.Frame(mb, bg=card); vol_row.pack(fill="x", pady=(6, 0))
        tk.Label(vol_row, text=f"{tx['svol']}:", font=("Segoe UI", 8, "bold"), bg=card, fg=sub).pack(side="left")
        lbl_v = tk.Label(vol_row, text=f"{st['vol']}%", font=("Segoe UI", 8, "bold"), bg=card, fg=t["work"], width=4)
        lbl_v.pack(side="right")
        def on_vol(val):
            st["vol"] = int(float(val)); db["vol"] = st["vol"]; save_data(db); lbl_v.config(text=f"{st['vol']}%"); apply_bgm_vol()
        sc = tk.Scale(vol_row, from_=0, to=100, orient="horizontal", showvalue=False, bg=card, fg=t["work"], troughcolor=pill, highlightthickness=0, bd=0, sliderrelief="flat", command=on_vol)
        sc.set(st["vol"]); sc.pack(side="left", fill="x", expand=True, padx=8)

    tk.Button(content, text=tx["srs"], font=("Segoe UI", 9, "bold"), bg=card, fg="#EF4444", relief="flat", pady=7, command=lambda: (db.update({"workouts": 0, "sets": 0, "seconds": 0, "week": list(bytes(7))}), save_data(db), rebuild())).pack(fill="x", pady=4)


def nxt():
    tx = TEXTS[st["lang"]]
    if st["phase"] == "WORK":
        db["sets"] += 1; db["seconds"] += st["work"]; db["week"][datetime.datetime.today().weekday()] += 1; save_data(db)
        if st["cur"] >= st["sets"]:
            db["workouts"] += 1; save_data(db); st.update({"run": False, "phase": "DONE", "rem": 0}); speak(tx["dn"])
        else:
            st.update({"phase": "REST", "rem": st["rest"]}); speak(tx["rst"])
    elif st["phase"] == "REST":
        st["cur"] += 1; st.update({"phase": "WORK", "rem": st["work"]}); speak(tx["go"])


def tick():
    if not st["run"]:
        return
    if st["rem"] > 1:
        st["rem"] -= 1
        if st["rem"] == 3:
            play_das()
    else:
        nxt()
    upd_timer()
    if st["run"]:
        root.after(1000, tick)


def toggle():
    tx = TEXTS[st["lang"]]
    if st["phase"] == "DONE":
        reset()
    w0 = not st["run"] and st["rem"] == st["work"] and st["phase"] == "WORK"
    st["run"] = not st["run"]
    if st["run"] and w0:
        speak(tx["go"])
    upd_timer()
    if st["run"]:
        tick()


def reset():
    st.update({"run": False, "phase": "WORK", "cur": 1, "rem": st["work"]}); upd_timer()


def skip():
    if st["phase"] != "DONE":
        nxt(); upd_timer()


def adj(k, d):
    st[k] = max(1, min(3599, st[k] + d))
    if not st["run"]:
        st["rem"] = st["work"] if st["phase"] == "WORK" else st["rest"]
    upd_timer()


def adjs(d):
    st["sets"] = max(1, min(99, st["sets"] + d))
    if st["cur"] > st["sets"]:
        st["cur"] = st["sets"]
    upd_timer()


rebuild()
root.mainloop()
