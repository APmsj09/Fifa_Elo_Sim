### `simulation_engine.py`
import pandas as pd
import numpy as np
import random
import math
import js
from pyodide.http import open_url

def calculate_recency_weight(match_date, latest_date):
    """
    Adjusted for International Football (Lower frequency of games).
    Matches from 4 years ago (full WC cycle) now retain ~60% importance.
    """
    days_old = (latest_date - match_date).days
    return math.exp(-0.00035 * max(0, days_old))

import re
import unicodedata

RAW_FIFA_RANKINGS = {
    'argentina': 1, 'spain': 2, 'france': 3, 'england': 4, 'portugal': 5,
    'brazil': 6, 'morocco': 7, 'netherlands': 8, 'belgium': 9, 'germany': 10,
    'croatia': 11, 'italy': 12, 'colombia': 13, 'mexico': 14, 'senegal': 15,
    'uruguay': 16, 'united states': 17, 'japan': 18, 'switzerland': 19, 'ir iran': 20,
    'denmark': 21, 'turkiye': 22, 'ecuador': 23, 'austria': 24, 'south korea': 25,
    'nigeria': 26, 'australia': 27, 'algeria': 28, 'egypt': 29, 'canada': 30,
    'norway': 31, 'ukraine': 32, "cote d'ivoire": 33, 'panama': 34, 'russia': 35,
    'poland': 36, 'wales': 37, 'sweden': 38, 'czech republic': 39, 'paraguay': 40,
    'hungary': 41, 'scotland': 42, 'serbia': 43, 'cameroon': 44, 'dr congo': 45,
    'tunisia': 46, 'slovakia': 47, 'greece': 48, 'venezuela': 49, 'uzbekistan': 50,
    'peru': 51, 'costa rica': 52, 'romania': 53, 'mali': 54, 'chile': 55,
    'iraq': 56, 'qatar': 57, 'republic of ireland': 58, 'slovenia': 59, 'south africa': 60,
    'saudi arabia': 61, 'burkina faso': 62, 'jordan': 63, 'bosnia and herzegovina': 64,
    'honduras': 65, 'albania': 66, 'cape verde': 67, 'united arab emirates': 68,
    'north macedonia': 69, 'northern ireland': 70, 'jamaica': 71, 'georgia': 72,
    'ghana': 73, 'iceland': 74, 'finland': 75, 'israel': 76, 'bolivia': 77,
    'kosovo': 78, 'oman': 79, 'montenegro': 80, 'guinea': 81, 'curacao': 82,
    'haiti': 83, 'syria': 84, 'new zealand': 85
}

def get_slug(name):
    """Accents, Synonyms, and Formatting handler"""
    if not name: return ""
    
    # 1. Basic Cleaning
    name = str(name).strip().lower()

    # 2. THE SYNONYM MAP (The "Fix-All" Dictionary)
    # This maps common variations to a single 'Master Name'
    synonyms = {
        # CONCACAF
        'usa': 'united states', 'u.s.a.': 'united states', 'united states of america': 'united states',
        'curacao': 'curaçao',
        
        # AFC
        'south korea': 'korea republic', 'korea': 'korea republic', 'rep of korea': 'korea republic',
        'iran': 'ir iran', 'islamic republic of iran': 'ir iran',
        'uae': 'united arab emirates',
        'kyrgyzstan': 'kyrgyz republic',
        
        # UEFA
        'czechia': 'czech republic',
        'turkiye': 'turkey', 'türkiye': 'turkey',
        'ireland': 'republic of ireland', 'eire': 'republic of ireland',
        
        # CAF
        "cote d'ivoire": "cote d'ivoire", 'ivory coast': "cote d'ivoire",
        'dr congo': 'congo dr', 'democratic republic of the congo': 'congo dr',
        'cape verde': 'cabo verde',
    }
    
    # Check if the name is a known synonym
    if name in synonyms:
        name = synonyms[name]

    # 3. UNICODE NORMALIZATION (Turns 'ç' into 'c')
    name = unicodedata.normalize('NFKD', name).encode('ascii', 'ignore').decode('utf-8')
    
    # 4. FINAL SLUG (Remove all non-alphanumeric characters)
    # This turns 'Cote d'Ivoire' into 'cotedivoire'
    # and 'United States' into 'unitedstates'
    return re.sub(r'[^a-z0-9]', '', name.lower())

FIFA_RANKINGS = {get_slug(k): v for k, v in RAW_FIFA_RANKINGS.items()}

def get_player_slug(name):
    """Aggressive slugifying for player names to maximize matching across disjoint datasets"""
    if not name or pd.isna(name): return ""
    n = str(name).strip().lower()
    
    # Remove accents
    n = unicodedata.normalize('NFKD', n).encode('ascii', 'ignore').decode('utf-8')
    n = re.sub(r'\(.*?\)', '', n) # Remove text in parenthesis
    
    # 1. Replace hyphens and dots with spaces so we can cleanly separate the name
    n = n.replace('-', ' ').replace('.', ' ')
    
    # 2. Keep ONLY letters and spaces
    n = re.sub(r'[^a-z\s]', '', n)
    
    # 3. Remove common suffixes safely
    n = ' ' + n + ' '
    n = n.replace(' jr ', ' ').replace(' sr ', ' ')
    
    # 4. THE FIX: Split the name into parts, sort alphabetically, and smash together.
    # "Kang In Lee" -> ['in', 'kang', 'lee'] -> "inkanglee"
    # "Lee Kang In" -> ['in', 'kang', 'lee'] -> "inkanglee"
    tokens = n.split()
    tokens.sort()
    
    return "".join(tokens)

def map_pos_to_unit(pos_str):
    """Maps varied position acronyms from squad files into our 4 core units"""
    p = str(pos_str).upper()
    
    if 'GK' in p: return 'GK'
    
    # Attackers: Strikers, Center Forwards, Wingers, Forwards
    if any(x in p for x in ['ST', 'CF', 'FW', 'ATT', 'LW', 'RW', 'AML', 'AMR', 'WF']): 
        return 'ATT'
        
    # Defenders: Center Backs, Full Backs, Wing Backs, Sweepers
    if any(x in p for x in ['DF', 'DEF', 'CB', 'LB', 'RB', 'WB', 'DC', 'DL', 'DR', 'SW']): 
        return 'DEF'
        
    # Midfielders: Central, Defensive, Attacking, Wide
    # DM, MC, AMC, ML, MR, CM, CAM, CDM, LM, RM, MF, MID
    return 'MID'

def parse_formation_to_targets(fmt_str):
    """
    Explicitly maps modern formations to their true role counts.
    """
    import re
    fmt = str(fmt_str).strip()
    
    mapping = {
        '4-2-3-1': ['GK', 'CB', 'CB', 'FB', 'FB', 'DM', 'DM', 'AM', 'W', 'W', 'ST'],
        '4-3-3':   ['GK', 'CB', 'CB', 'FB', 'FB', 'CM', 'CM', 'DM', 'W', 'W', 'ST'],
        '4-4-2':   ['GK', 'CB', 'CB', 'FB', 'FB', 'CM', 'CM', 'WM', 'WM', 'ST', 'ST'],
        '3-4-3':   ['GK', 'CB', 'CB', 'CB', 'WB', 'WB', 'CM', 'CM', 'W', 'W', 'ST'],
        '3-4-2-1': ['GK', 'CB', 'CB', 'CB', 'WB', 'WB', 'CM', 'CM', 'AM', 'AM', 'ST'],
        '3-5-2':   ['GK', 'CB', 'CB', 'CB', 'WB', 'WB', 'DM', 'CM', 'CM', 'ST', 'ST'],
        '4-1-4-1': ['GK', 'CB', 'CB', 'FB', 'FB', 'DM', 'CM', 'CM', 'WM', 'WM', 'ST'],
        '5-3-2':   ['GK', 'CB', 'CB', 'CB', 'FB', 'FB', 'CM', 'CM', 'CM', 'ST', 'ST'],
        '4-3-2-1': ['GK', 'CB', 'CB', 'FB', 'FB', 'CM', 'CM', 'CM', 'AM', 'AM', 'ST'],
        '4-3-1-2': ['GK', 'CB', 'CB', 'FB', 'FB', 'CM', 'CM', 'CM', 'AM', 'ST', 'ST'],
        '4-4-1-1': ['GK', 'CB', 'CB', 'FB', 'FB', 'CM', 'CM', 'WM', 'WM', 'AM', 'ST'],
        '4-2-2-2': ['GK', 'CB', 'CB', 'FB', 'FB', 'DM', 'DM', 'AM', 'AM', 'ST', 'ST'],
    }
    
    slots = mapping.get(fmt)
    if not slots:
        nums = [int(n) for n in re.findall(r'\d', fmt)]
        slots = ['GK']
        if len(nums) >= 3:
            d, m, a = nums[0], nums[1], nums[2]
            
            if d == 3: slots.extend(['CB']*3)
            elif d == 4: slots.extend(['CB', 'CB', 'FB', 'FB'])
            elif d == 5: slots.extend(['CB', 'CB', 'CB', 'FB', 'FB'])
            else: slots.extend(['CB']*d)
            
            if len(nums) == 4:
                m1, m2 = nums[1], nums[2]
                a = nums[3]
                slots.extend(['DM']*m1)
                slots.extend(['AM']*m2)
            else:
                slots.extend(['CM']*m)
                
            slots.extend(['ST']*a)
            
        if len(slots) < 11:
            slots.extend(['CM'] * (11 - len(slots)))
        slots = slots[:11]
        
    return slots
# We will store the 'Pretty' version of names here as we find them
PRETTY_NAMES = {}

R32_LOOKUP = {}

def load_r32_combinations():
    global R32_LOOKUP
    R32_LOOKUP = {}
    try:
        with open(f"{CORE_DIR}/possible_matchups.tsv", "r", encoding="utf-8") as f:
            for line in f:
                if not line.strip() or line.startswith('['): continue
                
                # Clean up tabs and split by whitespace
                tokens = line.replace('\t', ' ').split()
                
                # Extract the 8 advancing group letters (A through L)
                advancing = [t.upper() for t in tokens if len(t) == 1 and t.isalpha()]
                
                # Extract the 8 assigned opponents (e.g., '3E' becomes 'E')
                opponents = [t[1].upper() for t in tokens if len(t) == 2 and t.startswith('3')]
                
                if len(advancing) == 8 and len(opponents) == 8:
                    combo_key = "".join(sorted(advancing))
                    
                    # Based on FIFA's table structure, the columns map to winners in this exact order:
                    # 1A | 1B | 1D | 1E | 1G | 1I | 1K | 1L
                    R32_LOOKUP[combo_key] = {
                        'A': opponents[0],
                        'B': opponents[1],
                        'D': opponents[2],
                        'E': opponents[3],
                        'G': opponents[4],
                        'I': opponents[5],
                        'K': opponents[6],
                        'L': opponents[7]
                    }
        js.console.log(f"Loaded {len(R32_LOOKUP)} exact FIFA combinations from possible_matchups.tsv.")
    except Exception as e:
        js.console.error(f"Error parsing possible_matchups.tsv: {e}")

# =============================================================================
# --- PART 1: SETUP & DATA LOADING ---
# =============================================================================

ACTIVE_SNAPSHOT = "wc2026"
CORE_DIR = "data/core"
SNAPSHOT_DIR = f"data/{ACTIVE_SNAPSHOT}"
SIM_CUTOFF_DATE = "2026-06-11"  # Set to None to use latest live matches

TEAM_STATS = {}
TEAM_PROFILES = {}
TEAM_HISTORY = {}
ADVANCED_TEAM_DATA = {} 
AVG_GOALS = 2.91
calculated_hfa = 0.0
RAW_RESULTS_DF = None

# The 48 Teams of World Cup 2026 (Fully Qualified)
WC_TEAMS = [
    # Group A
    'mexico', 'south africa', 'south korea', 'czech republic',
    # Group B
    'canada', 'bosnia and herzegovina', 'qatar', 'switzerland',
    # Group C
    'brazil', 'morocco', 'haiti', 'scotland',
    # Group D
    'united states', 'paraguay', 'australia', 'turkey',
    # Group E
    'germany', 'curacao', 'ivory coast', 'ecuador',
    # Group F
    'netherlands', 'japan', 'sweden', 'tunisia',
    # Group G
    'belgium', 'egypt', 'iran', 'new zealand',
    # Group H
    'spain', 'cape verde', 'saudi arabia', 'uruguay',
    # Group I
    'france', 'senegal', 'iraq', 'norway',
    # Group J
    'argentina', 'algeria', 'austria', 'jordan',
    # Group K
    'portugal', 'dr congo', 'uzbekistan', 'colombia',
    # Group L
    'england', 'croatia', 'ghana', 'panama'
]

