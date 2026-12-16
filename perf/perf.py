import sys, os, time
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tkinter as tk
CUT = sys.argv[1]
import common
if CUT == "novalue":
    _S = tk.Scale.__init__
    def _init(self, *a, **k):
        k["showvalue"] = False; _S(self, *a, **k)
    tk.Scale.__init__ = _init
if CUT == "ttkscale":
    def _mk(self, master=None, cnf={}, **k):
        for x in ("resolution","showvalue","sliderlength","width","bd","highlightthickness","font"): k.pop(x, None)
        common.ttk.Scale.__init__(self, master, **k)
    tk.Scale.__init__ = _mk
if CUT == "noscroll":
    class Plain(common.ttk.Frame):
        def __init__(self, master, **k):
            super().__init__(master); self.inner = self; self.canvas = self
        def scroll(self, d): pass
    common.ScrollFrame = Plain
import app as A
root = A.TkinterDnD.Tk() if A.TkinterDnD else tk.Tk()
a = A.App(root); root.geometry("1200x800+50+50")
for _ in range(30): root.update()
it = a.image_tab
a.nb.select(a.nb.tabs()[1]); a.image_tab_nb = None
for _ in range(10): root.update()
inner = it.image if hasattr(it, "image") else None
# 이미지 가공 탭 안의 Paned 찾기
def find(w, cls):
    for c in w.winfo_children():
        if isinstance(c, cls): return c
        r = find(c, cls)
        if r: return r
import common
pan = find(it, common.Paned)
kids = [root.nametowidget(p) for p in pan.panes()]
if CUT == "noleft": kids[0].destroy()
if CUT == "nomid": kids[1].destroy()
if CUT == "noright": kids[2].destroy()
if CUT == "noadjust": find(kids[1], common.AdjustPanel).destroy()
if CUT == "nosizer": find(kids[2], common.SizeCropPanel).destroy()
if CUT == "othertabs":
    for tb in a.nb.tabs():
        if tb != a.nb.select(): root.nametowidget(tb).destroy()
for _ in range(10): root.update()
worst = 0; t0 = time.time()
for i in range(30):
    t = time.time(); root.geometry(f"{900+(i%20)*20}x{700+(i%20)*8}"); root.update(); worst = max(worst, time.time()-t)
print(f"[{CUT:10s}] resize avg {(time.time()-t0)/30*1000:.0f}ms worst {worst*1000:.0f}ms")
