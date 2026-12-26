-- The debug warp's screen scenes (everything that isn't a story event). warp.lua explains the fields:
--   town   location index 0-7 to start in (none: the home village)   keys  "wN" waits, "button*count" presses
--   call   game function to run after New Game, a0/a1 its arguments, before a function to run first
--   read   string addresses: SCENE_OK once the game reads one        exec  SCENE_OK once the game runs this address
local S = {}

-- title and New Game prompt
S.title = { title = true, keys = "w4400", exec = 0x800a6e48 }
S.vibration = { stop_at_prompt = true, keys = "w300", read = { 0x8004c9bc } }

-- the viewer of tools/debug/tour.lua, which writes the program at 0x8000f100: lines in the dialogue box, choice lists
S.lines = { call = 0x8000f100, exec = 0x800738d8 }
S.lists = { call = 0x8000f100, exec = 0x80095844 }

-- home village and the pause menu (triangle)
local VILLAGE = { 0x80016da8 }  -- どこに行こうかな？
S.village = { keys = "w700", read = VILLAGE }
local MENU = { 0x800167e4 }      -- パーティー
for i, name in ipairs({ "party", "magic", "items", "requests", "memcard", "config" }) do
  local downs = i > 1 and ("down*" .. (i - 1) .. " ") or ""
  S[name] = { keys = "w300 triangle " .. downs .. "circle w300", read = MENU }
end
S.pause = { keys = "w300 triangle w300", read = MENU }

