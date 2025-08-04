from poke_env.battle import AbstractBattle
from poke_env.player import Player
from enum import Enum
from typing import Optional

class Effectiveness(Enum):
    IMMUNE = 0
    HALF = 0.5
    NORMAL = 1
    DOUBLE = 2
    QUAD = 4

# turn random moves mode on
randomiser = True  # Set to True to enable random moves, False for custom logic

# pokemon team, BASED ON GEN 9 Ubers category
# Choose a pokemon, they will have a specific type (up to 2 types, NOT THE SAME AS TERA TYPE)

team = """
Ogerpon-Hearthflame @ Hearthflame Mask  
Ability: Mold Breaker  
Tera Type: Fire  
EVs: 252 Atk / 4 SpD / 252 Spe  
Jolly Nature  
- Ivy Cudgel  
- Play Rough  
- Trailblaze  
- Swords Dance

Flutter Mane @ Choice Specs  
Ability: Protosynthesis  
Tera Type: Ghost  
EVs: 252 SpA / 4 SpD / 252 Spe  
Timid Nature  
IVs: 0 Atk  
- Shadow Ball  
- Moonblast  
- Thunderbolt  
- Power Gem

Dragonite @ Weakness Policy  
Ability: Multiscale  
Tera Type: Normal  
EVs: 252 Atk / 4 SpD / 252 Spe  
Adamant Nature  
- Dragon Dance  
- Extreme Speed  
- Dragon Claw  
- Body Slam

Ursaluna-Bloodmoon @ Leftovers  
Ability: Mind's Eye  
Tera Type: Normal  
EVs: 252 HP / 252 SpA / 4 SpD  
Modest Nature  
IVs: 0 Atk  
- Calm Mind  
- Blood Moon  
- Earth Power  
- Protect

Urshifu-Rapid-Strike @ Life Orb  
Ability: Unseen Fist  
Tera Type: Fighting  
EVs: 252 Atk / 4 SpD / 252 Spe  
Jolly Nature  
- Aqua Jet  
- Surging Strikes  
- Close Combat  
- U-turn

Iron Bundle @ Booster Energy  
Ability: Quark Drive  
Tera Type: Ice  
EVs: 252 SpA / 4 SpD / 252 Spe  
Timid Nature  
- Hydro Pump  
- Freeze-Dry  
- Flip Turn  
- Encore
"""


# team = """
# Pikachu @ Focus Sash  
# Ability: Static  
# Tera Type: Electric  
# EVs: 8 HP / 248 SpA / 252 Spe  
# Timid Nature  
# IVs: 0 Atk  
# - Thunder Wave  
# - Thunder  
# - Reflect
# - Thunderbolt  
# """



class CustomAgent(Player):
    def __init__(self, *args, **kwargs):
        super().__init__(team=team, *args, **kwargs)

# Only changing the choose_move method, DO NOT CHANGE THE NAMES OF CustomAgent OR choose_move

# custom functions

# is player faster than opponent
    def is_player_faster(self, battle: AbstractBattle):
        opponent_active = battle.opponent_active_pokemon
        player_active = battle.active_pokemon
        
        if opponent_active and player_active:
            return player_active.speed > opponent_active.speed
        return False
    
# does player have a super effective move against opponent
def get_effectiveness_against_opponent(self, battle: AbstractBattle) -> Optional[Effectiveness]:
    opponent_active = battle.opponent_active_pokemon
    player_active = battle.active_pokemon

    if not opponent_active or not player_active:
        return None

    type_chart = battle._data.type_chart
    best_multiplier = 0.0

    for move in battle.available_moves:
        if move.base_power > 0:
            multiplier = move.type.damage_multiplier(
                opponent_active.type_1,
                opponent_active.type_2,
                type_chart=type_chart,
            )
            best_multiplier = max(best_multiplier, multiplier)

    # Map the best multiplier to the corresponding Effectiveness enum
    if best_multiplier >= 4:
        return Effectiveness.QUAD
    elif best_multiplier >= 2:
        return Effectiveness.DOUBLE
    elif best_multiplier >= 1:
        return Effectiveness.NORMAL
    elif best_multiplier >= 0.5:
        return Effectiveness.HALF
    else:
        return Effectiveness.IMMUNE
    
    def choose_move(self, battle: AbstractBattle):
        
        # opponent_active - the opponent's active pokemon
        # player_active - the player's active pokemon
        # opponent_types - the opponent's active pokemon types
        # player_types - the player's active pokemon types
        # opponent_active.speed - the opponent's active pokemon speed
        # player_active.speed - the player's active pokemon speed
        
        ################################################################### Custom logic for choosing a move
        if randomiser == False:
            

            pass
        else:
            return self.choose_random_move(battle)
        
    ## DEFAULT POKEMON
# team = """
# Pikachu @ Focus Sash  
# Ability: Static  
# Tera Type: Electric  
# EVs: 8 HP / 248 SpA / 252 Spe  
# Timid Nature  
# IVs: 0 Atk  
# - Thunder Wave  
# - Thunder  
# - Reflect
# - Thunderbolt  
# """

## LEGAL TEAM
# team = """
# Ogerpon-Hearthflame @ Hearthflame Mask  
# Ability: Mold Breaker  
# Tera Type: Fire  
# EVs: 252 Atk / 4 SpD / 252 Spe  
# Jolly Nature  
# - Ivy Cudgel  
# - Play Rough  
# - Trailblaze  
# - Swords Dance

# Flutter Mane @ Choice Specs  
# Ability: Protosynthesis  
# Tera Type: Ghost  
# EVs: 252 SpA / 4 SpD / 252 Spe  
# Timid Nature  
# IVs: 0 Atk  
# - Shadow Ball  
# - Moonblast  
# - Thunderbolt  
# - Power Gem

# Dragonite @ Weakness Policy  
# Ability: Multiscale  
# Tera Type: Normal  
# EVs: 252 Atk / 4 SpD / 252 Spe  
# Adamant Nature  
# - Dragon Dance  
# - Extreme Speed  
# - Dragon Claw  
# - Body Slam

# Ursaluna-Bloodmoon @ Leftovers  
# Ability: Mind's Eye  
# Tera Type: Normal  
# EVs: 252 HP / 252 SpA / 4 SpD  
# Modest Nature  
# IVs: 0 Atk  
# - Calm Mind  
# - Blood Moon  
# - Earth Power  
# - Protect

# Urshifu-Rapid-Strike @ Life Orb  
# Ability: Unseen Fist  
# Tera Type: Fighting  
# EVs: 252 Atk / 4 SpD / 252 Spe  
# Jolly Nature  
# - Aqua Jet  
# - Surging Strikes  
# - Close Combat  
# - U-turn

# Iron Bundle @ Booster Energy  
# Ability: Quark Drive  
# Tera Type: Ice  
# EVs: 252 SpA / 4 SpD / 252 Spe  
# Timid Nature  
# - Hydro Pump  
# - Freeze-Dry  
# - Flip Turn  
# - Encore
# """