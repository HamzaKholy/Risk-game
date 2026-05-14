# shared/game_logic.py

TERRITORIES = {
    # Kuzey 
    "K1": {"name": "Kuzey Ovası",    "continent": "Kuzey", "neighbors": ["K2", "K3", "B1", "D1"]},
    "K2": {"name": "Kuzey Dağları",  "continent": "Kuzey", "neighbors": ["K1", "K4", "B2"]},
    "K3": {"name": "Kuzey Ormanı",   "continent": "Kuzey", "neighbors": ["K1", "K4", "D2"]},
    "K4": {"name": "Kuzey Limanı",   "continent": "Kuzey", "neighbors": ["K2", "K3", "G1"]},

    # Güney 
    "G1": {"name": "Güney Ovası",    "continent": "Güney", "neighbors": ["K4", "G2", "B3"]},
    "G2": {"name": "Güney Dağları",  "continent": "Güney", "neighbors": ["G1", "G3", "D3"]},
    "G3": {"name": "Güney Ormanı",   "continent": "Güney", "neighbors": ["G2", "G4", "B4"]},
    "G4": {"name": "Güney Limanı",   "continent": "Güney", "neighbors": ["G3", "D4"]},

    # Batı 
    "B1": {"name": "Batı Ovası",     "continent": "Batı",  "neighbors": ["K1", "B2", "B3", "G1"]},
    "B2": {"name": "Batı Dağları",   "continent": "Batı",  "neighbors": ["K2", "B1", "B4"]},
    "B3": {"name": "Batı Ormanı",    "continent": "Batı",  "neighbors": ["B1", "B4", "G1"]},
    "B4": {"name": "Batı Limanı",    "continent": "Batı",  "neighbors": ["B2", "B3", "G3"]},
    "B5": {"name": "Batı Kalesi",    "continent": "Batı",  "neighbors": ["B2", "B4"]},

    # Doğu 
    "D1": {"name": "Doğu Ovası",     "continent": "Doğu",  "neighbors": ["K1", "D2", "D3"]},
    "D2": {"name": "Doğu Dağları",   "continent": "Doğu",  "neighbors": ["K3", "D1", "D4"]},
    "D3": {"name": "Doğu Ormanı",    "continent": "Doğu",  "neighbors": ["G2", "D1", "D5"]},
    "D4": {"name": "Doğu Limanı",    "continent": "Doğu",  "neighbors": ["G4", "D2", "D5"]},
    "D5": {"name": "Doğu Kalesi",    "continent": "Doğu",  "neighbors": ["D3", "D4"]},
}

# her kıta için bonus 
CONTINENT_BONUS = {
    "Kuzey": 3,
    "Güney": 2,
    "Batı":  3,
    "Doğu":  3,
}

# her kıtanın bölgeleri 
CONTINENT_TERRITORIES = {
    "Kuzey": ["K1", "K2", "K3", "K4"],
    "Güney": ["G1", "G2", "G3", "G4"],
    "Batı":  ["B1", "B2", "B3", "B4", "B5"],
    "Doğu":  ["D1", "D2", "D3", "D4", "D5"],
}

import random

# 
def roll_dice(num):
    return sorted([random.randint(1, 6) for _ in range(num)], reverse=True)

# ===== حساب نتيجة الهجوم =====
def resolve_attack(attacker_dice, defender_dice):
    attacker_losses = 0
    defender_losses = 0
    for a, d in zip(attacker_dice, defender_dice):
        if a > d:
            defender_losses += 1
        else:
            attacker_losses += 1
    return attacker_losses, defender_losses

# ===== حساب الجنود الجدد =====
def calculate_reinforcements(territories_owned):
    troops = max(3, len(territories_owned) // 3)
    for continent, regions in CONTINENT_TERRITORIES.items():
        if all(r in territories_owned for r in regions):
            troops += CONTINENT_BONUS[continent]
    return troops

# ===== التحقق من الفائز =====
def check_winner(game_state):
    players = list(game_state["players"].keys())
    for player in players:
        owned = [t for t, data in game_state["territories"].items()
                if data["owner"] == player]
        if len(owned) == len(TERRITORIES):
            return player
    return None

# ===== إنشاء حالة اللعبة الأولية =====
def create_initial_state(player1, player2):
    territories = list(TERRITORIES.keys())
    random.shuffle(territories)

    half = len(territories) // 2
    p1_territories = territories[:half]
    p2_territories = territories[half:]

    state = {
        "players": {
            player1: {"troops_to_place": 0},
            player2: {"troops_to_place": 0},
        },
        "territories": {},
        "current_turn": player1,
        "phase": "reinforcement",
        "winner": None,
    }

    for t in p1_territories:
        state["territories"][t] = {"owner": player1, "troops": 3}
    for t in p2_territories:
        state["territories"][t] = {"owner": player2, "troops": 3}

    return state