-- tavern (the village menu's first entry) and the other village entries
local TAVERN = { 0x80016224, 0x800163c8, 0x8001cffc }  -- どうしようかな
S.tavern = { keys = "w300 circle w400", read = TAVERN }
for i, name in ipairs({ "rumor", "stay", "request_accept", "request_abandon" }) do
  local downs = i > 1 and ("down*" .. (i - 1) .. " ") or ""
  S[name] = { keys = "w300 circle " .. downs .. "circle w300", read = TAVERN }
end
S.home = { keys = "w300 down circle w400", read = VILLAGE }
S.destine = { keys = "w300 down*2 circle w400", read = VILLAGE }
-- leaving the village plays Bernard's scene first; one circle too many on the map walks back into the village
S.worldmap = { keys = "w300 down*3 circle circle*14 w900", gap = 300, exec = 0x8006f9cc }
S.worldmap_en = { keys = "w300 down*3 circle circle*13 w900", gap = 300, exec = 0x8006f9cc }  -- fewer pages in English

-- towns (location 2 is the home village above): the arrival card; the tavern, past the arrival scene where there is
-- one; the town menu and its shops
local CARDS = { [0] = 0x8001d58c, [1] = 0x8001d4dc, [3] = 0x8001d354, [4] = 0x8001d29c, [5] = 0x8001d1cc,
                [6] = 0x8001d124, [7] = 0x8001d088 }
local MENU_KEYS = "w1300 circle w500"  -- dismisses the card once a full one is typed; 1, 5, 6, 7 have no arrival scene
for t, card in pairs(CARDS) do
  S["card" .. t] = { town = t, keys = "w800", read = { card } }
  S["tavern" .. t] = { town = t, talk = true, read = TAVERN }
end
for _, t in ipairs({ 1, 5, 6, 7 }) do S["town" .. t] = { town = t, keys = MENU_KEYS, read = VILLAGE } end
S.itemshop1 = { town = 1, keys = MENU_KEYS .. " down circle w900", read = VILLAGE }
S.magicshop5 = { town = 5, keys = MENU_KEYS .. " down circle w900", read = VILLAGE }
S.palace = { town = 5, keys = MENU_KEYS .. " down*2 circle w900", read = VILLAGE }
S.magicshop7 = { town = 7, keys = MENU_KEYS .. " down circle w900", read = VILLAGE }
-- 0, 3 and 4: circle through the arrival scene into the tavern, then leave it (its last entry)
for t, presses in pairs({ [0] = 44, [3] = 45, [4] = 44 }) do  -- an odd one out leaves a rumor box open
  S["town" .. t] = { town = t, keys = "circle*" .. presses .. " w400 down*4 circle w600", gap = 60, read = VILLAGE }
end
S.arena = { town = 4, keys = S.town4.keys .. " down*2 circle w900", gap = 60, read = VILLAGE }
-- each shop entry of the item and magic shops
for i, name in ipairs({ "buy", "sell", "finds", "appraise" }) do
  local downs = i > 1 and (" down*" .. (i - 1)) or ""
  S["item_" .. name] = { town = 1, keys = MENU_KEYS .. " down circle w900" .. downs .. " circle w900", read = VILLAGE }
end
S.magicshop3 = { town = 3, keys = S.town3.keys .. " down circle w900", gap = 60, read = VILLAGE }
S.freemarket = { town = 3, keys = S.town3.keys .. " down*2 circle w900", gap = 60, read = VILLAGE }
for i, name in ipairs({ "buy", "sell", "beast" }) do
  local downs = i > 1 and (" down*" .. (i - 1)) or ""
  S["magic_" .. name] = { town = 5, keys = MENU_KEYS .. " down circle w700" .. downs .. " circle w700", read = VILLAGE }
end

-- battle: the arena event's last battle
S.battle = { call = 0x80099628, a0 = 71, keys = "circle*3 w300", gap = 300, exec = 0x8005bce8 }

-- the same battle with every enemy hurt, as in a dungeon (no arena flag): the "can be caught" label blinks over them
-- while no unit acts, so only until the menu opens (frame 6080)
S.capture = { call = 0x80099628, a0 = 71, keys = "circle*3 w900", gap = 300, exec = 0x8005bce8, tick = function(ram)
  ram.byte(0x8012976a, 0)
  for i = 0, 5 do
    local unit = ram.word(0x80131150 + 4 * i)
    if unit > 0x80000000 and ram.byte(unit) ~= 0 then
      local stats = ram.word(unit + 4)
      if stats > 0x80000000 then ram.byte(stats + 0x14, 1); ram.byte(stats + 0x15, 0) end
    end
  end
end }

-- the academy's list of beasts that can be made, at level 99 (nothing hidden)
S.fusion = { call = 0x8007c580, keys = "w400 down w100", exec = 0x8007c580, tick = function(ram)
  ram.byte(0x8012b4af, 99)
end }

-- the first round of that battle, with a spell: names and results fly apart over the units
S.popup = { call = 0x80099628, a0 = 71, keys = "circle*3 w1500 down circle w200 circle*3 w2500", gap = 300,
            exec = 0x80063848 }

-- the save list once a game is saved in the first slot
S.saved = { keys = "w300 triangle down*4 circle w300 circle w300 circle w300 circle w300 circle w900", exec = 0x800942e4 }

-- the dish washing game's result: a message the game puts together
S.result = { call = 0x8009b3c4, keys = "w300 circle w700 circle w200 circle w200 circle w3300 circle w200",
             exec = 0x8009c60c }

-- the ending: narration and credits roll (event 68)
S.credits = { call = 0x80099628, a0 = 68, keys = "w5900", exec = 0x800a9524 }

-- the four full-screen narrations over a picture (event op 0x80071ac0 plays them)
for i = 0, 3 do S["narration" .. i] = { call = 0x80097920, a0 = i, keys = "w1900", exec = 0x80097920 } end

-- minigames: the arcade menu and each of its six games (instructions first)
S.minigames = { call = 0x8009b3c4, keys = "w800", exec = 0x8009b3c4 }
-- the first instruction line of each: dishes, orders, chickens, vegetables, laundry, fishing
local HOWTO = { 0x8004be54, 0x8004bf84, 0x8004c138, 0x8004c2a4, 0x8004c424, 0x8004c594 }
for i = 0, 5 do
  local downs = i > 0 and ("down*" .. i .. " ") or ""
  S["minigame" .. i] = { call = 0x8009b3c4, keys = "w300 " .. downs .. "circle w700", read = { HOWTO[i + 1] } }
end

-- name entry, on the first monster's name
S.nameentry = { before = 0x80073ba4, call = 0x80074480, a0 = 0x8009a858, a1 = 0x8012a9b0, keys = "w500",
                exec = 0x80073e18 }

-- dungeons (the world map's dungeon places; 0x800f7100 lists their ids)
for i = 0, 3 do
  S["dungeon" .. i] = { call = 0x80068a38, a0 = i, keys = "w1200", exec = 0x8006c204 }
end

return S
