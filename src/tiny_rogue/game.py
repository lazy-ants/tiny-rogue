"""The turn engine: owns all game state and applies player actions."""

from __future__ import annotations

import random

from . import ai, autoplay, items
from .combat import attack, roll_damage
from .dungeon import generate_level
from .entities import INVENTORY_SIZE, MAX_SATIETY, Monster, Player
from .geometry import Point, add, chebyshev, manhattan
from .level import Level
from .monsters import choose_template, create_monster
from .pathing import distance_map
from .tiles import Tile

FOV_RADIUS = 8
MAX_DEPTH = 8
REGEN_INTERVAL = 12  # one HP per this many turns while fed


class Game:
    def __init__(self, seed: int, max_depth: int = MAX_DEPTH) -> None:
        self.seed = seed
        self.rng = random.Random(seed)
        self.max_depth = max_depth
        self.depth = 1
        self.turn = 0
        self.state = "playing"  # "playing" | "dead" | "won"
        self.killed_by: str | None = None
        self._dmap_key: tuple[int, Point] | None = None
        self._dmap: dict[Point, int] = {}
        self.messages: list[str] = []
        self.monsters: list[Monster] = []
        self.items: dict[Point, str] = {}
        self.traps: dict[Point, bool] = {}  # position -> revealed?
        self.declined: set[Point] = set()  # items left behind on purpose; auto-explore skips them
        self.level = generate_level(self.rng)
        self.player = Player.new(self.level.start)
        self._populate(self.level)
        self._refresh_view()
        self.log("You enter the dungeon. Find the stairs down.")

    # -- helpers -----------------------------------------------------------------------------
    def log(self, text: str) -> None:
        self.messages.append(text)

    @property
    def over(self) -> bool:
        return self.state != "playing"

    def _refresh_view(self) -> None:
        self.level.update_fov(self.player.pos, FOV_RADIUS)

    def monster_at(self, pos: Point) -> Monster | None:
        for m in self.monsters:
            if m.pos == pos:
                return m
        return None

    def free_floor(self, level: Level, avoid_start_room: bool = True) -> list[Point]:
        """Walkable tiles without monsters, optionally excluding the arrival room and stairs."""
        start_room = level.rooms[0]
        taken = {m.pos for m in self.monsters}
        return [
            p
            for p in level.floor_points()
            if p not in taken
            and p != level.stairs_down
            and not (avoid_start_room and start_room.contains(p))
        ]

    def _populate(self, level: Level) -> None:
        """Scatter monsters suited to the current depth on a freshly generated floor."""
        if self.depth == self.max_depth:
            self._place_boss(level)
        count = min(14, 4 + self.depth + self.rng.randint(0, 3))
        for _ in range(count):
            spots = self.free_floor(level)
            if not spots:
                break
            template = choose_template(self.depth, self.rng)
            self.monsters.append(create_monster(template.key, self.rng.choice(spots)))
        self._scatter_items(level)
        self._set_traps(level)

    def _set_traps(self, level: Level) -> None:
        """Hide a few spike traps outside the arrival room."""
        for _ in range(self.rng.randint(1, 2 + self.depth // 3)):
            spots = [
                p for p in self.free_floor(level) if p not in self.items and p not in self.traps
            ]
            if spots:
                self.traps[self.rng.choice(spots)] = False

    def _place_boss(self, level: Level) -> None:
        """The last floor has no stairs: the dragon guards where they would have been."""
        lair = level.stairs_down
        if lair is None:
            return
        level.set(lair, Tile.FLOOR)
        level.stairs_down = None
        self.monsters.append(create_monster("dragon", lair))
        self.log("A great shadow stirs somewhere on this floor...")

    def _scatter_items(self, level: Level) -> None:
        """Loot on the floor: a few items, some gold, and usually a bite to eat."""
        for _ in range(3 + self.rng.randint(0, 2)):
            spots = [
                p for p in self.free_floor(level, avoid_start_room=False) if p not in self.items
            ]
            if spots:
                self.items[self.rng.choice(spots)] = items.choose_item(self.depth, self.rng).key
        for key, chance in (("gold", 0.8), ("ration", 0.5)):
            spots = [
                p for p in self.free_floor(level, avoid_start_room=False) if p not in self.items
            ]
            if spots and self.rng.random() < chance:
                self.items[self.rng.choice(spots)] = key

    # -- actions -----------------------------------------------------------------------------
    def move_player(self, dx: int, dy: int) -> bool:
        """Try to step (or later attack) in a direction. Returns True if a turn was spent."""
        if self.over:
            return False
        if (dx, dy) == (0, 0) or max(abs(dx), abs(dy)) > 1:
            raise ValueError(f"not a single step: {(dx, dy)}")
        target = add(self.player.pos, (dx, dy))
        monster = self.monster_at(target)
        if monster is not None:
            self._player_attacks(monster)
            self.end_turn()
            return True
        if not self.level.can_step(self.player.pos, target):
            return False
        self.player.pos = target
        self._on_enter_tile()
        self.end_turn()
        return True

    def descend(self) -> bool:
        """Take the stairs down if standing on them. Returns True if a turn was spent."""
        if self.over:
            return False
        if self.level.get(self.player.pos) != Tile.STAIRS_DOWN:
            self.log("There are no stairs here.")
            return False
        self.depth += 1
        self._enter_new_floor()
        self.turn += 1
        self.log(f"You descend to depth {self.depth}.")
        return True

    def _enter_new_floor(self) -> None:
        self.monsters.clear()
        self.items.clear()
        self.traps.clear()
        self.declined.clear()
        self.level = generate_level(self.rng)
        self.player.pos = self.level.start
        self._populate(self.level)
        self._refresh_view()

    def _on_enter_tile(self) -> None:
        self._pick_up()
        self._trigger_trap()

    def trap_damage(self) -> int:
        return 3 + self.depth // 2

    def _trigger_trap(self) -> None:
        pos = self.player.pos
        if pos not in self.traps:
            return
        self.traps[pos] = True
        lost = self.damage_player(self.trap_damage(), "a spike trap")
        self.log(f"Spikes shoot up from the floor! You take {lost} damage.")

    def _sense_traps(self) -> None:
        """Adjacent traps are noticed with some luck, so careful walking pays off."""
        for pos, revealed in self.traps.items():
            if not revealed and chebyshev(pos, self.player.pos) == 1 and self.rng.random() < 0.35:
                self.traps[pos] = True
                self.log("You notice a trap nearby.")

    def _pick_up(self) -> None:
        key = self.items.get(self.player.pos)
        if key is None:
            return
        template = items.get(key)
        if key == "gold":
            amount = items.gold_amount(self.depth, self.rng)
            self.player.gold += amount
            del self.items[self.player.pos]
            self.log(f"You pick up {amount} gold.")
        elif len(self.player.inventory) >= INVENTORY_SIZE:
            self.declined.add(self.player.pos)
            self.log(f"Your pack is full; you leave the {template.name}.")
        else:
            self.player.inventory.append(key)
            del self.items[self.player.pos]
            self.log(f"You pick up a {template.name}.")

    def use_item(self, index: int) -> bool:
        """Use the inventory item at ``index``. Returns True if a turn was spent."""
        if self.over or not 0 <= index < len(self.player.inventory):
            return False
        key = self.player.inventory[index]
        template = items.get(key)
        handler = {
            items.POTION: self._drink,
            items.SCROLL: self._read,
            items.WEAPON: lambda t: self._equip(t, index),
            items.ARMOR: lambda t: self._equip(t, index),
            items.FOOD: self._eat,
        }.get(template.kind)
        if handler is None:
            self.log(f"You can't figure out how to use the {template.name}.")
            return False
        if handler(template):
            self.player.inventory.pop(index)
        self.end_turn()
        return True

    def _drink(self, template: items.ItemTemplate) -> bool:
        p = self.player
        if template.key == "potion_heal":
            gained = p.heal(template.value)
            self.log(f"You drink the {template.name} and recover {gained} HP.")
        elif template.key == "potion_might":
            p.power += template.value
            self.log("You feel stronger! (+1 power)")
        elif template.key == "potion_vigor":
            p.max_hp += template.value
            p.hp += template.value
            self.log(f"Vitality surges through you. (+{template.value} max HP)")
        else:  # pragma: no cover - guarded by the template table
            raise ValueError(f"unknown potion {template.key}")
        return True

    def _eat(self, template: items.ItemTemplate) -> bool:
        p = self.player
        p.satiety = min(MAX_SATIETY, p.satiety + template.value)
        self.log(
            f"You eat the {template.name}. "
            + ("You feel full." if p.satiety == MAX_SATIETY else "Tasty.")
        )
        return True

    def drop_item(self, index: int) -> bool:
        """Drop the inventory item at ``index`` on the floor. Returns True if a turn was spent."""
        if self.over or not 0 <= index < len(self.player.inventory):
            return False
        if self.player.pos in self.items:
            self.log("There is no room to drop that here.")
            return False
        key = self.player.inventory.pop(index)
        self.items[self.player.pos] = key
        self.declined.add(self.player.pos)
        self.log(f"You drop the {items.get(key).name}.")
        self.end_turn()
        return True

    def _equip(self, template: items.ItemTemplate, index: int) -> bool:
        """Wield or wear the item; the previously equipped piece takes its place in the pack."""
        p = self.player
        slot = "weapon" if template.kind == items.WEAPON else "armor"
        old = getattr(p, slot)
        setattr(p, slot, template.key)
        verb = "wield" if slot == "weapon" else "put on"
        self.log(f"You {verb} the {template.name}.")
        if old is None:
            return True  # nothing to swap back: the item leaves the pack
        p.inventory[index] = old
        self.log(f"You stow the {items.get(old).name}.")
        return False

    def _read(self, template: items.ItemTemplate) -> bool:
        self.log(f"You read the {template.name}.")
        if template.key == "scroll_teleport":
            far = [
                p
                for p in self.free_floor(self.level, avoid_start_room=False)
                if manhattan(p, self.player.pos) >= 10
            ]
            if far:
                self.player.pos = self.rng.choice(far)
                self.log("The world lurches and you find yourself elsewhere.")
                self._on_enter_tile()
            else:
                self.log("Nothing happens.")
        elif template.key == "scroll_mapping":
            self.level.reveal_all()
            for pos in self.traps:
                self.traps[pos] = True
            self.log("A map of the floor etches itself into your mind.")
        elif template.key == "scroll_fire":
            burning = [m for m in self.monsters if self.level.is_visible(m.pos)]
            if not burning:
                self.log("Flames dance harmlessly around you.")
            for monster in burning:
                monster.take_damage(template.value)
                monster.alerted = True
                if monster.alive:
                    self.log(f"The {monster.name} is scorched for {template.value}.")
                else:
                    self.log(f"The {monster.name} burns to ash!")
                    self._kill_monster(monster)
        else:  # pragma: no cover - guarded by the template table
            raise ValueError(f"unknown scroll {template.key}")
        return True

    def wait(self) -> bool:
        if self.over:
            return False
        self.end_turn()
        return True

    def end_turn(self) -> None:
        self._refresh_view()
        for monster in list(self.monsters):
            if self.over or not self.player.alive:
                break
            if monster in self.monsters:
                ai.act(self, monster)
        self._tick_hunger()
        self._regenerate()
        self._sense_traps()
        self.turn += 1
        self._check_player_death()

    def _can_regenerate(self) -> bool:
        return self.player.hunger in ("Fed", "Hungry")

    def _regenerate(self) -> None:
        p = self.player
        if p.alive and (self.turn + 1) % REGEN_INTERVAL == 0 and self._can_regenerate():
            p.heal(1)

    def auto_explore(self) -> int:
        """Walk towards loot and unexplored ground until something interrupts. Returns turns."""
        spent = autoplay.run(self, autoplay.explore_path)
        if spent == 0 and not self.enemies_in_sight() and not self.over:
            self.log(
                "There is nothing left to explore here."
                if self.level.stairs_down
                else "Nowhere left to explore; the dragon must be near."
            )
        return spent

    def go_down(self) -> int:
        """Take the stairs if standing on them, otherwise travel to known stairs."""
        if self.over:
            return 0
        if self.level.get(self.player.pos) == Tile.STAIRS_DOWN:
            return 1 if self.descend() else 0
        if self.level.stairs_down is None or not self.level.is_explored(self.level.stairs_down):
            self.log("You haven't found the stairs down yet.")
            return 0
        return autoplay.run(self, autoplay.stairs_path)

    def rest(self, limit: int = 150) -> int:
        """Wait until healed, something happens, or ``limit`` turns pass. Returns turns spent.

        Refused when too hungry to heal: waiting would only burn food, and then HP.
        """
        if self.over:
            return 0
        if self.enemies_in_sight():
            self.log("You can't rest with enemies in sight.")
            return 0
        if self.player.hp < self.player.max_hp and not self._can_regenerate():
            self.log("You are too hungry to heal by resting. Find something to eat.")
            return 0
        spent = 0
        while spent < limit and not self.over and self.player.hp < self.player.max_hp:
            hp, logged = self.player.hp, len(self.messages)
            self.wait()
            spent += 1
            if self.over:
                break
            if self.enemies_in_sight():
                self.log("Something comes into view!")
                break
            if self.player.hp < hp or len(self.messages) > logged:
                break  # hunger, a noticed trap...: let the player decide
        return spent

    def enemies_in_sight(self) -> list[Monster]:
        return [m for m in self.monsters if self.level.is_visible(m.pos)]

    def _tick_hunger(self) -> None:
        p = self.player
        before = p.hunger
        p.satiety = max(0, p.satiety - 1)
        if p.hunger != before:
            self.log(
                {
                    "Hungry": "Your stomach growls. You are hungry.",
                    "Weak": "You feel weak from hunger!",
                    "Starving": "You are starving!",
                }[p.hunger]
            )
        if p.satiety == 0:
            self.damage_player(1, "starvation")

    def occupied(self) -> set[Point]:
        return {m.pos for m in self.monsters}

    def distance_to_player(self) -> dict[Point, int]:
        """Steps from the player to nearby tiles, computed once per turn and cached."""
        key = (self.turn, self.player.pos)
        if self._dmap_key != key:
            self._dmap = distance_map(self.level, self.player.pos, max_dist=30)
            self._dmap_key = key
        return self._dmap

    # -- combat ------------------------------------------------------------------------------
    def monster_attacks(
        self, monster: Monster, power: int | None = None, verb: str = "hits"
    ) -> None:
        damage, crit = roll_damage(
            monster.attack_power if power is None else power, self.player.armor_value, self.rng
        )
        article = "an" if monster.name[0] in "aeiou" else "a"
        lost = self.damage_player(damage, f"{article} {monster.name}")
        self.log(f"The {monster.name} {verb} you for {lost}{'!' if crit else '.'}")

    def _player_attacks(self, monster: Monster) -> None:
        result = attack(self.player, monster, self.rng)
        monster.alerted = True
        if result.killed:
            self.log(f"You {'brutally ' if result.crit else ''}kill the {monster.name}!")
            self._kill_monster(monster)
        else:
            verb = "critically hit" if result.crit else "hit"
            self.log(f"You {verb} the {monster.name} for {result.damage}.")

    def _kill_monster(self, monster: Monster) -> None:
        self.monsters.remove(monster)
        self.player.kills += 1
        for level in self.player.gain_xp(monster.xp_value):
            self.log(f"Welcome to level {level}! You feel tougher.")
        if monster.behaviour == "boss":
            self.state = "won"
            self.log(f"The {monster.name} falls! You have conquered the dungeon!")

    def damage_player(self, amount: int, source: str) -> int:
        """Hurt the player; the first source to bring HP to zero is recorded as the killer."""
        lost = self.player.take_damage(amount)
        if not self.player.alive and self.killed_by is None:
            self.killed_by = source
        return lost

    def _check_player_death(self) -> None:
        if not self.player.alive and self.state == "playing":
            self.state = "dead"
            self.log(f"You die, killed by {self.killed_by or 'unknown causes'}...")
