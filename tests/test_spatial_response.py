from math import sqrt

import pytest

import sc2_frame_capture as renderer
from sc2_frame_capture import _ground_paths
from types import SimpleNamespace as NS
from sc2_frame_capture import _spatial_response


def _actor(tag, x, enemy=False):
    return NS(tag=tag, owner=5 if enemy else 2, alliance=4 if enemy else 1,
              unit_type=tag, pos=NS(x=x, y=1), health=20, shield=5, radius=.25,
              weapon_cooldown=0, engaged_target_tag=0, is_flying=False,
              armor_upgrade_level=0, shield_upgrade_level=0, is_burrowed=False)


def _kind(damage=0):
    attack = NS(type=1, range=1, damage=damage, damage_bonus=[], attacks=1, speed=.5)
    return NS(name="Test", armor=1, attributes=[], mineral_cost=50, vespene_cost=0,
              movement_speed=4, weapons=[attack] if damage else [])


def test_battle_shield_spill_and_cooldown():
    target, enemy = _actor(1, 1), _actor(2, 2, True)
    enemy.weapon_cooldown = 2
    def run(ticks):
        return renderer._skirmish([target, enemy], {1:_kind(), 2:_kind(10)},
                                   lambda *_: True, target, 16, duration=ticks/16)
    assert run(2)["shots"] == 0
    assert run(3)["shield"] == 0 and run(3)["hp"] == 16
    assert run(10)["shots"] == 1 and run(11)["hp"] == 7
    assert target.health == 20 and target.shield == 5


def test_battle_pursuit_focus_retarget_and_blocked_terrain():
    target, decoy, enemy = _actor(1, 6), _actor(2, 2), _actor(3, 1, True)
    args = [target, decoy, enemy], {1:_kind(), 2:_kind(), 3:_kind(30)}
    near = renderer._skirmish(*args, lambda *_: True, target, 16, duration=.5)
    focus = renderer._skirmish(*args, lambda *_: True, target, 16, focus_fire=True)
    blocked = renderer._skirmish(*args, lambda x,y: x != 3, target, 16)
    assert near["losses"] == 1 and near["hp"] == 20
    assert focus["losses"] == 2 and focus["pursuit_steps"] > 0
    assert blocked["losses"] == 1 and blocked["death_time"] is None


def test_battle_simultaneous_hits_and_pullback():
    unit, enemy = _actor(1, 2), _actor(2, 3, True)
    args = [unit, enemy], {1:_kind(30), 2:_kind(30)}, lambda *_: True, unit, 16
    assert renderer._skirmish(*args)["shots"] == 2
    enemy.weapon_cooldown = 16
    args[1][1] = _kind()
    args[1][2].movement_speed = 0
    assert renderer._skirmish(*args)["death_time"] == 1
    assert renderer._skirmish(*args, route=[(2,1), (0,1)])["hp"] == 20


def test_route_uses_only_current_team_vision_and_compatible_support():
    def unit(tag, owner, x, alliance, flying=False, seen=1):
        return NS(tag=tag, owner=owner, pos=NS(x=x,y=12.5), alliance=alliance, radius=.5,
                  unit_type=tag, is_flying=flying, is_burrowed=False, display_type=seen,
                  is_hallucination=False, build_progress=1)
    raw = NS(units=[unit(1, 2, 12.5, 1), unit(2, 5, 10.5, 4),
                    unit(3, 1, 21.5, 2, True), unit(4, 2, 15.5, 1)])
    grid = NS(size=NS(x=32,y=32), bits_per_pixel=1, data=b"\xff"*128)
    types = {i:NS(name=name, movement_speed=2, weapons=[NS(type=1, range=4)])
             for i,name in enumerate(["", "Probe", "Marine", "Battlecruiser", "Zealot"])}
    def review():
        return _spatial_response(raw, grid, types, (148,12,12,5,1), 100, 16, 2, (12,12))
    result = review()
    assert result["escape"]["eta"] == 2 and result["escape"]["fits"]
    assert not result["escape"]["exposed"]
    types[2].weapons[0].range = 6
    assert review()["escape"]["exposed"]
    assert result["own"]["eta"] == 1.5
    assert result["ally"]["eta"] == 4.5 and not result["ally"]["fits"]
    raw.units[1].display_type = 2
    assert "escape" not in review()
    raw.units[0].tag = 42
    assert review() is None


def test_ground_path_detours_around_wall_and_records_predecessors():
    # A narrow U-shaped corridor leaves only one legal route.
    route = [(1, 1), (1, 2), (1, 3), (2, 3), (3, 3), (3, 2), (3, 1)]
    paths = _ground_paths(lambda x, y: (x, y) in route, route[0], 6)
    assert paths[route[0]] == (0, None)
    for distance, (previous, cell) in enumerate(zip(route, route[1:]), 1):
        assert paths[cell] == (distance, previous)


