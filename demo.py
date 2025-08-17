from poke_env.battle import AbstractBattle
from poke_env.player import Player

# what mode to turn on
MODE = "max"
# "random" for random moves logic
# "max" for max damage logic
# "smart" for smart logic

# pokemon team, BASED ON GEN 9 Ubers category
# Choose a pokemon, they will have a specific type (up to 2 types, NOT THE SAME AS TERA TYPE)
team = """
Necrozma-Dusk-Mane @ Rocky Helmet  
Ability: Prism Armor  
Tera Type: Fairy  
EVs: 252 HP / 252 Def / 4 SpD  
Impish Nature  
- Stealth Rock  
- Sunsteel Strike  
- Morning Sun  
- Knock Off  

Koraidon @ Choice Scarf  
Ability: Orichalcum Pulse  
Tera Type: Fire  
EVs: 252 Atk / 4 SpD / 252 Spe  
Jolly Nature  
- Flare Blitz  
- Close Combat  
- Dragon Claw  
- U-turn  

Walking Wake @ Choice Specs  
Ability: Protosynthesis  
Tera Type: Water  
EVs: 12 HP / 244 SpA  
Timid Nature  
IVs: 0 Atk  
- Hydro Steam  
- Draco Meteor  
- Flamethrower  
- Dragon Pulse  

Ho-Oh @ Heavy-Duty Boots  
Ability: Regenerator  
Tera Type: Flying  
EVs: 248 HP / 68 Def / 192 SpD  
Careful Nature  
- Sacred Fire  
- Brave Bird  
- Whirlwind  
- Recover  

Arceus-Ground @ Earth Plate  
Ability: Multitype  
Tera Type: Fairy  
EVs: 248 HP / 252 SpD / 8 Spe  
Calm Nature  
- Calm Mind  
- Judgment  
- Ice Beam  
- Recover  

Ting-Lu @ Leftovers  
Ability: Vessel of Ruin  
Tera Type: Steel  
EVs: 252 HP / 4 Atk / 252 SpD  
Careful Nature  
- Spikes  
- Earthquake  
- Ruination  
- Whirlwind  
"""