TEAM_CONFEDS = {
    # UEFA
    'france': 'UEFA', 'germany': 'UEFA', 'england': 'UEFA', 'spain': 'UEFA', 
    'belgium': 'UEFA', 'netherlands': 'UEFA', 'portugal': 'UEFA', 'croatia': 'UEFA',
    'italy': 'UEFA', 'denmark': 'UEFA', 'switzerland': 'UEFA', 'serbia': 'UEFA',
    'poland': 'UEFA', 'sweden': 'UEFA', 'wales': 'UEFA', 'ukraine': 'UEFA',
    'scotland': 'UEFA', 'austria': 'UEFA', 'turkey': 'UEFA', 'norway': 'UEFA',
    'romania': 'UEFA', 'czech republic': 'UEFA', 'hungary': 'UEFA', 'greece': 'UEFA',
    'slovakia': 'UEFA', 'republic of ireland': 'UEFA', 'northern ireland': 'UEFA',
    'bosnia and herzegovina': 'UEFA', 'iceland': 'UEFA', 'north macedonia': 'UEFA',
    'albania': 'UEFA', 'slovenia': 'UEFA', 'montenegro': 'UEFA', 'kosovo': 'UEFA',
    'georgia': 'UEFA', 'bulgaria': 'UEFA', 'finland': 'UEFA', 'luxembourg': 'UEFA',
    'russia': 'UEFA', 'belarus': 'UEFA', 'israel': 'UEFA',

    # CONMEBOL
    'brazil': 'CONMEBOL', 'argentina': 'CONMEBOL', 'uruguay': 'CONMEBOL', 
    'colombia': 'CONMEBOL', 'ecuador': 'CONMEBOL', 'chile': 'CONMEBOL', 
    'peru': 'CONMEBOL', 'paraguay': 'CONMEBOL', 'venezuela': 'CONMEBOL', 'bolivia': 'CONMEBOL',

    # CONCACAF
    'united states': 'CONCACAF', 'mexico': 'CONCACAF', 'canada': 'CONCACAF', 
    'costa rica': 'CONCACAF', 'panama': 'CONCACAF', 'jamaica': 'CONCACAF',
    'honduras': 'CONCACAF', 'el salvador': 'CONCACAF', 'haiti': 'CONCACAF',
    'curaçao': 'CONCACAF', 'trinidad & tobago': 'CONCACAF', 'guatemala': 'CONCACAF',

    # CAF
    'morocco': 'CAF', 'senegal': 'CAF', 'tunisia': 'CAF', 'nigeria': 'CAF', 
    'algeria': 'CAF', 'egypt': 'CAF', 'cameroon': 'CAF', 'ghana': 'CAF', 
    'mali': 'CAF', 'ivory coast': 'CAF', 'burkina faso': 'CAF', 'south africa': 'CAF',
    'dr congo': 'CAF', 'cabo verde': 'CAF', 'guinea': 'CAF', 'zambia': 'CAF',

    # AFC
    'japan': 'AFC', 'iran': 'AFC', 'south korea': 'AFC', 'australia': 'AFC', 
    'saudi arabia': 'AFC', 'qatar': 'AFC', 'iraq': 'AFC', 'uae': 'AFC', 
    'oman': 'AFC', 'uzbekistan': 'AFC', 'china': 'AFC', 'jordan': 'AFC', 
    'bahrain': 'AFC', 'syria': 'AFC', 'vietnam': 'AFC', 'thailand': 'AFC',

    # OFC
    'new zealand': 'OFC', 'new caledonia': 'OFC', 'fiji': 'OFC', 'solomon islands': 'OFC'
}

# Where we will store the calculated multipliers
CONFED_MULTIPLIERS = {}

FINALIZED_SLOTS = {
    'Path A': 'bosnia and herzegovina',
    'Path B': 'sweden',                  
    'Path C': 'turkey',                  
    'Path D': 'czech republic',          
    'ICP1': 'dr congo',                  
    'ICP2': 'iraq'                       
}

TEAM_TALENT = {}
TEAM_FORMATIONS = {}

ENGINE_SETTINGS = {
    'goal_scale': 1.15,
    'knockout_parity': 1.0,
    'volatility_scale': 1.10,
    'shootout_sensitivity': 0.5
}

def load_data():
    import unicodedata
    try:
        def safe_read(file, sep=',', base_dir=CORE_DIR):
            # Only load columns required for simulation logic
            cols = None
            if file == "results.csv":
                cols = ['date', 'home_team', 'away_team', 'home_score', 'away_score', 'tournament', 'neutral']
            elif file == "goalscorers.csv":
                cols = ['date', 'team', 'penalty', 'minute']
            
            data_path = file if file.startswith("/") else f"{base_dir}/{file}"
            try:
                df = pd.read_csv(data_path, sep=sep, encoding='utf-8-sig', on_bad_lines='skip', usecols=cols)
            except:
                df = pd.read_csv(data_path, sep=sep, encoding='latin1', on_bad_lines='skip', usecols=cols)
            
            for col in df.select_dtypes(include=['object']):
                if 'team' in col.lower() or 'nation' in col.lower():
                    for val in df[col].dropna().unique():
                        slug = get_slug(val)
                        if slug and slug not in PRETTY_NAMES:
                            PRETTY_NAMES[slug] = str(val).strip()
                df[col] = df[col].str.strip()
            return df

        # Append-only global history
        results_df = safe_read("results.csv", base_dir=CORE_DIR)
        goalscorers_df = safe_read("goalscorers.csv", base_dir=CORE_DIR)
        former_names_df = safe_read("former_names.csv", base_dir=CORE_DIR)

        # Frozen point-in-time tournament snapshot
        formation_df = safe_read("Formations.csv", base_dir=SNAPSHOT_DIR)
        player_df = safe_read("Player_Data.csv", base_dir=SNAPSHOT_DIR)
        roster_df = safe_read("Official_Rosters.tsv", sep='\t', base_dir=SNAPSHOT_DIR)
        
        return results_df, goalscorers_df, former_names_df, player_df, formation_df, roster_df
    except Exception as e:
        js.console.error(f"DATA LOAD ERROR: {e}")
        raise RuntimeError(f"Could not load CSV files: {e}")

