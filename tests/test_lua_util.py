from unittest.mock import MagicMock

import pytest
import randovania_lupa.lua51_sr as lupa

from open_samus_returns_rando.lua_editor import LuaEditor
from open_samus_returns_rando.misc_patches import lua_util

TEXTS = [
    pytest.param("Morph Ball acquired.", id="plain"),
    pytest.param("It's a Metroid!", id="apostrophe"),
    pytest.param("Energy Tank acquired.\nEnergy capacity increased by 100.", id="newline"),
    pytest.param('The "Best" Item', id="quotes"),
    pytest.param("back\\slash", id="backslash"),
    pytest.param("ends with \\", id="trailing_backslash"),
    pytest.param("literal \\n", id="literal_backslash_n"),
]


def test_create_script_copy_exists():
    editor = MagicMock()
    editor.does_asset_exists.return_value = True

    # Run
    lua_util.create_script_copy(editor, "system/scripts/init")

    # Assert
    editor.does_asset_exists.assert_called_once_with("system/scripts/init_original.lc")
    editor.add_new_asset.assert_not_called()


def _caption_shown_in_game(caption: str) -> str:
    """Creates the script of a pickup, collects it in Lua and returns the text of the popup."""
    pickup = {"resources": [[{"item_id": "ITEM_MORPH_BALL", "quantity": 1}]], "caption": caption}
    script_class = LuaEditor().create_script_class(pickup)

    lua = lupa.LuaRuntime()
    lua.execute("""
        Game = {ImportLibrary = function() end, PlayMusicStream = function() end}
        Scenario = {QueueAsyncPopup = function(text) shown_text = text end}
        RandomizerPowerup = {OnPickedUp = function() end}
    """)
    lua.execute(script_class.lua_content)
    lua.execute(f"{script_class.class_name}.OnPickedUp(nil)")
    return lua.globals().shown_text


@pytest.mark.parametrize("caption", TEXTS)
def test_pickup_caption(caption):
    assert _caption_shown_in_game(caption) == caption


def _hint_boxes_shown_in_game(text: str) -> list[str]:
    """Adds a hint and returns the text of each dialog box after it was read by Lua."""
    lua_editor = LuaEditor()
    lua_editor.add_hint({"accesspoint_actor": {"scenario": "s010_area1", "actor": "LE_Hint"}, "text": text})
    boxes = lua_util.lua_convert(lua_editor._hint_dict["s010_area1"]["LE_Hint"])
    return list(lupa.LuaRuntime().eval(boxes).values())


@pytest.mark.parametrize("text", TEXTS)
def test_hint(text):
    # Two lines are shown per dialog box
    lines = [*text.split("\n"), "Second line"][:2]
    hint = "\n".join(lines)
    assert _hint_boxes_shown_in_game(hint) == [hint]


def test_wrap_string_number():
    # The cosmetic colors are numbers
    assert lua_util.wrap_string(0.5) == '"0.5"'