def test_ground_path_cannot_cut_a_blocked_corner():
    open_cells = {(1, 1), (2, 2)}
    paths = _ground_paths(lambda x, y: (x, y) in open_cells, (1, 1), 5)
    assert set(paths) == {(1, 1)}


def test_ground_path_caps_travel_distance_in_world_units():
    paths = _ground_paths(lambda x, y: True, (4, 4), 2)
    assert paths[5, 5][0] == pytest.approx(sqrt(2))
    assert paths[6, 4] == (2, (5, 4))
    assert (6, 5) not in paths
    assert all(distance <= 2 for distance, _ in paths.values())


def test_ground_path_rejects_blocked_start():
    assert _ground_paths(lambda x, y: (x, y) != (1, 1), (1, 1), 3) == {}


def _estimate(monkeypatch, losses, *, other_owner=()):
    types = {
        1: NS(name="Probe", mineral_cost=50, vespene_cost=0, movement_speed=2),
        2: NS(name="Stalker", mineral_cost=125, vespene_cost=50, movement_speed=3),
        3: NS(name="Pylon", mineral_cost=100, vespene_cost=0, movement_speed=0),
    }
    ids = {kind.name: key for key, kind in types.items()}
    raw = NS(units=[
        NS(tag=(1 << 32) | tag, owner=3 if tag in other_owner else 2,
           unit_type=ids[name], is_flying=False, display_type=1,
           is_hallucination=False, build_progress=1)
        for tag, name in {(row[4], row[5]) for row in losses if row[5] in ids}
    ])
    # Different victims can have different escape routes. Support must always
    # use travel to the first loss, even if another victim is closer.
    monkeypatch.setattr(renderer, "_spatial_response", lambda *_: {
        "escape": {"eta": 2}, "own": {"eta": 0}, "ally": {"eta": 0}})
    first = {"escape": {"eta": 1.5}, "own": {"eta": 1}, "ally": {"eta": 1.5}}
    return renderer._savings(raw, None, types, losses, 100, 16, 2, (10, 10), first)


def test_savings_anchor_filters_duplicate_outlying_and_late_deaths(monkeypatch):
    anchor = (132, 10, 10, 5, 1, "Probe")
    result = _estimate(monkeypatch, [
        (292, 22, 10, 5, 2, "Stalker"),  # Inclusive 10 seconds and 12 tiles.
        (293, 10, 10, 5, 3, "Probe"),
        (150, 22, 11, 5, 4, "Probe"),
        anchor, anchor,
        (160, 12, 12, 5, 5, "UnknownUnit"),
        (170, 12, 12, 5, 6, "Stalker"),
    ], other_owner={6})
    assert result["observed"] == {
        "units": {"Probe": 1, "Stalker": 2, "UnknownUnit": 1},
        "minerals": 300, "gas": 100, "unknown": 1,
    }
    assert result["matched"] == 2
    assert result["escape"]["units"] == {"Probe": 1, "Stalker": 1}
    assert result["escape"]["minerals"] == 175
    assert result["escape"]["gas"] == 50
    assert not result["own"]["units"] and not result["ally"]["units"]


def test_savings_distinguish_order_and_reinforcement_delays(monkeypatch):
    result = _estimate(monkeypatch, [
        (132, 10, 10, 5, 1, "Probe"),   # Exactly 1.5 s travel + 0.5 s order.
        (139, 10, 10, 5, 2, "Probe"),   # One loop short of 2.5 s.
        (140, 16, 10, 5, 3, "Stalker"), # Exactly 1 s support + 1.5 s delay.
        (147, 10, 10, 5, 4, "Probe"),   # One loop short of allied support.
        (148, 10, 10, 5, 5, "Pylon"),   # A structure cannot escape.
    ])
    assert result["escape"]["units"] == {"Probe": 2, "Stalker": 1}
    assert result["own"]["units"] == {"Stalker": 1, "Probe": 1, "Pylon": 1}
    assert result["ally"]["units"] == {"Pylon": 1}


def test_savings_support_requires_same_attacker_and_first_loss_area(monkeypatch):
    result = _estimate(monkeypatch, [
        (148, 10, 10, 5, 1, "Probe"),
        (160, 10, 16, 5, 2, "Probe"),
        (170, 10, 17, 5, 3, "Probe"),
        (180, 10, 11, 6, 4, "Stalker"),
    ])
    assert result["matched"] == 4
    for key in ("own", "ally"):
        assert result[key]["units"] == {"Probe": 2}
        assert result[key]["minerals"] == 100 and result[key]["gas"] == 0