def calculate_squad_ratings(player_df, formation_df, roster_df):
    if player_df is None: return {}
    import re
    import numpy as np
    import difflib
    
    # 1. Clean Player Data & Auto-Repair Swapped Age/Position/Club Columns
    player_df.columns = [str(c).strip().lower() for c in player_df.columns]
    if 'rat' not in player_df.columns and 'rating' in player_df.columns: player_df['rat'] = player_df['rating']

    pos_col = next((c for c in ['position(s)', 'pos', 'position'] if c in player_df.columns), 'position(s)')
    if pos_col not in player_df.columns: player_df[pos_col] = ''
    if 'club' not in player_df.columns: player_df['club'] = ''
    if 'age' not in player_df.columns: player_df['age'] = 28

    _pos_tokens = {
        'GK', 'ST', 'CF', 'FW', 'LW', 'RW', 'AML', 'AMR', 'AMC', 'CAM', 'AM',
        'DM', 'CDM', 'MC', 'CM', 'LM', 'RM', 'ML', 'MR', 'CB', 'DC', 'LB', 'RB',
        'DL', 'DR', 'LWB', 'RWB', 'WBL', 'WBR', 'WB', 'DF', 'MF', 'DEF', 'MID', 'ATT'
    }

    def _looks_like_pos(val):
        s = str(val).strip().upper()
        if not s or s in {'NAN', '-', '—'}: return False
        parts = [p.strip().replace('.', '') for p in s.split(',') if p.strip()]
        return bool(parts) and all(p in _pos_tokens or p == 'ETC' for p in parts)

    def _repair_player_row(row):
        age_v = str(row.get('age', '')).strip()
        pos_v = str(row.get(pos_col, '')).strip()
        club_v = str(row.get('club', '')).strip()

        # Fix Age <-> Position(s) swap (e.g., England: Alex Scott, Jacob Ramsey)
        if not re.fullmatch(r'\d+(\.\d+)?', age_v) and re.fullmatch(r'\d+(\.\d+)?', pos_v):
            age_v, pos_v = pos_v, age_v

        # Fix Position(s) <-> Club swap (e.g., Japan onward)
        if _looks_like_pos(club_v) and not _looks_like_pos(pos_v):
            pos_v, club_v = club_v, pos_v

        if club_v in {'-', '—', 'nan', 'NaN', 'Expired'}:
            club_v = ''
        return pd.Series([age_v, pos_v, club_v])

    player_df[['age', pos_col, 'club']] = player_df.apply(_repair_player_row, axis=1)
    player_df['rat'] = pd.to_numeric(player_df['rat'].astype(str).str.extract(r'(\d+)')[0], errors='coerce')
    player_df['player_slug'] = player_df.get('name', '').apply(get_player_slug)
    player_df['team_slug'] = player_df.get('nation', '').apply(get_slug)

    # Dynamic fallback medians
    normal_players = player_df[player_df['rat'] <= 86]
    team_medians = normal_players.groupby('team_slug')['rat'].median().to_dict()

    # 2. Process Official Roster Data
    if roster_df is not None and not roster_df.empty:
        roster_df.columns = [str(c).strip().lower() for c in roster_df.columns]
        
        # Dynamically detect name/team cols
        name_col = next((c for c in roster_df.columns if 'name' in c or 'player' in c), 'name')
        team_col = next((c for c in roster_df.columns if 'team' in c or 'nation' in c), 'team')
        
        roster_df['player_slug'] = roster_df.get(name_col, '').apply(get_player_slug)
        roster_df['team_slug'] = roster_df.get(team_col, '').apply(get_slug)
        
        roster_df['caps'] = pd.to_numeric(roster_df.get('caps', 0), errors='coerce').fillna(0)
        roster_df['age'] = pd.to_numeric(roster_df.get('age', 28), errors='coerce').fillna(28)
            
        # FIX: Added .copy() to prevent the SettingWithCopyWarning
        roster_df = roster_df.drop_duplicates(subset=['team_slug', 'player_slug']).copy()

        # Smart Name, Club, and Age Alignment
        if 'club' not in player_df.columns: player_df['club'] = ''
        player_df['age'] = pd.to_numeric(player_df.get('age', 28), errors='coerce').fillna(28)
        
        db_players_by_team = {}
        for t_slug, group in player_df.groupby('team_slug'):
            db_players_by_team[t_slug] = group[['player_slug', 'club', 'age']].to_dict('records')
            
        def clubs_match(c1, c2):
            if pd.isna(c1) or pd.isna(c2): return False
            
            # 1. Normalize accents (e.g., "Fenerbahçe" -> "fenerbahce", "São Paulo" -> "sao paulo")
            s1 = unicodedata.normalize('NFKD', str(c1)).encode('ascii', 'ignore').decode('utf-8').lower().strip()
            s2 = unicodedata.normalize('NFKD', str(c2)).encode('ascii', 'ignore').decode('utf-8').lower().strip()
            
            if not s1 or not s2: return False
            
            # Catch empty/free agents immediately so they don't falsely match each other
            empty_clubs = {'free agent', 'expired', '-', '—', '', 'none', 'unattached', 'nan'}
            if s1 in empty_clubs or s2 in empty_clubs:
                return False
                
            # 2. Exact or direct substring
            if s1 in s2 or s2 in s1: return True
            
            # 3. Word overlap (ignoring common fluff)
            w1 = set(re.findall(r'[a-z]+', s1))
            w2 = set(re.findall(r'[a-z]+', s2))
            
            # Expanded ignore list for global team prefixes/suffixes
            ignore = {'fc', 'cf', 'ac', 'as', 'ud', 'sc', 'de', 'la', 'the', 'club', 
                      'united', 'city', 'real', 'athletic', 'sporting', 'hotspur', 
                      'cd', 'ss', 'fk', 'nk', 'sv', 'rc', 'afc', 'al', 'el', 'st', 'san', 'di', 'da', 'do'}
                      
            if w1.intersection(w2) - ignore: return True
            
            # 4. Massive Dictionary of Known Shorthands/Acronyms & Translations
            pairs = [
                # England
                ('manchester', 'man'), ('spurs', 'tottenham'), ('wolves', 'wolverhampton'),
                ('nottm', 'nottingham'), ('sheff', 'sheffield'), ('brighton', 'hove'),
                ('villa', 'aston'), ('whu', 'west'), ('palace', 'crystal'), ('qpr', 'queens'),
                
                # Spain
                ('barca', 'barcelona'), ('atleti', 'atletico'), ('atl', 'atletico'), 
                ('sociedad', 'rso'), ('betis', 'rbb'), ('espanyol', 'rcde'), ('valencia', 'vcf'),
                
                # Italy
                ('inter', 'internazionale'), ('juve', 'juventus'), ('milan', 'milano'),
                ('roma', 'rome'), ('napoli', 'naples'), ('fiorentina', 'viola'), 
                ('lazio', 'ssl'), ('torino', 'toro'),
                
                # Germany
                ('bvb', 'dortmund'), ('gladbach', 'monchengladbach'), ('munich', 'munchen'),
                ('cologne', 'koln'), ('leverkusen', 'bayer'), ('leipzig', 'rb'), 
                ('schalke', 's04'), ('frankfurt', 'eintracht'), ('stuttgart', 'vfb'),
                
                # France
                ('psg', 'paris'), ('om', 'marseille'), ('ol', 'lyon'), ('losc', 'lille'),
                ('asse', 'etienne'), ('monaco', 'asm'), ('bordeaux', 'fcgb'),
                
                # Rest of Europe
                ('psv', 'eindhoven'), ('ajax', 'amsterdam'), ('gala', 'galatasaray'),
                ('fener', 'fenerbahce'), ('bjk', 'besiktas'), ('cp', 'lisbon'), 
                ('benfica', 'slb'), ('porto', 'fcp'), ('celtic', 'cfc'), ('rangers', 'rfc'),
                ('kiev', 'kyiv'), ('shakhtar', 'donetsk'), ('dinamo', 'dynamo'),
                ('red', 'crvena'), ('star', 'zvezda'), 
                
                # Americas & Rest of World
                ('boca', 'juniors'), ('river', 'plate'), ('flamengo', 'fla'),
                ('corinthians', 'sccp'), ('palmeiras', 'sep'), ('sao', 'spfc'),
                ('galaxy', 'lag'), ('nyrb', 'red'), ('nycfc', 'nyc'),
                ('yoko', 'yokohama'), ('melb', 'melbourne')
            ]
            
            for a, b in pairs:
                if (a in w1 and b in w2) or (b in w1 and a in w2): return True
                
            return False

        def ages_match(a1, a2):
            try:
                # Allow a 1-year margin of error for birthdays / data staleness
                return abs(float(a1) - float(a2)) <= 1.0
            except:
                return False

        roster_club_col = next((c for c in roster_df.columns if 'club' in c), 'club')

        def align_slug(row):
            t_slug = row['team_slug']
            p_slug = row['player_slug']
            r_club = row.get(roster_club_col, '')
            r_age = row.get('age', 28)
            
            if t_slug not in db_players_by_team: return p_slug
            
            db_candidates = db_players_by_team[t_slug]
            valid_slugs = [c['player_slug'] for c in db_candidates]
            
            # 1. Exact Match
            if p_slug in valid_slugs: return p_slug
            
            def get_generous_match(candidates, cutoff):
                matches = difflib.get_close_matches(p_slug, candidates, n=1, cutoff=cutoff)
                if matches: return matches[0]
                for vs in candidates:
                    if (len(p_slug) >= 3 and p_slug in vs) or (len(vs) >= 3 and vs in p_slug):
                        return vs
                return None

            high_conf = [] # BOTH Club and Age match
            med_conf = []  # EITHER Club or Age match
            
            for c in db_candidates:
                c_match = clubs_match(r_club, c.get('club', ''))
                a_match = ages_match(r_age, c.get('age', 28))
                
                if c_match and a_match: high_conf.append(c['player_slug'])
                elif c_match or a_match: med_conf.append(c['player_slug'])
                    
            # 2. High Confidence (Club + Age Match) -> Ultra generous name matching (50%)
            if high_conf:
                m = get_generous_match(high_conf, 0.50)
                if m: return m
                
            # 3. Medium Confidence (Club OR Age Match) -> Generous name matching (65%)
            if med_conf:
                m = get_generous_match(med_conf, 0.65)
                if m: return m

            # 4. Standard strict fallback (Name only, 85%)
            matches = difflib.get_close_matches(p_slug, valid_slugs, n=1, cutoff=0.85)
            if matches: return matches[0]
            
            contain_matches = []
            for vs in valid_slugs:
                if (len(p_slug) >= 4 and p_slug in vs) or (len(vs) >= 4 and vs in p_slug):
                    contain_matches.append(vs)
            
            if len(contain_matches) == 1:
                return contain_matches[0]
            elif len(contain_matches) > 1:
                contain_matches.sort(key=lambda x: abs(len(x) - len(p_slug)))
                return contain_matches[0]
            
            return p_slug

        roster_df['player_slug'] = roster_df.apply(align_slug, axis=1)

        # 3. Merge Datasets - STRICTLY KEEP ROSTER PLAYERS (right join)
        pool = pd.merge(player_df, roster_df, on=['team_slug', 'player_slug'], how='right', suffixes=('', '_c'))
    else:
        # Fallback if no roster provided
        pool = player_df.copy()
        pool['caps'], pool['age'], pool['status'], pool['captain?'] = 0, 28, '', ''

    def get_merged_val(row, col_name, default_val):
        val_c = row.get(f'{col_name}_c')
        if pd.notna(val_c) and str(val_c).strip().upper() != 'NAN' and str(val_c).strip() != '': return val_c
        val = row.get(col_name)
        if pd.notna(val) and str(val).strip().upper() != 'NAN' and str(val).strip() != '': return val
        return default_val

    # 4. Standardize Positional Units & Names
    def resolve_row(row):
        name = get_merged_val(row, 'name', 'Unknown Player')
        
        raw_p_pos = str(row.get('position(s)', '')).upper()
        raw_p_pos2 = str(row.get('pos', '')).upper()
        raw_p_pos3 = str(row.get('position a', '')).upper()
        raw_p_pos4 = str(row.get('pos_c', '')).upper() # Handles TSV merge suffix
        raw_c_pos = str(row.get('pos.', '')).upper()
        
        raw_club = str(row.get('club', '')).upper()
        raw_club_c = str(row.get('club_c', '')).upper()
        
        all_vals = [raw_p_pos, raw_p_pos2, raw_p_pos3, raw_p_pos4, raw_c_pos, raw_club, raw_club_c]
        valid_vals = [v.strip() for v in all_vals if v.strip() and v.strip() != 'NAN']
        
        known_pos = ['GK', 'ST', 'CF', 'FW', 'LW', 'RW', 'AML', 'AMR', 'AMC', 'CAM', 'DM', 'CDM', 'MC', 'CM', 'LM', 'RM', 'CB', 'DC', 'LB', 'RB', 'DL', 'DR', 'LWB', 'RWB', 'WB', 'DEF', 'MID', 'ATT', 'MF', 'DF']
        
        pos_cands = []
        club_cands = []
        
        for v in valid_vals:
            if any(p == v for p in known_pos) or (',' in v and len(v) < 15):
                if v not in pos_cands: pos_cands.append(v)
            else:
                if v not in club_cands: club_cands.append(v)
                
        detailed_pos = [p for p in pos_cands if ',' in p]
        if detailed_pos:
            true_pos = detailed_pos[0]
        elif pos_cands:
            true_pos = pos_cands[0]
        else:
            true_pos = ""
            
        if raw_club_c in club_cands:
            true_club = raw_club_c 
        elif club_cands:
            true_club = club_cands[-1]
        else:
            true_club = "Unknown"
            
        if 'GK' in true_pos or 'GK' == raw_c_pos: unit = 'GK'
        elif 'DF' in raw_c_pos or 'DEF' in true_pos: unit = 'DEF'
        elif 'FW' in raw_c_pos or 'ATT' in true_pos: unit = 'ATT'
        elif 'MF' in raw_c_pos or 'MID' in true_pos: unit = 'MID'
        else: unit = map_pos_to_unit(true_pos)
        
        display_pos = true_pos if true_pos else unit

        t_slug = row.get('team_slug', '')
        fallback_rat = team_medians.get(t_slug, 64.0) - 2.0
        
        try: rat = float(row.get('rat', fallback_rat))
        except: rat = fallback_rat
        if pd.isna(rat): rat = fallback_rat 
        
        def get_roles(pos_str):
            p = str(pos_str).upper()
            roles = set()
            if 'GK' in p: roles.add('GK')
            
            if any(x in p for x in ['ST', 'CF', 'FW']): roles.add('ST')
            if any(x in p for x in ['LW', 'RW', 'AML', 'AMR', 'WF', 'WING']): roles.add('W')
            
            if any(x in p for x in ['AMC', 'CAM', 'AM']): roles.add('AM')
            if any(x in p for x in ['DM', 'CDM']): roles.add('DM')
            if any(x in p for x in ['MC', 'CM', 'MF', 'MID']): roles.add('CM')
            if any(x in p for x in ['LM', 'RM', 'ML', 'MR', 'WIDE']): roles.add('WM')
            
            if any(x in p for x in ['CB', 'DC', 'SW', 'DF', 'DEF']): roles.add('CB')
            if any(x in p for x in ['LB', 'RB', 'DL', 'DR', 'FB']): roles.add('FB')
            if any(x in p for x in ['WB', 'LWB', 'RWB']): roles.add('WB')
            
            if not roles:
                if 'ATT' in p: roles.add('ST')
                elif 'MID' in p: roles.add('CM')
                elif 'DEF' in p: roles.add('CB')
                
            return list(roles) if roles else ['CM']
            
        role_list = get_roles(true_pos if true_pos else raw_c_pos)
        
        return pd.Series([name, display_pos, true_club.title(), unit, rat, role_list])
        
    pool[['display_name', 'display_pos', 'display_club', 'unit', 'rat', 'roles']] = pool.apply(resolve_row, axis=1)

    # 5. Calculate SELECTION SCORE
    pool['selection_score'] = pool['rat']
    pool = pool[pool['selection_score'] > 0]

    ROLE_PREFS = {
        'GK': [['GK'], [], [], ['GK']],
        'CB': [['CB'], ['FB', 'DM'], ['WB'], ['DEF']],
        'FB': [['FB', 'WB'], ['CB', 'WM'], ['W', 'DM'], ['DEF', 'MID']],
        'WB': [['WB', 'FB'], ['WM', 'W'], ['DM', 'AM'], ['DEF', 'MID']],
        'DM': [['DM'], ['CM'], ['CB', 'FB'], ['MID', 'DEF']],
        'CM': [['CM', 'DM'], ['AM', 'WM'], ['WB'], ['MID']],
        'WM': [['WM', 'W'], ['AM', 'CM'], ['WB', 'FB'], ['MID', 'ATT']],
        'AM': [['AM'], ['W', 'CM'], ['ST', 'WM'], ['MID', 'ATT']],
        'W':  [['W', 'WM'], ['AM', 'ST'], ['CM'], ['ATT', 'MID']],
        'ST': [['ST', 'CF'], ['W', 'AM'], ['WM'], ['ATT']]
    }

    def get_suitability_score(player, slot):
        rat = player['rat']
        p_roles = player['roles']
        p_unit = player['unit']
        prefs = ROLE_PREFS.get(slot, [['CM'], [], [], ['MID']])
        
        if any(r in p_roles for r in prefs[0]): return rat
        if any(r in p_roles for r in prefs[1]): return rat - 3.0
        if any(r in p_roles for r in prefs[2]): return rat - 6.0
        if p_unit in prefs[3]: return rat - 10.0
        return rat - 20.0

    team_ratings = {}
    
    # 6. Squad Building per Team
    for team_slug, group in pool.groupby('team_slug'):
        fmt_data = TEAM_FORMATIONS.get(team_slug, {})
        fmt_str = fmt_data.get('formation 1', '4-2-3-1') 
        slots = parse_formation_to_targets(fmt_str)
        squad_avg = group['rat'].mean() if not group.empty else 68

        unassigned_players = group.sort_values('selection_score', ascending=False).to_dict('records')
        unfilled_slots = slots.copy()
        
        starters = []
        
        # Greedy assignment to find the optimal Starting 11 based on assigned formation roles
        while unfilled_slots and unassigned_players:
            best_score = -999
            best_match = None
            
            for i, slot in enumerate(unfilled_slots):
                for j, p in enumerate(unassigned_players):
                    score = get_suitability_score(p, slot)
                    score += (p['rat'] / 1000.0) 
                    
                    if score > best_score:
                        best_score = score
                        best_match = (i, j)
            
            if best_match:
                slot_idx, player_idx = best_match
                p = unassigned_players.pop(player_idx)
                p['roster_status'] = 'Starter'
                starters.append(p)
                unfilled_slots.pop(slot_idx)
            else:
                break

        remaining_df = pd.DataFrame(unassigned_players)
        
        if not remaining_df.empty:
            gks = remaining_df[remaining_df['unit'] == 'GK'].sort_values('selection_score', ascending=False)
            outfield = remaining_df[remaining_df['unit'] != 'GK'].sort_values('selection_score', ascending=False)
        else:
            gks = pd.DataFrame()
            outfield = pd.DataFrame()

        backups = []
        fringe = []

        def pick_rem(pool_df, count, role, dest_list):
            picks = pool_df.head(count).copy()
            if not picks.empty:
                picks['roster_status'] = role
                dest_list.extend(picks.to_dict('records'))
            return pool_df.iloc[count:]
            
        # Backups (Targeting EXACTLY 26 players total = 11 Starters + 2 Backup GKs + 13 Backup Outfielders)
        gks = pick_rem(gks, 2, 'Backup', backups)
        outfield = pick_rem(outfield, 13, 'Backup', backups)
        
        pick_rem(gks, 99, 'Fringe', fringe)
        pick_rem(outfield, 99, 'Fringe', fringe)
        
        final_squad = pd.DataFrame(starters + backups + fringe)
        if final_squad.empty: continue

        final_units = {}
        for unit in ['GK', 'DEF', 'MID', 'ATT']:
            unit_df = final_squad[final_squad['unit'] == unit]
            s_rat = unit_df[unit_df['roster_status'] == 'Starter']['rat'].mean()
            b_rat = unit_df[unit_df['roster_status'] == 'Backup']['rat'].mean()
            f_rat = unit_df[unit_df['roster_status'] == 'Fringe']['rat'].mean()

            if pd.isna(s_rat): s_rat = squad_avg
            if pd.isna(b_rat): b_rat = max(50, s_rat - 5)
            if pd.isna(f_rat): f_rat = max(50, b_rat - 3)

            final_units[unit] = (s_rat * 0.75) + (b_rat * 0.20) + (f_rat * 0.05)

        overall_talent = (final_units['GK']*0.1 + final_units['DEF']*0.3 + 
                          final_units['MID']*0.3 + final_units['ATT']*0.3)
        
        fixed_top_players = []
        final_squad['status_rank'] = final_squad['roster_status'].map({'Starter': 1, 'Backup': 2, 'Fringe': 3})
        for _, row in final_squad.sort_values(by=['status_rank', 'rat'], ascending=[True, False]).iterrows():
            
            try: final_caps = int(float(get_merged_val(row, 'caps', 0)))
            except: final_caps = 0
                
            try: final_age = int(float(get_merged_val(row, 'age', 28)))
            except: final_age = 28
            
            cap_flag = str(row.get('captain?', row.get('captain?_c', ''))).lower()
            status_val = str(get_merged_val(row, 'status', ''))
            if 'captain' in cap_flag:
                status_val += " Captain"
            
            fixed_top_players.append({
                'name': str(row['display_name']),
                'pos': str(row['display_pos']),
                'club': str(row['display_club']),
                'unit': str(row['unit']),
                'rat': float(row['rat']),
                'caps': final_caps,
                'age': final_age,
                'status': status_val,
                'roster_status': str(row['roster_status'])
            })
        
        team_ratings[team_slug] = {
            'talent_score': overall_talent,
            'talent_weight': np.clip(overall_talent / 75.0, 0.85, 1.25),
            'rating_gk': final_units['GK'],
            'rating_def': final_units['DEF'],
            'rating_mid': final_units['MID'],
            'rating_att': final_units['ATT'],
            'formation': fmt_str,
            'top_players': fixed_top_players
        }
            
    return team_ratings

