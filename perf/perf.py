import sys, os, time, shutil, ctypes
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
USE_DND = sys.argv[1] == "dnd"
from PIL import Image
H = os.path.join(os.environ["RUNNER_TEMP"], "perf_" + sys.argv[1]); shutil.rmtree(H, ignore_errors=True); os.makedirs(H)
src = os.path.join(H, "src"); os.makedirs(src)
big = Image.effect_mandelbrot((2000, 1500), (-2, -1.5, 1, 1.5), 40).convert("RGB")
folders = []
for i in range(12):
    d = os.path.join(src, f"ex{i} proc{i}"); os.makedirs(d); folders.append(d)
    for j in range(15): big.save(os.path.join(d, f"{j}.jpg"), quality=90)
import tkinter as tk
import common
if not USE_DND:
    common.DND_FILES = None
import app as A
if not USE_DND:
    A.TkinterDnD = None
root = (A.TkinterDnD.Tk() if (USE_DND and A.TkinterDnD) else tk.Tk())
a = A.App(root); root.geometry("1200x800+50+50")
for _ in range(30): root.update()
import tkinter.messagebox as mb; mb.askyesnocancel = lambda *x, **k: False
cap = a.cap_tab
a.nb.select(str(cap)); root.update()
t = time.time(); cap._dropped(folders); print(f"[{sys.argv[1]}] drop 180 imgs: {time.time()-t:.2f}s")
for k in range(4): cap._dropped(folders)
a.nb.select(str(cap))
for _ in range(10): root.update()
print(f"[{sys.argv[1]}] tiles {len(cap.tiles)}")
def bench(name, fn, n):
    worst = 0; t0 = time.time()
    for i in range(n):
        t = time.time(); fn(i); root.update(); worst = max(worst, time.time() - t)
    print(f"[{sys.argv[1]}] {name}: avg {(time.time()-t0)/n*1000:.1f}ms worst {worst*1000:.0f}ms")
bench("move", lambda i: root.geometry(f"+{50+(i%30)*10}+{50+(i%30)*5}"), 100)
bench("resize", lambda i: root.geometry(f"{900+(i%20)*20}x{700+(i%20)*8}"), 40)
hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
SWP = 0x0001 | 0x0004 | 0x0010
bench("win32 move", lambda i: ctypes.windll.user32.SetWindowPos(hwnd, 0, 60+(i%30)*10, 60+(i%30)*5, 0, 0, SWP), 100)
t0 = time.process_time(); end = time.time() + 3
while time.time() < end: root.update(); time.sleep(0.005)
print(f"[{sys.argv[1]}] idle cpu 3s: {time.process_time()-t0:.2f}s")
