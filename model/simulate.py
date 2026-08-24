#!/usr/bin/env python3
"""
2026 FIFA World Cup — Monte Carlo bracket model.

Pipeline:
  Elo ratings  ->  per-match expected goals  ->  independent Poisson scorelines
               ->  group standings (official 2026 tiebreakers)
               ->  8 best third-placed teams (Annex-C-respecting R32 routing)
               ->  knockout simulation (R32 -> Final)

Run N independent tournaments to get advancement probabilities, then emit a
single coherent "recommended bracket" (chalk: favourite advances each round)
that maximises expected correct picks.

Pure stdlib (no numpy) so it runs anywhere. ~20k sims in well under two minutes.
"""

import json
import math
import os
import random
import sys
from collections import defaultdict

random.seed(20260610)  # deterministic output; change to re-roll

# --------------------------------------------------------------------------
# 1. TEAM DATA
# Elo = World Football Elo Ratings snapshot ~1 June 2026 (eloratings.net scale).
# iso2 drives flag emoji in the UI. Hosts get a venue boost (see HOST_BOOST).
# --------------------------------------------------------------------------
# code, name, group, elo, iso2
TEAMS_RAW = [
    ("MEX", "Mexico", "A", 1868, "MX"),
    ("RSA", "South Africa", "A", 1517, "ZA"),
    ("KOR", "South Korea", "A", 1756, "KR"),
    ("CZE", "Czechia", "A", 1733, "CZ"),
    ("CAN", "Canada", "B", 1793, "CA"),
    ("BIH", "Bosnia & Herzegovina", "B", 1591, "BA"),
    ("QAT", "Qatar", "B", 1423, "QA"),
    ("SUI", "Switzerland", "B", 1894, "CH"),
    ("BRA", "Brazil", "C", 1988, "BR"),
    ("MAR", "Morocco", "C", 1822, "MA"),
    ("HAI", "Haiti", "C", 1532, "HT"),
    ("SCO", "Scotland", "C", 1770, "GB-SCT"),
    ("USA", "United States", "D", 1733, "US"),
    ("PAR", "Paraguay", "D", 1833, "PY"),
    ("AUS", "Australia", "D", 1775, "AU"),
    ("TUR", "Türkiye", "D", 1906, "TR"),
    ("GER", "Germany", "E", 1925, "DE"),
    ("CUW", "Curaçao", "E", 1433, "CW"),
    ("CIV", "Côte d'Ivoire", "E", 1676, "CI"),
    ("ECU", "Ecuador", "E", 1935, "EC"),
    ("NED", "Netherlands", "F", 1961, "NL"),
    ("JPN", "Japan", "F", 1906, "JP"),
    ("SWE", "Sweden", "F", 1714, "SE"),
    ("TUN", "Tunisia", "F", 1633, "TN"),
    ("BEL", "Belgium", "G", 1866, "BE"),
    ("EGY", "Egypt", "G", 1699, "EG"),
    ("IRN", "Iran", "G", 1764, "IR"),
    ("NZL", "New Zealand", "G", 1585, "NZ"),
    ("ESP", "Spain", "H", 2165, "ES"),
    ("CPV", "Cape Verde", "H", 1576, "CV"),
    ("KSA", "Saudi Arabia", "H", 1566, "SA"),
    ("URU", "Uruguay", "H", 1892, "UY"),
    ("FRA", "France", "I", 2081, "FR"),
    ("SEN", "Senegal", "I", 1866, "SN"),
    ("IRQ", "Iraq", "I", 1608, "IQ"),
    ("NOR", "Norway", "I", 1917, "NO"),
    ("ARG", "Argentina", "J", 2113, "AR"),
    ("ALG", "Algeria", "J", 1743, "DZ"),
    ("AUT", "Austria", "J", 1830, "AT"),
    ("JOR", "Jordan", "J", 1685, "JO"),
    ("POR", "Portugal", "K", 1984, "PT"),
    ("COD", "DR Congo", "K", 1655, "CD"),
    ("UZB", "Uzbekistan", "K", 1718, "UZ"),
    ("COL", "Colombia", "K", 1977, "CO"),
    ("ENG", "England", "L", 2020, "GB-ENG"),
    ("CRO", "Croatia", "L", 1930, "HR"),
    ("GHA", "Ghana", "L", 1503, "GH"),
    ("PAN", "Panama", "L", 1733, "PA"),
]

