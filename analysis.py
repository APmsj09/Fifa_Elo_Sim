import js
import asyncio
import traceback
import math
import numpy as np
import matplotlib.pyplot as plt
import simulation_engine as sim
from pyodide.ffi import create_proxy
from pyscript import display

ANALYSIS_HANDLERS = []

# ==========================================================
# --- VERIFIED HISTORICAL WORLD CUP GROUND TRUTH ---
# ==========================================================
TOURNAMENTS = {
    '2026': {
        'name': 'North America 2026',
        'format': 48,
        'cutoff_date': '2026-06-11',
        'real_winner': 'spain',
        'real_runner_up': 'argentina',
        'real_third': 'england',
        'real_fourth': 'france',
        'groups': {
            'A': ['mexico', 'south africa', 'south korea', 'czech republic'],
            'B': ['canada', 'switzerland', 'qatar', 'bosnia and herzegovina'],
            'C': ['brazil', 'morocco', 'haiti', 'scotland'],
            'D': ['united states', 'paraguay', 'australia', 'turkey'],
            'E': ['germany', 'curacao', 'ivory coast', 'ecuador'],
            'F': ['netherlands', 'japan', 'tunisia', 'sweden'],
            'G': ['belgium', 'egypt', 'iran', 'new zealand'],
            'H': ['spain', 'cape verde', 'saudi arabia', 'uruguay'],
            'I': ['france', 'senegal', 'norway', 'iraq'],
            'J': ['argentina', 'algeria', 'austria', 'jordan'],
            'K': ['portugal', 'uzbekistan', 'colombia', 'dr congo'],
            'L': ['england', 'croatia', 'ghana', 'panama']
        },
        'actual_group_winners': [
            'mexico', 'switzerland', 'brazil', 'united states', 'germany', 'netherlands',
            'belgium', 'spain', 'france', 'argentina', 'colombia', 'england'
        ],
        'actual_group_runners': [
            'south africa', 'canada', 'morocco', 'australia', 'ivory coast', 'japan',
            'egypt', 'cape verde', 'norway', 'austria', 'portugal', 'croatia'
        ],
        'actual_r32': [
            # Champion / Final / SF / QF (8)
            'spain', 'argentina', 'england', 'france', 'morocco', 'belgium', 'norway', 'switzerland',
            # Eliminated in R16 (8)
            'canada', 'paraguay', 'brazil', 'mexico', 'portugal', 'united states', 'egypt', 'colombia',
            # Eliminated in R32 (16)
            'germany', 'sweden', 'south africa', 'netherlands', 'croatia', 'austria',
            'bosnia and herzegovina', 'senegal', 'japan', 'ivory coast', 'ecuador',
            'dr congo', 'cape verde', 'australia', 'algeria', 'ghana'
        ],
        'actual_r16': [
            'spain', 'argentina', 'england', 'france', 'morocco', 'belgium', 'norway', 'switzerland',
            'canada', 'paraguay', 'brazil', 'mexico', 'portugal', 'united states', 'egypt', 'colombia'
        ],
        'actual_qf': [
            'spain', 'argentina', 'england', 'france', 'morocco', 'belgium', 'norway', 'switzerland'
        ],
        'actual_sf': ['spain', 'argentina', 'england', 'france'],
        'actual_final': ['spain', 'argentina']
    },
    '2022': {
        'name': 'Qatar 2022',
        'format': 32,
        'cutoff_date': '2022-11-20',
        'real_winner': 'argentina',
        'real_runner_up': 'france',
        'real_third': 'croatia',
        'real_fourth': 'morocco',
        'groups': {
            'A': ['qatar', 'ecuador', 'senegal', 'netherlands'],
            'B': ['england', 'iran', 'united states', 'wales'],
            'C': ['argentina', 'saudi arabia', 'mexico', 'poland'],
            'D': ['france', 'australia', 'denmark', 'tunisia'],
            'E': ['spain', 'costa rica', 'germany', 'japan'],
            'F': ['belgium', 'canada', 'morocco', 'croatia'],
            'G': ['brazil', 'serbia', 'switzerland', 'cameroon'],
            'H': ['portugal', 'ghana', 'uruguay', 'south korea']
        },
        'actual_group_winners': [
            'netherlands', 'england', 'argentina', 'france', 'japan', 'morocco', 'brazil', 'portugal'
        ],
        'actual_group_runners': [
            'senegal', 'united states', 'poland', 'australia', 'spain', 'croatia', 'switzerland', 'south korea'
        ],
        'actual_r16': [
            'netherlands', 'senegal', 'england', 'united states', 'argentina', 'poland',
            'france', 'australia', 'japan', 'spain', 'morocco', 'croatia',
            'brazil', 'switzerland', 'portugal', 'south korea'
        ],
        'actual_qf': [
            'netherlands', 'argentina', 'croatia', 'brazil', 'england', 'france', 'morocco', 'portugal'
        ],
        'actual_sf': ['argentina', 'croatia', 'france', 'morocco'],
        'actual_final': ['argentina', 'france']
    },
    '2018': {
        'name': 'Russia 2018',
        'format': 32,
        'cutoff_date': '2018-06-14',
        'real_winner': 'france',
        'real_runner_up': 'croatia',
        'real_third': 'belgium',
        'real_fourth': 'england',
        'groups': {
            'A': ['russia', 'saudi arabia', 'egypt', 'uruguay'],
            'B': ['portugal', 'spain', 'morocco', 'iran'],
            'C': ['france', 'australia', 'peru', 'denmark'],
            'D': ['argentina', 'iceland', 'croatia', 'nigeria'],
            'E': ['brazil', 'switzerland', 'costa rica', 'serbia'],
            'F': ['germany', 'mexico', 'sweden', 'south korea'],
            'G': ['belgium', 'panama', 'tunisia', 'england'],
            'H': ['poland', 'senegal', 'colombia', 'japan']
        },
        'actual_group_winners': [
            'uruguay', 'spain', 'france', 'croatia', 'brazil', 'sweden', 'belgium', 'colombia'
        ],
        'actual_group_runners': [
            'russia', 'portugal', 'denmark', 'argentina', 'switzerland', 'mexico', 'england', 'japan'
        ],
        'actual_r16': [
            'uruguay', 'russia', 'spain', 'portugal', 'france', 'denmark', 'croatia', 'argentina',
            'brazil', 'switzerland', 'sweden', 'mexico', 'belgium', 'england', 'colombia', 'japan'
        ],
        'actual_qf': [
            'uruguay', 'france', 'brazil', 'belgium', 'russia', 'croatia', 'sweden', 'england'
        ],
        'actual_sf': ['france', 'belgium', 'croatia', 'england'],
        'actual_final': ['france', 'croatia']
    },
    '2014': {
        'name': 'Brazil 2014',
        'format': 32,
        'cutoff_date': '2014-06-12',
        'real_winner': 'germany',
        'real_runner_up': 'argentina',
        'real_third': 'netherlands',
        'real_fourth': 'brazil',
        'groups': {
            'A': ['brazil', 'croatia', 'mexico', 'cameroon'],
            'B': ['spain', 'netherlands', 'chile', 'australia'],
            'C': ['colombia', 'greece', 'ivory coast', 'japan'],
            'D': ['uruguay', 'costa rica', 'england', 'italy'],
            'E': ['switzerland', 'ecuador', 'france', 'honduras'],
            'F': ['argentina', 'bosnia and herzegovina', 'iran', 'nigeria'],
            'G': ['germany', 'portugal', 'ghana', 'united states'],
            'H': ['belgium', 'algeria', 'russia', 'south korea']
        },
        'actual_group_winners': [
            'brazil', 'netherlands', 'colombia', 'costa rica', 'france', 'argentina', 'germany', 'belgium'
        ],
        'actual_group_runners': [
            'mexico', 'chile', 'greece', 'uruguay', 'switzerland', 'nigeria', 'united states', 'algeria'
        ],
        'actual_r16': [
            'brazil', 'mexico', 'netherlands', 'chile', 'colombia', 'greece', 'costa rica', 'uruguay',
            'france', 'switzerland', 'argentina', 'nigeria', 'germany', 'united states', 'belgium', 'algeria'
        ],
        'actual_qf': [
            'brazil', 'colombia', 'france', 'germany', 'netherlands', 'costa rica', 'argentina', 'belgium'
        ],
        'actual_sf': ['brazil', 'germany', 'netherlands', 'argentina'],
        'actual_final': ['germany', 'argentina']
    }
}


# ==========================================================
# --- TOURNAMENT RUNNERS (32-TEAM & 48-TEAM FAST) ---
# ==========================================================
def sim_32_team_tournament(slug_groups):
    """Simulates a 32-team World Cup (2014–2022) and returns stage qualifiers + exact final."""
    group_winners = {}
    group_runners = {}

    for grp, teams in slug_groups.items():
        table = {t: {'p': 0, 'gd': 0, 'gf': 0} for t in teams}
        teams_shuffled = teams.copy()
        np.random.shuffle(teams_shuffled)

        for i in range(len(teams_shuffled)):
            for j in range(i + 1, len(teams_shuffled)):
                t1, t2 = teams_shuffled[i], teams_shuffled[j]
                _, g1, g2 = sim.sim_match(t1, t2, knockout=False)
                table[t1]['gf'] += g1
                table[t2]['gf'] += g2
                table[t1]['gd'] += (g1 - g2)
                table[t2]['gd'] += (g2 - g1)
                if g1 > g2:
                    table[t1]['p'] += 3
                elif g2 > g1:
                    table[t2]['p'] += 3
                else:
                    table[t1]['p'] += 1
                    table[t2]['p'] += 1

        sorted_teams = sorted(
            teams_shuffled,
            key=lambda t: (table[t]['p'], table[t]['gd'], table[t]['gf']),
            reverse=True
        )
        group_winners[grp] = sorted_teams[0]
        group_runners[grp] = sorted_teams[1]

    ro16_matches = [
        (group_winners['A'], group_runners['B']), (group_winners['C'], group_runners['D']),
        (group_winners['E'], group_runners['F']), (group_winners['G'], group_runners['H']),
        (group_winners['B'], group_runners['A']), (group_winners['D'], group_runners['C']),
        (group_winners['F'], group_runners['E']), (group_winners['H'], group_runners['G'])
    ]

    r16_set = set(group_winners.values()).union(set(group_runners.values()))

    def play_ko(t1, t2):
        w, _, _, _ = sim.sim_match(t1, t2, knockout=True)
        return w

    quarters = [play_ko(t1, t2) for t1, t2 in ro16_matches]
    semis = [play_ko(quarters[i], quarters[i + 1]) for i in range(0, len(quarters), 2)]
    finalists = [play_ko(semis[i], semis[i + 1]) for i in range(0, len(semis), 2)]
    champion = play_ko(finalists[0], finalists[1])

    return {
        'grp_1st': set(group_winners.values()),
        'grp_top2': r16_set,
        'r16': r16_set,
        'qf': set(quarters),
        'sf': set(semis),
        'final': set(finalists),
        'win': {champion}
    }, tuple(sorted(finalists))