# =============================================================================
# --- PART 2: INITIALIZATION (OPTIMIZED) ---
# =============================================================================
def get_match_importance(tourney, match_date):
    t_str = str(tourney).lower()
    
    # 1. World Cup Finals (The absolute gold standard of data)
    if 'world cup' in t_str and 'qualification' not in t_str:
        return 1.2
    # 2. Continental Majors (Euros, Copa America)
    elif any(x in t_str for x in ['copa américa', 'euro', 'african cup', 'asian cup', 'gold cup']) and 'qualification' not in t_str:
        return 1.1
    # 3. Qualifiers & Nations League (Highly competitive)
    elif 'qualification' in t_str or 'nations league' in t_str:
        return 1.0
    # 4. Friendlies
    elif 'friendly' in t_str:
        # Pre-Tournament Friendlies (Usually played in May/June, or Nov for Qatar 2022)
        if match_date.month in [5, 6] or (match_date.year == 2022 and match_date.month == 11):
            return 0.7  # Teams play their starters, good data
        else:
            return 0.3  # Standard friendly, heavy rotation, mostly noise
    # 5. Minor Tournaments
    else:
        return 0.6

def get_k_factor(tourney, goal_diff, home_team, away_team):
    t_str = str(tourney)
     # --- CONFEDERATION LOOKUP
    tier_map = { 'UEFA': 1.0, 'CONMEBOL': 1.0, 'CAF': 0.9, 'AFC': 0.8, 'CONCACAF': 0.8, 'OFC': 0.7 }
    
    h_conf = TEAM_CONFEDS.get(home_team, 'OFC') 
    a_conf = TEAM_CONFEDS.get(away_team, 'OFC')
    
    if h_conf == a_conf:
        region_weight = tier_map.get(h_conf, 0.75)
    else:
        region_weight = (tier_map.get(h_conf, 0.75) + tier_map.get(a_conf, 0.75)) / 2.0

    # =========================================================
    # TIER -1: NON-FIFA / INDEPENDENT (The "Noise" Filter)
    # =========================================================
    # These tournaments are for non-FIFA members (e.g. Tibet, Kurdistan).
    # We set K extremely low to prevent them from affecting global FIFA rankings.
    if any(x in t_str for x in ['CONIFA', 'VIVA', 'Island Games', 'Wild Cup', 'ELF Cup', 'FIFI', 'Inter Games', 'Coupe de l\'Outre-Mer', 'Unity Cup']):
        return 5 

    # =========================================================
    # TIER 0: FRIENDLIES & MINOR INVITATIONALS
    # =========================================================
    # Catch specific friendly tournament names from your list
    if any(x in t_str for x in ['Friendly', 'FIFA Series', 'Kirin', 'King\'s Cup', 'Merdeka', 'Nehru', 'China Cup', 'Bangabandhu', 'Four Nations', 'Mundialito', 'Lunar New Year', 'Tournoi de France']):
        k = 15

    # =========================================================
    # TIER 1: WORLD CUP FINALS
    # =========================================================
    elif 'World Cup' in t_str and 'qualification' not in t_str:
        k = 65
    
    # =========================================================
    # TIER 2: CONTINENTAL MAJORS (FINALS)
    # =========================================================
    elif any(x in t_str for x in ['Copa América', 'UEFA Euro', 'African Cup of Nations', 'Asian Cup', 'Gold Cup', 'CONCACAF Championship', 'Oceania Nations Cup', 'CONMEBOL–UEFA Cup of Champions']) and 'qualification' not in t_str:
        k = 50
    # =========================================================
    # TIER 3: QUALIFIERS & MAJOR OFFICIAL (Weighted by Region)
    # =========================================================
    elif any(x in t_str for x in ['qualification', 'Nations League', 'Confederations Cup', 'Arab Cup', 'Gulf Cup']):
        # "qualification" catches: World Cup, Euro, Asian Cup, Gold Cup, etc.
        # "Nations League" catches: UEFA NL, CONCACAF NL
        k = 40 * region_weight
    # =========================================================
    # TIER 4: SUB-REGIONAL & OLYMPICS (Weighted by Region)
    # =========================================================
    # This tier is massive in your dataset. These are official but smaller than Continental Cups.
    elif any(x in t_str for x in ['AFF', 'ASEAN', 'EAFF', 'CAFA', 'WAFF', 'SAFF', 'CECAFA', 'COSAFA', 'WAFU', 'CEMAC', 'UNCAF', 'CFU', 'Caribbean Cup', 'Baltic Cup', 'Nordic', 'British Home', 'Pacific Games', 'Melanesian', 'Polynesian', 'Olympic Games', 'Asian Games', 'Pan American']):
        k = 25 * region_weight
    # =========================================================
    # DEFAULT CATCH-ALL
    # =========================================================
    else:
        k = 20

    if goal_diff <= 1:
        gd_factor = 1.0
    elif goal_diff == 2:
        gd_factor = 1.5
    else:
        gd_factor = (11.0 + goal_diff) / 8.0
        
    return k * gd_factor

def initialize_engine():
    try:
        return _initialize_engine_impl()
    except Exception as e:
        js.console.error(f"Error in initialize_engine: {e}")
        # Return safe defaults so the app can still start
        return {}, {}, 2.5, None