# Documented, deliberately-small manual adjustments to raw Elo (points).
# These are the ONLY subjective inputs in the model; zero them out to run pure-Elo.
# Rationale comes from the pre-tournament injury/form scan.
ADJUSTMENTS = {
    "BRA": -45,   # Rodrygo (ACL, out), Neymar (doubtful), Estêvão (out) — attack depleted
    "ESP": -15,   # Yamal & Rodri carrying fitness flags
}

HOSTS = {"USA", "MEX", "CAN"}
HOST_BOOST = 70           # Elo-equivalent venue advantage for the three co-hosts
GOAL_DIV = 250.0          # Elo points per 1.0 goal of expected supremacy
BASE_TOTAL = 2.65         # expected total goals in an evenly-matched game
MIN_LAMBDA = 0.20         # floor so blowouts stay finite

NSIMS = int(os.environ.get("NSIMS", "20000"))

TEAMS = {}
for code, name, group, elo, iso2 in TEAMS_RAW:
    TEAMS[code] = {
        "code": code, "name": name, "group": group,
        "elo": elo, "iso2": iso2,
        "rating": elo + ADJUSTMENTS.get(code, 0),
    }

GROUPS = defaultdict(list)
for code, t in TEAMS.items():
    GROUPS[t["group"]].append(code)
GROUP_KEYS = sorted(GROUPS.keys())

# --------------------------------------------------------------------------
# 2. MATCH MODEL
# --------------------------------------------------------------------------
def effective_rating(code):
    r = TEAMS[code]["rating"]
    if code in HOSTS:
        r += HOST_BOOST
    return r


def expected_goals(a, b):
    """Expected (lambda_a, lambda_b) for an A-vs-B match."""
    diff = (effective_rating(a) - effective_rating(b)) / GOAL_DIV
    la = max(MIN_LAMBDA, (BASE_TOTAL + diff) / 2.0)
    lb = max(MIN_LAMBDA, (BASE_TOTAL - diff) / 2.0)
    return la, lb


def win_expectancy(a, b):
    """Elo logistic win expectancy of A over B (draws split), for tiebreaks/ET."""
    diff = effective_rating(a) - effective_rating(b)
    return 1.0 / (1.0 + 10.0 ** (-diff / 400.0))


def poisson(lam):
    """Knuth's Poisson sampler."""
    L = math.exp(-lam)
    k = 0
    p = 1.0
    while True:
        k += 1
        p *= random.random()
        if p <= L:
            return k - 1


def play_group_match(a, b):
    la, lb = expected_goals(a, b)
    return poisson(la), poisson(lb)


def play_knockout(a, b):
    """Return winner code. Draw in regulation -> Elo-weighted ET/penalties."""
    la, lb = expected_goals(a, b)
    ga, gb = poisson(la), poisson(lb)
    if ga > gb:
        return a
    if gb > ga:
        return b
    return a if random.random() < win_expectancy(a, b) else b


# --------------------------------------------------------------------------
# 3. GROUP STAGE with official 2026 tiebreakers
#    points -> head-to-head(points,GD,GF) -> overall GD -> overall GF -> elo -> coin
# --------------------------------------------------------------------------
def group_fixtures(codes):
    c = codes
    return [(c[0], c[1]), (c[2], c[3]),
            (c[0], c[2]), (c[1], c[3]),
            (c[0], c[3]), (c[1], c[2])]


def rank_group(codes):
    pts = {c: 0 for c in codes}
    gf = {c: 0 for c in codes}
    ga = {c: 0 for c in codes}
    results = {}  # (home, away) -> (hg, ag)
    for a, b in group_fixtures(codes):
        hg, ag = play_group_match(a, b)
        results[(a, b)] = (hg, ag)
        gf[a] += hg; ga[a] += ag
        gf[b] += ag; ga[b] += hg
        if hg > ag:
            pts[a] += 3
        elif ag > hg:
            pts[b] += 3
        else:
            pts[a] += 1; pts[b] += 1

    def h2h_key(c, tied):
        hp = hgd = hgf = 0
        for (x, y), (xg, yg) in results.items():
            if x in tied and y in tied:
                if x == c:
                    hgf += xg; hgd += xg - yg
                    hp += 3 if xg > yg else (1 if xg == yg else 0)
                elif y == c:
                    hgf += yg; hgd += yg - xg
                    hp += 3 if yg > xg else (1 if yg == xg else 0)
        return (hp, hgd, hgf)

    # Sort: points first; resolve equal-point blocks by H2H, then overall GD/GF, elo, jitter.
    order = sorted(codes, key=lambda c: pts[c], reverse=True)
    final = []
    i = 0
    while i < len(order):
        j = i
        while j < len(order) and pts[order[j]] == pts[order[i]]:
            j += 1
        block = order[i:j]
        if len(block) > 1:
            block.sort(key=lambda c: (
                h2h_key(c, block),
                (gf[c] - ga[c]),
                gf[c],
                TEAMS[c]["rating"],
                random.random(),
            ), reverse=True)
        final.extend(block)
        i = j

    standings = []
    for c in final:
        standings.append({"code": c, "pts": pts[c],
                          "gd": gf[c] - ga[c], "gf": gf[c]})
    return standings


