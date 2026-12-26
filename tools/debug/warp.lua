-- warp.lua: from a cold boot, land on any scene. Needs --debugger. Run it through tools/debug/warp.py.
--   SCENE='evNNN'  story event 0-172 (docs/re/events.md), with a map background already on screen
--   SCENE='<name>' a screen from tools/debug/screens.lua
--   SCENE='view'   the string viewer: the opening event with its first lines replaced by SHOW={addr, ...}
--   TALK=1         press circle all through the run, to page past the first box
--   REPO='<path>'  the repo root (warp.py passes it)
-- scene_states.py also passes SCENE_FLAG/SCENE_VAL; the proof here is stronger than a RAM byte: SCENE_OK is logged
-- when the game reads a line of the event's message table, or runs/reads what the screen's definition names.
dofile((REPO or ".") .. "/tools/lua/seekfix.lua")
local SCREENS = dofile((REPO or ".") .. "/tools/debug/screens.lua")

local RUN_EVENT = 0x80099628        -- a0 = event number
local CALL1, CALL2 = 0x8004d604, 0x8004d60c  -- main()'s calls after New Game: the opening, events 1 and 2
local STUB = 0x8000f000             -- unused top of the kernel's RAM
local SHOW_BG, FADE_IN = 0x8005e97c, 0x80052728
local EVENTS, COUNT = 0x800fc55c, 173  -- 16 bytes each: setup, script, messages, extra
local LOCATIONS = 0x800f782c        -- 0x18 bytes each, byte 0x14 = background id
local LOCATION = 0x8012a644         -- u16 current map; bits 17-23 the town index
-- AT_TITLE=1: the run starts from a state of this same build at the title menu (tools/tour.py makes it), not from boot
local TITLE_FRAMES = AT_TITLE and 30 or 4400
local BOOTED = AT_TITLE and 5 or 400

local ffi = require("ffi")
local mem32 = function() return ffi.cast("uint32_t*", PCSX.getMemPtr()) end
local function u32(a) return tonumber(mem32()[(a % 0x200000) / 4]) end
local function put(a, v) mem32()[(a % 0x200000) / 4] = v end
local function jal(a) return 0x0c000000 + (a % 0x10000000) / 4 end
-- MAP='<build>.strings.lua' (warp.py passes it): where a translated build moved each string; addresses given to this
-- script are always the original game's
local moved, is_moved = MAP and dofile(MAP) or {}, {}
for _, to in pairs(moved) do is_moved[to] = true end
local function now_at(a) return moved[a] or a end
local function is_string(p)
  if MAP then return is_moved[p] or false end
  return (p >= 0x80015040 and p < 0x8004ce00) or (p >= 0x801298ac and p < 0x8012a4ce)
end

local function scene()
  if not SCENE or SCENE == "" then return nil end
  if SCENE == "view" then return { call = RUN_EVENT, a0 = 1, event = 1 } end
  local n = tonumber(SCENE:match("^ev(%d+)$"))
  if n then
    if n >= COUNT then error("warp.lua: no event " .. n) end
    return { call = RUN_EVENT, a0 = n, event = n }
  end
  return SCREENS[SCENE] or error("warp.lua: no scene " .. SCENE)
end

local s = scene()
if not s then
  -- no scene (scene_states.py --sav-cases): only report whether the loaded save's flag byte holds
  if SCENE_FLAG then
    local last
    L.on_frame(function(f)
      local now = PCSX.getMemPtr()[SCENE_FLAG % 0x200000] == SCENE_VAL
      if now ~= last then
        L.log((now and "SCENE_OK" or "SCENE_FAIL") .. " - frame " .. f)
        last = now
      end
    end)
  end
  return
end