def sim_48_team_tournament(slug_groups):
    """
    Fast 48-team 2026 simulator using identical FIFA R32_LOOKUP rules as sim.run_simulation,
    without building per-run UI dicts.
    """
    group_results = {}
    third_place = []

    for grp, teams in slug_groups.items():
        teams_shuffled = teams.copy()
        np.random.shuffle(teams_shuffled)
        table = {t: {'p': 0, 'gd': 0, 'gf': 0} for t in teams_shuffled}

        for i in range(4):
            for j in range(i + 1, 4):
                t1, t2 = teams_shuffled[i], teams_shuffled[j]
                _, g1, g2 = sim.sim_match(t1, t2, knockout=False)
                table[t1]['gf'] += g1
                table[t2]['gf'] += g2
                table[t1]['gd'] += (g1 - g2)
                table[t2]['gd'] += (g2 - g1)
                if g1 > g2:
                    table[t1]['p'] += 3
                elif g2 > g1:
                    table[t2]['p'] += 3
                else:
                    table[t1]['p'] += 1
                    table[t2]['p'] += 1

        sorted_teams = sorted(
            teams_shuffled,
            key=lambda t: (table[t]['p'], table[t]['gd'], table[t]['gf'], -sim.TEAM_STATS.get(t, {}).get('fifa_rank', 999)),
            reverse=True
        )
        group_results[grp] = sorted_teams
        third_place.append((sorted_teams[2], grp, table[sorted_teams[2]]))

    best_3rds = sorted(
        third_place,
        key=lambda x: (x[2]['p'], x[2]['gd'], x[2]['gf'], -sim.TEAM_STATS.get(x[0], {}).get('fifa_rank', 999)),
        reverse=True
    )[:8]

    third_map = {grp: team for team, grp, _ in best_3rds}
    lookup_key = "".join(sorted(third_map.keys()))

    t3 = {}
    if lookup_key in sim.R32_LOOKUP:
        fallback_t = next(iter(third_map.values()))
        for w_slot, target_grp in sim.R32_LOOKUP[lookup_key].items():
            t3[w_slot] = third_map.get(target_grp, fallback_t)
    else:
        vals = list(third_map.values())
        for i, w_slot in enumerate(['A', 'B', 'D', 'E', 'G', 'I', 'K', 'L']):
            t3[w_slot] = vals[i]

    g = group_results
    r32_matches = [
        (g['E'][0], t3['E']), (g['I'][0], t3['I']), (g['A'][1], g['B'][1]), (g['F'][0], g['C'][1]),
        (g['K'][1], g['L'][1]), (g['H'][0], g['J'][1]), (g['D'][0], t3['D']), (g['G'][0], t3['G']),
        (g['C'][0], g['F'][1]), (g['E'][1], g['I'][1]), (g['A'][0], t3['A']), (g['L'][0], t3['L']),
        (g['J'][0], g['H'][1]), (g['D'][1], g['G'][1]), (g['B'][0], t3['B']), (g['K'][0], t3['K'])
    ]

    def play_ko(t1, t2):
        w, _, _, _ = sim.sim_match(t1, t2, knockout=True)
        return w

    r16 = [play_ko(t1, t2) for t1, t2 in r32_matches]
    qf = [play_ko(r16[i], r16[i + 1]) for i in range(0, 16, 2)]
    sf = [play_ko(qf[i], qf[i + 1]) for i in range(0, 8, 2)]
    finalists = [play_ko(sf[i], sf[i + 1]) for i in range(0, 4, 2)]
    champion = play_ko(finalists[0], finalists[1])

    grp_1st = {teams[0] for teams in g.values()}
    grp_top2 = grp_1st.union({teams[1] for teams in g.values()})
    r32_set = grp_top2.union(set(third_map.values()))

    return {
        'grp_1st': grp_1st,
        'grp_top2': grp_top2,
        'r32': r32_set,
        'r16': set(r16),
        'qf': set(qf),
        'sf': set(sf),
        'final': set(finalists),
        'win': {champion}
    }, tuple(sorted(finalists))


# ==========================================================
# --- STATISTICAL SCORING & CALIBRATION ENGINE ---
# ==========================================================
def compute_ece(pairs, n_bins=10):
    """Expected Calibration Error (weighted average |pred - actual| across bins, in %)."""
    if not pairs:
        return 0.0
    n = len(pairs)
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        bucket = [p for p in pairs if (lo <= p[0] < hi) or (i == n_bins - 1 and p[0] == 1.0)]
        if bucket:
            avg_p = sum(b[0] for b in bucket) / len(bucket)
            avg_y = sum(b[1] for b in bucket) / len(bucket)
            ece += (len(bucket) / n) * abs(avg_p - avg_y)
    return ece * 100.0


def evaluate_backtest(counts, final_pairs, sim_count, t_data, pure_elos, active_elos):
    """
    Computes Brier Score, BSS, Log Loss, ECE, Sharpness, Bracket Challenge Score,
    Group-by-Group Audit, Exact Final Matchup Odds, and Surprise Deltas.
    """
    is_48 = (t_data['format'] == 48)
    slug_groups = {grp: [sim.get_slug(t) for t in teams] for grp, teams in t_data['groups'].items()}
    all_teams = [t for teams in slug_groups.values() for t in teams]
    n_teams = len(all_teams)

    def slug_set(lst):
        return {sim.get_slug(x) for x in lst}

    actual_sets = {
        'grp_1st': slug_set(t_data['actual_group_winners']),
        'r16': slug_set(t_data['actual_r16']),
        'qf': slug_set(t_data['actual_qf']),
        'sf': slug_set(t_data['actual_sf']),
        'final': slug_set(t_data['actual_final']),
        'win': {sim.get_slug(t_data['real_winner'])}
    }
    if is_48:
        actual_sets['r32'] = slug_set(t_data['actual_r32'])

    stages_order = (
        [('grp_1st', 'Group 1st', 12), ('r32', 'Round of 32', 32), ('r16', 'Round of 16', 16),
         ('qf', 'Quarter-Finals', 8), ('sf', 'Semi-Finals', 4), ('final', 'Final', 2), ('win', 'Champion', 1)]
        if is_48 else
        [('grp_1st', 'Group 1st', 8), ('r16', 'Round of 16', 16), ('qf', 'Quarter-Finals', 8),
         ('sf', 'Semi-Finals', 4), ('final', 'Final', 2), ('win', 'Champion', 1)]
    )

    eps = max(1e-4, 0.5 / sim_count)
    stage_metrics = []
    calibration_pairs = []

    # ESPN-style Bracket Challenge Points per correct pick
    bracket_weights = (
        {'r32': 10, 'r16': 20, 'qf': 40, 'sf': 80, 'final': 160, 'win': 320}
        if is_48 else
        {'r16': 10, 'qf': 20, 'sf': 40, 'final': 80, 'win': 160}
    )
    bracket_score = 0
    bracket_max = 0
    bracket_random_exp = 0.0

    for key, label, k_slots in stages_order:
        act = actual_sets[key]
        base_p = k_slots / n_teams
        bs_sum = ll_sum = bs_base_sum = ll_base_sum = 0.0

        team_probs = []
        for t in all_teams:
            p = counts[t][key] / sim_count
            y = 1.0 if t in act else 0.0
            team_probs.append((t, p, y))

            p_safe = min(1.0 - eps, max(eps, p))
            bs_sum += (p - y) ** 2
            ll_sum += -(y * math.log(p_safe) + (1.0 - y) * math.log(1.0 - p_safe))
            bs_base_sum += (base_p - y) ** 2
            ll_base_sum += -(y * math.log(base_p) + (1.0 - y) * math.log(1.0 - base_p))
            calibration_pairs.append((p, y))

        brier = bs_sum / n_teams
        brier_base = bs_base_sum / n_teams
        bss = (1.0 - (brier / brier_base)) * 100.0 if brier_base > 0 else 0.0
        ll = ll_sum / n_teams
        ll_base = ll_base_sum / n_teams

        if key == 'grp_1st':
            top_k_pred = {max(g_teams, key=lambda t: counts[t]['grp_1st']) for g_teams in slug_groups.values()}
        else:
            top_k_pred = {x[0] for x in sorted(team_probs, key=lambda x: x[1], reverse=True)[:k_slots]}
        hits = len(top_k_pred.intersection(act))

        if key in bracket_weights:
            w_pts = bracket_weights[key]
            bracket_score += hits * w_pts
            bracket_max += k_slots * w_pts
            bracket_random_exp += (k_slots * base_p) * w_pts

        stage_metrics.append({
            'key': key,
            'label': label,
            'k': k_slots,
            'hits': hits,
            'hit_pct': (hits / k_slots) * 100.0,
            'brier': brier,
            'brier_base': brier_base,
            'bss': bss,
            'log_loss': ll,
            'log_loss_base': ll_base
        })

    avg_bss = float(np.mean([m['bss'] for m in stage_metrics]))
    avg_brier = float(np.mean([m['brier'] for m in stage_metrics]))
    avg_ll = float(np.mean([m['log_loss'] for m in stage_metrics]))
    avg_ll_base = float(np.mean([m['log_loss_base'] for m in stage_metrics]))
    ece = compute_ece(calibration_pairs, n_bins=10)
    sharpness = float(np.mean([abs(p - 0.5) * 200.0 for p, _ in calibration_pairs]))

    win_slug = sim.get_slug(t_data['real_winner'])
    run_slug = sim.get_slug(t_data['real_runner_up'])
    third_slug = sim.get_slug(t_data['real_third'])
    fourth_slug = sim.get_slug(t_data['real_fourth'])

    sorted_win = sorted(all_teams, key=lambda t: counts[t]['win'], reverse=True)
    winner_rank = sorted_win.index(win_slug) + 1 if win_slug in sorted_win else n_teams
    winner_prob = (counts[win_slug]['win'] / sim_count) * 100.0
    runner_final_prob = (counts[run_slug]['final'] / sim_count) * 100.0

    # Exact Final Matchup Probability & Rank
    actual_final_pair = tuple(sorted([win_slug, run_slug]))
    sorted_finals = sorted(final_pairs.items(), key=lambda x: x[1], reverse=True)
    exact_final_prob = (final_pairs.get(actual_final_pair, 0) / sim_count) * 100.0
    final_keys = [k for k, _ in sorted_finals]
    exact_final_rank = (final_keys.index(actual_final_pair) + 1) if actual_final_pair in final_keys else len(final_keys) + 1
    top_pred_final = sorted_finals[0] if sorted_finals else (actual_final_pair, 0)

    # Group-by-Group Audit
    group_audit = []
    grp_letters = sorted(slug_groups.keys())
    act_winners_list = [sim.get_slug(x) for x in t_data['actual_group_winners']]
    act_runners_list = [sim.get_slug(x) for x in t_data.get('actual_group_runners', [])]
    grp_winner_hits = 0
    grp_top2_hits = 0

    for idx, grp in enumerate(grp_letters):
        g_teams = slug_groups[grp]
        pred_1st = max(g_teams, key=lambda t: counts[t]['grp_1st'])
        pred_top2 = sorted(g_teams, key=lambda t: counts[t]['grp_top2'], reverse=True)[:2]

        act_1st = act_winners_list[idx] if idx < len(act_winners_list) else ''
        act_2nd = act_runners_list[idx] if idx < len(act_runners_list) else ''
        act_top2 = {x for x in [act_1st, act_2nd] if x}

        hit_1st = (pred_1st == act_1st)
        hit_top2_cnt = len(set(pred_top2).intersection(act_top2))
        if hit_1st:
            grp_winner_hits += 1
        grp_top2_hits += hit_top2_cnt

        group_audit.append({
            'group': grp,
            'pred_1st': sim.PRETTY_NAMES.get(pred_1st, pred_1st.title()),
            'pred_1st_prob': (counts[pred_1st]['grp_1st'] / sim_count) * 100.0,
            'pred_2nd': sim.PRETTY_NAMES.get(pred_top2[1], pred_top2[1].title()),
            'act_1st': sim.PRETTY_NAMES.get(act_1st, act_1st.title()),
            'act_2nd': sim.PRETTY_NAMES.get(act_2nd, act_2nd.title()),
            'hit_1st': hit_1st,
            'hit_top2_cnt': hit_top2_cnt
        })

    # Letter Grade
    if avg_bss >= 30 and winner_rank <= 3:
        grade = "A+"
    elif avg_bss >= 22 and winner_rank <= 5:
        grade = "A"
    elif avg_bss >= 14:
        grade = "B"
    elif avg_bss >= 5:
        grade = "C"
    else:
        grade = "D"

    # Team-by-Team Expected vs. Actual Progression
    ko_keys = ['r32', 'r16', 'qf', 'sf', 'final', 'win'] if is_48 else ['r16', 'qf', 'sf', 'final', 'win']
    team_rows = []

    for t in all_teams:
        if t == win_slug:
            act_label, act_col, act_order = '🥇 Champion', '#f59e0b', 1
        elif t == run_slug:
            act_label, act_col, act_order = '🥈 Runner-up', '#94a3b8', 2
        elif t == third_slug:
            act_label, act_col, act_order = '🥉 3rd Place', '#b45309', 3
        elif t == fourth_slug:
            act_label, act_col, act_order = '4th Place', '#64748b', 4
        elif t in actual_sets['qf']:
            act_label, act_col, act_order = 'Quarter-Finals', '#3b82f6', 5
        elif t in actual_sets['r16']:
            act_label, act_col, act_order = 'Round of 16', '#8b5cf6', 6
        elif is_48 and t in actual_sets['r32']:
            act_label, act_col, act_order = 'Round of 32', '#10b981', 7
        else:
            act_label, act_col, act_order = 'Group Stage', '#ef4444', 8

        actual_rounds = sum(1.0 for k in ko_keys if t in actual_sets[k])
        expected_rounds = sum(counts[t][k] / sim_count for k in ko_keys)
        delta = actual_rounds - expected_rounds

        team_rows.append({
            'slug': t,
            'name': sim.PRETTY_NAMES.get(t, t.title()),
            'pure_elo': int(round(pure_elos.get(t, 1200))),
            'active_elo': int(round(active_elos.get(t, 1200))),
            'act_label': act_label,
            'act_col': act_col,
            'act_order': act_order,
            'actual_rounds': actual_rounds,
            'expected_rounds': expected_rounds,
            'delta': delta,
            'grp_1st': (counts[t]['grp_1st'] / sim_count) * 100.0,
            'r32': (counts[t].get('r32', 0) / sim_count) * 100.0,
            'r16': (counts[t]['r16'] / sim_count) * 100.0,
            'qf': (counts[t]['qf'] / sim_count) * 100.0,
            'sf': (counts[t]['sf'] / sim_count) * 100.0,
            'final': (counts[t]['final'] / sim_count) * 100.0,
            'win': (counts[t]['win'] / sim_count) * 100.0
        })

    team_rows.sort(key=lambda r: (r['act_order'], -r['win'], -r['expected_rounds']))
    top_contenders = set(sorted_win[:6])
    cinderella_pool = [r for r in team_rows if r['slug'] not in top_contenders and r['actual_rounds'] >= 1]
    top_surprises = sorted(cinderella_pool, key=lambda r: r['delta'], reverse=True)[:5]
    top_flops = sorted(team_rows, key=lambda r: r['delta'])[:5]

    return {
        'stage_metrics': stage_metrics,
        'avg_bss': avg_bss,
        'avg_brier': avg_brier,
        'avg_ll': avg_ll,
        'avg_ll_base': avg_ll_base,
        'ece': ece,
        'sharpness': sharpness,
        'bracket_score': bracket_score,
        'bracket_max': bracket_max,
        'bracket_random_exp': bracket_random_exp,
        'winner_rank': winner_rank,
        'winner_prob': winner_prob,
        'runner_final_prob': runner_final_prob,
        'exact_final_prob': exact_final_prob,
        'exact_final_rank': exact_final_rank,
        'top_pred_final_names': f"{sim.PRETTY_NAMES.get(top_pred_final[0][0], top_pred_final[0][0].title())} vs. {sim.PRETTY_NAMES.get(top_pred_final[0][1], top_pred_final[0][1].title())}",
        'top_pred_final_prob': (top_pred_final[1] / sim_count) * 100.0,
        'group_audit': group_audit,
        'grp_winner_hits': grp_winner_hits,
        'grp_top2_hits': grp_top2_hits,
        'n_groups': len(grp_letters),
        'top_fav': sim.PRETTY_NAMES.get(sorted_win[0], sorted_win[0].title()),
        'top_fav_prob': (counts[sorted_win[0]]['win'] / sim_count) * 100.0,
        'grade': grade,
        'calibration_pairs': calibration_pairs,
        'team_rows': team_rows,
        'top_surprises': top_surprises,
        'top_flops': top_flops,
        'sorted_win': [(sim.PRETTY_NAMES.get(t, t.title()), (counts[t]['win'] / sim_count) * 100.0, t) for t in sorted_win[:8]]
    }