def rank_thirds(thirds):
    """thirds: list of standings dicts (one per group's 3rd). Best 8 advance."""
    return sorted(thirds, key=lambda s: (
        s["pts"], s["gd"], s["gf"], TEAMS[s["code"]]["rating"], random.random()
    ), reverse=True)


# --------------------------------------------------------------------------
# 4. KNOCKOUT BRACKET — official 2026 slot map (matches 73..104)
# --------------------------------------------------------------------------
# Each group-winner slot that hosts a 3rd-placed team has an allowed set of
# 3rd-place groups (FIFA's published parentheticals). We match the 8 qualifying
# thirds into these slots (Annex-C-respecting; no team meets a group-mate).
THIRD_SLOT_ALLOWED = {
    "1A": set("CEFHI"),
    "1B": set("EFGIJ"),
    "1D": set("BEFIJ"),
    "1E": set("ABCDF"),
    "1G": set("AEHIJ"),
    "1I": set("CDFGH"),
    "1K": set("DEIJL"),
    "1L": set("EHIJK"),
}
THIRD_SLOT_ORDER = ["1A", "1B", "1D", "1E", "1G", "1I", "1K", "1L"]


def assign_thirds(qualified_third_groups):
    """Backtracking perfect matching: slot -> third-place group letter."""
    groups_left = list(qualified_third_groups)
    assign = {}

    def bt(i):
        if i == len(THIRD_SLOT_ORDER):
            return True
        slot = THIRD_SLOT_ORDER[i]
        for g in list(groups_left):
            if g in THIRD_SLOT_ALLOWED[slot]:
                groups_left.remove(g)
                assign[slot] = g
                if bt(i + 1):
                    return True
                groups_left.append(g)
                del assign[slot]
        return False

    if not bt(0):
        # Fallback (should never trigger for a valid Annex-C set): fill in order.
        for slot in THIRD_SLOT_ORDER:
            if slot not in assign and groups_left:
                assign[slot] = groups_left.pop(0)
    return assign  # {"1A": "E", ...}


def build_r32(winners, runners, third_by_group, third_assign):
    """Return list of (matchnum, teamA, teamB) for the Round of 32."""
    W = winners; R = runners
    t = {slot: third_by_group[third_assign[slot]] for slot in THIRD_SLOT_ORDER}
    return [
        (73, R["A"], R["B"]),
        (74, W["E"], t["1E"]),
        (75, W["F"], R["C"]),
        (76, W["C"], R["F"]),
        (77, W["I"], t["1I"]),
        (78, R["E"], R["I"]),
        (79, W["A"], t["1A"]),
        (80, W["L"], t["1L"]),
        (81, W["D"], t["1D"]),
        (82, W["G"], t["1G"]),
        (83, R["K"], R["L"]),
        (84, W["H"], R["J"]),
        (85, W["B"], t["1B"]),
        (86, W["J"], R["H"]),
        (87, W["K"], t["1K"]),
        (88, R["D"], R["G"]),
    ]


# match -> (feeder_match_a, feeder_match_b)
R16_MAP = {89: (74, 77), 90: (73, 75), 91: (76, 78), 92: (79, 80),
           93: (83, 84), 94: (81, 82), 95: (86, 88), 96: (85, 87)}
QF_MAP = {97: (89, 90), 98: (93, 94), 99: (91, 92), 100: (95, 96)}
SF_MAP = {101: (97, 98), 102: (99, 100)}
FINAL = (101, 102)


def deterministic_winner(a, b):
    """For the recommended bracket: the favourite (no randomness)."""
    return a if win_expectancy(a, b) >= 0.5 else b


# --------------------------------------------------------------------------
# 5. ONE SIMULATED TOURNAMENT
# --------------------------------------------------------------------------
ROUND_OF = {"R32": 32, "R16": 16, "QF": 8, "SF": 4, "RU": 2, "W": 1}


