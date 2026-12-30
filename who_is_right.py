"""who_is_right.py - run once: Ramiro Bentes' play-by-play for the few shots where Ball Don't Lie and today's list differ."""
import bdl_fives_past as F
W = {2022: [(22200145, 609), (22200271, 468), (22200271, 520), (22200391, 467), (22200442, 136), (22200442, 151), (22200442, 157), (22200442, 161), (22200930, 196)],
     2023: [(22300091, 346), (22300091, 351), (22301118, 22)], 2024: [(22400795, 498), (22400888, 356), (22400888, 359), (22401194, 653)],
     2025: [(22500792, 403)], 2003: [(20300778, 462)]}
F.COLS[:] = ["game_id", "event_num", "msg_type", "period", "clock", "player1_name", "description", "shot_pts"]
for y, w in W.items():
    d = F.ramiro(y)
    for g, e in w:
        r = d[(d.game_id.astype(int) == g) & (d.event_num == e)]
        print("WHO", y, g, e, r[["period", "clock", "player1_name", "msg_type", "description", "shot_pts"]].values.tolist(), flush=True)
