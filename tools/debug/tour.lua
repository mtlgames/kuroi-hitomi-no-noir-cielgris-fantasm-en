-- tour.lua: plays a warped scene by itself and shoots every text once it is complete. Loaded after warp.lua by
-- tools/tour.py; works on the original and on the English build (same game code).
--   L0001.png  a dialogue line   M0001.png  a choice list   S0001.png  anything else, when nothing new was said for a while
-- The log (log.txt) has one line per shot:
--   LINE n f<frame> spk<speaker id> <address> <bytes>      a call of the game's "say" routine
--   SHOWN n <frames it stayed> wait<0|1>                   wait1: it waited for a button
--   MENU n f<frame> <count> <address>...                   the strings of the list on screen
--   LOAD <address> f<frame>                                an entry of the resource table (docs/re/boot.md) is loaded
--   TEXT <address>                                       first time this string was drawn (English build: SYMS)
-- Variables: PICK=k takes entry k of each list (and k+1.. when the same list comes back); TICK=N frames without
-- news before the tour presses circle by itself; SYMS={name=address} of the engine's routines; AUTO=0: no input, only
-- the shots and the log (scenes with their own keys).
-- The scenes "lines" and "lists" (screens.lua) are the viewer: SAY={speaker, address, ...} goes through the game's own
-- box one after the other, LISTS={{address, ...}, ...} through its choice list.
local ffi = require("ffi")
local SAY_LINE, OPEN_LIST = 0x800738d8, 0x80095844
local BOX, LIST = 0x801298a8, 0x80129d50        -- pointers to the state of the dialogue box and of the choice list
local PROGRAM, DATA = 0x8000f100, 0x8000f200    -- unused kernel RAM, after warp.lua's stub at f000
local TICK_FN = 0x8009a858                      -- the game's "one frame" for a scene
local moved = MAP and dofile(MAP) or {}

