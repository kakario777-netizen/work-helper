"""업무 도우미 - 계정별 키워드 정리 (링크 목록 → 블로그·카페 닉네임별 키워드)"""
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox

import account
from common import APP_NAME, FONT_B, text_box, copy_to_clipboard, help_label, Paned

KIND_TXT = {"blog": "블로그", "cafe": "카페"}


class AccountPanel(ttk.Frame):
    def __init__(self, master, app):
        super().__init__(master, padding=8)
        self.app = app
        self.regs = [dict(r) for r in app.settings.get("acct_regs", [])]
        self.q = queue.Queue()
        self.worker = None

        top = Paned(self, app, "acct_top")
        top.pack(fill="both", expand=True)

        # 왼쪽: 링크 목록 입력
        left = ttk.Frame(top)
        bar = ttk.Frame(left)
        bar.pack(fill="x")
        ttk.Label(bar, text="링크 목록 붙여넣기", font=FONT_B).pack(side="left")
        help_label(bar, "한 줄에 '링크 [병원명] 키워드' 형태로 붙여넣으세요. ([병원명]은 없어도 돼요)\n"
                        "블로그 링크는 주소에 있는 블로그 아이디로, 카페·naver.me 짧은 링크는\n"
                        "프로그램이 직접 들어가 어느 카페인지 확인해서 닉네임별로 묶어 줍니다.\n"
                        "오른쪽에 등록하지 않은 계정은 결과 맨 아래 '(미등록)'으로 따로 모아요.").pack(side="left", padx=8)
        lf, self.inp = text_box(left, height=8)
        self.inp.configure(wrap="none")
        lf.pack(fill="both", expand=True, pady=(6, 0))
        top.add(left, weight=1)

        # 오른쪽: 계정 등록
        right = ttk.LabelFrame(top, text=" 계정 등록 (블로그 주소·아이디 / 카페 주소 → 닉네임) ", padding=6)
        cols = ("kind", "addr", "nick")
        tf = ttk.Frame(right)
        tf.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(tf, columns=cols, show="headings", height=8, selectmode="extended")
        for c, t, w in (("kind", "종류", 60), ("addr", "주소 / 아이디", 230), ("nick", "닉네임", 110)):
            self.tree.heading(c, text=t)
            self.tree.column(c, width=w, stretch=(c != "kind"))
        sb = ttk.Scrollbar(tf, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self._picked)
        self.tree.bind("<Delete>", lambda e: self._remove())

        form = ttk.Frame(right)
        form.pack(fill="x", pady=(6, 0))
        ttk.Label(form, text="주소").grid(row=0, column=0, sticky="w")
        self.addr = tk.StringVar()
        ttk.Entry(form, textvariable=self.addr).grid(row=0, column=1, sticky="ew", padx=4)
        ttk.Label(form, text="닉네임").grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.nick = tk.StringVar()
        ne = ttk.Entry(form, textvariable=self.nick)
        ne.grid(row=1, column=1, sticky="ew", padx=4, pady=(4, 0))
        ne.bind("<Return>", lambda e: self._add())
        form.columnconfigure(1, weight=1)
        btns = ttk.Frame(right)
        btns.pack(fill="x", pady=(6, 0))
        ttk.Button(btns, text="추가 / 수정", command=self._add).pack(side="left")
        ttk.Button(btns, text="선택 삭제", command=self._remove).pack(side="left", padx=6)
        ttk.Label(right, text="예) blog.naver.com/아이디  ·  cafe.naver.com/카페주소", foreground="#777").pack(anchor="w", pady=(4, 0))
        top.add(right, weight=0, width=440)

        # 가운데 버튼 줄
        mid = ttk.Frame(self)
        mid.pack(fill="x", pady=8)
        self.run_btn = ttk.Button(mid, text="닉네임별 정리 ▼", style="Big.TButton", command=self._run)
        self.run_btn.pack(side="left", ipady=3)
        ttk.Button(mid, text="결과 복사", command=self._copy).pack(side="left", padx=(10, 0))
        ttk.Button(mid, text="모두 지우기", command=self._clear).pack(side="left", padx=6)
        self.info = ttk.Label(mid, text="")
        self.info.pack(side="left", padx=10)

        # 아래: 결과
        ttk.Label(self, text="결과 (수정 가능)", font=FONT_B).pack(anchor="w")
        of, self.out = text_box(self, height=12)
        of.pack(fill="both", expand=True, pady=(4, 0))
        self._fill()

    # ── 등록 ──
    def _fill(self):
        self.tree.delete(*self.tree.get_children())
        for i, r in enumerate(self.regs):
            kind, _ = account.reg_key(r["addr"])
            self.tree.insert("", "end", iid=str(i), values=(KIND_TXT.get(kind, "?"), r["addr"], r["nick"]))

    def _save(self):
        self.app.settings["acct_regs"] = [dict(r) for r in self.regs]

    def _picked(self, e=None):
        sel = self.tree.selection()
        if len(sel) == 1:
            r = self.regs[int(sel[0])]
            self.addr.set(r["addr"])
            self.nick.set(r["nick"])

    def _add(self):
        addr, nick = self.addr.get().strip(), self.nick.get().strip()
        if not addr or not nick:
            messagebox.showinfo(APP_NAME, "주소(또는 블로그 아이디)와 닉네임을 둘 다 적어주세요.")
            return
        kind, key = account.reg_key(addr)
        if not kind or (kind == "cafe" and not any(key)):
            messagebox.showinfo(APP_NAME, "블로그 주소·아이디나 카페 주소를 알아보지 못했습니다.\n"
                                          "예) blog.naver.com/아이디  ·  cafe.naver.com/카페주소")
            return
        same = next((r for r in self.regs if account.reg_key(r["addr"]) == (kind, key)), None)
        if same:
            same.update(addr=addr, nick=nick)
        else:
            self.regs.append({"addr": addr, "nick": nick})
        self._save()
        self._fill()
        self.addr.set("")
        self.nick.set("")

    def _remove(self):
        idx = sorted((int(i) for i in self.tree.selection()), reverse=True)
        for i in idx:
            del self.regs[i]
        self._save()
        self._fill()

    # ── 정리 ──
    def _run(self):
        if self.worker and self.worker.is_alive():
            return
        text = self.inp.get("1.0", "end-1c")   # 화면 값은 여기서(메인)만 읽음
        if not account.parse_lines(text):
            messagebox.showinfo(APP_NAME, "링크가 들어 있는 줄을 찾지 못했습니다.")
            return
        regs = [dict(r) for r in self.regs]
        self.run_btn.config(state="disabled")
        self.info.config(text="링크 확인 중…")

        def work():
            try:
                res = account.group(text, regs, progress=lambda i, n: self.q.put(("prog", i, n)))
                self.q.put(("done", res, regs))
            except Exception as e:
                self.q.put(("err", str(e)))
        self.worker = threading.Thread(target=work, daemon=True)
        self.worker.start()
        self.after(100, self._poll)

    def _poll(self):
        try:
            while True:
                m = self.q.get_nowait()
                if m[0] == "prog":
                    self.info.config(text=f"링크 확인 중… {m[1] + 1}/{m[2]}")
                elif m[0] == "done":
                    (txt, unknown, n), regs = m[1], m[2]
                    self.out.delete("1.0", "end")
                    self.out.insert("1.0", txt)
                    for r, nr in zip(self.regs, regs):   # 찾아 둔 카페 번호 저장
                        if nr.get("club") and r.get("addr") == nr.get("addr"):
                            r["club"] = nr["club"]
                    self._save()
                    self.info.config(text=f"{n}줄 정리" + (f" · 미등록 {unknown}줄 (맨 아래)" if unknown else ""))
                    self.run_btn.config(state="normal")
                    return
                elif m[0] == "err":
                    self.info.config(text="")
                    self.run_btn.config(state="normal")
                    messagebox.showerror(APP_NAME, f"정리 중 문제가 생겼습니다.\n{m[1]}")
                    return
        except queue.Empty:
            pass
        self.after(100, self._poll)

    def _copy(self):
        copy_to_clipboard(self.app.root, self.out.get("1.0", "end-1c"))
        self.app.status("클립보드에 복사했습니다.")

    def _clear(self):
        self.inp.delete("1.0", "end")
        self.out.delete("1.0", "end")
        self.info.config(text="")

    def remember(self):
        self._save()
