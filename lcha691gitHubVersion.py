from poke_env.battle import AbstractBattle
from poke_env.player import Player
# what mode to turn on
MODE = "max"
# "random" for random moves logic, defined
# "max" for max damage logic
# "smart" for smart logic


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


class CustomAgent(Player):
    def __init__(self, *args, **kwargs):
        super().__init__(team=team, *args, **kwargs)

    # custom functions ##################################################################################################################
    
    # Function to create an order for the pokemon
    def teampreview(self, battle):
        return "/team 123456"
    
    def max_damage(self, battle):
        if battle.available_moves:
            best_move = max(battle.available_moves, key=lambda move: move.base_power)
            return self.create_order(best_move)
        else:
            return self.choose_random_move(battle)

    def printInfo(self, battle: AbstractBattle):
        # print("Current turn:", battle.turn)
        # print("Weather:", battle.weather)
        # print("Side conditions:", battle.side_conditions)
        print("Active Pokemon:", battle.active_pokemon)
        print("Opponent active:", battle.opponent_active_pokemon)
        print("Available moves:", battle.available_moves)
        
    def smart_damage(self, battle):
        if battle.available_moves:
            best_move = max(battle.available_moves, key=lambda move: move.base_power)
            return self.create_order(best_move)
        else:
            return self.choose_random_move(battle)
    
    # update opponent info ############################################################    
    def get_opponent_info(self, battle: AbstractBattle):
        # print("Opponent Pokémon info:")
        # Iterate through the opponent's team (using dictionary data structure )if known and returns the known information
        for mon in battle.opponent_team.values():

        #    Debugging
            print(
                f"Species: {mon.species}, "
                f"HP: {mon.current_hp}/{mon.max_hp}, "
                f"Status: {mon.status}, "
                f"Moves: {[move.id for move in mon.moves.values()]}, "
                f"Item: {mon.item}, "
                f"Ability: {mon.ability}"
                f"Boosts: {mon._boosts}"
            ) # 
            
    def low_health(self, battle: AbstractBattle, threshold: float = 0.25) -> bool:
        # Returns True if the active Pokémon's HP is below a certain level (set to 25%).
        
        active_pokemon = battle.active_pokemon
        if active_pokemon is not None and active_pokemon.max_hp > 0:
            hp_ratio = active_pokemon.current_hp / active_pokemon.max_hp
            return hp_ratio <= threshold

        return False   
    
    def am_i_faster(self, battle: AbstractBattle) -> bool:
        """
        Returns True if my active Pokémon is faster than the opponent's active Pokémon.
        If the opponent's speed is unknown, assume 100 as default.
        """
        # need to take into account the stat boosts
        def stage_multiplier(stage: int) -> float:
            if stage >= 0:
                return (2 + stage) / 2
            else:
                return 2 / (2 - stage)
        
        
        my_speed = battle.active_pokemon.stats.get("spe") * stage_multiplier(battle.active_pokemon._boosts.get("spe"))  # Takes boosts into account
        opp_speed = battle.opponent_active_pokemon._base_stats.get("spe") * stage_multiplier(battle.opponent_active_pokemon._boosts.get("spe")) # Takes boosts into account

        # # If my own speed is faster than the opponent's speed, print I am fastert
        if my_speed > opp_speed:
            print("I am faster than the opponent's active Pokémon.")
        
        # print(f"My speed: {my_speed}, Opponent speed: {opp_speed}")
        return my_speed > opp_speed
        
    def will_kill_me(self, battle: AbstractBattle) -> bool:
        """
        Returns True if my Pokémon can be knocked out by the opponent, False otherwise.
        """
        
        # check if the opponent is faster than me
        if not self.am_i_faster(battle):
            # If the opponent is faster, check what moves they have
            known_opponent_moves = battle.opponent_active_pokemon.moves
            
            
            # 3. If I'm slower, check opponent's moves
            if known_opponent_moves:
                # Calculate max possible damage from known moves
                max_damage = 0
                for move in known_opponent_moves.values():
                    damage = calculate_damage(move, opponent, self, gen)
                    max_damage = max(max_damage, damage)
            else:
                # Assume worst-case: max power, super-effective, STAB, etc.
                max_damage = assume_worst_case_damage(opponent, self, gen)

            # 4. KO check
            my_hp = self.current_hp_fraction * get_max_hp(self)
            return max_damage >= my_hp
        
        
    def estimate_max_opponent_damage(self, battle: AbstractBattle) -> float:
        """
        Return the estimated max damage the opponent's active Pokémon can do to my active Pokémon.
        """
        opponent = battle.opponent_active_pokemon
        me = battle.active_pokemon
        if not opponent or not me:
            return 0

        max_damage = 0

        # Check known moves
        if opponent.moves:
            for move in opponent.moves.values():
                if move.base_power > 0:  # ignore status effect moves
                    # Choose correct stats based on move category
                    if move.category.name == "PHYSICAL":
                        atk = opponent.stats["atk"] + opponent._boosts["atk"]
                        defense = me.stats["def"] + me._boosts["def"]
                    elif move.category.name == "SPECIAL":
                        atk = opponent.stats["spa"] + opponent._boosts["spa"]
                        defense = me.stats["spd"] + me._boosts["spd"]
                    else:
                        continue

                    # Type effectiveness
                    multiplier = 1.0
                    for t in me.types:
                        multiplier *= move.type.damage_multiplier(t)

                    # STAB
                    stab = 1.5 if move.type in opponent.types else 1.0

                    # Simplified damage estimate (ignores level, RNG, etc.)
                    est = (((2 * 100 / 5 + 2) * move.base_power * atk / defense) / 50 + 2) * stab * multiplier
                    max_damage = max(max_damage, est)
        else:
            # Worst-case guess
            max_atk = max(opponent.stats["atk"], opponent.stats["spa"])
            min_def = min(me.stats["def"], me.stats["spd"])
            est = (((2 * 100 / 5 + 2) * 120 * max_atk / min_def) / 50 + 2) * 1.5 * 2
            max_damage = est

        return max_damage

    def estimate_my_max_damage(self, battle: AbstractBattle):
        """
        Returns (best_move, estimated_max_damage) for my active Pokémon vs the opponent's active Pokémon.
        Uses a simplified damage model (level=100, ignores RNG/accuracy/weather/screens).
        """
        
        """
        HOW TO USE IT
        def choose_move(self, battle: AbstractBattle):
            best_move, dmg = self.estimate_max_my_damage(battle)
            if best_move is not None:
                return self.create_order(best_move)
            return self.choose_random_move(battle)                          
        """
        me = battle.active_pokemon
        opp = battle.opponent_active_pokemon
        if not me or not opp:
            return None, 0.0

        best_move = None
        best_damage = 0.0

        for move in battle.available_moves:  # legal moves this turn
            # Skip status / non-damaging moves
            if move.base_power <= 0:
                continue

            # Pick correct atk/def based on category and boosts
            if move.category.name == "PHYSICAL":
                atk = me.stats["atk"] + me._boosts["atk"]
                defense = max(1, opp.stats["def"] + opp._boosts["def"])
            elif move.category.name == "SPECIAL":
                atk = me.stats["spa"] + me._boosts["spa"]
                defense = max(1, opp.stats["spd"] + opp._boosts["spd"])
            else:
                continue

            # Type effectiveness (multiply across opponent's types)
            effectiveness = 1.0
            for t in opp.types:
                effectiveness *= move.type.damage_multiplier(t)

            # STAB
            stab = 1.5 if move.type in me.types else 1.0

            # Multihit expectation (e.g., 2–5 hits) — poke-env exposes this
            hits = getattr(move, "expected_hits", 1)

            # Simple “max-ish” damage model (Level=100; no RNG; no screens; no weather; no items; no abilities)
            # ((2L/5+2)*BP*Atk/Def)/50 + 2, then * STAB * type * hits
            L = 100
            bp = move.base_power
            base = (((2 * L / 5 + 2) * bp * atk / defense) / 50) + 2
            est_damage = base * stab * effectiveness * hits

            if est_damage > best_damage:
                best_damage = est_damage
                best_move = move
            
        return best_move, best_damage
    
    def switch_after_i_died(self, battle: AbstractBattle):
        # Returns the best Pokémon to switch to based on the current battle information
        # check the opponent's active Pokémon and my active Pokémon
        me = battle.active_pokemon
        opponent = battle.opponent_active_pokemon
        if not me or not opponent:
            return None
        # Get all my Pokémon that are not fainted
        my_team = [mon for mon in battle.my_team.values() if mon.current_hp > 0 and mon != me]  
        if not my_team:
            return None
        # find a pokemon that hase a move that is super effective against the opponent's active Pokémon and not weak to the opponent's active Pokémon moves
        best_switch = None
        best_effective_speed = 0
    
        
                
        
            

# You will need to implement:
# - calculate_effective_speed
# - calculate_max_possible_speed
# - calculate_damage
# - assume_worst_case_damage
# - get_max_hp


# switching logic
# am I low on health?
# will opp kill me next move?
# if so, what can I do?
# maybe recover
# will it save me?
# - if not, who can I switch to?
# how do I decide?
# who can tank the most damage?, based on the opponent's moves, opp type, weather, abilities etc.
# 


    
    ###################################################### Logic for choosing moves ######################################################
    def choose_move(self, battle: AbstractBattle):
        
        # get the opponent's info each time to ensure we have the latest information
        # self.get_opponent_info(battle)
        
        # if I am faster than the opponent and not in danger then choose the best move
        if not self.in_danger(battle) and self.am_i_faster(battle):
            # Print battle information for debugging
            # self.printInfo(battle)
    
    
        # check if I am faster than the opponent
        
        # check if I have moves that can kill
        
        
    
    
            # choose the best move
            if MODE == "max":
                return self.max_damage(battle)
            elif MODE == "random":
                return self.choose_random_move(battle)
            elif MODE == "smart":
                return self.smart_damage(battle)
            elif MODE == "magic":
                return self.magic_bounce(battle)
        else:
            return self.choose_random_move(battle)