def build_actual_depth_map(t_data):
    """Maps every team slug to its exact actual tournament depth (used to resolve KO shootouts cleanly)."""
    depth = {}
    is_48 = (t_data['format'] == 48)
    for grp in t_data['groups'].values():
        for t in grp:
            depth[sim.get_slug(t)] = 0
    if is_48:
        for t in t_data['actual_r32']:
            depth[sim.get_slug(t)] = 40
    for t in t_data['actual_r16']:
        depth[sim.get_slug(t)] = 50
    for t in t_data['actual_qf']:
        depth[sim.get_slug(t)] = 60
    for t in t_data['actual_sf']:
        depth[sim.get_slug(t)] = 70
    depth[sim.get_slug(t_data['real_third'])] = 80
    depth[sim.get_slug(t_data['real_runner_up'])] = 90
    depth[sim.get_slug(t_data['real_winner'])] = 100
    return depth


def run_match_replay_audit(actual_wc_matches, t_data, reps=2000):
    """
    Vectorized Match-by-Match Replay Audit.
    Properly separates Group Stage (1X2, RPS, Brier, Log Loss) from Knockout Stage (Advance %, Brier, LL),
    plus Over 2.5, BTTS, Expected Goals, and full match-by-match ledger.
    """
    if actual_wc_matches is None or len(actual_wc_matches) == 0:
        return None

    n = len(actual_wc_matches)
    n_group_expected = 72 if t_data['format'] == 48 else 48
    depth_map = build_actual_depth_map(t_data)

    grp_cnt = 0
    grp_1x2_hits = 0
    grp_rps_sum = 0.0
    grp_brier_sum = 0.0
    grp_ll_sum = 0.0

    ko_cnt = 0
    ko_adv_hits = 0
    ko_brier_sum = 0.0
    ko_ll_sum = 0.0

    all_1x2_hits = 0
    all_rps_sum = 0.0
    all_brier_sum = 0.0
    all_ll_sum = 0.0

    over25_hits = 0
    btts_hits = 0
    pred_goals_total = 0.0
    act_goals_total = 0.0
    gd_abs_err_sum = 0.0

    ledger = []
    eps = 1.0 / (reps + 2.0)

    for idx, (dt, h, a, hs, as_) in enumerate(zip(
        actual_wc_matches['date'],
        actual_wc_matches['home_team'], actual_wc_matches['away_team'],
        actual_wc_matches['home_score'], actual_wc_matches['away_score']
    )):
        is_ko = (idx >= n_group_expected)
        dist = sim.predict_match_distribution(h, a, knockout=is_ko, reps=reps)

        p_h, p_d, p_a = dist['p_h'], dist['p_d'], dist['p_a']
        y_h = 1.0 if hs > as_ else 0.0
        y_d = 1.0 if hs == as_ else 0.0
        y_a = 1.0 if as_ > hs else 0.0

        # 3-way metrics (90/120-min scoreline direction)
        rps = 0.5 * ((p_h - y_h) ** 2 + (p_a - y_a) ** 2)
        brier_3 = (p_h - y_h) ** 2 + (p_d - y_d) ** 2 + (p_a - y_a) ** 2
        p_act_3 = p_h if y_h else (p_d if y_d else p_a)
        ll_3 = -math.log(max(eps, p_act_3))

        pred_dir = max([(p_h, 'H'), (p_d, 'D'), (p_a, 'A')], key=lambda x: x[0])[1]
        act_dir = 'H' if hs > as_ else ('A' if as_ > hs else 'D')
        hit_1x2 = (pred_dir == act_dir)

        all_1x2_hits += int(hit_1x2)
        all_rps_sum += rps
        all_brier_sum += brier_3
        all_ll_sum += ll_3

        # Goal & Market metrics
        pred_hg, pred_ag = dist['exp_g1'], dist['exp_g2']
        pred_goals_total += (pred_hg + pred_ag)
        act_goals_total += (hs + as_)
        gd_abs_err_sum += abs((pred_hg - pred_ag) - (hs - as_))

        act_over25 = (hs + as_) >= 3
        act_btts = (hs > 0) and (as_ > 0)
        if (dist['p_over25'] >= 0.5) == act_over25:
            over25_hits += 1
        if (dist['p_btts'] >= 0.5) == act_btts:
            btts_hits += 1

        h_name = sim.PRETTY_NAMES.get(h, h.title())
        a_name = sim.PRETTY_NAMES.get(a, a.title())
        dt_str = str(dt)[:10]

        if not is_ko:
            grp_cnt += 1
            grp_1x2_hits += int(hit_1x2)
            grp_rps_sum += rps
            grp_brier_sum += brier_3
            grp_ll_sum += ll_3

            prob_actual = p_act_3 * 100.0
            surprise_ll = ll_3
            is_upset = (prob_actual < 22.0)
            is_hit = hit_1x2 and (prob_actual >= 42.0)
            score_disp = f"{hs} – {as_}"
            adv_note = ""
        else:
            ko_cnt += 1
            if hs > as_:
                ko_winner = h
                pk_suffix = ""
            elif as_ > hs:
                ko_winner = a
                pk_suffix = ""
            else:
                ko_winner = h if depth_map.get(h, 0) >= depth_map.get(a, 0) else a
                pk_suffix = " (P)"

            p_adv_win = dist['p_adv_h'] if ko_winner == h else dist['p_adv_a']
            y_adv_h = 1.0 if ko_winner == h else 0.0
            hit_adv = (dist['p_adv_h'] >= 0.5 and ko_winner == h) or (dist['p_adv_a'] > 0.5 and ko_winner == a)

            ko_adv_hits += int(hit_adv)
            ko_brier_sum += (dist['p_adv_h'] - y_adv_h) ** 2
            ko_ll = -math.log(max(eps, p_adv_win))
            ko_ll_sum += ko_ll

            prob_actual = p_adv_win * 100.0
            surprise_ll = ko_ll
            is_upset = (prob_actual < 32.0)
            is_hit = hit_adv and (prob_actual >= 58.0)
            score_disp = f"{hs} – {as_}{pk_suffix}"
            adv_note = sim.PRETTY_NAMES.get(ko_winner, ko_winner.title())

        ledger.append({
            'date': dt_str,
            'stage': 'ko' if is_ko else 'group',
            'stage_label': 'Knockout' if is_ko else 'Group',
            'home': h_name,
            'away': a_name,
            'score': score_disp,
            'xg': f"{pred_hg:.2f} – {pred_ag:.2f}",
            'p_h': p_h * 100.0,
            'p_d': p_d * 100.0,
            'p_a': p_a * 100.0,
            'p_adv_h': dist['p_adv_h'] * 100.0,
            'p_adv_a': dist['p_adv_a'] * 100.0,
            'adv_winner': adv_note,
            'pred_prob': prob_actual,
            'rps': rps,
            'll': surprise_ll,
            'tag': 'upset' if is_upset else ('hit' if is_hit else 'neutral'),
            'hit': hit_1x2 if not is_ko else hit_adv
        })

    top_upsets = sorted(ledger, key=lambda x: x['ll'], reverse=True)[:5]

    return {
        'matches': n,
        'grp_matches': grp_cnt,
        'ko_matches': ko_cnt,
        'acc_1x2': (all_1x2_hits / n) * 100.0,
        'grp_acc_1x2': (grp_1x2_hits / grp_cnt * 100.0) if grp_cnt else 0.0,
        'grp_rps': (grp_rps_sum / grp_cnt) if grp_cnt else (all_rps_sum / n),
        'all_rps': all_rps_sum / n,
        'brier_3way': (grp_brier_sum / grp_cnt) if grp_cnt else (all_brier_sum / n),
        'll_3way': (grp_ll_sum / grp_cnt) if grp_cnt else (all_ll_sum / n),
        'ko_acc': (ko_adv_hits / ko_cnt * 100.0) if ko_cnt else 0.0,
        'ko_brier': (ko_brier_sum / ko_cnt) if ko_cnt else 0.0,
        'ko_ll': (ko_ll_sum / ko_cnt) if ko_cnt else 0.0,
        'over25_acc': (over25_hits / n) * 100.0,
        'btts_acc': (btts_hits / n) * 100.0,
        'pred_gpg': pred_goals_total / n,
        'act_gpg': act_goals_total / n,
        'gd_mae': gd_abs_err_sum / n,
        'top_upsets': top_upsets,
        'ledger': ledger
    }