def simulate_once(tracker):
    winners, runners = {}, {}
    third_by_group = {}
    thirds = []
    for g in GROUP_KEYS:
        st = rank_group(GROUPS[g])
        winners[g] = st[0]["code"]
        runners[g] = st[1]["code"]
        third_by_group[g] = st[2]["code"]
        thirds.append({**st[2], "group": g})
        tracker["group_pos"][st[0]["code"]][0] += 1
        tracker["group_pos"][st[1]["code"]][1] += 1
        tracker["group_pos"][st[2]["code"]][2] += 1
        tracker["group_pos"][st[3]["code"]][3] += 1
        for s in st:
            tracker["pts_sum"][s["code"]] += s["pts"]

    ranked_thirds = rank_thirds(thirds)
    qualifying = ranked_thirds[:8]
    qual_groups = [s["group"] for s in qualifying]
    for s in qualifying:
        tracker["third_qual"][s["code"]] += 1

    # Everyone who reached the knockouts has cleared R32 entry.
    knockout_teams = (list(winners.values()) + list(runners.values())
                      + [s["code"] for s in qualifying])
    for c in knockout_teams:
        tracker["reach"]["R32"][c] += 1

    third_assign = assign_thirds(qual_groups)
    r32 = build_r32(winners, runners, third_by_group, third_assign)

    win_by_match = {}
    for m, a, b in r32:
        win_by_match[m] = play_knockout(a, b)
    for c in win_by_match.values():
        tracker["reach"]["R16"][c] += 1

    for m, (fa, fb) in R16_MAP.items():
        win_by_match[m] = play_knockout(win_by_match[fa], win_by_match[fb])
    for m in R16_MAP:
        tracker["reach"]["QF"][win_by_match[m]] += 1

    for m, (fa, fb) in QF_MAP.items():
        win_by_match[m] = play_knockout(win_by_match[fa], win_by_match[fb])
    for m in QF_MAP:
        tracker["reach"]["SF"][win_by_match[m]] += 1

    for m, (fa, fb) in SF_MAP.items():
        win_by_match[m] = play_knockout(win_by_match[fa], win_by_match[fb])
    finalists = [win_by_match[101], win_by_match[102]]
    for c in finalists:
        tracker["reach"]["F"][c] += 1

    champ = play_knockout(finalists[0], finalists[1])
    tracker["reach"]["W"][champ] += 1


# --------------------------------------------------------------------------
# 6. RECOMMENDED (CHALK) BRACKET — single coherent most-likely outcome
# --------------------------------------------------------------------------
def recommended_bracket(exp_pts):
    """Order each group by expected points; favourite advances every knockout."""
    winners, runners, third_by_group = {}, {}, {}
    group_table = {}
    thirds = []
    for g in GROUP_KEYS:
        order = sorted(GROUPS[g], key=lambda c: (exp_pts[c], TEAMS[c]["rating"]),
                       reverse=True)
        group_table[g] = order
        winners[g], runners[g], third_by_group[g] = order[0], order[1], order[2]
        thirds.append({"code": order[2], "group": g})

    ranked = sorted(thirds, key=lambda s: (exp_pts[s["code"]],
                    TEAMS[s["code"]]["rating"]), reverse=True)
    qualifying = ranked[:8]
    qual_groups = sorted(s["group"] for s in qualifying)
    third_assign = assign_thirds(qual_groups)
    r32 = build_r32(winners, runners, third_by_group, third_assign)

    rounds = {"r32": [], "r16": [], "qf": [], "sf": [], "final": None, "champion": None}
    win_by_match = {}
    for m, a, b in r32:
        w = deterministic_winner(a, b)
        win_by_match[m] = w
        rounds["r32"].append({"m": m, "a": a, "b": b, "w": w,
                              "p": round(max(win_expectancy(a, b), 1 - win_expectancy(a, b)), 3)})
    for label, mp in (("r16", R16_MAP), ("qf", QF_MAP), ("sf", SF_MAP)):
        for m, (fa, fb) in mp.items():
            a, b = win_by_match[fa], win_by_match[fb]
            w = deterministic_winner(a, b)
            win_by_match[m] = w
            rounds[label].append({"m": m, "a": a, "b": b, "w": w,
                                  "p": round(max(win_expectancy(a, b), 1 - win_expectancy(a, b)), 3)})
    fa, fb = win_by_match[101], win_by_match[102]
    champ = deterministic_winner(fa, fb)
    rounds["final"] = {"m": 104, "a": fa, "b": fb, "w": champ,
                       "p": round(max(win_expectancy(fa, fb), 1 - win_expectancy(fa, fb)), 3)}
    rounds["champion"] = champ
    rounds["group_table"] = group_table
    rounds["qualifying_thirds"] = [s["code"] for s in qualifying]
    return rounds


