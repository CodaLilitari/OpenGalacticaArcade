"""Use the same flight logic and display lists as the cabinet, without MAME."""

from __future__ import annotations

from lupa.lua54 import LuaRuntime

from assets import LUA


def controls(**overrides) -> dict:
    return {
        "x": 0,
        "y": 0,
        "dx": 0,
        "dy": 0,
        "mouse": False,
        "fire": False,
        "boost": False,
        "help": False,
        "reset": False,
        "ok": False,
        "one": False,
        "two": False,
        "three": False,
        "four": False,
        **overrides,
    }


class Flight:
    def __init__(self, chips, effects=None):
        lua = self.lua = LuaRuntime(
            register_eval=False, register_builtins=False, unpack_returned_tuples=True
        )

        def module(name):
            return lua.execute(
                (LUA / f"{name}.lua").read_text(encoding="utf-8"), name=f"@flight/{name}.lua"
            )

        self.reel = module("reel")()
        self.reel.effects = effects
        self.film = module("film")
        self.game = module("sortie")(self.reel, self.film, module("tracks"))
        self.signs = dict(
            module("letters")(chips["bsg_6b.bin"].__getitem__, chips["136026.125"].__getitem__)
        )
        self.glass = module("glass")
        self.hud = module("hud")

    def bind(self, renderer):
        surface = self.lua.table(draw_box=renderer.box, draw_line=renderer.line)
        glass = self.glass(surface, renderer.letter)
        return self.hud(glass, self.game, self.reel)

    def tick(self, keys):
        self.game.tick(self.lua.table_from(keys))

    def picture(self):
        if self.game.mode == "flight" and not self.game.cover:
            return self.game.picture()
        return None
