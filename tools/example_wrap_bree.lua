-- Bree with the appearance dialog: runs the original Bree script, then opens the game's own
-- "customize appearance" dialog a while after the world has loaded. Build with: luatool.py wrap
local original = function(...) end
original(...)
local load_end = OnWorldLoadEnd
function OnWorldLoadEnd(...)
  if load_end then load_end(...) end
  Function.Game.AddTimedScript("he_mirror", "bree", "scripts\\bree", 45)
end
function he_mirror()
  Function.GUI.OpenCharacterCustomization(Function.Game.GetLocalPlayerByIndex(1), nil, nil)
end