-- The stub does what a map location has already done for an event (background drawn, screen faded in), then the
-- scene's call, then returns into main() in place of the opening.
local function write_stub()
  local bg = tonumber(PCSX.getMemPtr()[(LOCATIONS + 0x14) % 0x200000])
  local code = { 0x27bdffe8, 0xafbf0010,            -- addiu sp,-0x18; sw ra,0x10(sp)
                 jal(SHOW_BG), 0x24040000 + bg, jal(FADE_IN), 0 }
  if s.before then code[#code + 1] = jal(s.before); code[#code + 1] = 0 end
  local a1 = s.a1 or 0
  code[#code + 1] = 0x3c040000 + math.floor((s.a0 or 0) / 0x10000)  -- lui a0
  code[#code + 1] = 0x34840000 + (s.a0 or 0) % 0x10000             -- ori a0
  code[#code + 1] = 0x3c050000 + math.floor(a1 / 0x10000)          -- lui a1
  code[#code + 1] = jal(s.call)
  code[#code + 1] = 0x34a50000 + a1 % 0x10000                      -- ori a1 (delay slot)
  code[#code + 1] = 0x8fbf0010                                     -- lw ra,0x10(sp)
  code[#code + 1] = 0x03e00008                                     -- jr ra
  code[#code + 1] = 0x27bd0018
  for i, word in ipairs(code) do put(STUB + 4 * (i - 1), word) end
end

local installed, seen = false, false
L.on_frame(function(f)
  if installed or f <= BOOTED or u32(CALL1) ~= jal(RUN_EVENT) then return end
  installed = true
  if s.call then write_stub(); put(CALL1, jal(STUB)) else put(CALL1, 0) end
  put(CALL2, 0)
end)

local function ok()
  if seen then return end
  seen = true
  L.log("SCENE_OK " .. SCENE .. " frame " .. L.frame)
end

-- exec proofs must be registered now; they count only once the warp has happened
local warped = s.title and true or false
-- the New Game prompt comes before main()'s call, so its read proof cannot wait for the warp
if s.stop_at_prompt then
  for _, a in ipairs(s.read) do L.on_read(now_at(a), now_at(a) + 3, ok) end
end
if s.exec then L.on_exec(s.exec, function() if warped then ok() end end) end

L.on_exec(CALL1, function()
  if warped then return end
  warped = true
  L.log("WARP " .. SCENE .. " frame " .. L.frame)
  if s.town then
    local half = ffi.cast("uint16_t*", PCSX.getMemPtr())
    half[(LOCATION % 0x200000) / 2] = s.town
    put(LOCATION, bit.bor(bit.band(u32(LOCATION), 0xff01ffff), bit.lshift(s.town, 17)))
  end
  if s.event then
    local lo = u32(EVENTS + 16 * s.event + 8)
    local hi = lo
    while is_string(u32(hi + 4)) do hi = hi + 8 end
    L.log(string.format("messages %08x, %d lines", lo, (hi - lo) / 8))
    for i, addr in ipairs(SCENE == "view" and SHOW or {}) do
      if lo + 8 * i > hi then break end
      put(lo + 8 * i - 4, now_at(addr))
      L.log(string.format("view line %d = %08x", i, addr))
    end
    L.on_read(lo, hi - 1, ok)
  end
  for _, a in ipairs(s.read or {}) do L.on_read(now_at(a), now_at(a) + 3, ok) end
end)

-- TRACE=N: a frozen game's registers and the code addresses on its stack, for 6 frames from frame N
if TRACE then
  L.on_frame(function(f)
    if f < TRACE or f >= TRACE + 6 then return end
    local r = PCSX.getRegisters()
    local n = r.GPR.n
    local calls = {}
    for i = 0, 127 do
      local w = u32(tonumber(n.sp) + 4 * i)
      if w >= 0x8004ca00 and w < 0x800c5000 and #calls < 14 then calls[#calls + 1] = string.format("%08x", w) end
    end
    L.log(string.format("TRACE pc %08x ra %08x a0 %08x a1 %08x v0 %08x sp %08x: %s", tonumber(r.pc), tonumber(n.ra),
                        tonumber(n.a0), tonumber(n.a1), tonumber(n.v0), tonumber(n.sp), table.concat(calls, " ")))
    if f > TRACE then return end
    -- the text engine's tables (tools/engine/text.c): each string's slot with its chain of cells
    local half = ffi.cast("uint16_t*", PCSX.getMemPtr())
    local function u16(a) return tonumber(half[(a % 0x200000) / 2]) end
    for i = 0, 35 do
      local s = 0x8012e070 + 12 * i
      local cells, c = {}, bit.band(u16(s + 10), 0x1ff)
      while c ~= 0x1ff and #cells < 70 do cells[#cells + 1] = c; c = bit.band(u16(0x8012de30 + 2 * c), 0x1ff) end
      if u32(s) ~= 0 then
        L.log(string.format("SLOT %d str %08x stamp %d: %s", i, u32(s), u32(s + 4), table.concat(cells, " ")))
      end
    end
  end)
end

-- a scene's own memory edits, every frame after the warp: tick(ram), ram.word(a), ram.byte(a[, new value])
if s.tick then
  local ram = { word = u32, byte = function(a, v)
    local p = PCSX.getMemPtr()
    if v then p[a % 0x200000] = v end
    return tonumber(p[a % 0x200000])
  end }
  L.on_frame(function() if warped then s.tick(ram) end end)
end

if not s.title then
  -- New Game is the title menu's first entry, then "use the vibration function?" (yes is preselected)
  L.press("-", TITLE_FRAMES)
  L.press("circle", 6)
  if not s.stop_at_prompt then
    L.press("-", 200)
    L.press("circle", 6)
  end
end
-- the screen's own keys: "wN" waits N frames, a button (name*count) is pressed with `gap` frames before it
-- WKEYS='...' adds more of the same after them, to explore from a scene
for token in ((s.keys or "") .. " " .. (WKEYS or "")):gmatch("%S+") do
  local wait = token:match("^w(%d+)$")
  if wait then
    L.press("-", tonumber(wait))
  else
    local key, times = token:match("^([%a%d]+)%*(%d+)$")
    for _ = 1, tonumber(times or 1) do
      L.press("-", s.gap or 200)
      L.press(key or token, 6)
    end
  end
end
if TALK or s.talk then
  -- the viewer waits for each box to finish typing before paging on
  for _ = 1, 1000 do L.press("-", SCENE == "view" and 240 or 60); L.press("circle", 6) end
end