async def execute_single_model_backtest(t_data, sim_count, elo_weight_override, prog_bar, prog_offset=0.0, prog_span=100.0):
    """Builds a leak-free historical snapshot, runs N simulations, and evaluates accuracy."""
    hist_stats, hist_precompute, actual_wc_matches = sim.build_historical_snapshot(
        t_data['cutoff_date'],
        elo_weight_override=elo_weight_override
    )

    sim.TEAM_STATS.clear()
    sim.TEAM_STATS.update(hist_stats)
    sim.TEAM_PRECOMPUTE.clear()
    sim.TEAM_PRECOMPUTE.update(hist_precompute)

    is_48 = (t_data['format'] == 48)
    slug_groups = {grp: [sim.get_slug(t) for t in teams] for grp, teams in t_data['groups'].items()}
    all_teams = [t for teams in slug_groups.values() for t in teams]
    stage_keys = (
        ['grp_1st', 'grp_top2', 'r32', 'r16', 'qf', 'sf', 'final', 'win']
        if is_48 else
        ['grp_1st', 'grp_top2', 'r16', 'qf', 'sf', 'final', 'win']
    )

    counts = {t: {k: 0 for k in stage_keys} for t in all_teams}
    final_pairs = {}

    step_yield = max(1, sim_count // 35)
    for i in range(sim_count):
        res_sets, f_pair = sim_48_team_tournament(slug_groups) if is_48 else sim_32_team_tournament(slug_groups)
        final_pairs[f_pair] = final_pairs.get(f_pair, 0) + 1
        for k, team_set in res_sets.items():
            for t in team_set:
                if t in counts:
                    counts[t][k] += 1

        if i % step_yield == 0:
            if prog_bar:
                pct = prog_offset + ((i / sim_count) * prog_span)
                prog_bar.style.width = f"{min(100, int(pct))}%"
            await asyncio.sleep(0)

    pure_elos = {t: hist_stats.get(t, {}).get('elo', 1200) for t in all_teams}
    active_elos = {t: hist_precompute.get(t, {}).get('elo', 1200) for t in all_teams}
    eval_res = evaluate_backtest(counts, final_pairs, sim_count, t_data, pure_elos, active_elos)
    replay_res = run_match_replay_audit(actual_wc_matches, t_data, reps=2000)
    return eval_res, replay_res


# ==========================================================
# --- CHARTS (FAN SUMMARY, ANALYST DEEP DIVE, ALL-ERAS) ---
# ==========================================================
def _chart_theme():
    is_dark = js.document.documentElement.classList.contains("dark-mode")
    return (
        "#e2e8f0" if is_dark else "#334155",
        "#94a3b8" if is_dark else "#64748b",
        "#334155" if is_dark else "#cbd5e1"
    )


def render_summary_charts(primary_res, t_data, compare_res=None, primary_label="Active Model", compare_label="Pure Elo"):
    """Panel 1: Top 8 Contenders Win Odds | Panel 2: Expected vs. Actual Knockout Run Scatter."""
    text_col, sub_col, grid_col = _chart_theme()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.7), dpi=100)
    fig.patch.set_alpha(0.0)
    ax1.patch.set_alpha(0.0)
    ax2.patch.set_alpha(0.0)

    win_slug = sim.get_slug(t_data['real_winner'])
    run_slug = sim.get_slug(t_data['real_runner_up'])

    # --- Panel 1: Top Contenders ---
    top_data = primary_res['sorted_win'][:7]
    names = [x[0] for x in top_data]
    probs_a = [x[1] for x in top_data]
    slugs = [x[2] for x in top_data]
    x = np.arange(len(names))

    if compare_res is not None:
        comp_map = {r['slug']: r['win'] for r in compare_res['team_rows']}
        probs_b = [comp_map.get(s, 0.0) for s in slugs]
        w = 0.37
        b1 = ax1.bar(x - w / 2, probs_a, width=w, color='#3b82f6', label=primary_label, alpha=0.92)
        b2 = ax1.bar(x + w / 2, probs_b, width=w, color='#8b5cf6', label=compare_label, alpha=0.82)
        for b in b1:
            h = b.get_height()
            ax1.text(b.get_x() + b.get_width() / 2., h + 0.25, f'{h:.1f}%', ha='center', va='bottom', fontsize=7.8, fontweight='bold', color=text_col)
        for b in b2:
            h = b.get_height()
            ax1.text(b.get_x() + b.get_width() / 2., h + 0.25, f'{h:.1f}%', ha='center', va='bottom', fontsize=7.5, color=sub_col)
        ax1.legend(frameon=False, labelcolor=text_col, fontsize=8.5)
    else:
        colors = ['#10b981' if s == win_slug else ('#f59e0b' if s == run_slug else '#3b82f6') for s in slugs]
        bars = ax1.bar(x, probs_a, color=colors, width=0.58, alpha=0.92)
        for b in bars:
            h = b.get_height()
            ax1.text(b.get_x() + b.get_width() / 2., h + 0.25, f'{h:.1f}%', ha='center', va='bottom', fontsize=8.5, fontweight='bold', color=text_col)

    ax1.set_xticks(x)
    ax1.set_xticklabels(names, rotation=20, ha='right', fontsize=8.5, color=text_col)
    ax1.set_ylabel("Title Probability (%)", color=sub_col, fontweight='bold')
    ax1.set_title(f"Top Contenders — {t_data['name']} (Green = Winner)", color=text_col, fontweight='bold', pad=10)
    ax1.spines['top'].set_visible(False)
    ax1.spines['right'].set_visible(False)
    ax1.spines['left'].set_color(grid_col)
    ax1.spines['bottom'].set_color(grid_col)
    ax1.tick_params(colors=sub_col)
    ax1.grid(axis='y', linestyle='--', alpha=0.35, color=grid_col)

    # --- Panel 2: Expected vs Actual Knockout Depth (Surprise Plot) ---
    max_r = 6 if t_data['format'] == 48 else 5
    ax2.plot([0, max_r], [0, max_r], linestyle='--', color=sub_col, alpha=0.65, linewidth=1.4, label='Expected = Actual')

    rows = primary_res['team_rows']
    xs = [r['expected_rounds'] for r in rows]
    ys = [r['actual_rounds'] for r in rows]
    cols = ['#10b981' if r['delta'] > 0.65 else ('#ef4444' if r['delta'] < -0.65 else '#3b82f6') for r in rows]
    ax2.scatter(xs, ys, c=cols, s=52, alpha=0.88, edgecolors='white', linewidth=0.7, zorder=4)

    # Label top 4 overperformers, top 4 underperformers, plus champion
    highlight = set(r['slug'] for r in primary_res['top_surprises'][:4] + primary_res['top_flops'][:4])
    highlight.add(win_slug)
    for r in rows:
        if r['slug'] in highlight:
            dy = 0.14 if r['delta'] >= 0 else -0.24
            ax2.annotate(
                r['name'], (r['expected_rounds'], r['actual_rounds']),
                xytext=(4, 5 if dy > 0 else -11), textcoords='offset points',
                fontsize=7.8, fontweight='bold', color=text_col
            )

    ax2.set_xlim(-0.2, max_r + 0.35)
    ax2.set_ylim(-0.35, max_r + 0.45)
    ax2.set_xlabel("Expected Knockout Rounds (Model)", color=sub_col, fontweight='bold')
    ax2.set_ylabel("Actual Knockout Rounds Reached", color=sub_col, fontweight='bold')
    ax2.set_title("Cinderellas (Above Line) vs. Flops (Below Line)", color=text_col, fontweight='bold', pad=10)
    ax2.spines['top'].set_visible(False)
    ax2.spines['right'].set_visible(False)
    ax2.spines['left'].set_color(grid_col)
    ax2.spines['bottom'].set_color(grid_col)
    ax2.tick_params(colors=sub_col)
    ax2.grid(True, linestyle=':', alpha=0.35, color=grid_col)
    ax2.legend(frameon=False, labelcolor=text_col, fontsize=8.5, loc='upper left')

    fig.tight_layout()
    display(fig, target="validation-charts-summary")
    plt.close(fig)


def render_analyst_charts(primary_res, t_data, compare_res=None, primary_label="Active Model", compare_label="Pure Elo"):
    """Panel 1: Reliability / Calibration Curve (with ECE) | Panel 2: Stage-by-Stage Brier Skill Score."""
    text_col, sub_col, grid_col = _chart_theme()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.7), dpi=100)
    fig.patch.set_alpha(0.0)
    ax1.patch.set_alpha(0.0)
    ax2.patch.set_alpha(0.0)

    # --- Panel 1: Calibration Curve ---
    def calc_bins(pairs, n_bins=8):
        edges = np.linspace(0.0, 1.0, n_bins + 1)
        xs, ys, sizes = [], [], []
        for i in range(n_bins):
            lo, hi = edges[i], edges[i + 1]
            bucket = [p for p in pairs if (lo <= p[0] < hi) or (i == n_bins - 1 and p[0] == 1.0)]
            if bucket:
                xs.append(np.mean([b[0] for b in bucket]) * 100.0)
                ys.append(np.mean([b[1] for b in bucket]) * 100.0)
                sizes.append(min(220, max(35, len(bucket) * 4)))
        return xs, ys, sizes

    ax1.plot([0, 100], [0, 100], linestyle='--', color=sub_col, alpha=0.7, linewidth=1.4, label='Perfect Calibration')
    cx1, cy1, cs1 = calc_bins(primary_res['calibration_pairs'])
    ax1.plot(cx1, cy1, color='#10b981', linewidth=2.2, label=f"{primary_label} (ECE: {primary_res['ece']:.1f}%)")
    ax1.scatter(cx1, cy1, s=cs1, color='#10b981', edgecolors='white', linewidth=1, zorder=5)

    if compare_res is not None:
        cx2, cy2, cs2 = calc_bins(compare_res['calibration_pairs'])
        ax1.plot(cx2, cy2, color='#8b5cf6', linewidth=2.0, linestyle='-.', label=f"{compare_label} (ECE: {compare_res['ece']:.1f}%)")
        ax1.scatter(cx2, cy2, s=cs2, color='#8b5cf6', alpha=0.8, edgecolors='white', linewidth=1, zorder=4)

    ax1.set_xlim(-3, 103)
    ax1.set_ylim(-3, 103)
    ax1.set_xlabel("Predicted Probability (%)", color=sub_col, fontweight='bold')
    ax1.set_ylabel("Observed Frequency (%)", color=sub_col, fontweight='bold')
    ax1.set_title("Reliability Curve (Closer to Diagonal = Better)", color=text_col, fontweight='bold', pad=10)
    ax1.spines['top'].set_visible(False)
    ax1.spines['right'].set_visible(False)
    ax1.spines['left'].set_color(grid_col)
    ax1.spines['bottom'].set_color(grid_col)
    ax1.tick_params(colors=sub_col)
    ax1.grid(True, linestyle=':', alpha=0.4, color=grid_col)
    ax1.legend(frameon=False, labelcolor=text_col, fontsize=8.3, loc='upper left')

    # --- Panel 2: Stage-by-Stage Brier Skill Score ---
    labels = [m['label'] for m in primary_res['stage_metrics']]
    bss_a = [m['bss'] for m in primary_res['stage_metrics']]
    x = np.arange(len(labels))
    ax2.axhline(0, color=sub_col, linewidth=1, alpha=0.7)

    if compare_res is not None:
        bss_b = [m['bss'] for m in compare_res['stage_metrics']]
        w = 0.37
        ax2.bar(x - w / 2, bss_a, width=w, color='#3b82f6', label=primary_label, alpha=0.92)
        ax2.bar(x + w / 2, bss_b, width=w, color='#8b5cf6', label=compare_label, alpha=0.82)
        ax2.legend(frameon=False, labelcolor=text_col, fontsize=8.5)
    else:
        bar_cols = ['#10b981' if v >= 20 else ('#3b82f6' if v > 0 else '#ef4444') for v in bss_a]
        bars = ax2.bar(x, bss_a, color=bar_cols, width=0.56, alpha=0.92)
        for b, v in zip(bars, bss_a):
            ax2.text(
                b.get_x() + b.get_width() / 2., v + (1.2 if v >= 0 else -2.8),
                f'{v:+.0f}%', ha='center', va='bottom' if v >= 0 else 'top',
                fontsize=8.2, fontweight='bold', color=text_col
            )

    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, rotation=22, ha='right', fontsize=8.3, color=text_col)
    ax2.set_ylabel("Brier Skill Score (%)", color=sub_col, fontweight='bold')
    ax2.set_title("Skill by Tournament Stage (>0% Beats Random)", color=text_col, fontweight='bold', pad=10)
    ax2.spines['top'].set_visible(False)
    ax2.spines['right'].set_visible(False)
    ax2.spines['left'].set_color(grid_col)
    ax2.spines['bottom'].set_color(grid_col)
    ax2.tick_params(colors=sub_col)
    ax2.grid(axis='y', linestyle='--', alpha=0.35, color=grid_col)

    fig.tight_layout()
    display(fig, target="validation-charts-analyst")
    plt.close(fig)


