-- Test: does own code run at all? No original Bree script, only a timer that opens the appearance dialog.
function OnWorldLoadBegin() end
function OnWorldLoadEnd()
  Function.Game.AddTimedScript("he_mirror", "bree", "scripts\\bree", 30)
end
function he_mirror()
  Function.GUI.OpenCharacterCustomization(Function.Game.GetLocalPlayerByIndex(1), nil, nil)
end
