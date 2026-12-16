import sys, os, time, ctypes
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tkinter as tk
import common
MODE = sys.argv[1]
if MODE == "nowrap":
    common.WrapLabel.__init__ = lambda self, master, **kw: (kw.setdefault("justify", "left"), common.ttk.Label.__init__(self, master, **kw))[1]
import app as A
root = A.TkinterDnD.Tk() if A.TkinterDnD else tk.Tk()
a = A.App(root); root.geometry("1200x800+50+50")
for _ in range(30): root.update()
def bench(fn, n):
    worst = 0; t0 = time.time()
    for i in range(n):
        t = time.time(); fn(i); root.update(); worst = max(worst, time.time() - t)
    return (time.time()-t0)/n*1000, worst*1000
for tb in a.nb.tabs():
    a.nb.select(tb)
    for _ in range(5): root.update()
    cnt = [0]
    bid = root.bind_all("<Configure>", lambda e: cnt.__setitem__(0, cnt[0]+1), add="+")
    r = bench(lambda i: root.geometry(f"{900+(i%20)*20}x{700+(i%20)*8}"), 30)
    m = bench(lambda i: root.geometry(f"+{50+(i%30)*10}+{50+(i%30)*5}"), 30)
    print(f"[{MODE}] {a.nb.tab(tb,'text').strip():12s} resize avg {r[0]:.0f}ms worst {r[1]:.0f}  move avg {m[0]:.1f}ms  cfg/resize {cnt[0]/60:.0f}")