def render_all_eras_charts(era_results):
    """Cross-Era Consistency Chart across 2014, 2018, 2022, and 2026."""
    text_col, sub_col, grid_col = _chart_theme()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.5), dpi=100)
    fig.patch.set_alpha(0.0)
    ax1.patch.set_alpha(0.0)
    ax2.patch.set_alpha(0.0)

    labels = [r['label'] for r in era_results]
    bss_vals = [r['eval']['avg_bss'] for r in era_results]
    x = np.arange(len(labels))

    bars1 = ax1.bar(x, bss_vals, color=['#10b981' if v >= 20 else '#3b82f6' for v in bss_vals], width=0.52, alpha=0.92)
    ax1.axhline(0, color=sub_col, linewidth=1)
    for b, v in zip(bars1, bss_vals):
        ax1.text(b.get_x() + b.get_width() / 2., v + 0.8, f'{v:+.1f}%', ha='center', va='bottom', fontsize=9, fontweight='bold', color=text_col)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9.5, color=text_col, fontweight='bold')
    ax1.set_ylabel("Avg Brier Skill Score (%)", color=sub_col, fontweight='bold')
    ax1.set_title("Multi-Era Tournament Skill (2014–2026)", color=text_col, fontweight='bold', pad=10)
    ax1.spines['top'].set_visible(False)
    ax1.spines['right'].set_visible(False)
    ax1.spines['left'].set_color(grid_col)
    ax1.spines['bottom'].set_color(grid_col)
    ax1.tick_params(colors=sub_col)
    ax1.grid(axis='y', linestyle='--', alpha=0.35, color=grid_col)

    rps_vals = [r['replay']['grp_rps'] if r['replay'] else 0.0 for r in era_results]
    bars2 = ax2.bar(x, rps_vals, color='#8b5cf6', width=0.52, alpha=0.9)
    ax2.axhline(0.2222, color='#ef4444', linestyle='--', linewidth=1.3, label='Random Baseline (0.222)')
    for b, v in zip(bars2, rps_vals):
        if v > 0:
            ax2.text(b.get_x() + b.get_width() / 2., v + 0.004, f'{v:.3f}', ha='center', va='bottom', fontsize=9, fontweight='bold', color=text_col)
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=9.5, color=text_col, fontweight='bold')
    ax2.set_ylabel("Group Stage RPS (Lower is Better)", color=sub_col, fontweight='bold')
    ax2.set_title("Match-Level Ranked Probability Score by Era", color=text_col, fontweight='bold', pad=10)
    ax2.set_ylim(0, 0.28)
    ax2.spines['top'].set_visible(False)
    ax2.spines['right'].set_visible(False)
    ax2.spines['left'].set_color(grid_col)
    ax2.spines['bottom'].set_color(grid_col)
    ax2.tick_params(colors=sub_col)
    ax2.grid(axis='y', linestyle='--', alpha=0.35, color=grid_col)
    ax2.legend(frameon=False, labelcolor=text_col, fontsize=8.5)

    fig.tight_layout()
    display(fig, target="validation-charts")
    plt.close(fig)


def build_tuning_advice(res, replay_res, compare_res=None, compare_replay=None, blend_pct=57):
    bullets = []

    hi_pairs = [p for p in res['calibration_pairs'] if p[0] >= 0.55]
    if hi_pairs:
        pred_hi = np.mean([p[0] for p in hi_pairs]) * 100.0
        act_hi = np.mean([p[1] for p in hi_pairs]) * 100.0
        gap = pred_hi - act_hi
        if gap > 7.5:
            bullets.append(
                f"<b>⚠️ Slightly Overconfident on Favorites:</b> Predictions ≥55% averaged <b>{pred_hi:.1f}%</b> predicted vs. <b>{act_hi:.1f}%</b> actual (ECE: <b>{res['ece']:.1f}%</b>). "
                f"Consider nudging <b>Knockout Parity</b> or <b>Volatility Scale</b> up (+5% to +10%) in Engine Settings."
            )
        elif gap < -7.5:
            bullets.append(
                f"<b>📉 Slightly Underconfident on Favorites:</b> Predictions ≥55% averaged <b>{pred_hi:.1f}%</b> predicted vs. <b>{act_hi:.1f}%</b> actual (ECE: <b>{res['ece']:.1f}%</b>). "
                f"Try lowering <b>Knockout Parity</b> or <b>Volatility Scale</b> (-5% to -10%) to reduce upset noise."
            )
        else:
            bullets.append(
                f"<b>✅ Well-Calibrated Favorites:</b> High-confidence calls (≥55%) averaged <b>{pred_hi:.1f}%</b> predicted vs. <b>{act_hi:.1f}%</b> actual (gap: {gap:+.1f}%, overall ECE: <b>{res['ece']:.1f}%</b>)."
            )

    if compare_res is not None:
        bss_diff = res['avg_bss'] - compare_res['avg_bss']
        rps_note = ""
        if replay_res and compare_replay:
            rps_diff = compare_replay['grp_rps'] - replay_res['grp_rps']
            rps_note = f" Match-level Group RPS shifted by <b>{-rps_diff:+.4f}</b> ({replay_res['grp_rps']:.4f} vs {compare_replay['grp_rps']:.4f})."
        if bss_diff > 0.5:
            bullets.append(
                f"<b>🏆 Squad Talent Blend Beat Pure Elo:</b> Your {blend_pct}/{100-blend_pct} blend beat Pure Elo by <b>+{bss_diff:.1f}% Brier Skill</b> "
                f"(Log Loss {res['avg_ll']:.3f} vs. {compare_res['avg_ll']:.3f}).{rps_note}"
            )
        elif bss_diff < -0.5:
            bullets.append(
                f"<b>📈 Pure Pre-WC Elo Outperformed Current Blend:</b> Pure Elo beat the {blend_pct}/{100-blend_pct} blend by <b>{abs(bss_diff):.1f}% Brier Skill</b> "
                f"(Log Loss {compare_res['avg_ll']:.3f} vs. {res['avg_ll']:.3f}). Try raising the <b>Engine Blend</b> slider toward 70%–85% Elo.{rps_note}"
            )
        else:
            bullets.append(
                f"<b>⚖️ Dead Heat (Blend vs. Pure Elo):</b> Virtually identical tournament skill (BSS diff: {bss_diff:+.1f}%).{rps_note}"
            )

    if replay_res is not None:
        g_diff = replay_res['pred_gpg'] - replay_res['act_gpg']
        if abs(g_diff) > 0.25:
            cur_scale = sim.ENGINE_SETTINGS.get('goal_scale', 1.0)
            rec_scale = int(round((replay_res['act_gpg'] / max(0.5, replay_res['pred_gpg'])) * cur_scale * 100))
            bullets.append(
                f"<b>⚽ Goal Environment Drift:</b> Predicted <b>{replay_res['pred_gpg']:.2f}</b> goals/match vs. <b>{replay_res['act_gpg']:.2f}</b> actual. "
                f"Setting <b>Goal Environment</b> near <b>{rec_scale}%</b> aligns scoring volume."
            )
        else:
            bullets.append(
                f"<b>⚽ Accurate Goal Environment:</b> Predicted <b>{replay_res['pred_gpg']:.2f}</b> goals/match vs. <b>{replay_res['act_gpg']:.2f}</b> actual (GD MAE: <b>{replay_res['gd_mae']:.2f}</b>)."
            )

        rps_bench = "elite (<0.195)" if replay_res['grp_rps'] < 0.195 else ("strong (<0.210)" if replay_res['grp_rps'] < 0.210 else "room to sharpen")
        bullets.append(
            f"<b>🎯 Match-Level RPS Verdict:</b> Group-stage Ranked Probability Score of <b>{replay_res['grp_rps']:.4f}</b> vs. 0.2222 random baseline — rated <b>{rps_bench}</b>."
        )

    return "".join([f"<li style='margin-bottom:8px;'>{b}</li>" for b in bullets])


def _render_prob_bar_html(m):
    if m['stage'] == 'group':
        return f"""
        <div class="bt-prob-bar" title="Home {m['p_h']:.1f}% | Draw {m['p_d']:.1f}% | Away {m['p_a']:.1f}%">
            <div class="bt-prob-seg" style="width:{m['p_h']:.1f}%; background:#3b82f6;">{f"{m['p_h']:.0f}%" if m['p_h'] >= 18 else ""}</div>
            <div class="bt-prob-seg" style="width:{m['p_d']:.1f}%; background:#64748b;">{f"{m['p_d']:.0f}%" if m['p_d'] >= 18 else ""}</div>
            <div class="bt-prob-seg" style="width:{m['p_a']:.1f}%; background:#f59e0b;">{f"{m['p_a']:.0f}%" if m['p_a'] >= 18 else ""}</div>
        </div>
        """
    return f"""
    <div class="bt-prob-bar" title="{m['home']} Advance {m['p_adv_h']:.1f}% | {m['away']} Advance {m['p_adv_a']:.1f}%">
        <div class="bt-prob-seg" style="width:{m['p_adv_h']:.1f}%; background:#10b981;">{f"{m['p_adv_h']:.0f}%" if m['p_adv_h'] >= 20 else ""}</div>
        <div class="bt-prob-seg" style="width:{m['p_adv_a']:.1f}%; background:#8b5cf6;">{f"{m['p_adv_a']:.0f}%" if m['p_adv_a'] >= 20 else ""}</div>
    </div>
    """


