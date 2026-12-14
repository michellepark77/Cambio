"""
cli.py -- text-only version of Supremum Cambio (same rules, same engine).

Used automatically if tkinter is missing, or run directly:
    python main.py --cli
"""

from __future__ import annotations

import random

import engine
from deck import ALL_CARDS, CHAPTERS
from exact import BidError, parse_bid

LINE = "─" * 72


def ask(prompt: str) -> str:
    try:
        return input(prompt)
    except EOFError:
        raise SystemExit


def ask_bid(card, prompt):
    while True:
        try:
            return parse_bid(ask(prompt), allow_sqrt=card.allow_sqrt)
        except BidError as e:
            print("  ", e)


def show_card(card):
    print(LINE)
    print(f"  {card.title.upper()}      (universe {card.universe})")
    print(f"  {card.set_text}")
    print(f"  {card.listing}")
    print(LINE)


def setup_players():
    players = []
    print("Enter player names (blank line to finish).")
    while len(players) < 4:
        n = ask(f"  Player {len(players) + 1} name: ").strip()
        if not n:
            break
        players.append(engine.Player(n))
    if ask("Add bot 'Sharp Sofia'? [Y/n] ").strip().lower() != "n":
        players.append(engine.Player("Sharp Sofia (bot)", True, "sharp"))
    if ask("Add bot 'Cautious Carl'? [y/N] ").strip().lower() == "y":
        players.append(engine.Player("Cautious Carl (bot)", True, "cautious"))
    if not players:
        players.append(engine.Player("Player 1"))
    return players


def play_auction(card, players, rng):
    show_card(card)
    if ask("  (press Enter, or type h for a hint) ").strip().lower() == "h":
        print("  Hint:", card.hint)
    bids = []
    for p in players:
        if p.is_bot:
            b, claim = engine.bot_auction_bid(card, p, rng)
        else:
            print(f"\n  {p.name}: (others look away!)")
            b = ask_bid(card, "    upper bound b = ")
            while True:
                a = ask("    does S have a maximum? [y/n] ").strip().lower()
                if a in ("y", "n"):
                    break
            claim = a == "y"
            print("\n" * 30)          # crude screen wipe so the next player can't see
        bids.append((p, b, claim))
    res = engine.resolve_auction(card, bids)
    print("\n  ══ REVEAL ══")
    for o in res.outcomes:
        verdict = ("EXACT SUPREMUM ✓" if o.exact_sup else "upper bound ✓") if o.valid else "NOT an upper bound ✗"
        print(f"  {o.player.name:22s} bid {str(o.bid):12s} max:{'Y' if o.claims_max else 'N'}  "
              f"{verdict:22s} {o.points:+d}")
        if not o.valid:
            print("      " + engine.describe_witness(card, o.bid, o.witness))
        elif o.smaller_bound is not None:
            print(f"      smaller upper bound that also works: {o.smaller_bound}")
    print(f"\n  sup S = {card.sup}. {card.sup_proof}")
    print(f"  Maximum? {card.max_text}")


def play_ladder(card, players, rng):
    show_card(card)
    lad = engine.Ladder(card, list(players))
    print(f"  BOUND LADDER: start ceiling {lad.ceiling}. Name a strictly lower upper bound, "
          f"or type 'fold'.")
    while not lad.finished:
        p = lad.current
        if p.is_bot:
            mv = engine.bot_ladder_move(lad, p, rng)
            ev = lad.fold() if (mv is None or not mv < lad.ceiling) else lad.submit(mv)
        else:
            raw = ask(f"  [{p.name}] ceiling {lad.ceiling}, steps {lad.steps}/{lad.max_steps}  →  b = ")
            if raw.strip().lower() == "fold":
                ev = lad.fold()
            else:
                try:
                    ev = lad.submit(parse_bid(raw, allow_sqrt=card.allow_sqrt))
                except BidError as e:
                    print("   ", e)
                    continue
        print("   ", ev.message, f"[{ev.points:+d}]" if ev.points else "")
    print("\n  ══ LADDER OVER ══")
    print("  " + lad.summary().replace("\n", "\n  "))
    print(f"  sup S = {card.sup}. {card.sup_proof}")


def scores(players):
    print("\n  SCORES: " + "   ".join(f"{p.name}: {p.score}" for p in players))


def run():
    rng = random.Random()
    print("\nSUPREMUM CAMBIO — text edition\n")
    players = setup_players()
    while True:
        print("\n  1) " + CHAPTERS[1]["name"] + "\n  2) " + CHAPTERS[2]["name"] +
              "\n  3) " + CHAPTERS[3]["name"] + "\n  4) Free play\n  q) Quit")
        c = ask("  choose: ").strip().lower()
        if c == "q":
            break
        if c in ("1", "2", "3"):
            ch = CHAPTERS[int(c)]
            print("\n  GOAL:", ch["goal"])
            for card in ch["cards"]:
                (play_auction if ch["mode"] == "auction" else play_ladder)(card, players, rng)
                scores(players)
        elif c == "4":
            for card in rng.sample(ALL_CARDS, 6):
                play_auction(card, players, rng)
                scores(players)


if __name__ == "__main__":
    run()