# --------------------------------------------------------------------------
# 7. RUN
# --------------------------------------------------------------------------
def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else "simulation.json"
    tracker = {
        "reach": {r: defaultdict(int) for r in ["R32", "R16", "QF", "SF", "F", "W"]},
        "group_pos": {c: [0, 0, 0, 0] for c in TEAMS},  # 1st,2nd,3rd,4th counts
        "third_qual": defaultdict(int),
        "pts_sum": defaultdict(float),
    }

    sys.stderr.write(f"Simulating {NSIMS} tournaments...\n")
    for i in range(NSIMS):
        simulate_once(tracker)
        if (i + 1) % 5000 == 0:
            sys.stderr.write(f"  {i+1}/{NSIMS}\n")

    n = float(NSIMS)
    exp_pts = {c: tracker["pts_sum"][c] / n for c in TEAMS}

    teams_out = []
    for c, t in TEAMS.items():
        gp = tracker["group_pos"][c]
        teams_out.append({
            "code": c, "name": t["name"], "group": t["group"],
            "iso2": t["iso2"], "elo": t["elo"],
            "adj": ADJUSTMENTS.get(c, 0), "host": c in HOSTS,
            "expPts": round(exp_pts[c], 3),
            "pWinGroup": round(gp[0] / n, 4),
            "pRunnerUp": round(gp[1] / n, 4),
            "pThird": round(gp[2] / n, 4),
            "pAdvance": round(tracker["reach"]["R32"][c] / n, 4),
            "pR16": round(tracker["reach"]["R16"][c] / n, 4),
            "pQF": round(tracker["reach"]["QF"][c] / n, 4),
            "pSF": round(tracker["reach"]["SF"][c] / n, 4),
            "pFinal": round(tracker["reach"]["F"][c] / n, 4),
            "pWin": round(tracker["reach"]["W"][c] / n, 4),
        })
    teams_out.sort(key=lambda x: x["pWin"], reverse=True)

    groups_out = {}
    for g in GROUP_KEYS:
        members = sorted(GROUPS[g], key=lambda c: exp_pts[c], reverse=True)
        groups_out[g] = [{
            "code": c, "name": TEAMS[c]["name"], "iso2": TEAMS[c]["iso2"],
            "elo": TEAMS[c]["elo"], "host": c in HOSTS,
            "expPts": round(exp_pts[c], 2),
            "pWinGroup": round(tracker["group_pos"][c][0] / n, 4),
            "pRunnerUp": round(tracker["group_pos"][c][1] / n, 4),
            "pAdvance": round(tracker["reach"]["R32"][c] / n, 4),
        } for c in members]

    bracket = recommended_bracket(exp_pts)

    data = {
        "meta": {
            "nsims": NSIMS,
            "generated": "2026-06-10",
            "model": "Elo -> Poisson goals -> Monte Carlo (official 2026 bracket)",
            "params": {"goalDiv": GOAL_DIV, "baseTotal": BASE_TOTAL,
                       "hostBoost": HOST_BOOST, "hosts": sorted(HOSTS)},
            "adjustments": ADJUSTMENTS,
        },
        "teams": teams_out,
        "groups": groups_out,
        "bracket": bracket,
        "names": {c: TEAMS[c]["name"] for c in TEAMS},
        "iso2": {c: TEAMS[c]["iso2"] for c in TEAMS},
    }

    with open(out_path, "w") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    sys.stderr.write(f"Wrote {out_path}\n")

    # Console summary
    print("\n=== TITLE ODDS (top 12) ===")
    for t in teams_out[:12]:
        print(f"  {t['name']:<16} {t['pWin']*100:5.1f}%   (SF {t['pSF']*100:4.1f}%, "
              f"reach final {t['pFinal']*100:4.1f}%)")
    print(f"\nPredicted champion: {TEAMS[bracket['champion']]['name']}")
    print("Final:", TEAMS[bracket['final']['a']]['name'], "vs",
          TEAMS[bracket['final']['b']]['name'])


if __name__ == "__main__":
    main()