# ==========================================================
# --- MAIN BACKTEST CONTROLLER (SINGLE TOURNAMENT) ---
# ==========================================================
async def run_sim_backtest(event):
    out_div = js.document.getElementById("validation-text")
    chart_div = js.document.getElementById("validation-charts")
    btn = js.document.getElementById("btn-backtest-sim")
    btn_suite = js.document.getElementById("btn-backtest-suite")
    prog_container = js.document.getElementById("sim-progress-container")
    prog_bar = js.document.getElementById("sim-progress-bar")

    try:
        tourney_id = js.document.getElementById("backtest-tourney").value
        sim_count = max(100, min(10000, int(js.document.getElementById("backtest-count").value)))
        mode_el = js.document.getElementById("backtest-mode")
        mode = mode_el.value if mode_el else 'compare'
    except Exception:
        tourney_id, sim_count, mode = '2026', 1000, 'compare'

    t_data = TOURNAMENTS[tourney_id]
    is_48 = (t_data['format'] == 48)
    if tourney_id != '2026':
        mode = 'pure_elo'

    try:
        blend_pct = int(float(js.document.getElementById("slider-elo-weight").value))
    except Exception:
        blend_pct = 57

    if btn:
        btn.disabled = True
        btn.innerHTML = "<span class='loader-circle' style='width:12px; height:12px; border-width:2px; display:inline-block; margin:0 8px -2px 0;'></span> Running..."
    if btn_suite:
        btn_suite.disabled = True

    if chart_div:
        chart_div.innerHTML = ""
        chart_div.style.display = "none"

    out_div.innerHTML = f"<div style='color:var(--accent-blue); font-weight:600;'>Step 1: Building leak-free pre-{t_data['cutoff_date']} snapshot for {t_data['name']}...</div>"
    if prog_container:
        prog_container.style.display = "block"
        prog_bar.style.width = "3%"
    await asyncio.sleep(0.05)

    stats_backup = {t: sim.TEAM_STATS[t].copy() for t in sim.TEAM_STATS}
    precomp_backup = {t: sim.TEAM_PRECOMPUTE[t].copy() for t in sim.TEAM_PRECOMPUTE}

    try:
        compare_res = None
        compare_replay = None

        if mode == 'compare':
            out_div.innerHTML = f"<div style='color:var(--accent-blue); font-weight:600;'>Pass 1/2: Simulating Active Blend ({blend_pct}% Elo / {100-blend_pct}% Talent) × {sim_count:,}...</div>"
            await asyncio.sleep(0.02)
            primary_res, primary_replay = await execute_single_model_backtest(
                t_data, sim_count, elo_weight_override=None, prog_bar=prog_bar, prog_offset=5.0, prog_span=45.0
            )
            out_div.innerHTML = f"<div style='color:var(--accent-blue); font-weight:600;'>Pass 2/2: Simulating Pure Pre-WC Elo (100% Elo) × {sim_count:,}...</div>"
            await asyncio.sleep(0.02)
            compare_res, compare_replay = await execute_single_model_backtest(
                t_data, sim_count, elo_weight_override=1.0, prog_bar=prog_bar, prog_offset=50.0, prog_span=48.0
            )
            primary_label = f"Blend ({blend_pct}/{100-blend_pct})"
            compare_label = "Pure Elo (100/0)"
        elif mode == 'blend':
            out_div.innerHTML = f"<div style='color:var(--accent-blue); font-weight:600;'>Simulating {t_data['name']} ({blend_pct}% Elo / {100-blend_pct}% Talent) × {sim_count:,}...</div>"
            await asyncio.sleep(0.02)
            primary_res, primary_replay = await execute_single_model_backtest(
                t_data, sim_count, elo_weight_override=None, prog_bar=prog_bar, prog_offset=5.0, prog_span=92.0
            )
            primary_label = f"Blend ({blend_pct}/{100-blend_pct})"
            compare_label = ""
        else:
            out_div.innerHTML = f"<div style='color:var(--accent-blue); font-weight:600;'>Simulating {t_data['name']} (Pure Pre-WC Elo) × {sim_count:,}...</div>"
            await asyncio.sleep(0.02)
            primary_res, primary_replay = await execute_single_model_backtest(
                t_data, sim_count, elo_weight_override=1.0, prog_bar=prog_bar, prog_offset=5.0, prog_span=92.0
            )
            primary_label = "Pure Pre-WC Elo"
            compare_label = ""

        if prog_bar:
            prog_bar.style.width = "100%"
        await asyncio.sleep(0.03)

        win_name = sim.PRETTY_NAMES.get(sim.get_slug(t_data['real_winner']), t_data['real_winner'].title())
        run_name = sim.PRETTY_NAMES.get(sim.get_slug(t_data['real_runner_up']), t_data['real_runner_up'].title())
        grade_col = "#10b981" if primary_res['grade'].startswith("A") else ("#3b82f6" if primary_res['grade'] == "B" else "#f59e0b")

        # --- HERO KPI STRIP (ALWAYS VISIBLE) ---
        replay_kpi = (
            f"""
            <div class="stat-pill" style="border-top:4px solid #10b981;">
                <div class="stat-pill-title"><span class="ci-value" data-ci="Ranked Probability Score on actual Group matches (0 = perfect, 0.222 = random)">Match RPS / 1X2</span></div>
                <div class="stat-pill-value" style="font-size:1.55em; color:#10b981;">{primary_replay['grp_rps']:.3f} <span style="font-size:0.62em; color:var(--text-light);">({primary_replay['grp_acc_1x2']:.0f}%)</span></div>
                <div style="font-size:0.78em; color:var(--text-light); margin-top:4px;">KO Advance Acc: <b>{primary_replay['ko_acc']:.1f}%</b> ({primary_replay['matches']} games)</div>
            </div>
            """
            if primary_replay else
            f"""
            <div class="stat-pill" style="border-top:4px solid #8b5cf6;">
                <div class="stat-pill-title"><span class="ci-value" data-ci="Average Log Loss across all tournament stages (lower is better)">Multi-Stage Log Loss</span></div>
                <div class="stat-pill-value" style="font-size:1.65em; color:#8b5cf6;">{primary_res['avg_ll']:.3f}</div>
                <div style="font-size:0.78em; color:var(--text-light); margin-top:4px;">Random Baseline: <b>{primary_res['avg_ll_base']:.3f}</b></div>
            </div>
            """
        )

        top_kpis = f"""
        <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap:14px; margin-bottom:20px;">
            <div class="stat-pill" style="border-top:4px solid {grade_col};">
                <div class="stat-pill-title">Overall Grade ({primary_label})</div>
                <div class="stat-pill-value" style="font-size:2.0em; color:{grade_col};">{primary_res['grade']}</div>
                <div style="font-size:0.78em; color:var(--text-light); margin-top:4px;"><span class="ci-value" data-ci="Error reduction vs blind random forecast (0% = random, 20%+ = strong, 30%+ = elite)">Brier Skill: <b>{primary_res['avg_bss']:+.1f}%</b></span></div>
            </div>
            <div class="stat-pill" style="border-top:4px solid #3b82f6;">
                <div class="stat-pill-title">Champion Call</div>
                <div class="stat-pill-value" style="font-size:1.65em; color:#3b82f6;">#{primary_res['winner_rank']} <span style="font-size:0.72em;">({primary_res['winner_prob']:.1f}%)</span></div>
                <div style="font-size:0.78em; color:var(--text-light); margin-top:4px;">Actual Winner: <b>{win_name}</b></div>
            </div>
            <div class="stat-pill" style="border-top:4px solid #f59e0b;">
                <div class="stat-pill-title">AI Bracket Challenge</div>
                <div class="stat-pill-value" style="font-size:1.65em; color:#f59e0b;">{primary_res['bracket_score']:,} <span style="font-size:0.62em; color:var(--text-light);">/ {primary_res['bracket_max']:,}</span></div>
                <div style="font-size:0.78em; color:var(--text-light); margin-top:4px;">Random Bracket Avg: <b>{primary_res['bracket_random_exp']:.0f} pts</b></div>
            </div>
            {replay_kpi}
        </div>
        """

        # --- SUB-TAB BAR ---
        replay_tab_badge = f" ({primary_replay['matches']})" if primary_replay else ""
        subtab_bar = f"""
        <div class="sub-tab-container" style="margin-bottom:20px; flex-wrap:wrap;">
            <button class="sub-tab-btn bt-subtab-btn active" data-tab="summary" onclick="switchBacktestSubTab('summary')">🏆 Fan Summary</button>
            <button class="sub-tab-btn bt-subtab-btn" data-tab="analyst" onclick="switchBacktestSubTab('analyst')">🔬 Analyst Deep Dive</button>
            <button class="sub-tab-btn bt-subtab-btn" data-tab="replay" onclick="switchBacktestSubTab('replay')">🎬 Match Replay{replay_tab_badge}</button>
            <button class="sub-tab-btn bt-subtab-btn" data-tab="field" onclick="switchBacktestSubTab('field')">📋 Full Field ({len(primary_res['team_rows'])})</button>
        </div>
        """

        # ==================================================
        # TAB 1: FAN SUMMARY (CASUAL-FRIENDLY)
        # ==================================================
        champ_verdict = (
            f"<b>Nailed it!</b> The engine ranked eventual champion <b>{win_name}</b> as its <b>#1 title favorite</b> ({primary_res['winner_prob']:.1f}%)."
            if primary_res['winner_rank'] == 1 else
            f"The engine ranked eventual champion <b>{win_name}</b> at <b>#{primary_res['winner_rank']}</b> ({primary_res['winner_prob']:.1f}%), behind pre-tournament favorite <b>{primary_res['top_fav']}</b> ({primary_res['top_fav_prob']:.1f}%)."
        )
        final_story = (
            f"The exact <b>{win_name} vs. {run_name}</b> final occurred in <b>{primary_res['exact_final_prob']:.2f}%</b> of simulations "
            f"(the <b>#{primary_res['exact_final_rank']}</b> most likely final matchup; top predicted final was <b>{primary_res['top_pred_final_names']}</b> at {primary_res['top_pred_final_prob']:.2f}%)."
        )
        grp_story = (
            f"In the group stage, the engine called <b>{primary_res['grp_winner_hits']}/{primary_res['n_groups']}</b> group winners "
            f"and <b>{primary_res['grp_top2_hits']}/{primary_res['n_groups']*2}</b> top-two automatic qualifiers."
        )

        # Group-by-Group Visual Grid
        grp_cards = ""
        for g in primary_res['group_audit']:
            icon1 = "✅" if g['hit_1st'] else "❌"
            badge_col = "#10b981" if g['hit_top2_cnt'] == 2 else ("#f59e0b" if g['hit_top2_cnt'] == 1 else "#ef4444")
            grp_cards += f"""
            <div class="bt-group-card">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:6px; border-bottom:1px solid var(--sidebar-border); padding-bottom:4px;">
                    <b style="color:var(--text-main);">Group {g['group']}</b>
                    <span style="font-size:0.8em; font-weight:700; color:{badge_col};">{g['hit_top2_cnt']}/2 Top-2</span>
                </div>
                <div style="margin-bottom:3px;"><span style="color:var(--text-light);">Actual 1st:</span> <b>{g['act_1st']}</b> {icon1}</div>
                <div style="margin-bottom:5px; font-size:0.9em; color:var(--text-light);">Model 1st: {g['pred_1st']} ({g['pred_1st_prob']:.0f}%)</div>
                <div style="font-size:0.88em;"><span style="color:var(--text-light);">Actual 2nd:</span> <b>{g['act_2nd']}</b></div>
            </div>
            """

        def render_delta_list(rows, is_pos):
            col = "#10b981" if is_pos else "#ef4444"
            out = ""
            for r in rows:
                out += f"""
                <div style="display:flex; justify-content:space-between; align-items:center; padding:8px 0; border-bottom:1px solid var(--sidebar-border); font-size:0.9em;">
                    <div>
                        <b style="color:var(--text-main);">{r['name']}</b>
                        <span style="font-size:0.8em; color:var(--text-light); margin-left:6px;">({r['act_label']})</span>
                    </div>
                    <div style="text-align:right;">
                        <span style="color:{col}; font-weight:800;">{r['delta']:+.2f} rds</span>
                        <span style="font-size:0.78em; color:var(--text-light); display:block;">Exp {r['expected_rounds']:.2f} vs Act {int(r['actual_rounds'])}</span>
                    </div>
                </div>
                """
            return out

        # Top 5 Wildest Upsets card (if replay exists)
        upsets_summary_html = ""
        if primary_replay:
            u_rows = ""
            for u in primary_replay['top_upsets']:
                u_rows += f"""
                <tr>
                    <td><span style="font-size:0.76em; padding:2px 6px; border-radius:4px; background:rgba(59,130,246,0.15); color:var(--accent-blue); font-weight:700;">{u['stage_label']}</span> <b>{u['home']}</b> vs <b>{u['away']}</b></td>
                    <td style="text-align:center; font-weight:800;">{u['score']}</td>
                    <td style="min-width:150px;">{_render_prob_bar_html(u)}</td>
                    <td style="text-align:right; color:#ef4444; font-weight:800;">{u['pred_prob']:.1f}%</td>
                </tr>
                """
            upsets_summary_html = f"""
            <div class="dashboard-card" style="border-left:4px solid #ef4444; margin-top:20px;">
                <h3 style="margin:0 0 10px 0; font-size:1.08em;">🤯 Top 5 Shocks That Broke the Model</h3>
                <div style="overflow-x:auto;">
                    <table class="rankings-table" style="margin:0;">
                        <thead><tr><th>Match</th><th style="text-align:center;">Actual Score</th><th>Pre-Match Odds Bar</th><th style="text-align:right;">Prob of Result</th></tr></thead>
                        <tbody>{u_rows}</tbody>
                    </table>
                </div>
            </div>
            """

        panel_summary = f"""
        <div id="bt-panel-summary" class="bt-subtab-panel active">
            <div class="bt-hero-story">
                <div style="font-size:0.78em; font-weight:800; text-transform:uppercase; letter-spacing:1px; color:var(--accent-blue); margin-bottom:4px;">🗣️ Plain-English Verdict — {t_data['name']}</div>
                <div>{champ_verdict} {final_story} {grp_story}</div>
            </div>

            <div id="validation-charts-summary" class="bt-chart-wrap"></div>

            <h3 style="margin:18px 0 10px 0;">🎯 Group Stage Report Card ({primary_res['grp_winner_hits']}/{primary_res['n_groups']} Winners · {primary_res['grp_top2_hits']}/{primary_res['n_groups']*2} Top-2)</h3>
            <div class="bt-group-grid">{grp_cards}</div>

            <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap:18px;">
                <div class="dashboard-card" style="margin:0; border-top:3px solid #10b981;">
                    <h4 style="margin:0 0 10px 0; color:#10b981; text-transform:uppercase; font-size:0.85em; letter-spacing:1px;">🚀 Biggest Cinderellas (Overperformers)</h4>
                    {render_delta_list(primary_res['top_surprises'], True)}
                </div>
                <div class="dashboard-card" style="margin:0; border-top:3px solid #ef4444;">
                    <h4 style="margin:0 0 10px 0; color:#ef4444; text-transform:uppercase; font-size:0.85em; letter-spacing:1px;">📉 Biggest Heartbreaks (Underperformers)</h4>
                    {render_delta_list(primary_res['top_flops'], False)}
                </div>
            </div>
            {upsets_summary_html}
        </div>
        """

        # ==================================================
        # TAB 2: ANALYST DEEP DIVE
        # ==================================================
        ab_html = ""
        if compare_res is not None:
            w_bss_a = "color:#10b981; font-weight:900;" if primary_res['avg_bss'] >= compare_res['avg_bss'] else ""
            w_bss_b = "color:#10b981; font-weight:900;" if compare_res['avg_bss'] > primary_res['avg_bss'] else ""
            w_ll_a = "color:#10b981; font-weight:900;" if primary_res['avg_ll'] <= compare_res['avg_ll'] else ""
            w_ll_b = "color:#10b981; font-weight:900;" if compare_res['avg_ll'] < primary_res['avg_ll'] else ""
            w_ece_a = "color:#10b981; font-weight:900;" if primary_res['ece'] <= compare_res['ece'] else ""
            w_ece_b = "color:#10b981; font-weight:900;" if compare_res['ece'] < primary_res['ece'] else ""

            replay_cols_th = "<th>Grp RPS ↓</th><th>Grp 1X2 ↑</th><th>KO Adv ↑</th>" if (primary_replay and compare_replay) else ""
            if primary_replay and compare_replay:
                w_rps_a = "color:#10b981; font-weight:900;" if primary_replay['grp_rps'] <= compare_replay['grp_rps'] else ""
                w_rps_b = "color:#10b981; font-weight:900;" if compare_replay['grp_rps'] < primary_replay['grp_rps'] else ""
                r_tds_a = f"<td style='{w_rps_a}'>{primary_replay['grp_rps']:.4f}</td><td>{primary_replay['grp_acc_1x2']:.1f}%</td><td>{primary_replay['ko_acc']:.1f}%</td>"
                r_tds_b = f"<td style='{w_rps_b}'>{compare_replay['grp_rps']:.4f}</td><td>{compare_replay['grp_acc_1x2']:.1f}%</td><td>{compare_replay['ko_acc']:.1f}%</td>"
            else:
                r_tds_a = r_tds_b = ""

            ab_html = f"""
            <div class="dashboard-card" style="border-left:4px solid #8b5cf6; padding:18px; margin-bottom:20px;">
                <h3 style="margin:0 0 12px 0; font-size:1.08em;">⚖️ A/B Model Showdown (Tournament + Match Replay)</h3>
                <div style="overflow-x:auto;">
                    <table class="rankings-table" style="margin:0;">
                        <thead>
                            <tr>
                                <th>Model</th>
                                <th>Avg BSS ↑</th>
                                <th>Log Loss ↓</th>
                                <th>ECE ↓</th>
                                <th>{win_name} Win %</th>
                                {replay_cols_th}
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td style="font-weight:700; color:#3b82f6;">⚡ {primary_label}</td>
                                <td style="{w_bss_a}">{primary_res['avg_bss']:+.1f}%</td>
                                <td style="{w_ll_a}">{primary_res['avg_ll']:.4f}</td>
                                <td style="{w_ece_a}">{primary_res['ece']:.2f}%</td>
                                <td>{primary_res['winner_prob']:.1f}% (#{primary_res['winner_rank']})</td>
                                {r_tds_a}
                            </tr>
                            <tr>
                                <td style="font-weight:700; color:#8b5cf6;">📈 {compare_label}</td>
                                <td style="{w_bss_b}">{compare_res['avg_bss']:+.1f}%</td>
                                <td style="{w_ll_b}">{compare_res['avg_ll']:.4f}</td>
                                <td style="{w_ece_b}">{compare_res['ece']:.2f}%</td>
                                <td>{compare_res['winner_prob']:.1f}% (#{compare_res['winner_rank']})</td>
                                {r_tds_b}
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
            """

        stage_rows = ""
        for m in primary_res['stage_metrics']:
            bss_col = "#10b981" if m['bss'] >= 20 else ("#3b82f6" if m['bss'] > 0 else "#ef4444")
            stage_rows += f"""
            <tr>
                <td style="font-weight:700;">{m['label']}</td>
                <td><b>{m['hits']}/{m['k']}</b> <span style="color:var(--text-light); font-size:0.85em;">({m['hit_pct']:.1f}%)</span></td>
                <td>{m['brier']:.4f}</td>
                <td style="color:var(--text-light);">{m['brier_base']:.4f}</td>
                <td style="font-weight:800; color:{bss_col};">{m['bss']:+.1f}%</td>
                <td>{m['log_loss']:.3f}</td>
                <td style="color:var(--text-light);">{m['log_loss_base']:.3f}</td>
            </tr>
            """

        advice_html = build_tuning_advice(primary_res, primary_replay, compare_res=compare_res, compare_replay=compare_replay, blend_pct=blend_pct)

        panel_analyst = f"""
        <div id="bt-panel-analyst" class="bt-subtab-panel">
            <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); gap:12px; margin-bottom:18px;">
                <div class="stat-pill"><div class="stat-pill-title"><span class="ci-value" data-ci="Weighted mean |predicted - actual| across 10 probability bins (lower = better calibrated)">Calibration ECE ↓</span></div><div class="stat-pill-value" style="color:#10b981;">{primary_res['ece']:.2f}%</div></div>
                <div class="stat-pill"><div class="stat-pill-title"><span class="ci-value" data-ci="How decisive the model's probabilities are away from 50/50 (higher = sharper)">Sharpness Index</span></div><div class="stat-pill-value" style="color:#3b82f6;">{primary_res['sharpness']:.1f}%</div></div>
                <div class="stat-pill"><div class="stat-pill-title"><span class="ci-value" data-ci="Average Brier Score across all tournament stages (lower is better)">Mean Brier ↓</span></div><div class="stat-pill-value">{primary_res['avg_brier']:.4f}</div></div>
                <div class="stat-pill"><div class="stat-pill-title"><span class="ci-value" data-ci="Average Cross-Entropy Log Loss across stages (penalizes confident misses heavily)">Mean Log Loss ↓</span></div><div class="stat-pill-value" style="color:#8b5cf6;">{primary_res['avg_ll']:.3f}</div><div style="font-size:0.75em; color:var(--text-light);">Base: {primary_res['avg_ll_base']:.3f}</div></div>
            </div>

            <div id="validation-charts-analyst" class="bt-chart-wrap"></div>

            {ab_html}

            <h3 style="margin:15px 0 10px 0;">📐 Stage-by-Stage Proper Scoring Scorecard</h3>
            <div style="overflow-x:auto; margin-bottom:22px;">
                <table class="rankings-table">
                    <thead>
                        <tr>
                            <th>Stage</th>
                            <th>Top-K Hit Rate</th>
                            <th>Model Brier ↓</th>
                            <th>Baseline Brier</th>
                            <th>Brier Skill (BSS) ↑</th>
                            <th>Log Loss ↓</th>
                            <th>Baseline LL</th>
                        </tr>
                    </thead>
                    <tbody>{stage_rows}</tbody>
                </table>
            </div>

            <div class="dashboard-card" style="border-left:4px solid #f59e0b; background:rgba(245, 158, 11, 0.06);">
                <h3 style="margin:0 0 10px 0; color:var(--accent-gold);">💡 Automated Model Diagnostics &amp; Slider Recommendations</h3>
                <ul style="margin:0; padding-left:20px; line-height:1.65; color:var(--text-main); font-size:0.93em;">
                    {advice_html}
                </ul>
            </div>
        </div>
        """

        # ==================================================
        # TAB 3: MATCH-BY-MATCH REPLAY LEDGER
        # ==================================================
        if primary_replay:
            ledger_rows = ""
            for m in primary_replay['ledger']:
                p_col = "#ef4444" if m['tag'] == 'upset' else ("#10b981" if m['tag'] == 'hit' else "var(--text-main)")
                status_icon = "🤯" if m['tag'] == 'upset' else ("🎯" if m['tag'] == 'hit' else ("✅" if m['hit'] else "•"))
                stage_bg = "rgba(139,92,246,0.16); color:#8b5cf6;" if m['stage'] == 'ko' else "rgba(59,130,246,0.14); color:#3b82f6;"
                adv_sub = f"<div style='font-size:0.75em; color:var(--text-light);'>Adv: {m['adv_winner']}</div>" if m['adv_winner'] else ""
                search_str = f"{m['home']} {m['away']} {m['date']} {m['stage_label']}"

                ledger_rows += f"""
                <tr data-stage="{m['stage']}" data-tag="{m['tag']}" data-search="{search_str}">
                    <td style="white-space:nowrap; font-size:0.84em; color:var(--text-light);">{m['date']}</td>
                    <td><span style="padding:2px 7px; border-radius:5px; font-size:0.76em; font-weight:700; background:{stage_bg}">{m['stage_label']}</span></td>
                    <td><b>{m['home']}</b> vs <b>{m['away']}</b></td>
                    <td style="text-align:center; font-weight:800; white-space:nowrap;">{m['score']}{adv_sub}</td>
                    <td style="text-align:center; color:var(--text-light); font-size:0.88em; white-space:nowrap;">{m['xg']}</td>
                    <td style="min-width:155px;">{_render_prob_bar_html(m)}</td>
                    <td style="text-align:right; font-weight:800; color:{p_col}; white-space:nowrap;">{status_icon} {m['pred_prob']:.1f}%</td>
                    <td style="text-align:right; font-size:0.86em; color:var(--text-light);">{m['rps']:.3f}</td>
                </tr>
                """

            panel_replay = f"""
            <div id="bt-panel-replay" class="bt-subtab-panel">
                <div style="display:grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap:12px; margin-bottom:18px;">
                    <div class="stat-pill"><div class="stat-pill-title">Group 1X2 Acc</div><div class="stat-pill-value" style="color:#10b981;">{primary_replay['grp_acc_1x2']:.1f}%</div><div style="font-size:0.75em; color:var(--text-light);">{primary_replay['grp_matches']} matches</div></div>
                    <div class="stat-pill"><div class="stat-pill-title"><span class="ci-value" data-ci="Ranked Probability Score on Group Stage 1X2 (0 = perfect, 0.222 = random)">Group RPS ↓</span></div><div class="stat-pill-value" style="color:#3b82f6;">{primary_replay['grp_rps']:.4f}</div><div style="font-size:0.75em; color:var(--text-light);">Random: 0.2222</div></div>
                    <div class="stat-pill"><div class="stat-pill-title">KO Advance Acc</div><div class="stat-pill-value" style="color:#8b5cf6;">{primary_replay['ko_acc']:.1f}%</div><div style="font-size:0.75em; color:var(--text-light);">KO Brier: {primary_replay['ko_brier']:.3f}</div></div>
                    <div class="stat-pill"><div class="stat-pill-title">Goals / Match</div><div class="stat-pill-value">{primary_replay['pred_gpg']:.2f} vs {primary_replay['act_gpg']:.2f}</div><div style="font-size:0.75em; color:var(--text-light);">Pred vs Actual</div></div>
                    <div class="stat-pill"><div class="stat-pill-title">Over 2.5 / BTTS</div><div class="stat-pill-value">{primary_replay['over25_acc']:.0f}% / {primary_replay['btts_acc']:.0f}%</div><div style="font-size:0.75em; color:var(--text-light);">GD MAE: {primary_replay['gd_mae']:.2f}</div></div>
                </div>

                <div class="bt-filter-bar" data-active-filter="all">
                    <button class="bt-filter-pill active" onclick="filterReplayTable('all', this)">All ({primary_replay['matches']})</button>
                    <button class="bt-filter-pill" onclick="filterReplayTable('upsets', this)">🤯 Biggest Upsets</button>
                    <button class="bt-filter-pill" onclick="filterReplayTable('hits', this)">🎯 Model Nailed It</button>
                    <button class="bt-filter-pill" onclick="filterReplayTable('group', this)">Group Stage ({primary_replay['grp_matches']})</button>
                    <button class="bt-filter-pill" onclick="filterReplayTable('ko', this)">Knockouts ({primary_replay['ko_matches']})</button>
                    <input id="bt-replay-search" class="bt-search-input" type="text" placeholder="Search team or date..." oninput="filterReplayTable(null, null)">
                </div>
                <div id="bt-replay-count" style="font-size:0.82em; color:var(--text-light); margin-bottom:8px;">Showing {primary_replay['matches']} of {primary_replay['matches']} matches</div>

                <div style="max-height:560px; overflow:auto; border-radius:12px;">
                    <table class="rankings-table" style="margin:0;">
                        <thead style="position:sticky; top:0; z-index:5;">
                            <tr>
                                <th>Date</th>
                                <th>Stage</th>
                                <th>Matchup</th>
                                <th style="text-align:center;">Actual</th>
                                <th style="text-align:center;">Pred xG</th>
                                <th>Pre-Match Odds (H/D/A or Adv)</th>
                                <th style="text-align:right;">Result Prob</th>
                                <th style="text-align:right;">RPS ↓</th>
                            </tr>
                        </thead>
                        <tbody id="bt-replay-tbody">{ledger_rows}</tbody>
                    </table>
                </div>
            </div>
            """
        else:
            panel_replay = f"""
            <div id="bt-panel-replay" class="bt-subtab-panel">
                <div class="dashboard-card" style="border-left:4px solid #f59e0b;">
                    <b>ℹ️ Match-by-Match Replay Unavailable:</b>
                    <span style="color:var(--text-light);">No {t_data['name']} World Cup matches were found in <code>data/results.csv</code> after {t_data['cutoff_date']}.</span>
                </div>
            </div>
            """

        # ==================================================
        # TAB 4: SORTABLE FULL FIELD AUDIT
        # ==================================================
        r32_th = '<th class="sortable-th" onclick="sortBacktestFieldTable(5, true)">R32 % ⇅</th>' if is_48 else ""
        col_shift = 1 if is_48 else 0
        field_rows = ""
        for r in primary_res['team_rows']:
            r32_td = f"<td data-val='{r['r32']:.4f}'>{r['r32']:.1f}%</td>" if is_48 else ""
            d_col = "#10b981" if r['delta'] > 0.4 else ("#ef4444" if r['delta'] < -0.4 else "var(--text-light)")
            rating_disp = f"{r['active_elo']} <span style='font-size:0.78em; color:var(--text-light);'>({r['pure_elo']})</span>" if r['active_elo'] != r['pure_elo'] else f"{r['pure_elo']}"
            field_rows += f"""
            <tr>
                <td data-val="{r['name']}" style="font-weight:700;">{r['name']}</td>
                <td data-val="{r['act_order']}"><span style="background:{r['act_col']}20; color:{r['act_col']}; padding:3px 8px; border-radius:6px; font-weight:700; font-size:0.82em; border:1px solid {r['act_col']}40; white-space:nowrap;">{r['act_label']}</span></td>
                <td data-val="{r['active_elo']}" style="font-weight:600;">{rating_disp}</td>
                <td data-val="{r['grp_1st']:.4f}">{r['grp_1st']:.1f}%</td>
                {r32_td}
                <td data-val="{r['r16']:.4f}">{r['r16']:.1f}%</td>
                <td data-val="{r['qf']:.4f}">{r['qf']:.1f}%</td>
                <td data-val="{r['sf']:.4f}">{r['sf']:.1f}%</td>
                <td data-val="{r['final']:.4f}">{r['final']:.1f}%</td>
                <td data-val="{r['win']:.4f}" style="font-weight:800; color:var(--accent-gold);">{r['win']:.1f}%</td>
                <td data-val="{r['delta']:.4f}" style="font-weight:700; color:{d_col};">{r['delta']:+.2f}</td>
            </tr>
            """

        panel_field = f"""
        <div id="bt-panel-field" class="bt-subtab-panel">
            <div style="font-size:0.85em; color:var(--text-light); margin-bottom:10px;">
                Click any column header to sort. Rating shows <b>Active Model Rating</b> (with Pure Pre-WC Elo in parentheses when blended).
            </div>
            <div style="max-height:580px; overflow:auto; border-radius:12px;">
                <table class="rankings-table" style="margin:0;">
                    <thead style="position:sticky; top:0; z-index:5;">
                        <tr>
                            <th class="sortable-th" onclick="sortBacktestFieldTable(0, false)">Team ⇅</th>
                            <th class="sortable-th" onclick="sortBacktestFieldTable(1, true)">Actual Finish ⇅</th>
                            <th class="sortable-th" onclick="sortBacktestFieldTable(2, true)">Pre-WC Rating ⇅</th>
                            <th class="sortable-th" onclick="sortBacktestFieldTable(3, true)">1st Grp % ⇅</th>
                            {r32_th}
                            <th class="sortable-th" onclick="sortBacktestFieldTable({4 + col_shift}, true)">R16 % ⇅</th>
                            <th class="sortable-th" onclick="sortBacktestFieldTable({5 + col_shift}, true)">QF % ⇅</th>
                            <th class="sortable-th" onclick="sortBacktestFieldTable({6 + col_shift}, true)">SF % ⇅</th>
                            <th class="sortable-th" onclick="sortBacktestFieldTable({7 + col_shift}, true)">Final % ⇅</th>
                            <th class="sortable-th" onclick="sortBacktestFieldTable({8 + col_shift}, true)">Win % ⇅</th>
                            <th class="sortable-th" onclick="sortBacktestFieldTable({9 + col_shift}, true)">Surprise Δ ⇅</th>
                        </tr>
                    </thead>
                    <tbody id="bt-field-tbody">{field_rows}</tbody>
                </table>
            </div>
        </div>
        """

        # Mount HTML first so chart targets exist in DOM, then render charts
        out_div.innerHTML = top_kpis + subtab_bar + panel_summary + panel_analyst + panel_replay + panel_field
        await asyncio.sleep(0.02)

        render_summary_charts(primary_res, t_data, compare_res=compare_res, primary_label=primary_label, compare_label=compare_label)
        render_analyst_charts(primary_res, t_data, compare_res=compare_res, primary_label=primary_label, compare_label=compare_label)

    except Exception as e:
        error_trace = traceback.format_exc()
        out_div.innerHTML = f"""
        <div style='color:#ef4444; padding:15px; background:rgba(239,68,68,0.1); border:1px solid #ef4444; border-radius:8px; overflow-x:auto;'>
            <h3 style='margin-top:0;'>Backtest Error:</h3>
            <pre style='font-size:0.85em;'>{error_trace}</pre>
        </div>
        """
        js.console.error(f"ANALYSIS SCRIPT ERROR: {e}")

    finally:
        sim.TEAM_STATS.clear()
        sim.TEAM_STATS.update(stats_backup)
        sim.TEAM_PRECOMPUTE.clear()
        sim.TEAM_PRECOMPUTE.update(precomp_backup)
        if prog_container:
            prog_container.style.display = "none"
        if btn:
            btn.disabled = False
            btn.innerHTML = "▶ Run Backtest"
        if btn_suite:
            btn_suite.disabled = False