class CustomAgent(Player):
    DEBUG = False  # flip True to print debug info

    def __init__(self, *args, **kwargs):
        super().__init__(team=team, *args, **kwargs)

    # =============================== Utilities ===============================

    @staticmethod
    def _stage_multiplier(stage: int) -> float:
        # Pokémon stat stage formula: -6..+6
        if stage >= 0:
            return (2 + stage) / 2
        return 2 / (2 - stage)

    @staticmethod
    def _safe(v, default):
        return default if v is None else v

    def _stat_with_boost(self, mon, stat_key: str) -> float:
        # Use revealed stats if available, else base stats; apply stage multiplier
        base = None
        if hasattr(mon, "stats") and mon.stats:
            base = mon.stats.get(stat_key)
        if base is None and hasattr(mon, "_base_stats") and mon._base_stats:
            base = mon._base_stats.get(stat_key)
        #defaults if unknown
        base = self._safe(base, 100 if stat_key == "spe" else 100)
        stage = 0
        if hasattr(mon, "_boosts") and mon._boosts:
            stage = mon._boosts.get(stat_key, 0)
        return max(1.0, float(base) * self._stage_multiplier(stage))

    def _type_multiplier(self, move, defender) -> float:
        mult = 1.0
        try:
            if not move or not hasattr(move, "type") or move.type is None:
                return 1.0
            if not hasattr(defender, "types") or defender.types is None:
                return 1.0
            for t in defender.types:
                mult *= move.type.damage_multiplier(t)
        except Exception:
            return 1.0
        return mult

    def _stab_multiplier(self, attacker, move) -> float:
        try:
            return 1.5 if move and hasattr(attacker, "types") and move.type in attacker.types else 1.0
        except Exception:
            return 1.0

    def _expected_hits(self, move) -> int:
        return getattr(move, "expected_hits", 1) or 1

    def _level(self) -> int:
        return 100  # Showdown formats generally level 100

    def _hp(self, mon) -> int:
        return int(self._safe(getattr(mon, "current_hp", None), 0))

    def _max_hp(self, mon) -> int:
        return int(self._safe(getattr(mon, "max_hp", None), 1))

    # =========================== Damage Estimation ===========================

    def estimate_move_damage(self, attacker, move, defender) -> float:
        """Simplified deterministic damage (no RNG/acc/crit/screens/items/abilities/weather)."""
        if move is None or getattr(move, "base_power", 0) <= 0:
            return 0.0

        cat = getattr(move, "category", None)
        if not cat:
            return 0.0

        if cat.name == "PHYSICAL":
            atk = self._stat_with_boost(attacker, "atk")
            defense = max(1.0, self._stat_with_boost(defender, "def"))
        elif cat.name == "SPECIAL":
            atk = self._stat_with_boost(attacker, "spa")
            defense = max(1.0, self._stat_with_boost(defender, "spd"))
        else:
            return 0.0

        L = self._level()
        bp = float(getattr(move, "base_power", 0) or 0)
        base = (((2 * L / 5 + 2) * bp * atk / defense) / 50.0) + 2.0

        type_mult = self._type_multiplier(move, defender)
        stab = self._stab_multiplier(attacker, move)
        hits = self._expected_hits(move)

        return max(0.0, base * stab * type_mult * hits)

    def estimate_my_max_damage(self, battle: AbstractBattle):
        """(best_move, est_damage) for my active vs their active; returns (None, 0) if no damaging move."""
        me, opp = battle.active_pokemon, battle.opponent_active_pokemon
        if not me or not opp:
            return None, 0.0

        best_move, best_dmg = None, 0.0
        for m in battle.available_moves or []:
            if getattr(m, "base_power", 0) <= 0:
                continue
            dmg = self.estimate_move_damage(me, m, opp)
            if dmg > best_dmg:
                best_move, best_dmg = m, dmg
        return best_move, best_dmg

    def estimate_max_opponent_damage(self, battle: AbstractBattle) -> float:
        """Max damage opp can do to me this turn (uses known opp moves if any; else worst-case)."""
        opp, me = battle.opponent_active_pokemon, battle.active_pokemon
        if not opp or not me:
            return 0.0
        # If we know their moves, estimate max damage from them
        if getattr(opp, "moves", None):
            return max(
                (self.estimate_move_damage(opp, mv, me) for mv in opp.moves.values() if getattr(mv, "base_power", 0) > 0),
                default=0.0,
            )

        # # Worst-case guess: 120 BP from best attacking stat, assume STAB (1.5) and SE (x2)
        # best_atk = max(self._stat_with_boost(opp, "atk"), self._stat_with_boost(opp, "spa"))
        # worst_def = min(self._stat_with_boost(me, "def"), self._stat_with_boost(me, "spd"))
        # L = self._level()
        # bp = 120.0
        # base = (((2 * L / 5 + 2) * bp * best_atk / max(1.0, worst_def)) / 50.0) + 2.0
        # return base * 1.5 * 2.0
        return 0.0

    # ============================ Speed / Priority ===========================

    def am_i_faster(self, battle: AbstractBattle) -> bool:
        me, opp = battle.active_pokemon, battle.opponent_active_pokemon
        if not me or not opp:
            return True
        my_spe = self._stat_with_boost(me, "spe")
        opp_spe = self._stat_with_boost(opp, "spe")
        return my_spe >= opp_spe

    def _best_priority_ko(self, battle: AbstractBattle):
        """If slower/in danger, see if any +priority move KOs."""
        me, opp = battle.active_pokemon, battle.opponent_active_pokemon
        if not me or not opp:
            return None
        opp_hp = self._hp(opp)
        for m in battle.available_moves or []:
            if getattr(m, "priority", 0) > 0 and self.estimate_move_damage(me, m, opp) >= opp_hp:
                return m
        return None

    # =============================== Danger Model ============================

    def in_danger(self, battle: AbstractBattle, buffer: float = 0.92) -> bool:
        """True if opponent’s max estimated damage likely KOs us."""
        me = battle.active_pokemon
        if not me:
            return False
        my_hp = self._hp(me)
        return self.estimate_max_opponent_damage(battle) >= buffer * max(1, my_hp)

    # ============================== Switching AI =============================

    def _score_switch_target(self, battle: AbstractBattle, candidate) -> float:
        """
        Higher is better.
        Score = survivability (HP fraction after opp max) *0.75 + counter-pressure *0.25
        """
        opp = battle.opponent_active_pokemon
        if not opp or not candidate:
            return -1e9

        # Incoming damage estimate into candidate
        if getattr(opp, "moves", None):
            inc = max(
                (self.estimate_move_damage(opp, mv, candidate) for mv in opp.moves.values() if getattr(mv, "base_power", 0) > 0),
                default=0.0,
            )
        else:
            best_atk = max(self._stat_with_boost(opp, "atk"), self._stat_with_boost(opp, "spa"))
            worst_def = min(self._stat_with_boost(candidate, "def"), self._stat_with_boost(candidate, "spd"))
            L = self._level()
            inc = (((2 * L / 5 + 2) * 120 * best_atk / max(1.0, worst_def)) / 50.0) + 2.0
            inc *= 1.5 * 2.0

        cand_hp = self._hp(candidate)
        cand_max = self._max_hp(candidate)
        survive = max(0.0, (cand_hp - inc) / max(1.0, cand_max))

        # Counter-pressure: approximate best offense next turn as % of opp max HP
        # If the candidate is currently active, we can use legal moves; otherwise approximate with a neutral 90 BP STAB.
        best_offense = 0.0
        if candidate == battle.active_pokemon:
            for mv in battle.available_moves or []:
                best_offense = max(best_offense, self.estimate_move_damage(candidate, mv, opp))
        else:
            class _FakeMove:
                base_power = 90
                category = type("C", (), {"name": "PHYSICAL"})  # switch to SPECIAL if Spa > Atk
                type = next(iter(candidate.types)) if candidate.types else None
                expected_hits = 1
            fake = _FakeMove()
            if self._stat_with_boost(candidate, "spa") > self._stat_with_boost(candidate, "atk"):
                fake.category = type("C", (), {"name": "SPECIAL"})
            best_offense = self.estimate_move_damage(candidate, fake, opp)

        opp_max = self._max_hp(opp)
        pressure = min(1.0, best_offense / max(1.0, opp_max))
        return survive * 0.75 + pressure * 0.25

    def choose_best_switch(self, battle: AbstractBattle):
        switches = battle.available_switches or []
        if not switches:
            return None
        return max(switches, key=lambda p: self._score_switch_target(battle, p))

    # ============================ Hazards Helpers ============================

    def _opp_side(self, battle):
        """Safe accessor for opponent side conditions dict."""
        d = getattr(battle, "opponent_side_conditions", None)
        if isinstance(d, dict):
            return d
        return d or {}

    def _normalize_sc_name(self, key) -> str:
        """SideCondition key -> normalized id string."""
        name = str(getattr(key, "name", key)).lower().replace("_", "")
        if name in ("stealthrock", "stealthrocks"):
            return "stealthrock"
        if name in ("toxicspikes", "toxicspike"):
            return "toxicspikes"
        if name in ("stickyweb", "stickywebs"):
            return "stickyweb"
        if name == "spikes":
            return "spikes"
        return name

    def _layers_on_opp(self, battle, which: str) -> int:
        """Return hazard layers on opponent's side (0..3 for Spikes, 0/1 for SR/Web, 0..2 for TSpikes)."""
        side = self._opp_side(battle)
        for k, v in side.items():
            if self._normalize_sc_name(k) == which:
                if isinstance(v, bool):
                    return 1 if v else 0
                try:
                    return int(v)
                except Exception:
                    return 1
        return 0

    def _get_move(self, battle, *ids):
        """Return first legal move whose id matches any in ids."""
        for m in (battle.available_moves or []):
            if getattr(m, "id", "") in ids and not getattr(m, "disabled", False):
                return m
        return None

    def _want_hazards_now(self, battle: AbstractBattle) -> bool:
        """
        Policy: Set hazards early (turns 1–3) if safe, or anytime layers are incomplete and we’re not about to die.
        """
        if self.in_danger(battle):  # don't set hazards if we're getting KO'd
            return False
        turn = getattr(battle, "turn", 1) or 1
        need_spikes = self._layers_on_opp(battle, "spikes") < 3
        need_sr = self._layers_on_opp(battle, "stealthrock") == 0
        need_tspikes = self._layers_on_opp(battle, "toxicspikes") < 2
        need_web = self._layers_on_opp(battle, "stickyweb") == 0
        incomplete = need_spikes or need_sr or need_tspikes or need_web
        return (turn <= 3 and incomplete) or (incomplete and self.am_i_faster(battle))

    def _pick_hazard_move(self, battle: AbstractBattle):
        """
        Prefer Spikes (to 3) > Stealth Rock > Toxic Spikes (to 2) > Sticky Web,
        selecting only among currently legal moves.
        """
        if self._layers_on_opp(battle, "spikes") < 3:
            mv = self._get_move(battle, "spikes")
            if mv:
                return mv
        if self._layers_on_opp(battle, "stealthrock") == 0:
            mv = self._get_move(battle, "stealthrock")
            if mv:
                return mv
        if self._layers_on_opp(battle, "toxicspikes") < 2:
            mv = self._get_move(battle, "toxicspikes")
            if mv:
                return mv
        if self._layers_on_opp(battle, "stickyweb") == 0:
            mv = self._get_move(battle, "stickyweb")
            if mv:
                return mv
        return None

    # ============================ Misc / Preview =============================

    def teampreview(self, battle):
        # Adjust if you want a specific ordering
        return "/team 123456"

    def printInfo(self, battle: AbstractBattle):
        if not self.DEBUG:
            return
        print(f"Turn {battle.turn}")
        print("Active:", battle.active_pokemon)
        print("Opp:", battle.opponent_active_pokemon)
        print("Moves:", [getattr(m, "id", "?") for m in (battle.available_moves or [])])

    # ============================== Main Policy ==============================

    def choose_move(self, battle: AbstractBattle):
        me, opp = battle.active_pokemon, battle.opponent_active_pokemon
        if not me or not opp:
            return self.choose_random_move(battle)

        self.printInfo(battle)
        
        #1 Hazard-first plan: lay Spikes → SR when safe (especially early).
        if self._want_hazards_now(battle):
            hazard_move = self._pick_hazard_move(battle)
            if hazard_move:
                return self.create_order(hazard_move)

        #2 should I switch?
        # check if another mon can take the hit of the known moves and the most damage back, 
        
        
        #3 If we can KO right now, do it.
        best_move, best_dmg = self.estimate_my_max_damage(battle)
        if best_move and best_dmg >= max(1, self._hp(opp)):
            return self.create_order(best_move)

        #4 Survival branch: if slower AND in danger → priority KO → Protect/Detect → best switch.
        faster = self.am_i_faster(battle)
        if (not faster) and self.in_danger(battle):
            prio = self._best_priority_ko(battle)
            if prio:
                return self.create_order(prio)

            for m in (battle.available_moves or []):
                if getattr(m, "id", "") in ("protect", "detect"):
                    return self.create_order(m)

            sw = self.choose_best_switch(battle)
            if sw:
                return self.create_order(sw)

        #5 Otherwise press damage by policy
        if MODE == "random":
            return self.choose_random_move(battle)

        # "max" and "smart" default to best-damage for now
        if best_move:
            return self.create_order(best_move)

        # if all else fails, choose a random move
        return self.choose_random_move(battle)
