from helpers import arena_game


def drink(g, key):
    g.player.inventory.append(key)
    return g.use_item(len(g.player.inventory) - 1)


def test_healing_potion_restores_hp_up_to_the_maximum_and_is_consumed():
    g = arena_game()
    g.player.hp = 10
    assert drink(g, "potion_heal")
    assert g.player.hp == 25 and not g.player.inventory
    g.player.hp = g.player.max_hp - 3
    drink(g, "potion_heal")
    assert g.player.hp == g.player.max_hp
    assert "recover 3 HP" in g.messages[-1]


def test_drinking_costs_a_turn():
    g = arena_game()
    drink(g, "potion_heal")
    assert g.turn == 1


def test_might_is_permanent_power():
    g = arena_game()
    before = g.player.power
    drink(g, "potion_might")
    assert g.player.power == before + 1


def test_vigor_raises_max_hp_and_current_hp():
    g = arena_game()
    hp, mx = g.player.hp, g.player.max_hp
    drink(g, "potion_vigor")
    assert g.player.max_hp == mx + 6 and g.player.hp == hp + 6


def test_bad_index_wastes_nothing():
    g = arena_game()
    g.player.inventory.append("potion_heal")
    assert not g.use_item(3) and not g.use_item(-1)
    assert g.turn == 0 and g.player.inventory == ["potion_heal"]


def test_cannot_use_items_when_dead():
    g = arena_game()
    g.player.inventory.append("potion_heal")
    g.state = "dead"
    assert not g.use_item(0)
    assert g.player.inventory == ["potion_heal"]


def test_only_the_chosen_item_is_removed():
    g = arena_game()
    g.player.inventory = ["potion_might", "potion_heal", "potion_vigor"]
    g.use_item(1)
    assert g.player.inventory == ["potion_might", "potion_vigor"]