def _initialize_engine_impl():
    global TEAM_TALENT, TEAM_FORMATIONS, TEAM_HISTORY, TEAM_STATS, calculated_hfa, TEAM_CONFEDS
    
    # 1. SLUGIFY CONFEDERATIONS
    TEAM_CONFEDS = {get_slug(k): v for k, v in TEAM_CONFEDS.items()}
    
    results_df, scorers_df, df_names, player_df, formation_df, roster_df = load_data()

    load_r32_combinations()
    
    # 2. POPULATE FORMATIONS FIRST
    TEAM_FORMATIONS = {}
    if formation_df is not None:
        formation_df.columns = [str(c).strip().lower() for c in formation_df.columns]
        if 'nation' in formation_df.columns:
            for _, row in formation_df.iterrows():
                TEAM_FORMATIONS[get_slug(row['nation'])] = row.to_dict()

    # 3. THEN CALCULATE SQUAD RATINGS
    TEAM_TALENT = calculate_squad_ratings(player_df, formation_df, roster_df)

    try:
        if df_names is not None and 'old_name' in df_names.columns and 'new_name' in df_names.columns:
            NAME_MAP = dict(zip(df_names['old_name'], df_names['new_name']))
        else:
            NAME_MAP = {}
    except:
        NAME_MAP = {}

    if results_df is None: return {}, {}, 2.5, None

    # CRASH PROTECTION
    if 'date' not in results_df.columns:
        raise ValueError(f"CRITICAL: 'date' column missing in results.csv. Check if your URL returns a 404 HTML page instead of CSV. Columns found: {list(results_df.columns)}")

    results_df['date'] = pd.to_datetime(results_df['date'], errors='coerce')
    results_df = results_df.dropna(subset=['date', 'home_score', 'away_score', 'neutral'])
    
    # 1. Apply historical name changes (e.g. 'Soviet Union' -> 'Russia')
    results_df['home_team'] = results_df['home_team'].replace(NAME_MAP)
    results_df['away_team'] = results_df['away_team'].replace(NAME_MAP)

    # 2. Convert to Slugs (e.g. 'Curaçao' -> 'curacao')
    # This ensures that even if names differ slightly across files, they match here.
    results_df['home_team'] = results_df['home_team'].apply(get_slug)
    results_df['away_team'] = results_df['away_team'].apply(get_slug)

    # 3. Ensure scores are integers
    results_df = results_df.astype({'home_score': int, 'away_score': int})

    global RAW_RESULTS_DF
    RAW_RESULTS_DF = results_df.copy()

    # HFA CALC
    non_neutral = results_df[results_df['neutral'] == False]
    h_wins = len(non_neutral[non_neutral['home_score'] > non_neutral['away_score']])
    total_non_neutral = len(non_neutral)
    
    if total_non_neutral > 0:
        h_win_prob = h_wins / total_non_neutral
        h_win_prob = max(0.01, min(0.99, h_win_prob))
        global calculated_hfa
        calculated_hfa = round(-400 * math.log10(1/h_win_prob - 1))
    else:
        calculated_hfa = 100 
    
    js.console.log(f"Data-Driven HFA: {calculated_hfa}")
    elo_df = results_df.sort_values('date')

    team_elo = {}
    INITIAL_RATING = 1200
    RELEVANCE_CUTOFF = pd.to_datetime('2021-01-01') 
    
    global TEAM_HISTORY, TEAM_STATS
    TEAM_HISTORY = {} 
    TEAM_STATS = {}
    
    LATEST_DATE = elo_df['date'].max()
    all_teams_set = set(elo_df['home_team']).union(set(elo_df['away_team']))
    recent_residuals = {t: [] for t in all_teams_set}
    
    for t in all_teams_set:
        TEAM_STATS[t] = {
            'elo': INITIAL_RATING, 'notable_results': [],
            'fifa_rank': FIFA_RANKINGS.get(t, 999),
            'rec_weaker': [0, 0, 0], 'rec_similar': [0, 0, 0], 'rec_stronger': [0, 0, 0], 'rec_elite': [0, 0, 0],
            'pedigree_pts': 0,
            'upsets_major_won': 0,  'upsets_minor_won': 0, 'upsets_major_lost': 0, 'upsets_minor_lost': 0,
            'matches': 0, 'clean_sheets': 0, 'btts': 0, 'gf_avg': 0, 'ga_avg': 0, 'off': 1.0, 'def': 1.0,
            'penalties': 0, 'first_half': 0, 'late_goals': 0, 'total_goals_recorded': 0, 'form': []
        }

    matches_data = zip(elo_df['home_team'], elo_df['away_team'], elo_df['home_score'], elo_df['away_score'], elo_df['tournament'], elo_df['neutral'], elo_df['date'])

    for h, a, hs, as_, tourney, neutral, date in matches_data:
        rh = team_elo.get(h, INITIAL_RATING)
        ra = team_elo.get(a, INITIAL_RATING)

        if hs > as_:   res_h, res_a = 0, 2
        elif hs == as_: res_h, res_a = 1, 1
        else:          res_h, res_a = 2, 0
        
        t_str = str(tourney).lower()
        is_wc_finals = 'world cup' in t_str and 'qualification' not in t_str
        is_continental_finals = any(x in t_str for x in ['copa américa', 'euro', 'african cup', 'asian cup', 'gold cup']) and 'qualification' not in t_str

        if is_wc_finals or is_continental_finals:
            ped_val = 1.0 if is_wc_finals else 0.35
            TEAM_STATS[h]['pedigree_pts'] = TEAM_STATS[h].get('pedigree_pts', 0) + ped_val
            TEAM_STATS[a]['pedigree_pts'] = TEAM_STATS[a].get('pedigree_pts', 0) + ped_val

        diff_h = ra - rh 
        if ra >= 1800: TEAM_STATS[h]['rec_elite'][res_h] += 1
        elif diff_h > 75: TEAM_STATS[h]['rec_stronger'][res_h] += 1
        elif diff_h < -75: TEAM_STATS[h]['rec_weaker'][res_h] += 1
        else: TEAM_STATS[h]['rec_similar'][res_h] += 1

        diff_a = rh - ra 
        if rh >= 1800: TEAM_STATS[a]['rec_elite'][res_a] += 1
        elif diff_a > 75: TEAM_STATS[a]['rec_stronger'][res_a] += 1
        elif diff_a < -75: TEAM_STATS[a]['rec_weaker'][res_a] += 1
        else: TEAM_STATS[a]['rec_similar'][res_a] += 1

        if date > RELEVANCE_CUTOFF:
            if is_wc_finals or is_continental_finals:
                w = calculate_recency_weight(date, LATEST_DATE) 
                TEAM_STATS[h]['ko_exp_weighted'] = TEAM_STATS[h].get('ko_exp_weighted', 0) + w
                TEAM_STATS[a]['ko_exp_weighted'] = TEAM_STATS[a].get('ko_exp_weighted', 0) + w

            def record_upset(team, opp, score_str, elo_diff, type_code, match_date):
                TEAM_STATS[team]['notable_results'].append({
                    'opp': opp, 'score': score_str, 'diff': abs(int(elo_diff)), 'date': match_date, 'type': type_code
                })
            
            score_h = f"{hs}-{as_}"
            if res_h == 0: 
                # ---- NEW: Track Best Win (Home) ----
                if ra > TEAM_STATS[h].get('best_win_elo', 0):
                    TEAM_STATS[h]['best_win_elo'] = ra
                    TEAM_STATS[h]['best_win'] = f"{a.title()} ({score_h})"
                # ------------------------------------
                if diff_h > 300:   
                    TEAM_STATS[h]['upsets_major_won'] += 1
                    record_upset(h, a, score_h, diff_h, "WON_MAJOR", date)
                elif diff_h > 150: 
                    TEAM_STATS[h]['upsets_minor_won'] += 1
                    record_upset(h, a, score_h, diff_h, "WON_MINOR", date)
            if res_h == 2: 
                if diff_h < -300:   
                    TEAM_STATS[h]['upsets_major_lost'] += 1
                    record_upset(h, a, score_h, diff_h, "LOST_MAJOR", date)
                elif diff_h < -150: TEAM_STATS[h]['upsets_minor_lost'] += 1
            
            score_a = f"{as_}-{hs}"
            if res_a == 0: 
                # ---- NEW: Track Best Win (Away) ----
                if rh > TEAM_STATS[a].get('best_win_elo', 0):
                    TEAM_STATS[a]['best_win_elo'] = rh
                    TEAM_STATS[a]['best_win'] = f"{h.title()} ({score_a})"
                # ------------------------------------
                if diff_a > 300:   
                    TEAM_STATS[a]['upsets_major_won'] += 1
                    record_upset(a, h, score_a, diff_a, "WON_MAJOR", date)
                elif diff_a > 150: 
                    TEAM_STATS[a]['upsets_minor_won'] += 1
                    record_upset(a, h, score_a, diff_a, "WON_MINOR", date)
        
        if h not in TEAM_HISTORY: TEAM_HISTORY[h] = {'dates': [], 'elo': []}
        if a not in TEAM_HISTORY: TEAM_HISTORY[a] = {'dates': [], 'elo': []}
        
        dr = rh - ra + (calculated_hfa if not neutral else 0)
        we_h = 1 / (10**(-dr/400) + 1)
        W_h = 1.0 if hs > as_ else (0.5 if hs == as_ else 0.0)
        
        k = get_k_factor(tourney, abs(hs - as_), h, a)
        change = k * (W_h - we_h)

        if date > RELEVANCE_CUTOFF:
            weight = calculate_recency_weight(date, LATEST_DATE) * get_match_importance(tourney, date)
            res_h_vol = (W_h - we_h)**2
            recent_residuals[h].append((weight, res_h_vol))
            res_a_vol = ((1.0 - W_h) - (1.0 - we_h))**2
            recent_residuals[a].append((weight, res_a_vol))
        
        team_elo[h] = rh + change
        team_elo[a] = ra - change
        
        TEAM_HISTORY[h]['dates'].append(date); TEAM_HISTORY[h]['elo'].append(team_elo[h])
        TEAM_HISTORY[a]['dates'].append(date); TEAM_HISTORY[a]['elo'].append(team_elo[a])

    for t in all_teams_set:
        TEAM_STATS[t]['elo'] = team_elo.get(t, INITIAL_RATING)

    recent_df = elo_df[elo_df['date'] > RELEVANCE_CUTOFF]
    if len(recent_df) > 0:
        LATEST_DATE = recent_df['date'].max()
        avg_goals_global = (recent_df['home_score'].mean() + recent_df['away_score'].mean()) / 2
    else:
        LATEST_DATE = pd.to_datetime('today')
        avg_goals_global = 1.25
    
    team_recent_aggregates = {t: {'gf':0, 'ga':0, 'eff_games':0, 'opp_elo_sum':0} for t in all_teams_set}
    
    for _, row in recent_df.iterrows():
        h, a = row['home_team'], row['away_team']
        hs, as_ = row['home_score'], row['away_score']
        match_date = row['date']
        
        h_elo = TEAM_STATS.get(h, {}).get('elo', 1200)
        a_elo = TEAM_STATS.get(a, {}).get('elo', 1200)

        weight = calculate_recency_weight(match_date, LATEST_DATE) * get_match_importance(row['tournament'], match_date)

        if h in TEAM_STATS:
            TEAM_STATS[h]['matches'] += 1
            res = 'W' if hs > as_ else ('L' if hs < as_ else 'D')
            TEAM_STATS[h]['form'].append(res)
            
            agg = team_recent_aggregates[h]
            agg['gf'] += (hs * weight)
            agg['ga'] += (as_ * weight)
            agg['eff_games'] += weight       
            agg['opp_elo_sum'] += (a_elo * weight)
            
            if as_ == 0: TEAM_STATS[h]['clean_sheets'] += 1
            if hs > 0 and as_ > 0: TEAM_STATS[h]['btts'] += 1

        if a in TEAM_STATS: 
            TEAM_STATS[a]['matches'] += 1
            res = 'W' if as_ > hs else ('L' if as_ < hs else 'D')
            TEAM_STATS[a]['form'].append(res)

            agg = team_recent_aggregates[a]
            agg['gf'] += (as_ * weight)
            agg['ga'] += (hs * weight)
            agg['eff_games'] += weight
            agg['opp_elo_sum'] += (h_elo * weight)
            
            if hs == 0: TEAM_STATS[a]['clean_sheets'] += 1
            if hs > 0 and as_ > 0: TEAM_STATS[a]['btts'] += 1

    if scorers_df is not None and 'team' in scorers_df.columns and 'date' in scorers_df.columns:
        # Replaced the .str.lower().str.strip() with a full apply(get_slug)
        scorers_df['team'] = scorers_df['team'].replace(NAME_MAP).apply(get_slug)
        scorers_df['date'] = pd.to_datetime(scorers_df['date'], errors='coerce')
        modern_scorers = scorers_df[
            (scorers_df['date'] > RELEVANCE_CUTOFF) & (scorers_df['date'] < cutoff_dt)
        ]
        
        for _, row in modern_scorers.iterrows():
            t = row['team']
            if t in TEAM_STATS:
                weight = calculate_recency_weight(row['date'], LATEST_DATE)
                TEAM_STATS[t]['total_goals_recorded'] += weight
                if 'penalty' in row and row['penalty']: TEAM_STATS[t]['penalties'] += weight
                try:
                    if 'minute' in row and pd.notnull(row['minute']):
                        minute = float(str(row['minute']).split('+')[0])
                        if minute <= 45: TEAM_STATS[t]['first_half'] += weight
                        if minute >= 75: TEAM_STATS[t]['late_goals'] += weight
                except: pass

    active_elos = [s['elo'] for s in TEAM_STATS.values()]
    GLOBAL_ELO_MEAN = sum(active_elos) / len(active_elos) if active_elos else 1500

    global TEAM_PROFILES
    TEAM_PROFILES = {}
    REGRESSION_DUMMY_GAMES = 6
    
    for t, s in TEAM_STATS.items():
        agg = team_recent_aggregates[t]
        
        denom = agg['eff_games'] + REGRESSION_DUMMY_GAMES
        numerator_gf = agg['gf'] + (REGRESSION_DUMMY_GAMES * avg_goals_global)
        numerator_ga = agg['ga'] + (REGRESSION_DUMMY_GAMES * avg_goals_global)
        
        raw_gf_avg = numerator_gf / denom
        raw_ga_avg = numerator_ga / denom
        s['gf_avg'] = raw_gf_avg
        s['ga_avg'] = raw_ga_avg 
        
        if agg['eff_games'] > 0: avg_opp_elo = agg['opp_elo_sum'] / agg['eff_games']
        else: avg_opp_elo = GLOBAL_ELO_MEAN
            
        weighted_opp_elo = (avg_opp_elo * agg['eff_games'] + GLOBAL_ELO_MEAN * REGRESSION_DUMMY_GAMES) / denom
        difficulty_ratio = weighted_opp_elo / GLOBAL_ELO_MEAN
        
        # Exponentially scale the difficulty ratio and widen the bounds.
        # Playing 1000 Elo teams (0.66 ratio) now severely punishes raw stats.
        sos_weight_off = np.clip(difficulty_ratio ** 2.0, 0.4, 1.6)
        adjusted_off = (raw_gf_avg / avg_goals_global) * sos_weight_off

        # Defense is also scaled exponentially. Conceding against minnows hurts badly.
        sos_weight_def = np.clip(difficulty_ratio ** 2.0, 0.4, 1.6)
        adjusted_def = (raw_ga_avg / avg_goals_global) / sos_weight_def

        elo_ratio = s['elo'] / GLOBAL_ELO_MEAN
        elo_off = elo_ratio ** 1.2
        elo_def = 1.0 / (elo_ratio ** 1.2) 
        
        elo_off = np.clip(elo_off, 0.5, 2.5)
        elo_def = np.clip(elo_def, 0.5, 2.5)

        elo_off_log = np.log(elo_off)
        elo_def_log = np.log(elo_def)

        # Shift weight slightly more towards Elo. International stats are highly 
        # confederation-dependent, so Elo serves as the true global equalizer.
        STAT_WEIGHT = 0.45  
        ELO_WEIGHT  = 0.55

        final_off_log = STAT_WEIGHT * np.log(adjusted_off) + ELO_WEIGHT * elo_off_log
        s['off'] = np.exp(final_off_log)

        final_def_log = STAT_WEIGHT * np.log(adjusted_def) + ELO_WEIGHT * elo_def_log
        s['def'] = np.exp(final_def_log)
        
        s['off'] = np.clip(s['off'], 0.5, 2.2) 
        s['def'] = np.clip(s['def'], 0.5, 2.2) 

        s['adj_gf'] = s['off'] * avg_goals_global
        s['adj_ga'] = s['def'] * avg_goals_global

        recent_form = s['form'][-5:] 
        s['form'] = "".join(recent_form) if recent_form else "-----"
        m = s['matches']
        g = s['total_goals_recorded']
        
        s['cs_pct'] = (s['clean_sheets'] / m * 100) if m > 0 else 0
        s['btts_pct'] = (s['btts'] / m * 100) if m > 0 else 0            
        s['pen_pct'] = (s['penalties'] / g * 100) if g > 0 else 0
        s['fh_pct'] = (s['first_half'] / g * 100) if g > 0 else 0
        s['late_pct'] = (s['late_goals'] / g * 100) if g > 0 else 0
        
        if t in recent_residuals and recent_residuals[t]:
            num = sum(w * r for w, r in recent_residuals[t])
            den = sum(w for w, r in recent_residuals[t])
            s['volatility'] = np.clip(num / den, 0.05, 0.18)
        else:
            s['volatility'] = 0.15
        
        if t in TEAM_HISTORY and len(TEAM_HISTORY[t]['elo']) >= 10:
            s['momentum'] = (TEAM_HISTORY[t]['elo'][-1] - TEAM_HISTORY[t]['elo'][-10]) / 100
        else:
            s['momentum'] = 0.0        

    return TEAM_STATS, TEAM_PROFILES, AVG_GOALS, results_df

