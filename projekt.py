import matplotlib
matplotlib.use("TkAgg")

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import tkinter as tk

# -------------------------------------------------------
# PARAMETRY GLOBALNE
# -------------------------------------------------------

L = 10
Nx = 1000
x = np.linspace(0, L, Nx)

safe_dict = {
    "np": np,
    "sin": np.sin,
    "cos": np.cos,
    "pi": np.pi,
    "exp": np.exp,
    "sqrt": np.sqrt,
    "log": np.log,
    "_builtins_": {}
}


def safe_eval(expr, vars_dict):
    """Bezpieczny eval — błędy zwracają zero."""
    env = safe_dict.copy()
    env.update(vars_dict)
    try:
        arr = eval(expr, {"_builtins_": {}}, env)
        arr = np.array(arr)
        if arr.shape != vars_dict["x"].shape:
            arr = np.broadcast_to(arr, vars_dict["x"].shape)
        return arr
    except Exception:
        return np.zeros_like(vars_dict["x"])


# -------------------------------------------------------
# DEFINICJA FAL (max 5 fal)
# -------------------------------------------------------

waves = [
    {"on": True,  "expr": "np.sin(2*np.pi*f*(x - v*t))", "A": 1.0, "f": 2.0, "v": 1.0},
    {"on": True,  "expr": "np.sin(2*np.pi*f*(x - v*t))", "A": 1.0, "f": 3.0, "v": 1.0},
    {"on": False, "expr": "np.sin(2*np.pi*f*(x - v*t))", "A": 1.0, "f": 4.0, "v": 1.0},
    {"on": False, "expr": "np.sin(2*np.pi*f*(x - v*t))", "A": 1.0, "f": 5.0, "v": 1.0},
    {"on": False, "expr": "np.sin(2*np.pi*f*(x - v*t))", "A": 1.0, "f": 6.0, "v": 1.0},
]


# -------------------------------------------------------
# OKNO GŁÓWNE – TYLKO WYKRES
# -------------------------------------------------------

root = tk.Tk()
root.title("Interferencja fal — wykres")
root.geometry("1300x700")

fig, ax = plt.subplots(figsize=(10, 5))
canvas = FigureCanvasTkAgg(fig, master=root)
canvas.get_tk_widget().pack(fill="both", expand=True)

ax.set_xlim(0, L)
ax.set_ylim(-6, 6)
ax.grid(True)

# Linie fal
lines = [ax.plot([], [], linewidth=1.5)[0] for _ in range(5)]
line_sum, = ax.plot([], [], linewidth=2, color="black")

fill_obj = None


# -------------------------------------------------------
# FUNKCJE ZOOM + PAN
# -------------------------------------------------------

last_event = {"x": None, "y": None}


def zoom(event):
    if event.inaxes != ax:
        return

    scale = 1.1 if event.button == "up" else 1/1.1
    xdata = event.xdata

    x_left, x_right = ax.get_xlim()
    new_left = xdata - (xdata - x_left) * scale
    new_right = xdata + (x_right - xdata) * scale

    ax.set_xlim(new_left, new_right)
    canvas.draw_idle()


def start_pan(event):
    if event.button == 3:  # prawy przycisk myszy
        last_event["x"] = event.xdata


def pan(event):
    if event.button != 3 or last_event["x"] is None:
        return

    dx = last_event["x"] - event.xdata
    x_left, x_right = ax.get_xlim()
    ax.set_xlim(x_left + dx, x_right + dx)
    last_event["x"] = event.xdata
    canvas.draw_idle()


fig.canvas.mpl_connect("scroll_event", zoom)
fig.canvas.mpl_connect("button_press_event", start_pan)
fig.canvas.mpl_connect("motion_notify_event", pan)


# -------------------------------------------------------
# OKNO KONTROLEK (2 kolumny)
# -------------------------------------------------------

control_win = tk.Toplevel(root)
control_win.title("Kontrolki fal")
control_win.geometry("850x600")

expr_entries = []
check_vars = []
sl_A = []
sl_f = []
sl_v = []


def create_controls():
    for i in range(5):
        frame = tk.LabelFrame(control_win, text=f"Fala {i+1}", padx=5, pady=5)
        frame.grid(row=i // 2, column=i % 2, padx=10, pady=10, sticky="n")

        var = tk.BooleanVar(value=waves[i]["on"])
        chk = tk.Checkbutton(frame, text="Włącz falę", variable=var)
        chk.pack(anchor="w")
        check_vars.append(var)

        tk.Label(frame, text="Wyrażenie:").pack(anchor="w")
        e = tk.Entry(frame, width=40)
        e.insert(0, waves[i]["expr"])
        e.pack()
        expr_entries.append(e)

        sA = tk.Scale(frame, label="A", from_=0, to=5, resolution=0.1,
                      orient="horizontal", length=200)
        sA.set(waves[i]["A"])
        sA.pack()

        sF = tk.Scale(frame, label="f", from_=0.2, to=10, resolution=0.1,
                      orient="horizontal", length=200)
        sF.set(waves[i]["f"])
        sF.pack()

        sV = tk.Scale(frame, label="v", from_=0.05, to=3, resolution=0.05,
                      orient="horizontal", length=200)
        sV.set(waves[i]["v"])
        sV.pack()

        sl_A.append(sA)
        sl_f.append(sF)
        sl_v.append(sV)


create_controls()


# -------------------------------------------------------
# ANIMACJA
# -------------------------------------------------------

def update(frame):
    global fill_obj
    t = frame / 30.0

    total = np.zeros_like(x)

    for i in range(5):
        waves[i]["on"] = check_vars[i].get()
        waves[i]["expr"] = expr_entries[i].get()
        waves[i]["A"] = sl_A[i].get()
        waves[i]["f"] = sl_f[i].get()
        waves[i]["v"] = sl_v[i].get()

        if not waves[i]["on"]:
            lines[i].set_data([], [])
            continue

        vars_dict = {"x": x, "t": t, "f": waves[i]["f"], "v": waves[i]["v"]}
        y = safe_eval(waves[i]["expr"], vars_dict) * waves[i]["A"]

        lines[i].set_data(x, y)
        total += y

    line_sum.set_data(x, total)

    if fill_obj is not None:
        try:
            fill_obj.remove()
        except:
            pass

    fill_obj = ax.fill_between(x, total, 0, alpha=0.2)

    canvas.draw()
    return lines + [line_sum]


ani = FuncAnimation(fig, update, interval=30, blit=False)

# -------------------------------------------------------
# START
# -------------------------------------------------------

root.mainloop()
