import typing

import pytest
import randovania_lupa.lua51_sr as lupa

from open_samus_returns_rando.lua_editor import SPECIFIC_CLASSES
from open_samus_returns_rando.pickups.multiworld_integration import get_lua_for_item

REGION = "s010_area1"


def _receive_item(progression: list, inventory: dict[str, int] | None = None) -> typing.Any:
    """Runs the code like the game does when it receives a multiworld item. Returns the Lua globals."""
    code = get_lua_for_item(progression, f'"{REGION}"')

    lua = lupa.LuaRuntime()
    lua.execute("""
        -- Stands in for all game functions and objects which are not relevant for the tests
        local mock = {}
        setmetatable(mock, {__index = function() return mock end, __call = function() return mock end})
        Game, GUI, Blackboard, Scenario, RandoApi = mock, mock, mock, mock, mock

        Init = {fEnergyPerTank = 100}
        Player = {SetAbilityUnlocked = function(ability) unlocked_ability = ability end}

        inventory = {}
        RandomizerPowerup = {
            GetItemAmount = function(item_id) return inventory[item_id] or 0 end,
            SetItemAmount = function(item_id, amount) inventory[item_id] = amount end,
            IncreaseMissileCheckValue = function() end,
            EnableMissileReserveTank = function() end,
            OnPickedUp = function(progression, actor, region)
                received, received_actor, received_region = progression, actor, region
            end,
        }
    """)
    for item_id, amount in (inventory or {}).items():
        lua.globals().inventory[item_id] = amount

    # Randovania sends the code inside of a single quoted string
    lua.execute(f"assert(loadstring('{code}'))()")
    return lua.globals()


def _received_progression(lua_globals: typing.Any) -> list[list[dict]]:
    return [[dict(item) for item in stage.values()] for stage in lua_globals.received.values()]


def test_generic_item():
    progression = [
        [{"item_id": "ITEM_WEAPON_WAVE_BEAM", "quantity": 1}],
        [{"item_id": "ITEM_WEAPON_SPAZER_BEAM", "quantity": 1}, {"item_id": "ITEM_MORPH_BALL", "quantity": 2}],
    ]

    result = _receive_item(progression)

    assert _received_progression(result) == progression
    assert result.received_actor is None
    assert result.received_region == REGION


@pytest.mark.parametrize("item_id", SPECIFIC_CLASSES)
def test_item_with_specific_class(item_id):
    progression = [[{"item_id": item_id, "quantity": 1}]]

    result = _receive_item(progression)

    assert _received_progression(result) == progression
    # The class must be renamed everywhere, to not overwrite the one which is used by the pickups of the world
    assert result[SPECIFIC_CLASSES[item_id]] is None


def test_specific_class_is_used():
    result = _receive_item([[{"item_id": "ITEM_SPECIAL_ENERGY_SCANNING_PULSE", "quantity": 1}]])

    assert result.unlocked_ability == "ScanningPulse"


@pytest.mark.parametrize(
    ("has_launcher", "expected"), [(0, "ITEM_MISSILE_TANKS"), (1, "ITEM_WEAPON_MISSILE_MAX")]
)
def test_missile_tank(has_launcher, expected):
    result = _receive_item(
        [[{"item_id": "ITEM_MISSILE_TANKS", "quantity": 3}]], {"ITEM_WEAPON_MISSILE_LAUNCHER": has_launcher}
    )

    assert _received_progression(result) == [[{"item_id": expected, "quantity": 3}]]


@pytest.mark.parametrize(
    "item_id",
    [
        pytest.param("it's", id="apostrophe"),
        pytest.param("two\nlines", id="newline"),
        pytest.param('"quoted"', id="quotes"),
        pytest.param("back\\slash", id="backslash"),
        pytest.param("ends with \\", id="trailing_backslash"),
        pytest.param("literal \\n", id="literal_backslash_n"),
    ],
)
def test_escaping(item_id):
    progression = [[{"item_id": item_id, "quantity": 1}]]

    assert _received_progression(_receive_item(progression)) == progression