# =============================================================================
# --- PART 3: SIMULATION ---
# =============================================================================
def calculate_confed_strength(results_df=None):
    global CONFED_MULTIPLIERS
    
    if results_df is None:
        results_df = load_data()[0] 
        if results_df is not None and 'date' in results_df.columns:
            results_df['date'] = pd.to_datetime(results_df['date'], errors='coerce')
            
    if results_df is None or 'date' not in results_df.columns:
        for confed in set(TEAM_CONFEDS.values()):
            CONFED_MULTIPLIERS[confed] = 0.85
        return

    recent_cutoff = pd.to_datetime('2014-01-01')
    modern_df = results_df[results_df['date'] > recent_cutoff]
    
    confed_performance = {c: {'pts': 0, 'matches': 0} for c in set(TEAM_CONFEDS.values())}
    
    for _, row in modern_df.iterrows():
        h_conf = TEAM_CONFEDS.get(row['home_team'].lower(), 'OFC')
        a_conf = TEAM_CONFEDS.get(row['away_team'].lower(), 'OFC')
        
        if h_conf != a_conf:
            confed_performance[h_conf]['matches'] += 1
            confed_performance[a_conf]['matches'] += 1
            if row['home_score'] > row['away_score']:
                confed_performance[h_conf]['pts'] += 1
            elif row['away_score'] > row['home_score']:
                confed_performance[a_conf]['pts'] += 1
            else:
                confed_performance[h_conf]['pts'] += 0.5
                confed_performance[a_conf]['pts'] += 0.5

    for confed, data in confed_performance.items():
        if data['matches'] > 0:
            win_rate = data['pts'] / data['matches']
            CONFED_MULTIPLIERS[confed] = round(0.8 + (win_rate * 0.4), 3)
        else:
            CONFED_MULTIPLIERS[confed] = 0.85 

def engineer_team_signatures(results_df):
    global TEAM_PROFILES, ADVANCED_TEAM_DATA
    TEAM_PROFILES = {}
    ADVANCED_TEAM_DATA = {} 
    
    if results_df is None or 'date' not in results_df.columns:
        for team in TEAM_STATS.keys():
            true_vol = TEAM_STATS[team].get('volatility', 0.15)
            TEAM_PROFILES[team] = "Balanced"
            ADVANCED_TEAM_DATA[team] = {'type': 'Balanced', 'poss': 0.5, 'press': 0.5, 'dir': 0.5, 'vol': true_vol}
            TEAM_STATS[team]['engineered_xg'] = 1.25
            TEAM_STATS[team]['pace_factor'] = 1.0
        return

    modern_df = results_df[results_df['date'] > pd.to_datetime('2012-01-01')].copy()
    global_avg = (modern_df['home_score'].mean() + modern_df['away_score'].mean()) / 2

    for team in TEAM_STATS.keys():
        t_games = modern_df[(modern_df['home_team'] == team) | (modern_df['away_team'] == team)]
        stats = TEAM_STATS[team]
        
        true_vol = stats.get('volatility', 0.15)
        
        if len(t_games) < 5:
            TEAM_PROFILES[team] = "Balanced"
            ADVANCED_TEAM_DATA[team] = {'type': 'Balanced', 'poss': 0.5, 'press': 0.5, 'dir': 0.5, 'vol': true_vol}
            continue

        off_res = []
        def_res = []
        pace_res = [] 
        
        for _, row in t_games.iterrows():
            is_home = row['home_team'] == team
            opp = row['away_team'] if is_home else row['home_team']
            scored = row['home_score'] if is_home else row['away_score']
            conceded = row['away_score'] if is_home else row['home_score']
            
            opp_ga = TEAM_STATS.get(opp, {}).get('ga_avg', global_avg)
            opp_gf = TEAM_STATS.get(opp, {}).get('gf_avg', global_avg)
            
            off_res.append(scored / max(opp_ga, 0.4))
            def_res.append(conceded / max(opp_gf, 0.4))
            pace_res.append((scored + conceded) / (global_avg * 2))

        avg_off = np.mean(off_res)
        avg_def = np.mean(def_res)
        avg_pace = np.mean(pace_res)

        if avg_pace > 1.15 and true_vol > 0.18: style = "Chaos & Intensity"
        elif avg_pace < 0.90 and avg_def < 0.95: style = "Compact Block"
        elif avg_off > 1.15 and avg_pace > 1.1: style = "Vertical Control"
        elif avg_off > 1.1 and avg_def > 1.1: style = "Direct-Physical"
        else: style = "Balanced"

        TEAM_PROFILES[team] = style
        
        control_index = np.clip((stats.get('elo', 1500) - 1000) / 1000.0, 0.2, 0.95)
        openness_index = np.clip(avg_pace * 0.50, 0.2, 0.95)
        efficiency_index = np.clip((avg_off / (avg_def + 0.1)) * 0.35, 0.2, 0.95)

        ADVANCED_TEAM_DATA[team] = {
            'type': style,
            'poss': control_index,   
            'press': openness_index, 
            'dir': efficiency_index, 
            'vol': true_vol          
        }
        
        stats['engineered_xg'] = avg_off
        stats['pace_factor'] = avg_pace

TEAM_PRECOMPUTE = {}

def get_talent_elo(raw_rating, stats_dict=None):
    """
    Maps a team's Squad OVR onto the same mean & spread as real Elo
    (falls back to main.py's 25-Elo-per-point scale if stats are unavailable).
    """
    src = stats_dict if stats_dict is not None else TEAM_STATS
    pairs = [
        (src[t]['elo'], TEAM_TALENT[t]['talent_score'])
        for t in TEAM_TALENT
        if t in src and TEAM_TALENT[t].get('talent_score', 0) > 0
    ]
    if len(pairs) >= 10:
        elos = np.array([p[0] for p in pairs], dtype=float)
        tals = np.array([p[1] for p in pairs], dtype=float)
        t_std = float(np.std(tals))
        if t_std > 0.1:
            return float(np.mean(elos) + ((raw_rating - float(np.mean(tals))) / t_std) * float(np.std(elos)))
    return 1500.0 + ((raw_rating - 70.0) / 8.0) * 200.0


def precompute_match_data():
    global TEAM_PRECOMPUTE
    TEAM_PRECOMPUTE = {}
    
    # 1. Dynamically read slider percentage from UI
    try:
        slider_val = float(js.document.getElementById("slider-elo-weight").value)
        elo_weight_pct = slider_val / 100.0
    except Exception:
        elo_weight_pct = 0.57  # Fallback default

    try:
        goal_scale = float(js.document.getElementById("slider-goal-scale").value) / 100.0
    except Exception:
        goal_scale = 1.0

    try:
        knockout_parity = float(js.document.getElementById("slider-knockout-parity").value) / 100.0
    except Exception:
        knockout_parity = 1.0

    try:
        volatility_scale = float(js.document.getElementById("slider-volatility-scale").value) / 100.0
    except Exception:
        volatility_scale = 1.0

    try:
        shootout_sensitivity = float(js.document.getElementById("slider-shootout-sensitivity").value) / 100.0
    except Exception:
        shootout_sensitivity = 0.5

    ENGINE_SETTINGS.update({
        'goal_scale': goal_scale,
        'knockout_parity': knockout_parity,
        'volatility_scale': volatility_scale,
        'shootout_sensitivity': shootout_sensitivity
    })
        
    talent_weight_pct = 1.0 - elo_weight_pct

    for t, s in TEAM_STATS.items():
        clean_name = str(t).lower().strip()
        talent = TEAM_TALENT.get(clean_name, {'talent_weight': 0.9, 'talent_score': 64.0})
        
        base_elo = s.get('elo', 1400)
        
        # Translate FIFA rating (0-99) into a "Talent Elo" equivalent
        raw_rating = talent.get('talent_score', 70.0)
        talent_elo = get_talent_elo(raw_rating)
        
        # 2. Apply the dynamic mathematical blend
        blended_elo = (base_elo * elo_weight_pct) + (talent_elo * talent_weight_pct)

        pen_skill = s.get('pen_pct', 5) / 100.0 
        experience = np.clip(s.get('ko_exp_weighted', 0) / 20.0, 0, 0.1)

        t_weight = talent.get('talent_weight', 1.0)
        enhanced_t_weight = t_weight ** 1.35

        TEAM_PRECOMPUTE[clean_name] = {
            'elo': blended_elo,
            'xg_coeff': s.get('off', 1.0),
            'xga_coeff': s.get('def', 1.0),
            'pace': s.get('pace_factor', 1.0),
            'vol': s.get('volatility', 0.15),
            'composure': np.clip(s.get('ko_exp_weighted', 0) / 10.0, 0, 1.0)
        }

def sim_match(t1, t2, knockout=False):
    # Convert both names to slugs immediately
    t1 = get_slug(t1) 
    t2 = get_slug(t2)
    
    p1 = TEAM_PRECOMPUTE.get(t1)
    p2 = TEAM_PRECOMPUTE.get(t2)

    # If a team is truly missing, return a draw/default 
    # instead of a guaranteed 1-0 win for Team A.
    if not p1 or not p2: 
        return (t1, 0, 0, 'reg') if knockout else ('draw', 0, 0)

    # 1. Match Environment 
    pace = (p1['pace'] + p2['pace']) / 2
    # Knockout matches are tighter -> fewer goals = more draws = better underdog odds
    intensity = 0.9 if knockout else 1.0 
    total_match_goals = AVG_GOALS * pace * intensity * ENGINE_SETTINGS.get('goal_scale', 1.0)
    
    dr = p1['elo'] - p2['elo']
    
    # 3. Elo Probability Distribution
    # Increase the divisor strictly for knockouts to simulate tournament parity
    active_divisor = 700 * ENGINE_SETTINGS.get('knockout_parity', 1.0) if knockout else 620
    win_prob = 1 / (10**(-dr/active_divisor) + 1)
    
    # Convert win probability into an odds ratio, capping to prevent extreme math errors
    ratio = max(0.08, min(20.0, win_prob / max(0.001, (1.0 - win_prob))))
    
    # Scale expected goals by the square root of the ratio to keep things realistic
    elo_lam1 = (total_match_goals / 2) * (ratio ** 0.5)
    elo_lam2 = (total_match_goals / 2) / (ratio ** 0.5)

    # 4. Tactical Stat Flavor
    # Uses raw xga_coeff. A bad defense (>1.0) will boost stat_lam1.
    stat_lam1 = (total_match_goals / 2) * p1['xg_coeff'] * p2['xga_coeff']
    stat_lam2 = (total_match_goals / 2) * p2['xg_coeff'] * p1['xga_coeff']

    # 5. The Master Blend
    # The Elo portion uses def_check. A good defense (<1.0) will shrink it. 
    # A bad defense is capped at 1.0, so the Elo blowout doesn't get exponentially worse.
    def_check_1 = min(1.0, p2['xga_coeff'] ** 0.5)
    def_check_2 = min(1.0, p1['xga_coeff'] ** 0.5)
    
    lam1 = max(0.1, (elo_lam1 * 0.65 * def_check_1) + (stat_lam1 * 0.35))
    lam2 = max(0.1, (elo_lam2 * 0.65 * def_check_2) + (stat_lam2 * 0.35))
    
    # 6. Consistency/Clinical Bonus
    lam1 *= (1.0 + max(0, 0.15 - p1['vol']) * 0.1)
    lam2 *= (1.0 + max(0, 0.15 - p2['vol']) * 0.1)

    # 7. THE ROLL (Gamma-Poisson Distribution)
    def roll(l, v, c, is_ko):
        if is_ko:
            # Underdogs keep high variance, top teams get a slightly smaller composure buff
            active_vol = v * (1.35 - (c * 0.35)) * ENGINE_SETTINGS.get('volatility_scale', 1.0)
        else:
            active_vol = v * ENGINE_SETTINGS.get('volatility_scale', 1.0)
        if active_vol > 0:
            l = np.random.gamma(1/active_vol, l * active_vol)
        return np.random.poisson(max(0.05, l))

    g1 = roll(lam1, p1['vol'], p1['composure'], knockout)
    g2 = roll(lam2, p2['vol'], p2['composure'], knockout)

    # 8. RESOLUTION
    if g1 > g2: return (t1, g1, g2, 'reg') if knockout else (t1, g1, g2)
    if g2 > g1: return (t2, g1, g2, 'reg') if knockout else (t2, g1, g2)
    if not knockout: return 'draw', g1, g2

    # Extra Time (Approx 1/3 of match time)
    g1 += roll(lam1 * 0.33, p1['vol'], p1['composure'], True)
    g2 += roll(lam2 * 0.33, p2['vol'], p2['composure'], True)
    if g1 > g2: return t1, g1, g2, 'aet'
    if g2 > g1: return t2, g1, g2, 'aet'
    
    # Penalties (Pressure + Skill + Luck)
    # Reduced the Elo advantage to make shootouts more of a 50/50 lottery
    shootout_sensitivity = ENGINE_SETTINGS.get('shootout_sensitivity', 0.5)
    win_chance = 0.5 + (dr / 3500.0) * shootout_sensitivity + ((p1['composure'] - p2['composure']) * 0.05) * shootout_sensitivity
    winner = t1 if random.random() < np.clip(win_chance, 0.40, 0.60) else t2
    return winner, g1, g2, 'pks'