# ==========================================================
# --- ALL-ERAS BENCHMARK SUITE (2014 – 2026) ---
# ==========================================================
async def run_all_eras_backtest(event):
    out_div = js.document.getElementById("validation-text")
    chart_div = js.document.getElementById("validation-charts")
    btn = js.document.getElementById("btn-backtest-sim")
    btn_suite = js.document.getElementById("btn-backtest-suite")
    prog_container = js.document.getElementById("sim-progress-container")
    prog_bar = js.document.getElementById("sim-progress-bar")

    try:
        raw_count = int(js.document.getElementById("backtest-count").value)
        era_sims = max(200, min(2000, raw_count))
    except Exception:
        era_sims = 600

    if btn:
        btn.disabled = True
    if btn_suite:
        btn_suite.disabled = True
        btn_suite.innerHTML = "<span class='loader-circle' style='width:12px; height:12px; border-width:2px; display:inline-block; margin:0 8px -2px 0;'></span> Running 4 Eras..."

    if chart_div:
        chart_div.innerHTML = ""
        chart_div.style.display = "block"
    if prog_container:
        prog_container.style.display = "block"
        prog_bar.style.width = "2%"

    stats_backup = {t: sim.TEAM_STATS[t].copy() for t in sim.TEAM_STATS}
    precomp_backup = {t: sim.TEAM_PRECOMPUTE[t].copy() for t in sim.TEAM_PRECOMPUTE}

    try:
        eras = ['2014', '2018', '2022', '2026']
        era_results = []

        for idx, tid in enumerate(eras):
            t_data = TOURNAMENTS[tid]
            out_div.innerHTML = f"<div style='color:#8b5cf6; font-weight:600;'>Running Era {idx+1}/4: {t_data['name']} (Pure Pre-WC Elo × {era_sims:,})...</div>"
            await asyncio.sleep(0.02)
            ev, rep = await execute_single_model_backtest(
                t_data, era_sims, elo_weight_override=1.0,
                prog_bar=prog_bar, prog_offset=idx * 25.0, prog_span=24.0
            )
            era_results.append({'id': tid, 'label': t_data['name'], 'data': t_data, 'eval': ev, 'replay': rep})

        if prog_bar:
            prog_bar.style.width = "100%"
        await asyncio.sleep(0.03)

        render_all_eras_charts(era_results)

        mean_bss = float(np.mean([r['eval']['avg_bss'] for r in era_results]))
        mean_ece = float(np.mean([r['eval']['ece'] for r in era_results]))
        replays = [r['replay'] for r in era_results if r['replay']]
        total_matches = sum(r['matches'] for r in replays)
        agg_rps = float(np.mean([r['grp_rps'] for r in replays])) if replays else 0.0
        agg_1x2 = float(np.mean([r['grp_acc_1x2'] for r in replays])) if replays else 0.0
        agg_ko = float(np.mean([r['ko_acc'] for r in replays])) if replays else 0.0

        rows_html = ""
        for r in era_results:
            ev, rep, td = r['eval'], r['replay'], r['data']
            win_n = sim.PRETTY_NAMES.get(sim.get_slug(td['real_winner']), td['real_winner'].title())
            rps_s = f"{rep['grp_rps']:.4f}" if rep else "—"
            acc_s = f"{rep['grp_acc_1x2']:.1f}%" if rep else "—"
            ko_s = f"{rep['ko_acc']:.1f}%" if rep else "—"
            gpg_s = f"{rep['pred_gpg']:.2f} / {rep['act_gpg']:.2f}" if rep else "—"
            g_col = "#10b981" if ev['grade'].startswith("A") else ("#3b82f6" if ev['grade'] == "B" else "#f59e0b")
            rows_html += f"""
            <tr>
                <td style="font-weight:700;">{td['name']}</td>
                <td style="font-weight:900; color:{g_col};">{ev['grade']}</td>
                <td style="font-weight:700;">{ev['avg_bss']:+.1f}%</td>
                <td>{ev['ece']:.2f}%</td>
                <td><b>{win_n}</b> (#{ev['winner_rank']}, {ev['winner_prob']:.1f}%)</td>
                <td>{ev['grp_winner_hits']}/{ev['n_groups']}</td>
                <td style="font-weight:700; color:#8b5cf6;">{rps_s}</td>
                <td>{acc_s}</td>
                <td>{ko_s}</td>
                <td style="white-space:nowrap;">{gpg_s}</td>
            </tr>
            """

        out_div.innerHTML = f"""
        <div class="bt-hero-story" style="border-left-color:#8b5cf6;">
            <div style="font-size:0.78em; font-weight:800; text-transform:uppercase; letter-spacing:1px; color:#8b5cf6; margin-bottom:4px;">🌐 Out-of-Sample Multi-Era Benchmark (2014–2026 · Pure Pre-WC Elo)</div>
            <div>Across <b>4 World Cups</b> (<b>144 teams</b> and <b>{total_matches} actual matches</b>), your frozen engine averaged <b>{mean_bss:+.1f}% Brier Skill Score</b>, <b>{mean_ece:.2f}% Calibration Error (ECE)</b>, <b>{agg_rps:.4f} Group RPS</b> (vs 0.2222 random), <b>{agg_1x2:.1f}% Group 1X2 Accuracy</b>, and <b>{agg_ko:.1f}% Knockout Advance Accuracy</b>.</div>
        </div>

        <div style="overflow-x:auto;">
            <table class="rankings-table">
                <thead>
                    <tr>
                        <th>Tournament</th>
                        <th>Grade</th>
                        <th>Avg BSS ↑</th>
                        <th>ECE ↓</th>
                        <th>Champion Call</th>
                        <th>Grp 1st Hits</th>
                        <th>Group RPS ↓</th>
                        <th>Group 1X2 ↑</th>
                        <th>KO Adv ↑</th>
                        <th>Goals/g (Pred/Act)</th>
                    </tr>
                </thead>
                <tbody>{rows_html}</tbody>
            </table>
        </div>
        """

    except Exception as e:
        out_div.innerHTML = f"<div style='color:#ef4444; padding:15px;'><pre>{traceback.format_exc()}</pre></div>"
        js.console.error(f"ALL-ERAS SUITE ERROR: {e}")

    finally:
        sim.TEAM_STATS.clear()
        sim.TEAM_STATS.update(stats_backup)
        sim.TEAM_PRECOMPUTE.clear()
        sim.TEAM_PRECOMPUTE.update(precomp_backup)
        if prog_container:
            prog_container.style.display = "none"
        if btn:
            btn.disabled = False
        if btn_suite:
            btn_suite.disabled = False
            btn_suite.innerHTML = "🌐 All-Eras (2014–2026)"


def init_analysis():
    btn = js.document.getElementById("btn-backtest-sim")
    if btn:
        proxy = create_proxy(run_sim_backtest)
        ANALYSIS_HANDLERS.append(proxy)
        btn.onclick = proxy

    btn_suite = js.document.getElementById("btn-backtest-suite")
    if btn_suite:
        proxy_suite = create_proxy(run_all_eras_backtest)
        ANALYSIS_HANDLERS.append(proxy_suite)
        btn_suite.onclick = proxy_suite


init_analysis()