local function ptr(a) return PCSX.getMemPtr() + a % 0x200000 end
local function u32(a) return tonumber(ffi.cast("uint32_t*", ptr(a))[0]) end
local function s16(a) return tonumber(ffi.cast("int16_t*", ptr(a))[0]) end
local function put(a, v) ffi.cast("uint32_t*", ptr(a))[0] = v end
local function put16(a, v) ffi.cast("int16_t*", ptr(a))[0] = v end
local function in_ram(a) return a >= 0x80000000 and a < 0x80200000 end
local function hex(a)
  local out, p = {}, ptr(a)
  for i = 0, 239 do
    if p[i] == 0 then break end
    out[#out + 1] = string.format("%02x", p[i])
  end
  return table.concat(out)
end

-- ---- the viewer programs ----
local function jal(a) return 0x0c000000 + (a % 0x10000000) / 4 end
local function hi(a) return math.floor(a / 0x10000) end
local function lo(a) return a % 0x10000 end
-- for each pair of words at DATA until a pair whose second word is 0: first(w0, w1); second(tick); third()
local function program(first, second, third)
  local code = {
    0x27bdffe0, 0xafbf0010, 0xafb00014,                              -- addiu sp,-0x20; sw ra; sw s0
    0x3c100000 + hi(DATA), 0x36100000 + lo(DATA),                    -- s0 = DATA
    0x8e050004, 0x8e040000,                                          -- loop: lw a1,4(s0); lw a0,0(s0)
    0x10a00000 + 11, 0,                                              -- beq a1,zero,end
    jal(first), 0x26100008,                                          -- jal first; addiu s0,8
    0x3c040000 + hi(TICK_FN), jal(second), 0x34840000 + lo(TICK_FN), -- lui a0; jal second; ori a0
    third and jal(third) or 0, 0,
    0x08000000 + ((PROGRAM % 0x10000000) + 4 * 5) / 4, 0,            -- j loop
    0,                                                               -- end:
    0x8fbf0010, 0x8fb00014, 0x03e00008, 0x27bd0020 }                 -- lw ra; lw s0; jr ra; addiu sp,0x20
  for i, w in ipairs(code) do put(PROGRAM + 4 * (i - 1), w) end
end
local function now_at(a) return moved[a] or a end
local viewer = SCENE == "lines" or SCENE == "lists"
local function load_viewer()
  local at = DATA
  if SCENE == "lines" then
    program(SAY_LINE, 0x80073c24)
    for i = 1, #SAY, 2 do put(at, SAY[i]); put(at + 4, now_at(SAY[i + 1])); at = at + 8 end
    put(at, 0); put(at + 4, 0)
  else
    program(OPEN_LIST, 0x80095db8, 0x80095cb0)
    local strings = DATA + 8 * (#LISTS + 1)
    for _, list in ipairs(LISTS) do
      put(at, strings); put(at + 4, #list); at = at + 8
      for _, a in ipairs(list) do put(strings, now_at(a)); strings = strings + 4 end
    end
    put(at, 0); put(at + 4, 0)
    at = strings
  end
  if at >= 0x80010000 then error("tour.lua: too many strings for one viewer run") end
end

-- ---- what was drawn ----
local seen = {}
local PARTY, PARTY_END, MEMBER, MONSTERS = 0x8012a9ae, 0x8012b4ae, 0x2c, 0x800c5578
local function drew(a)
  if seen[a] or not in_ram(a) then return end
  seen[a] = true
  L.log(string.format("TEXT %x", a))
  -- a party monster keeps a copy of its name, behind its kind: the name it stands for is on screen
  if a > PARTY and a < PARTY_END and (a - PARTY) % MEMBER == 2 then
    seen[a] = nil                    -- another monster may take this place
    drew(u32(MONSTERS + MEMBER * ptr(a - 2)[0]))
  end
end
if SYMS then
  local function arg(reg) return function() drew(tonumber(PCSX.getRegisters().GPR.n[reg]) % 2^32) end end
  -- t_layout runs when a text is set, before the per-frame t_draw and t_reveal: hooking those too only costs time
  for name, reg in pairs({ t_layout = "a0", t_register = "a0", s_text = "a1", t_append = "a1" }) do
    L.on_exec(SYMS[name], arg(reg))
  end
  L.on_exec(SYMS.n_open, function() drew(u32(0x800fc434 + 4 * tonumber(PCSX.getRegisters().GPR.n.a0))) end)
end

-- ---- the lines ----
local line, count, news = nil, 0, 0      -- the line on screen, how many so far, frame of the last event
local idle, said = 0, {}                 -- lists and waits since a line was said that had not been said before
local function close(f)
  if line then
    L.log(string.format("SHOWN %d %d wait%d%s", line.n, f - line.f, line.waited and 1 or 0, line.shot and "" or " NOSHOT"))
  end
  line = nil
end
L.on_exec(SAY_LINE, function()
  local n = PCSX.getRegisters().GPR.n
  local spk, a = tonumber(n.a0) % 2^32, tonumber(n.a1) % 2^32
  close(L.frame)
  count = count + 1
  line = { n = count, f = L.frame }
  news = L.frame
  if not said[a] then said[a] = true; idle = 0 end
  L.log(string.format("LINE %d f%d spk%d %x %s", count, L.frame, spk, a, in_ram(a) and hex(a) or ""))
end)

-- LOAD <address>: the entry of the game's resource table it loads (docs/re/boot.md); tools/tour.py names the file
local loads = {}
L.on_exec(0x80081f7c, function()
  local a = tonumber(PCSX.getRegisters().GPR.n.a0) % 2^32
  if not loads[a] then
    loads[a] = true
    L.log(string.format("LOAD %x f%d", a, L.frame))
  end
end)

local over = false
-- warp.lua's stub returns here once the scene's call is done
if SCENE:match("^ev%d+$") or viewer then
  L.on_exec(0x8000f000 + 4 * 11, function() if not over then over = L.frame; L.log("SCENE_END f" .. L.frame) end end)
end

local busy = 0            -- frame until which the pad is ours
local function press(key, wait)
  L.press(key, 3)
  L.press("-", wait or 4)
  busy = L.frame + 3 + (wait or 4)
end

local lists, menus, stalls = {}, 0, 0
local open = nil          -- the choice list on screen: {p = its block, f = since, done}
local TICK_N = TICK or 240
local warped = false
L.on_frame(function(f)
  if not warped then
    if viewer and f > (AT_TITLE and 5 or 400) and u32(0x8004d604) ~= 0 then load_viewer() end
    warped = f > (AT_TITLE and 230 or 4600)
    news = f
    return
  end
  if over then
    if f > over + 20 then close(f); L.stop() end
    return
  end
  local box, list = u32(BOX), u32(LIST)
  if not in_ram(box) or box == 0 then
    if line then close(f); news = f end
  elseif line then
    if s16(box + 0xb62) == 1 then line.waited = true end
    -- all of the line at once: the tour checks the text, not the typewriter
    if s16(box + 0xbb2) < 0x3c then put16(box + 0xbb2, 0x3c) end
    line.still = s16(box + 0xb60) <= 0 and (line.still or 0) + 1 or 0  -- it slides in from below
    -- a line that does not wait for a button may be set just before a file is loaded: give it time to appear
    if not line.shot and line.still >= 4 and f >= line.f + (line.waited and 6 or 12) then
      line.shot = true
      L.shot(string.format("L%04d.png", line.n))
    end
  end
  if in_ram(list) and list ~= 0 then
    if not open or open.p ~= list or open.at ~= u32(list + 0x3024) then
      open = { p = list, at = u32(list + 0x3024), f = f }
      news = f
    end
  else
    open = nil
  end
  if AUTO == 0 then return end
  -- short battles: every enemy (units 6-11) is one hit from falling
  for i = 6, 11 do
    local unit = u32(0x80131138 + 4 * i)
    local stats = in_ram(unit) and ptr(unit)[0] ~= 0 and u32(unit + 4) or 0
    if in_ram(stats) and s16(stats + 0x14) > 1 then put16(stats + 0x14, 1) end
  end
  if f < busy then return end
  if idle > 40 then
    L.log("GAVE_UP f" .. f)
    over = f
    return
  end
  if line and line.waited and line.shot and s16(box + 0xb62) == 1 then
    news = f
    press("circle")
  elseif open and not open.done and f >= open.f + 24 then
    open.done = true
    news = f
    menus = menus + 1
    local n, name = s16(open.p + 0x3020), {}
    for i = 0, n - 1 do
      local a = u32(open.at + 4 * i)
      name[#name + 1] = string.format("%x", a)
      drew(a)
    end
    name = table.concat(name, " ")
    L.log(string.format("MENU %d f%d %d %s", menus, f, n, name))
    L.shot(string.format("M%04d.png", menus))
    local pick = ((PICK or 0) + (lists[name] or 0)) % n
    lists[name] = (lists[name] or 0) + 1
    for _ = 1, pick do L.press("down", 3); L.press("-", 5) end
    idle = idle + 1
    L.press(idle % 7 == 6 and "cross" or "circle", 3)  -- now and then back out of a menu that leads to itself
    L.press("-", 6)
    busy = f + 8 * pick + 9
    open.f = f
  elseif open and open.done and f >= open.f + 120 + 8 * 9 then
    open.done = false      -- it is still there: the choice led back to it
  elseif f - news >= TICK_N then
    news = f
    stalls = stalls + 1
    idle = idle + 1
    if stalls <= 200 then
      L.log(string.format("STALL %d f%d", stalls, f))
      L.shot(string.format("S%04d.png", stalls))
    end
    -- name entry ends with start, the party screen with cross
    press(({ "circle", "circle", "start", "cross" })[(stalls - 1) % 4 + 1])
  end
end)