def predict_match_distribution(t1, t2, knockout=False, reps=2000):
    """
    Fast vectorized mirror of sim_match() for backtest match replay and H2H audits.
    Returns 90-min 1X2 probs, Over 2.5, BTTS, expected goals, and (if knockout) advance probs.
    """
    t1 = get_slug(t1)
    t2 = get_slug(t2)
    p1 = TEAM_PRECOMPUTE.get(t1)
    p2 = TEAM_PRECOMPUTE.get(t2)

    if not p1 or not p2:
        return {
            'p_h': 1/3, 'p_d': 1/3, 'p_a': 1/3,
            'p_adv_h': 0.5, 'p_adv_a': 0.5, 'p_et': 0.0,
            'exp_g1': 1.2, 'exp_g2': 1.2, 'p_over25': 0.5, 'p_btts': 0.5, 'p_cs': 0.5
        }

    pace = (p1['pace'] + p2['pace']) / 2.0
    intensity = 0.9 if knockout else 1.0
    total_match_goals = AVG_GOALS * pace * intensity * ENGINE_SETTINGS.get('goal_scale', 1.0)
    dr = p1['elo'] - p2['elo']

    active_divisor = 700.0 * ENGINE_SETTINGS.get('knockout_parity', 1.0) if knockout else 620.0
    win_prob = 1.0 / (10.0 ** (-dr / active_divisor) + 1.0)
    ratio = max(0.08, min(20.0, win_prob / max(0.001, (1.0 - win_prob))))

    elo_lam1 = (total_match_goals / 2.0) * (ratio ** 0.5)
    elo_lam2 = (total_match_goals / 2.0) / (ratio ** 0.5)

    stat_lam1 = (total_match_goals / 2.0) * p1['xg_coeff'] * p2['xga_coeff']
    stat_lam2 = (total_match_goals / 2.0) * p2['xg_coeff'] * p1['xga_coeff']

    def_check_1 = min(1.0, p2['xga_coeff'] ** 0.5)
    def_check_2 = min(1.0, p1['xga_coeff'] ** 0.5)

    lam1 = max(0.1, (elo_lam1 * 0.65 * def_check_1) + (stat_lam1 * 0.35))
    lam2 = max(0.1, (elo_lam2 * 0.65 * def_check_2) + (stat_lam2 * 0.35))

    lam1 *= (1.0 + max(0.0, 0.15 - p1['vol']) * 0.1)
    lam2 *= (1.0 + max(0.0, 0.15 - p2['vol']) * 0.1)

    vol_scale = ENGINE_SETTINGS.get('volatility_scale', 1.0)

    def roll_vec(l, v, c, is_ko, n):
        active_vol = (v * (1.35 - (c * 0.35)) * vol_scale) if is_ko else (v * vol_scale)
        if active_vol > 0:
            l_arr = np.random.gamma(1.0 / active_vol, l * active_vol, size=n)
        else:
            l_arr = np.full(n, l)
        return np.random.poisson(np.maximum(0.05, l_arr))

    g1 = roll_vec(lam1, p1['vol'], p1['composure'], knockout, reps)
    g2 = roll_vec(lam2, p2['vol'], p2['composure'], knockout, reps)

    p_h = float(np.mean(g1 > g2))
    p_d = float(np.mean(g1 == g2))
    p_a = float(np.mean(g2 > g1))

    g1_final = g1.copy()
    g2_final = g2.copy()
    p_adv_h = p_h + 0.5 * p_d
    p_et = 0.0

    if knockout:
        draw_mask = (g1 == g2)
        n_draws = int(np.sum(draw_mask))
        p_et = n_draws / reps
        adv_h = (g1 > g2).copy()

        if n_draws > 0:
            et1 = roll_vec(lam1 * 0.33, p1['vol'], p1['composure'], True, n_draws)
            et2 = roll_vec(lam2 * 0.33, p2['vol'], p2['composure'], True, n_draws)
            g1_final[draw_mask] += et1
            g2_final[draw_mask] += et2

            et_win_h = et1 > et2
            et_draw = et1 == et2
            adv_sub = et_win_h.copy()

            n_pk = int(np.sum(et_draw))
            if n_pk > 0:
                sens = ENGINE_SETTINGS.get('shootout_sensitivity', 0.5)
                pk_chance = float(np.clip(
                    0.5 + (dr / 3500.0) * sens + ((p1['composure'] - p2['composure']) * 0.05) * sens,
                    0.40, 0.60
                ))
                adv_sub[et_draw] = np.random.random(n_pk) < pk_chance

            adv_h[draw_mask] = adv_sub

        p_adv_h = float(np.mean(adv_h))

    return {
        'p_h': p_h,
        'p_d': p_d,
        'p_a': p_a,
        'p_adv_h': p_adv_h,
        'p_adv_a': 1.0 - p_adv_h,
        'p_et': p_et,
        'exp_g1': float(np.mean(g1_final)),
        'exp_g2': float(np.mean(g2_final)),
        'p_over25': float(np.mean((g1_final + g2_final) >= 3)),
        'p_btts': float(np.mean((g1_final > 0) & (g2_final > 0))),
        'p_cs': float(np.mean((g1_final == 0) | (g2_final == 0)))
    }


def run_simulation(verbose=False, quiet=False, fast_mode=False, finalized_slots=None):
    structured_groups = {} if not fast_mode else None
    structured_bracket = [] if not fast_mode else None
    group_matches_log = {} if not fast_mode else None

    if finalized_slots is None:
        slots = FINALIZED_SLOTS.copy()
    else:
        slots = finalized_slots

    groups = {
        'A': ['mexico', 'south africa', 'south korea', slots['Path D']],
        'B': ['canada', 'switzerland', 'qatar', slots['Path A']],
        'C': ['brazil', 'morocco', 'haiti', 'scotland'],
        'D': ['united states', 'paraguay', 'australia', slots['Path C']],
        'E': ['germany', 'curaçao', 'ivory coast', 'ecuador'],
        'F': ['netherlands', 'japan', 'tunisia', slots['Path B']],
        'G': ['belgium', 'egypt', 'iran', 'new zealand'],
        'H': ['spain', 'cape verde', 'saudi arabia', 'uruguay'],
        'I': ['france', 'senegal', 'norway', slots['ICP2']],
        'J': ['argentina', 'algeria', 'austria', 'jordan'],
        'K': ['portugal', 'uzbekistan', 'colombia', slots['ICP1']],
        'L': ['england', 'croatia', 'ghana', 'panama']
    }

    clean_groups = {}
    for grp, teams in groups.items():
        # Changed this from .lower().strip() to get_slug
        clean_groups[grp] = [get_slug(team) for team in teams]
    groups = clean_groups

    group_results_lists = {}
    third_place =[]
    
    for grp, teams in groups.items():
        teams_shuffled = teams.copy()
        np.random.shuffle(teams_shuffled)
        
        table_stats = {t: {'p':0, 'gd':0, 'gf':0, 'ga':0, 'w':0, 'd':0, 'l':0} for t in teams_shuffled}
        if not fast_mode: group_matches_log[grp] =[]

        for i in range(len(teams_shuffled)):
            for j in range(i+1, len(teams_shuffled)):
                t1, t2 = teams_shuffled[i], teams_shuffled[j]
                w, g1, g2 = sim_match(t1, t2)
                
                if not fast_mode:
                    group_matches_log[grp].append({'t1': t1, 't2': t2, 'g1': g1, 'g2': g2})
                
                table_stats[t1]['gf'] += g1
                table_stats[t1]['ga'] += g2  # ADD THIS
                table_stats[t1]['gd'] += (g1-g2)
                
                table_stats[t2]['gf'] += g2
                table_stats[t2]['ga'] += g1  # ADD THIS
                table_stats[t2]['gd'] += (g2-g1)
                
                if g1 > g2: 
                    table_stats[t1]['p'] += 3
                    table_stats[t1]['w'] += 1
                    table_stats[t2]['l'] += 1
                elif g2 > g1: 
                    table_stats[t2]['p'] += 3
                    table_stats[t2]['w'] += 1
                    table_stats[t1]['l'] += 1
                else: 
                    table_stats[t1]['p'] += 1; table_stats[t2]['p'] += 1
                    table_stats[t1]['d'] += 1; table_stats[t2]['d'] += 1

        sorted_teams = sorted(teams_shuffled, key=lambda t: (table_stats[t]['p'], table_stats[t]['gd'], table_stats[t]['gf'], -TEAM_STATS.get(t, {}).get('fifa_rank', 999)), reverse=True)
        group_results_lists[grp] = sorted_teams
        third_place.append({'team': sorted_teams[2], 'team_group': grp, 'stats': table_stats[sorted_teams[2]]})

        if not fast_mode:
            structured_groups[grp] =[]
            for t in sorted_teams:
                structured_groups[grp].append({'team': t, **table_stats[t]})

    def get_t(grp, pos):
        return group_results_lists[grp][pos]

    # 1. Identify the 8 best 3rd-place teams
    best_3rds_list = sorted(third_place, key=lambda x: (x['stats']['p'], x['stats']['gd'], x['stats']['gf'], -TEAM_STATS.get(x['team'], {}).get('fifa_rank', 999)), reverse=True)[:8]
    
    # 2. Map group letter to the team slug (e.g., {'E': 'germany', 'J': 'argentina'})
    third_place_teams = {x['team_group']: x['team'] for x in best_3rds_list}
    
    # 3. Create the lookup key based on the groups the user/sim chose
    advancing_group_letters = sorted(third_place_teams.keys())
    lookup_key = "".join(advancing_group_letters)
    
    # 4. Pull assignments dynamically
    t3_mapping = {}
    if lookup_key in R32_LOOKUP:
        assignments = R32_LOOKUP[lookup_key]
        for winner_slot, target_group in assignments.items():
            t3_mapping[winner_slot] = third_place_teams.get(target_group, third_place_teams[list(third_place_teams.keys())[0]])
    else:
        # Fallback if the specific combination isn't found
        target_winners =['A', 'B', 'D', 'E', 'G', 'I', 'K', 'L']
        for i, winner_letter in enumerate(target_winners):
            t3_mapping[winner_letter] = list(third_place_teams.values())[i]

    # 5. Build the Bracket
    # Officially mandated FIFA bracket structure for the 2026 World Cup
    bracket_matchups = [
        # --- LEFT SIDE OF BRACKET ---
        # Quarter 1
        (get_t('E', 0), t3_mapping['E']),  # Match 74: 1E vs 3rd Place
        (get_t('I', 0), t3_mapping['I']),  # Match 77: 1I vs 3rd Place
        (get_t('A', 1), get_t('B', 1)),    # Match 73: 2A vs 2B
        (get_t('F', 0), get_t('C', 1)),    # Match 75: 1F vs 2C

        # Quarter 2
        (get_t('K', 1), get_t('L', 1)),    # Match 83: 2K vs 2L
        (get_t('H', 0), get_t('J', 1)),    # Match 84: 1H vs 2J
        (get_t('D', 0), t3_mapping['D']),  # Match 81: 1D vs 3rd Place
        (get_t('G', 0), t3_mapping['G']),  # Match 82: 1G vs 3rd Place

        # --- RIGHT SIDE OF BRACKET ---
        # Quarter 3
        (get_t('C', 0), get_t('F', 1)),    # Match 76: 1C vs 2F
        (get_t('E', 1), get_t('I', 1)),    # Match 78: 2E vs 2I
        (get_t('A', 0), t3_mapping['A']),  # Match 79: 1A vs 3rd Place
        (get_t('L', 0), t3_mapping['L']),  # Match 80: 1L vs 3rd Place

        # Quarter 4
        (get_t('J', 0), get_t('H', 1)),    # Match 86: 1J vs 2H
        (get_t('D', 1), get_t('G', 1)),    # Match 88: 2D vs 2G
        (get_t('B', 0), t3_mapping['B']),  # Match 85: 1B vs 3rd Place
        (get_t('K', 0), t3_mapping['K']),  # Match 87: 1K vs 3rd Place
    ]
        
    rounds = ['Round of 32', 'Round of 16', 'Quarter-finals', 'Semi-finals', 'Final']
    champion = None
    runner_up = None 
    third_place_winner = None
    semi_losers = []
    
    for r_name in rounds:
        next_round_teams = []
        current_round_losers = []
        round_matches_log = [] if not fast_mode else None
        
        for t1, t2 in bracket_matchups:
            w, g1, g2, method = sim_match(t1, t2, knockout=True)
            next_round_teams.append(w)
            
            l = t2 if w == t1 else t1
            current_round_losers.append(l)
            
            if not fast_mode:
                round_matches_log.append({'t1': t1, 't2': t2, 'g1': g1, 'g2': g2, 'winner': w, 'method': method})
        
        if r_name == 'Semi-finals':
            semi_losers = current_round_losers

        if r_name == 'Final':
            champion = next_round_teams[0]
            runner_up = current_round_losers[0]
            
            t3_1, t3_2 = semi_losers[0], semi_losers[1]
            w_3rd, g3_1, g3_2, method_3rd = sim_match(t3_1, t3_2, knockout=True)
            third_place_winner = w_3rd 
            
            if not fast_mode:
                structured_bracket.append({'round': 'Third Place Play-off', 'matches': [{
                    't1': t3_1, 't2': t3_2, 'g1': g3_1, 'g2': g3_2, 'winner': w_3rd, 'method': method_3rd
                }]})

        if not fast_mode:
            structured_bracket.append({'round': r_name, 'matches': round_matches_log})
        
        bracket_matchups = []
        for i in range(0, len(next_round_teams), 2):
            if i+1 < len(next_round_teams):
                    bracket_matchups.append((next_round_teams[i], next_round_teams[i+1]))

    return {
        "champion": champion,
        "runner_up": runner_up, 
        "third_place": third_place_winner, 
        "groups_data": structured_groups,
        "bracket_data": structured_bracket,
        "group_matches": group_matches_log
    }

