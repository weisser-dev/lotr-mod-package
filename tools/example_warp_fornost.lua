-- Test helper, not part of the mod: Bree as usual, then warp the party to the first Fornost level a few
-- seconds after the world has loaded, so automated tests reach enemies without playing through Bree.
-- Build with: luatool.py wrap test_warp.lua bree.s2.lua OUT
local original = function(...) end
original(...)
local load_end = OnWorldLoadEnd
function OnWorldLoadEnd(...)
  if load_end then load_end(...) end
  Function.Game.AddTimedScript("he_test_warp", "bree", "scripts\\bree", 40)
end
function he_test_warp()
  Function.Level.WarpToLevel(Function.Game.GetFirstPlayer(), "worlds\\fornost\\area_4_level_1", "", true)
end
