"""
gui.py -- the graphical (tkinter) version of Supremum Cambio.

tkinter ships with the standard Python installer on Windows and macOS, so
there is nothing extra to install.  Run with:   python main.py
"""

from __future__ import annotations

import math
import os
import random
import tkinter as tk
from tkinter import ttk

import engine
from deck import ALL_CARDS, CHAPTERS
from exact import BidError, parse_bid

# ---- look & feel -----------------------------------------------------------
BG = "#14213d"          # table felt (navy)
PANEL = "#1d2d50"
CARD_BG = "#fdf6e3"     # playing card
CARD_FG = "#1b1b1b"
ACCENT = "#fca311"      # gold
GOOD = "#2e9d5b"
BAD = "#d1495b"
TEXT = "#e5e5e5"
SET_COLOR = "#3a86ff"
PLAYER_COLORS = ["#ff6b6b", "#4ecdc4", "#ffd166", "#c77dff", "#f78c6b", "#83c5be"]

FONT = "Helvetica"


def f(size, weight="normal"):
    return (FONT, size, weight)


# ===========================================================================
# Number line
# ===========================================================================
class NumberLine(tk.Canvas):
    """Draws S, the players' bids, and (after the reveal) sup S and the ray of upper bounds."""

    def __init__(self, master, **kw):
        super().__init__(master, bg=PANEL, highlightthickness=0, height=270, **kw)
        self.card = None
        self.flags = []          # (label, color, Num, valid or None)
        self.reveal = False
        self.ladder_bounds = []
        self.ceiling = None
        self.zoom = 1.0
        self.bind("<Configure>", lambda e: self.redraw())

    def show(self, card, flags=(), reveal=False, ladder_bounds=(), ceiling=None, keep_zoom=False):
        self.card, self.flags, self.reveal = card, list(flags), reveal
        self.ladder_bounds, self.ceiling = list(ladder_bounds), ceiling
        if not keep_zoom:
            self.zoom = 1.0
        self.redraw()

    # -- view window ---------------------------------------------------------
    def _window(self):
        c = self.card
        pts = self._pts
        sup = float(c.sup)
        lows = list(pts)
        if c.interval:
            lows.append(c.interval[0])
        lo = min(lows) if lows else sup - 1
        span = max(sup - lo, 1.0)
        x0, x1 = lo - 0.15 * span, sup + 0.7 * span
        extra = [float(v) for _, _, v, _ in self.flags] + [float(b) for b in self.ladder_bounds]
        for v in extra:
            if x0 - 2 * span < v < x1 + 4 * span:
                x0, x1 = min(x0, v - 0.1 * span), max(x1, v + 0.1 * span)
        if self.zoom > 1:
            w = (x1 - x0) / self.zoom
            x0, x1 = sup - 0.6 * w, sup + 0.4 * w
        return x0, x1

    def redraw(self):
        self.delete("all")
        c = self.card
        W, H = max(self.winfo_width(), 400), max(self.winfo_height(), 200)
        if c is None:
            return
        self._pts = []
        for n in c.draw_indices():
            try:
                self._pts.append(float(c.terms(n)))
            except OverflowError:
                break
        x0, x1 = self._window()
        m = 40
        ay = int(H * 0.68)

        def X(v):
            return m + (v - x0) / (x1 - x0) * (W - 2 * m)

        # axis + ticks
        self.create_line(m - 20, ay, W - m + 20, ay, fill=TEXT, width=2, arrow=tk.BOTH)
        rng = x1 - x0
        raw = rng / 8
        mag = 10 ** math.floor(math.log10(raw))
        step = min((s * mag for s in (1, 2, 5, 10) if s * mag >= raw), default=mag)
        digits = max(0, -int(math.floor(math.log10(step))))
        t = math.ceil(x0 / step) * step
        while t <= x1:
            x = X(t)
            self.create_line(x, ay - 5, x, ay + 5, fill=TEXT)
            lab = f"{t:.{digits}f}"
            if lab.startswith("-") and float(lab) == 0:
                lab = lab[1:]
            self.create_text(x, ay + 18, text=lab, fill=TEXT, font=f(9))
            t += step

        # the set S
        if c.interval:
            lo, hi, lc, hc = c.interval
            dash = (6, 4) if c.dense_rationals_only else None
            self.create_line(X(lo), ay, X(hi), ay, fill=SET_COLOR, width=7, dash=dash)
            for v, closed in ((lo, lc), (hi, hc)):
                self.create_oval(X(v) - 7, ay - 7, X(v) + 7, ay + 7, outline=SET_COLOR, width=3,
                                 fill=SET_COLOR if closed else PANEL)
            if c.dense_rationals_only:
                self.create_text(X(lo), ay + 62, anchor="w", fill=SET_COLOR, font=f(9, "italic"),
                                 text="rationals only (dense, full of holes)")
        for v in self._pts:
            if x0 <= v <= x1:
                self.create_oval(X(v) - 4, ay - 4, X(v) + 4, ay + 4, fill=SET_COLOR, outline="")
        if self._pts and not c.interval:
            self.create_text(m, 14, anchor="w", fill=SET_COLOR, font=f(9, "italic"),
                             text=f"blue dots: {len(self._pts)} sample elements of S "
                                  f"(a finite picture of a possibly infinite set)")

        # reveal: ray of upper bounds and sup
        if self.reveal:
            sx = X(float(c.sup))
            self.create_rectangle(max(sx, 0), ay - 95, W, ay + 6, fill=GOOD, stipple="gray25", outline="")
            ray = (f"upper bounds of S:  [{c.sup}, ∞)  — infinitely many" if c.sup_in_universe
                   else f"upper bounds of S: every rational > {c.sup} — no least one in ℚ")
            self.create_text(W - m, ay + 62, anchor="e", fill="#b7f0c8", font=f(10, "bold"), text=ray)
            fill = ACCENT if (c.has_max) else PANEL
            self.create_oval(sx - 9, ay - 9, sx + 9, ay + 9, outline=ACCENT, width=3, fill=fill)
            note = "∈ S → it's the MAX" if c.has_max else "∉ S → no max"
            if not c.sup_in_universe:
                note = "not in ℚ! (sup exists only in ℝ)"
            self.create_text(sx, ay + 38, fill=ACCENT, font=f(10, "bold"),
                             text=f"sup S = {c.sup}   ({note})")

        # ladder bounds
        for b in self.ladder_bounds:
            bx = X(float(b))
            if 0 <= bx <= W:
                self.create_line(bx, ay - 14, bx, ay + 2, fill=GOOD, width=2)
        if self.ceiling is not None:
            cx = X(float(self.ceiling))
            if 0 <= cx <= W:
                self.create_polygon(cx - 8, ay - 30, cx + 8, ay - 30, cx, ay - 16, fill=ACCENT)
                self.create_text(cx, ay - 40, fill=ACCENT, font=f(10, "bold"),
                                 text=f"ceiling = {self.ceiling}")

        # bid flags
        for i, (label, color, val, valid) in enumerate(self.flags):
            v = float(val)
            mark = "" if valid is None else ("✓" if valid else "✗")
            txt = f"{label}: {val} {mark}"
            top = ay - 40 - 26 * (i % 5)
            if v < x0 or v > x1:
                edge = m - 10 if v < x0 else W - m + 10
                self.create_text(edge, top, text=("← " if v < x0 else "") + txt + (" →" if v > x1 else ""),
                                 anchor="w" if v < x0 else "e", fill=color, font=f(10, "bold"))
                continue
            x = X(v)
            self.create_line(x, ay, x, top, fill=color, width=2)
            anchor = "w" if x < W * 0.7 else "e"
            dx = 4 if anchor == "w" else -4
            self.create_rectangle(*self._bbox_text(x + dx, top, txt, anchor), fill=PANEL, outline=color)
            self.create_text(x + dx, top, text=txt, anchor=anchor, fill=color, font=f(10, "bold"))

        if self.zoom > 1:
            self.create_text(W - m, 14, anchor="e", fill=ACCENT, font=f(10, "bold"),
                             text=f"ZOOM ×{self.zoom:,.0f} around sup S")

    def _bbox_text(self, x, y, txt, anchor):
        w = 7.2 * len(txt) + 6
        if anchor == "w":
            return x - 3, y - 10, x + w, y + 10
        return x - w, y - 10, x + 3, y + 10