def sync_engine_settings_from_ui():
    """Reads all simulation tuning sliders from the DOM into ENGINE_SETTINGS and returns elo_weight_pct."""
    try:
        elo_weight_pct = float(js.document.getElementById("slider-elo-weight").value) / 100.0
    except Exception:
        elo_weight_pct = 0.57

    try:
        goal_scale = float(js.document.getElementById("slider-goal-scale").value) / 100.0
    except Exception:
        goal_scale = 1.0

    try:
        knockout_parity = float(js.document.getElementById("slider-knockout-parity").value) / 100.0
    except Exception:
        knockout_parity = 1.0

    try:
        volatility_scale = float(js.document.getElementById("slider-volatility-scale").value) / 100.0
    except Exception:
        volatility_scale = 1.0

    try:
        shootout_sensitivity = float(js.document.getElementById("slider-shootout-sensitivity").value) / 100.0
    except Exception:
        shootout_sensitivity = 0.5

    ENGINE_SETTINGS.update({
        'goal_scale': goal_scale,
        'knockout_parity': knockout_parity,
        'volatility_scale': volatility_scale,
        'shootout_sensitivity': shootout_sensitivity
    })
    return elo_weight_pct


def build_historical_snapshot(cutoff_date='2026-06-11', elo_weight_override=None):
    """
    Leak-free Time Machine Snapshot.
    Strictly filters out all matches on/after `cutoff_date`, recomputes HFA, Elo,
    off/def ratings, pace, volatility, composure, and builds a clean TEAM_PRECOMPUTE dict.
    Also extracts any actual World Cup matches found in results.csv during the tournament window.
    """
    df = RAW_RESULTS_DF
    if df is None:
        results_df, _, df_names, _, _, _ = load_data()
        if results_df is None or 'date' not in results_df.columns:
            return {}, {}, None
        name_map = dict(zip(df_names['old_name'], df_names['new_name'])) if (df_names is not None and 'old_name' in df_names.columns) else {}
        results_df['date'] = pd.to_datetime(results_df['date'], errors='coerce')
        results_df = results_df.dropna(subset=['date', 'home_score', 'away_score', 'neutral'])
        results_df['home_team'] = results_df['home_team'].replace(name_map).apply(get_slug)
        results_df['away_team'] = results_df['away_team'].replace(name_map).apply(get_slug)
        results_df = results_df.astype({'home_score': int, 'away_score': int})
        df = results_df

    cutoff_dt = pd.to_datetime(cutoff_date)
    tourney_end = cutoff_dt + pd.Timedelta(days=45)

    # 1. Extract actual World Cup matches (for Match-by-Match Replay Audit if present in results.csv)
    t_lower = df['tournament'].astype(str).str.lower()
    wc_mask = (
        (df['date'] >= cutoff_dt) &
        (df['date'] <= tourney_end) &
        (t_lower.str.contains('world cup', na=False)) &
        (~t_lower.str.contains('qualification', na=False))
    )
    actual_wc_matches = df[wc_mask].sort_values('date', kind='mergesort').copy()

    # 2. Strictly slice pre-tournament matches
    historic_df = df[df['date'] < cutoff_dt].sort_values('date')
    if historic_df.empty:
        return {}, {}, actual_wc_matches

    # 3. Data-driven HFA strictly before cutoff
    non_neutral = historic_df[historic_df['neutral'] == False]
    if len(non_neutral) > 0:
        h_win_prob = max(0.01, min(0.99, len(non_neutral[non_neutral['home_score'] > non_neutral['away_score']]) / len(non_neutral)))
        hist_hfa = round(-400 * math.log10(1.0 / h_win_prob - 1.0))
    else:
        hist_hfa = 100

    # Rolling windows mirrored to live engine (5-year relevance, 12-year pace)
    latest_date = historic_df['date'].max()
    relevance_cutoff = cutoff_dt - pd.DateOffset(years=5)
    pace_cutoff = cutoff_dt - pd.DateOffset(years=12)

    INITIAL_RATING = 1200.0
    all_teams = set(historic_df['home_team']).union(set(historic_df['away_team']))
    team_elo = {}
    ko_exp_weighted = {t: 0.0 for t in all_teams}
    recent_residuals = {t: [] for t in all_teams}

    # 4. Fast single-pass Elo calculation (exact same 400-divisor math as live engine)
    for h, a, hs, as_, tourney, neutral, date in zip(
        historic_df['home_team'], historic_df['away_team'],
        historic_df['home_score'], historic_df['away_score'],
        historic_df['tournament'], historic_df['neutral'], historic_df['date']
    ):
        rh = team_elo.get(h, INITIAL_RATING)
        ra = team_elo.get(a, INITIAL_RATING)

        dr = rh - ra + (hist_hfa if not neutral else 0)
        we_h = 1.0 / (10.0 ** (-dr / 400.0) + 1.0)
        W_h = 1.0 if hs > as_ else (0.5 if hs == as_ else 0.0)

        k = get_k_factor(tourney, abs(hs - as_), h, a)
        change = k * (W_h - we_h)

        if date > relevance_cutoff:
            t_str = str(tourney).lower()
            is_wc = 'world cup' in t_str and 'qualification' not in t_str
            is_cont = any(x in t_str for x in ['copa américa', 'euro', 'african cup', 'asian cup', 'gold cup']) and 'qualification' not in t_str
            if is_wc or is_cont:
                w_rec = calculate_recency_weight(date, latest_date)
                ko_exp_weighted[h] += w_rec
                ko_exp_weighted[a] += w_rec

            w_imp = calculate_recency_weight(date, latest_date) * get_match_importance(tourney, date)
            recent_residuals[h].append((w_imp, (W_h - we_h) ** 2))
            recent_residuals[a].append((w_imp, ((1.0 - W_h) - (1.0 - we_h)) ** 2))

        team_elo[h] = rh + change
        team_elo[a] = ra - change

    # 5. Pre-cutoff Off / Def ratings (5-year window)
    recent_df = historic_df[historic_df['date'] > relevance_cutoff]
    avg_goals_global = (recent_df['home_score'].mean() + recent_df['away_score'].mean()) / 2.0 if len(recent_df) > 0 else 1.25
    agg = {t: {'gf': 0.0, 'ga': 0.0, 'eff': 0.0, 'opp_elo': 0.0} for t in all_teams}

    for h, a, hs, as_, tourney, date in zip(
        recent_df['home_team'], recent_df['away_team'],
        recent_df['home_score'], recent_df['away_score'],
        recent_df['tournament'], recent_df['date']
    ):
        w = calculate_recency_weight(date, latest_date) * get_match_importance(tourney, date)
        h_e = team_elo.get(h, INITIAL_RATING)
        a_e = team_elo.get(a, INITIAL_RATING)

        agg[h]['gf'] += hs * w
        agg[h]['ga'] += as_ * w
        agg[h]['eff'] += w
        agg[h]['opp_elo'] += a_e * w

        agg[a]['gf'] += as_ * w
        agg[a]['ga'] += hs * w
        agg[a]['eff'] += w
        agg[a]['opp_elo'] += h_e * w

    # 6. Pre-cutoff Pace Factor (12-year window, single pass)
    pace_df = historic_df[historic_df['date'] > pace_cutoff]
    pace_global_avg = (pace_df['home_score'].mean() + pace_df['away_score'].mean()) / 2.0 if len(pace_df) > 0 else 1.25
    pace_sum = {t: 0.0 for t in all_teams}
    pace_cnt = {t: 0 for t in all_teams}

    for h, a, hs, as_ in zip(pace_df['home_team'], pace_df['away_team'], pace_df['home_score'], pace_df['away_score']):
        p_val = (hs + as_) / (pace_global_avg * 2.0)
        pace_sum[h] += p_val
        pace_cnt[h] += 1
        pace_sum[a] += p_val
        pace_cnt[a] += 1

    active_elos = list(team_elo.values())
    global_elo_mean = sum(active_elos) / len(active_elos) if active_elos else 1500.0
    REGRESSION_DUMMY_GAMES = 6.0

    elo_weight_pct = sync_engine_settings_from_ui()
    if elo_weight_override is not None:
        elo_weight_pct = float(elo_weight_override)
    talent_weight_pct = 1.0 - elo_weight_pct

    hist_stats = {}
    hist_precompute = {}

    for t in all_teams:
        elo_val = team_elo.get(t, INITIAL_RATING)
        a_d = agg[t]
        denom = a_d['eff'] + REGRESSION_DUMMY_GAMES
        raw_gf_avg = (a_d['gf'] + REGRESSION_DUMMY_GAMES * avg_goals_global) / denom
        raw_ga_avg = (a_d['ga'] + REGRESSION_DUMMY_GAMES * avg_goals_global) / denom

        avg_opp_elo = (a_d['opp_elo'] / a_d['eff']) if a_d['eff'] > 0 else global_elo_mean
        weighted_opp_elo = (avg_opp_elo * a_d['eff'] + global_elo_mean * REGRESSION_DUMMY_GAMES) / denom
        diff_ratio = weighted_opp_elo / global_elo_mean

        sos_w = np.clip(diff_ratio ** 2.0, 0.4, 1.6)
        adj_off = max(0.05, (raw_gf_avg / avg_goals_global) * sos_w)
        adj_def = max(0.05, (raw_ga_avg / avg_goals_global) / sos_w)

        elo_ratio = elo_val / global_elo_mean
        elo_off = np.clip(elo_ratio ** 1.2, 0.5, 2.5)
        elo_def = np.clip(1.0 / (elo_ratio ** 1.2), 0.5, 2.5)

        off_val = float(np.clip(np.exp(0.45 * np.log(adj_off) + 0.55 * np.log(elo_off)), 0.5, 2.2))
        def_val = float(np.clip(np.exp(0.45 * np.log(adj_def) + 0.55 * np.log(elo_def)), 0.5, 2.2))

        if recent_residuals[t]:
            v_num = sum(w * r for w, r in recent_residuals[t])
            v_den = sum(w for w, r in recent_residuals[t])
            vol_val = float(np.clip(v_num / v_den, 0.05, 0.18))
        else:
            vol_val = 0.15

        pace_val = (pace_sum[t] / pace_cnt[t]) if pace_cnt[t] >= 5 else 1.0
        ko_val = ko_exp_weighted.get(t, 0.0)

        hist_stats[t] = {
            'elo': elo_val,
            'off': off_val,
            'def': def_val,
            'pace_factor': pace_val,
            'volatility': vol_val,
            'ko_exp_weighted': ko_val,
            'fifa_rank': FIFA_RANKINGS.get(t, 999)
        }

        if talent_weight_pct > 0.001:
            talent = TEAM_TALENT.get(t, {'talent_score': 64.0})
            raw_rating = talent.get('talent_score', 70.0)
            talent_elo = get_talent_elo(raw_rating, hist_stats)
            blended_elo = (elo_val * elo_weight_pct) + (talent_elo * talent_weight_pct)
        else:
            blended_elo = elo_val

        hist_precompute[t] = {
            'elo': blended_elo,
            'xg_coeff': off_val,
            'xga_coeff': def_val,
            'pace': pace_val,
            'vol': vol_val,
            'composure': float(np.clip(ko_val / 10.0, 0.0, 1.0))
        }

    return hist_stats, hist_precompute, actual_wc_matches


def get_historical_elo(cutoff_date='2026-06-11'):
    """Backwards-compatible wrapper returning pure pre-tournament Elo dict."""
    hist_stats, _, _ = build_historical_snapshot(cutoff_date, elo_weight_override=1.0)
    return {t: s['elo'] for t, s in hist_stats.items()}

WC_2022_GROUPS = {
    'A': ['qatar', 'ecuador', 'senegal', 'netherlands'],
    'B': ['england', 'iran', 'united states', 'wales'],
    'C': ['argentina', 'saudi arabia', 'mexico', 'poland'],
    'D': ['france', 'australia', 'denmark', 'tunisia'],
    'E': ['spain', 'costa rica', 'germany', 'japan'],
    'F': ['belgium', 'canada', 'morocco', 'croatia'],
    'G': ['brazil', 'serbia', 'switzerland', 'cameroon'],
    'H': ['portugal', 'ghana', 'uruguay', 'south korea']
}