# ===========================================================================
# Main application
# ===========================================================================
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Supremum Cambio — the upper-bound bidding game")
        self.geometry("1180x800")
        self.minsize(1000, 700)
        self.configure(bg=BG)
        self.rng = random.Random()
        self.players: list[engine.Player] = []
        self.screen = None
        style = ttk.Style(self)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        self.show_menu()

    # ---------------------------------------------------------------- utils
    def clear(self):
        if self.screen is not None:
            self.screen.destroy()
        self.screen = tk.Frame(self, bg=BG)
        self.screen.pack(fill="both", expand=True)
        return self.screen

    def button(self, parent, text, cmd, color=ACCENT, fg="#111", size=12):
        b = tk.Button(parent, text=text, command=cmd, bg=color, fg=fg, activebackground=TEXT,
                      font=f(size, "bold"), relief="flat", padx=14, pady=6, cursor="hand2")
        return b

    def label(self, parent, text, size=12, color=TEXT, weight="normal", bg=BG, **kw):
        return tk.Label(parent, text=text, fg=color, bg=bg, font=f(size, weight), **kw)

    # ----------------------------------------------------------------- menu
    def show_menu(self):
        s = self.clear()
        self.label(s, "SUPREMUM  CAMBIO", 34, ACCENT, "bold").pack(pady=(28, 0))
        self.label(s, "Bid the lowest upper bound. Know whether the top is reachable.", 14).pack()
        self.label(s, "sup S  =  the LEAST upper bound     ·     max S  =  a greatest element that is IN S",
                   12, "#9fb3d1").pack(pady=(4, 18))

        body = tk.Frame(s, bg=BG)
        body.pack()

        # players
        pf = tk.Frame(body, bg=PANEL, padx=18, pady=14)
        pf.grid(row=0, column=0, sticky="n", padx=12)
        self.label(pf, "Players (pass-and-play)", 14, ACCENT, "bold", bg=PANEL).pack(anchor="w")
        self.name_vars = []
        defaults = [p.name for p in self.players if not p.is_bot] or ["Player 1", ""]
        for i in range(4):
            v = tk.StringVar(value=defaults[i] if i < len(defaults) else "")
            self.name_vars.append(v)
            row = tk.Frame(pf, bg=PANEL)
            row.pack(anchor="w", pady=2)
            tk.Label(row, text=f"{i + 1}.", bg=PANEL, fg=PLAYER_COLORS[i], font=f(12, "bold")).pack(side="left")
            tk.Entry(row, textvariable=v, font=f(12), width=16).pack(side="left", padx=6)
        self.label(pf, "(leave blank to skip)", 9, "#9fb3d1", bg=PANEL).pack(anchor="w")
        self.bot_sharp = tk.BooleanVar(value=True)
        self.bot_cautious = tk.BooleanVar(value=False)
        for var, txt in ((self.bot_sharp, "Add bot: Sharp Sofia (bold, sometimes too bold)"),
                         (self.bot_cautious, "Add bot: Cautious Carl (always safe, rarely sharp)")):
            tk.Checkbutton(pf, text=txt, variable=var, bg=PANEL, fg=TEXT, selectcolor=BG,
                           activebackground=PANEL, font=f(11)).pack(anchor="w", pady=2)

        # modes
        mf = tk.Frame(body, bg=BG)
        mf.grid(row=0, column=1, sticky="n", padx=12)
        for ch_no, ch in CHAPTERS.items():
            box = tk.Frame(mf, bg=PANEL, padx=14, pady=10)
            box.pack(fill="x", pady=5)
            self.button(box, ch["name"], lambda n=ch_no: self.start_chapter(n), size=12).pack(anchor="w")
            mode = "Auction" if ch["mode"] == "auction" else "Bound Ladder"
            self.label(box, f"[{mode}]  {ch['goal']}", 10, TEXT, bg=PANEL, wraplength=520,
                       justify="left").pack(anchor="w", pady=(4, 0))
        row = tk.Frame(mf, bg=BG)
        row.pack(fill="x", pady=8)
        self.button(row, "Free Play (6 random cards)", self.start_free, color="#8ecae6").pack(side="left")
        self.button(row, "Rules", self.show_rules, color="#adb5bd").pack(side="left", padx=8)
        self.button(row, "Quit", self.destroy, color="#adb5bd").pack(side="left")
        self.menu_msg = self.label(s, "", 12, BAD)
        self.menu_msg.pack(pady=10)

    def _collect_players(self) -> bool:
        old = {p.name: p for p in self.players}
        ps = []
        for v in self.name_vars:
            n = v.get().strip()
            if n and n not in [p.name for p in ps]:
                ps.append(engine.Player(n))
        if self.bot_sharp.get():
            ps.append(engine.Player("Sharp Sofia (bot)", True, "sharp"))
        if self.bot_cautious.get():
            ps.append(engine.Player("Cautious Carl (bot)", True, "cautious"))
        if not ps:
            self.menu_msg.config(text="Add at least one player or bot.")
            return False
        for p in ps:                      # keep running totals across chapters
            if p.name in old:
                p.score = old[p.name].score
        self.players = ps
        for i, p in enumerate(self.players):
            p.color = PLAYER_COLORS[i % len(PLAYER_COLORS)]
        return True

    def start_chapter(self, n):
        if not self._collect_players():
            return
        ch = CHAPTERS[n]
        self.deck, self.deck_pos = list(ch["cards"]), 0
        self.chapter = n
        self.mode = ch["mode"]
        self.next_card()

    def start_free(self):
        if not self._collect_players():
            return
        self.deck = self.rng.sample(ALL_CARDS, 6)
        self.deck_pos, self.chapter, self.mode = 0, None, "auction"
        self.next_card()

    def next_card(self):
        if self.deck_pos >= len(self.deck):
            return self.show_summary()
        card = self.deck[self.deck_pos]
        self.deck_pos += 1
        if self.mode == "auction":
            self.show_auction(card)
        else:
            self.show_ladder(card)

    # -------------------------------------------------------- shared layout
    def _table(self, card, mode_name):
        s = self.clear()
        top = tk.Frame(s, bg=BG)
        top.pack(fill="x", padx=16, pady=(10, 4))
        title = CHAPTERS[self.chapter]["name"] if self.chapter else "Free Play"
        self.label(top, f"{title}   ·   {mode_name}   ·   card {self.deck_pos}/{len(self.deck)}",
                   11, "#9fb3d1").pack(side="left")
        self.button(top, "Menu", self.show_menu, color="#adb5bd", size=10).pack(side="right")
        self.score_lbl = self.label(top, "", 11, ACCENT, "bold")
        self.score_lbl.pack(side="right", padx=12)
        self._update_scores()

        mid = tk.Frame(s, bg=BG)
        mid.pack(fill="x", padx=16)
        # the playing card
        cf = tk.Frame(mid, bg=CARD_BG, padx=18, pady=12, highlightbackground=ACCENT, highlightthickness=3)
        cf.pack(side="left", fill="y")
        tk.Label(cf, text=card.title.upper(), bg=CARD_BG, fg="#7a5c00", font=f(11, "bold")).pack(anchor="w")
        tk.Label(cf, text=card.set_text, bg=CARD_BG, fg=CARD_FG, font=f(18, "bold"),
                 wraplength=560, justify="left").pack(anchor="w", pady=4)
        tk.Label(cf, text=card.listing, bg=CARD_BG, fg="#444", font=f(12),
                 wraplength=560, justify="left").pack(anchor="w")
        tk.Label(cf, text=f"universe: {card.universe}" + ("   ·   √ bids allowed" if card.allow_sqrt
                                                          else "   ·   rational bids only"),
                 bg=CARD_BG, fg="#666", font=f(10, "italic")).pack(anchor="w", pady=(6, 0))
        self.hint_lbl = tk.Label(cf, text="", bg=CARD_BG, fg="#7a5c00", font=f(10, "italic"),
                                 wraplength=560, justify="left")
        self.hint_lbl.pack(anchor="w")
        tk.Button(cf, text="hint", command=lambda: self.hint_lbl.config(text="Hint: " + card.hint),
                  font=f(9), relief="flat", bg="#eee8d5").pack(anchor="w", pady=(4, 0))

        self.side = tk.Frame(mid, bg=PANEL, padx=14, pady=10)
        self.side.pack(side="left", fill="both", expand=True, padx=(12, 0))

        self.line = NumberLine(s)
        self.line.pack(fill="x", padx=16, pady=8)

        bottom = tk.Frame(s, bg=BG)
        bottom.pack(fill="both", expand=True, padx=16, pady=(0, 10))
        self.log = tk.Text(bottom, bg=PANEL, fg=TEXT, font=f(11), wrap="word", relief="flat",
                           padx=10, pady=8, height=9)
        sb = tk.Scrollbar(bottom, command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True)
        for tag, col in (("good", "#7ee2a8"), ("bad", "#ff8fa3"), ("gold", ACCENT), ("dim", "#9fb3d1")):
            self.log.tag_configure(tag, foreground=col)
        self.log.tag_configure("h", foreground=ACCENT, font=f(12, "bold"))
        for p in self.players:
            self.log.tag_configure(p.name, foreground=p.color, font=f(11, "bold"))
        return s

    def _update_scores(self):
        self.score_lbl.config(text="   ".join(f"{p.name.replace(' (bot)', '')}: {p.score}"
                                              for p in self.players))

    def write(self, text, *tags):
        self.log.configure(state="normal")
        self.log.insert("end", text, tags)
        self.log.see("end")
        self.log.configure(state="disabled")

    # =============================================================== AUCTION
    def show_auction(self, card):
        self.card = card
        self._table(card, "Auction")
        self.humans = [p for p in self.players if not p.is_bot]
        self.bids = []
        self.bid_idx = 0
        self.line.show(card)
        self.write("How to bid: type an upper bound b for S (e.g. 3/2, 0.75, sqrt(2)) and call whether S "
                   "has a MAXIMUM. Lowest valid bid wins; bidding exactly sup S earns a bonus; a bid that "
                   "is not an upper bound costs a point and the game shows you an element of S above it.\n",
                   "dim")
        self._auction_prompt()

    def _auction_prompt(self):
        for w in self.side.winfo_children():
            w.destroy()
        if self.bid_idx >= len(self.humans):
            return self._auction_reveal()
        p = self.humans[self.bid_idx]
        self.label(self.side, f"{p.name}, your secret bid", 15, p.color, "bold", bg=PANEL).pack(anchor="w")
        if self.bid_idx > 0:
            self.label(self.side, "(previous player: pass the computer!)", 10, "#9fb3d1",
                       bg=PANEL).pack(anchor="w")
        row = tk.Frame(self.side, bg=PANEL)
        row.pack(anchor="w", pady=8)
        self.label(row, "upper bound  b =", 13, bg=PANEL).pack(side="left")
        self.hide_var = tk.BooleanVar(value=len(self.humans) > 1)
        self.bid_entry = tk.Entry(row, font=f(15), width=14, show="•" if self.hide_var.get() else "")
        self.bid_entry.pack(side="left", padx=6)
        self.bid_entry.focus_set()
        tk.Checkbutton(row, text="hide", variable=self.hide_var, bg=PANEL, fg=TEXT, selectcolor=BG,
                       activebackground=PANEL,
                       command=lambda: self.bid_entry.config(show="•" if self.hide_var.get() else "")
                       ).pack(side="left")
        self.max_var = tk.StringVar(value="")
        mrow = tk.Frame(self.side, bg=PANEL)
        mrow.pack(anchor="w")
        self.label(mrow, "Does S have a maximum?", 13, bg=PANEL).pack(side="left")
        for val, txt in (("yes", "YES"), ("no", "NO")):
            tk.Radiobutton(mrow, text=txt, value=val, variable=self.max_var, bg=PANEL, fg=TEXT,
                           selectcolor=BG, activebackground=PANEL, font=f(12, "bold")).pack(side="left", padx=6)
        self.err = self.label(self.side, "", 11, BAD, bg=PANEL, wraplength=460, justify="left")
        self.err.pack(anchor="w", pady=4)
        self.button(self.side, "Lock in bid", self._auction_submit).pack(anchor="w")
        self.bid_entry.bind("<Return>", lambda e: self._auction_submit())

    def _auction_submit(self):
        p = self.humans[self.bid_idx]
        try:
            b = parse_bid(self.bid_entry.get(), allow_sqrt=self.card.allow_sqrt)
        except BidError as e:
            self.err.config(text=str(e))
            return
        if self.max_var.get() not in ("yes", "no"):
            self.err.config(text="Also call it: does S have a maximum? (YES / NO)")
            return
        self.bids.append((p, b, self.max_var.get() == "yes"))
        self.write(f"{p.name} has locked in a bid.\n", "dim")
        self.bid_idx += 1
        self._auction_prompt()

    def _auction_reveal(self):
        card = self.card
        for p in self.players:
            if p.is_bot:
                b, claim = engine.bot_auction_bid(card, p, self.rng)
                self.bids.append((p, b, claim))
        res = engine.resolve_auction(card, self.bids)
        self._update_scores()
        flags = [(o.player.name.replace(" (bot)", ""), o.player.color, o.bid, o.valid) for o in res.outcomes]
        self.line.show(card, flags, reveal=True)

        self.write("\n══ REVEAL ══\n", "h")
        for o in res.outcomes:
            p = o.player
            self.write(f"{p.name}", p.name)
            self.write(f" bid {o.bid}, called max: {'YES' if o.claims_max else 'NO'}  →  ")
            if o.valid:
                tag = "EXACT SUPREMUM!" if o.exact_sup else ("lowest valid bid" if o.lowest else "valid")
                self.write(f"upper bound ✓ ({tag})", "good")
            else:
                self.write("NOT an upper bound ✗", "bad")
            self.write(f"   [{o.points:+d} pts]\n", "gold")
            if not o.valid:
                self.write("     " + engine.describe_witness(card, o.bid, o.witness) + "\n", "bad")
            elif o.smaller_bound is not None:
                self.write(f"     Could you go lower? Yes — {o.smaller_bound} is also an upper bound.\n", "dim")
            else:
                self.write("     Nothing smaller works: every b < this has an element of S above it.\n", "good")
            if o.max_correct:
                self.write("     Max call correct.\n", "good")
            else:
                self.write("     Max call wrong.\n", "bad")
        self.write("\nThe truth about S\n", "h")
        self.write(f"sup S = {card.sup}.  " + card.sup_proof + "\n")
        self.write("Maximum?  " + card.max_text + "\n", "gold")

        for w in self.side.winfo_children():
            w.destroy()
        self.label(self.side, "Round over", 15, ACCENT, "bold", bg=PANEL).pack(anchor="w")
        if res.lowest_valid is not None:
            winners = [o.player.name for o in res.outcomes if o.lowest]
            self.label(self.side, f"Lowest valid bound: {res.lowest_valid}  —  {', '.join(winners)}",
                       12, bg=PANEL, wraplength=470, justify="left").pack(anchor="w", pady=4)
        else:
            self.label(self.side, "Nobody bid a valid upper bound!", 12, BAD, bg=PANEL).pack(anchor="w")
        zr = tk.Frame(self.side, bg=PANEL)
        zr.pack(anchor="w", pady=6)
        self.label(zr, "Look closer at sup S:", 11, bg=PANEL).pack(side="left")
        for z in (10, 1000, 10**6):
            self.button(zr, f"×{z:,}", lambda z=z: self._zoom(z), color="#8ecae6", size=10).pack(side="left", padx=2)
        self.button(zr, "reset", lambda: self._zoom(1), color="#adb5bd", size=10).pack(side="left", padx=2)
        self.button(self.side, "Next card ▶", self.next_card).pack(anchor="w", pady=6)

    def _zoom(self, z):
        self.line.zoom = z
        self.line.redraw()

    # ================================================================ LADDER
    def show_ladder(self, card):
        self.card = card
        self._table(card, "Bound Ladder")
        self.ladder = engine.Ladder(card, list(self.players))
        self.write("BOUND LADDER. The ceiling starts at a number that IS an upper bound. On your turn, name "
                   "an upper bound STRICTLY LOWER than the ceiling (+1). Name something that is not an "
                   "upper bound and you fall off (−2). Name sup S itself and the ladder ends (+3 bonus). "
                   f"You may step off safely at any time. Ladder ends after {self.ladder.max_steps} steps.\n",
                   "dim")
        self._ladder_refresh()

    def _ladder_refresh(self):
        lad = self.ladder
        self.line.show(self.card, ladder_bounds=lad.bounds_named, ceiling=lad.ceiling,
                       reveal=lad.finished, keep_zoom=True)
        self._update_scores()
        for w in self.side.winfo_children():
            w.destroy()
        if lad.finished:
            return self._ladder_end()
        p = lad.current
        self.label(self.side, f"{p.name}'s turn", 15, p.color, "bold", bg=PANEL).pack(anchor="w")
        self.label(self.side, f"Current ceiling: {lad.ceiling}     steps: {lad.steps}/{lad.max_steps}",
                   12, bg=PANEL).pack(anchor="w")
        self.label(self.side, f"Upper bounds named so far: {len(lad.bounds_named)}  (and counting…)",
                   11, "#9fb3d1", bg=PANEL).pack(anchor="w")
        if p.is_bot:
            self.label(self.side, "thinking…", 12, "#9fb3d1", bg=PANEL).pack(anchor="w", pady=10)
            self.after(900, self._ladder_bot)
            return
        row = tk.Frame(self.side, bg=PANEL)
        row.pack(anchor="w", pady=8)
        self.label(row, "new upper bound  b =", 13, bg=PANEL).pack(side="left")
        self.bid_entry = tk.Entry(row, font=f(15), width=14)
        self.bid_entry.pack(side="left", padx=6)
        self.bid_entry.focus_set()
        self.bid_entry.bind("<Return>", lambda e: self._ladder_submit())
        self.err = self.label(self.side, "", 11, BAD, bg=PANEL, wraplength=460, justify="left")
        self.err.pack(anchor="w")
        br = tk.Frame(self.side, bg=PANEL)
        br.pack(anchor="w", pady=4)
        self.button(br, "Step down", self._ladder_submit).pack(side="left")
        self.button(br, "Step off (fold)", self._ladder_fold, color="#adb5bd").pack(side="left", padx=8)

    def _ladder_log(self, ev):
        tag = {"step": "good", "lub": "gold", "fall": "bad", "fold": "dim"}.get(ev.kind, "")
        self.write(ev.message + (f"  [{ev.points:+d}]" if ev.points else "") + "\n", tag)

    def _ladder_submit(self):
        try:
            b = parse_bid(self.bid_entry.get(), allow_sqrt=self.card.allow_sqrt)
        except BidError as e:
            self.err.config(text=str(e))
            return
        ev = self.ladder.submit(b)
        if ev.kind == "rejected":
            self.err.config(text=ev.message)
            return
        self._ladder_log(ev)
        self._ladder_refresh()

    def _ladder_fold(self):
        self._ladder_log(self.ladder.fold())
        self._ladder_refresh()

    def _ladder_bot(self):
        lad = self.ladder
        if lad.finished or lad.current is None or not lad.current.is_bot:
            return
        mv = engine.bot_ladder_move(lad, lad.current, self.rng)
        ev = lad.fold() if (mv is None or not mv < lad.ceiling) else lad.submit(mv)
        self._ladder_log(ev)
        self._ladder_refresh()

    def _ladder_end(self):
        lad, card = self.ladder, self.card
        self.write("\n══ LADDER OVER ══\n", "h")
        self.write(lad.summary() + "\n")
        self.write(f"\nsup S = {card.sup}.  " + card.sup_proof + "\n")
        self.write("Maximum?  " + card.max_text + "\n", "gold")
        self.label(self.side, "Ladder over", 15, ACCENT, "bold", bg=PANEL).pack(anchor="w")
        self.label(self.side, f"{len(lad.bounds_named)} upper bounds named — the green ray holds infinitely "
                              f"many more.", 12, bg=PANEL, wraplength=470, justify="left").pack(anchor="w")
        zr = tk.Frame(self.side, bg=PANEL)
        zr.pack(anchor="w", pady=6)
        self.label(zr, "Look closer at sup S:", 11, bg=PANEL).pack(side="left")
        for z in (10, 1000, 10**6):
            self.button(zr, f"×{z:,}", lambda z=z: self._zoom(z), color="#8ecae6", size=10).pack(side="left", padx=2)
        self.button(zr, "reset", lambda: self._zoom(1), color="#adb5bd", size=10).pack(side="left", padx=2)
        self.button(self.side, "Next card ▶", self.next_card).pack(anchor="w", pady=6)

    # =============================================================== SUMMARY
    def show_summary(self):
        s = self.clear()
        title = CHAPTERS[self.chapter]["name"] if self.chapter else "Free Play"
        self.label(s, title + " — complete", 24, ACCENT, "bold").pack(pady=(30, 10))
        board = tk.Frame(s, bg=PANEL, padx=30, pady=16)
        board.pack()
        for i, p in enumerate(sorted(self.players, key=lambda p: -p.score)):
            self.label(board, f"{i + 1}.  {p.name}", 16, p.color, "bold", bg=PANEL).grid(row=i, column=0, sticky="w")
            self.label(board, f"{p.score} pts", 16, TEXT, bg=PANEL).grid(row=i, column=1, sticky="e", padx=(40, 0))
        takeaways = {
            1: "TAKEAWAY: When sup S belongs to S, it is the maximum. To prove sup S = m it is enough to "
               "show (i) m is an upper bound and (ii) m ∈ S — then no smaller number can be an upper bound.",
            2: "TAKEAWAY: sup S can exist without being in S. Then S has NO maximum, yet every b < sup S is "
               "beaten by some element of S. Think 0.9, 0.99, 0.999, … creeping toward 1.",
            3: "TAKEAWAY: A set that is bounded above has infinitely many upper bounds — a whole ray "
               "[sup S, ∞). The supremum is the least element of that ray. In ℝ it always exists "
               "(Least-Upper-Bound property); in ℚ it can fail, as the Rational Hole shows.",
            None: "TAKEAWAY: sup S is the least upper bound. It is a maximum exactly when it belongs to S.",
        }
        self.label(s, takeaways[self.chapter], 14, TEXT, wraplength=900, justify="left").pack(pady=24)
        row = tk.Frame(s, bg=BG)
        row.pack()
        if self.chapter in (1, 2):
            self.button(row, f"Continue to Chapter {self.chapter + 1} ▶",
                        lambda: self.start_chapter_keep(self.chapter + 1)).pack(side="left", padx=6)
        self.button(row, "Main menu", self.show_menu, color="#adb5bd").pack(side="left", padx=6)

    def start_chapter_keep(self, n):
        ch = CHAPTERS[n]
        self.deck, self.deck_pos, self.chapter, self.mode = list(ch["cards"]), 0, n, ch["mode"]
        self.next_card()

    # ================================================================= RULES
    def show_rules(self):
        s = self.clear()
        self.label(s, "Rules", 22, ACCENT, "bold").pack(pady=(16, 6))
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "RULES.md")
        try:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
        except OSError:
            text = "RULES.md not found next to gui.py."
        box = tk.Text(s, bg=PANEL, fg=TEXT, font=f(12), wrap="word", padx=16, pady=12, relief="flat")
        box.insert("1.0", text)
        box.configure(state="disabled")
        box.pack(fill="both", expand=True, padx=30, pady=6)
        self.button(s, "Back", self.show_menu).pack(pady=10)


def run():
    App().mainloop()


if __name__ == "__main__":
    run()
