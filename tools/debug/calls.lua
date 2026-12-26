-- calls.lua: makes the game call its own routines one after the other, for screens and messages that need a state no
-- event sets up (tools/tour_calls.py). Loaded after tour.lua, with SCENE='lines' and SAY={}: it puts its own program
-- where tour.lua's viewer was.
--   CALLS={ {fn, a0, a1, a2, a3, poke={[address]="hex bytes"}}, ... }   run in this order; missing arguments are 0;
--                               poke ("copy <address> <size>" too) is written just before the call. New Game has set up everything by then
--   HOLD={ [address]="hex bytes", ... }                                 written every frame once the first call began
-- An argument may be a string: "text:<original address>" is that string's address in this build, "ret" what the call
-- before returned (800760d8 and 8007617c, which append to a buffer, return its end).
local ffi = require("ffi")
local PROGRAM, DATA = 0x8000f100, 0x8000f200    -- as tour.lua
local moved = MAP and dofile(MAP) or {}
local function ptr(a) return PCSX.getMemPtr() + a % 0x200000 end
local function put(a, v) ffi.cast("uint32_t*", ptr(a))[0] = v end
local function write(pokes)
  for a, bytes in pairs(pokes or {}) do
    local p, i = ptr(a), 0
    local from, size = bytes:match("^copy (%x+) (%d+)$")  -- a block from elsewhere in memory
    if from then ffi.copy(p, ptr(tonumber(from, 16)), tonumber(size)); bytes = "" end
    for b in bytes:gmatch("%x%x") do p[i] = tonumber(b, 16); i = i + 1 end
  end
end

local LOOP = PROGRAM + 4 * 4
local code = {
  0x27bdffe8, 0xafbf0010,                                     -- addiu sp,-0x18; sw ra
  0, 0,
  0x3c088000, 0x3508f200,                                     -- loop: t0 = DATA (written by the hook below)
  0x8d020000, 0x8d040004, 0x8d050008, 0x8d06000c, 0x8d070010, -- lw v0,a0,a1,a2,a3
  0x10400004, 0,                                              -- beq v0,zero,end
  0x0040f809, 0,                                              -- jalr v0
  0x08000000 + (LOOP % 0x10000000) / 4, 0,                    -- j loop; end:
  0x8fbf0010, 0, 0x03e00008, 0x27bd0018 }                     -- lw ra; nop; jr ra; addiu sp,0x18

local step = 0
L.on_exec(LOOP, function()
  local returned = tonumber(PCSX.getRegisters().GPR.n.v0) % 2^32
  step = step + 1
  local call = CALLS[step] or { 0 }
  write(call.poke)
  for i = 1, 5 do
    local v = call[i] or 0
    if v == "ret" then v = returned end
    if v == 0x800760d8 and SYMS then v = SYMS.t_append end  -- the build's calls go there, the old routine is dead
    if type(v) == "string" then
      local a = tonumber(v:match("^text:(%x+)$"), 16)
      v = moved[a] or a
    end
    put(DATA + 4 * (i - 1), v)
  end
  L.log(CALLS[step] and string.format("CALL %d f%d %x", step, L.frame, call[1]) or "CALLS_END f" .. L.frame)
end)
L.on_frame(function(f)
  if step == 0 then
    for i, w in ipairs(code) do put(PROGRAM + 4 * (i - 1), w) end
  else
    write(HOLD)
  end
end)

-- WALK={at=frame, n=times, key="down", wait=frames}: through a long list: shot W0001.png, key, wait, shot W0002.png...
-- key may be several, "right down"; hold=frames each is held (3)
if WALK then
  L.on_frame(function(f)
    local k = f - WALK.at
    if k < 0 or k % WALK.wait ~= 0 or k / WALK.wait >= WALK.n then return end
    L.shot(string.format("W%04d.png", k / WALK.wait + 1))
    for key in (WALK.key or "down"):gmatch("%S+") do L.press(key, WALK.hold or 3); L.press("-", WALK.wait > 60 and 24 or 5) end
  end)
end

-- POPUPS={address, ...}: in a battle, the words that fly up over a unit (80063848), each over the units standing there
-- in turn; shots P0001.png... show up to PER of them. The call goes in where the battle's frame routine (80058c20)
-- ends with its call of 8005e120.
if POPUPS then
  local STUB, REQUEST, PER, EVERY = 0x8000fb00, 0x8000fc00, 2, 70
  local FRAME, LAST, POPUP, UNITS = 0x80058c20, 0x8005e120, 0x80063848, 0x80131138
  local function jal(a) return 0x0c000000 + (a % 0x10000000) / 4 end
  local function u32(a) return tonumber(ffi.cast("uint32_t*", ptr(a))[0]) end
  local function s16(a) return tonumber(ffi.cast("int16_t*", ptr(a))[0]) end
  local stub = {
    0x27bdffe0, 0xafbf0018, 0x3c088000, 0x3508fc00,             -- addiu sp,-0x20; sw ra; t0 = REQUEST
    0x8d020000, 0, 0x1040000a, 0,                               -- lw v0,0(t0); beq v0,zero,skip
    0x8d040004, 0x8d050008, 0x8d06000c, 0x8d070000, 0x8d030010, -- lw a0,a1,a2,a3,v1
    0, 0xafa30010, jal(POPUP), 0xad000000,                      -- sw v1,0x10(sp); jal; sw zero,0(t0)
    jal(LAST), 0, 0x8fbf0018, 0, 0x03e00008, 0x27bd0020 }       -- skip: jal; lw ra; jr ra; addiu sp,0x20
  local patched, first, given, shots = false, nil, 0, 0
  L.on_exec(FRAME, function()
    if not patched then
      patched, first = true, L.frame + 150
      for i, w in ipairs(stub) do put(STUB + 4 * (i - 1), w) end
      put(REQUEST, 0)
      for a = FRAME, FRAME + 304, 4 do
        if u32(a) == jal(LAST) then put(a, jal(STUB)) end
      end
    end
    local k = L.frame - first
    if k < 0 then return end
    local slot = k % EVERY
    if slot < 4 * PER and slot % 4 == 0 and given < #POPUPS then
      local over = {}                                            -- the enemies: a menu covers the own unit
      for i = 6, 11 do
        local unit = u32(UNITS + 4 * i)
        if unit > 0x80000000 and ptr(unit)[0] ~= 0 then over[#over + 1] = unit end
      end
      local unit = over[slot / 4 % #over + 1]
      given = given + 1
      put(REQUEST + 4, s16(unit + 0xe) % 2^32); put(REQUEST + 8, 0); put(REQUEST + 12, s16(unit + 0x12) % 2^32)
      put(REQUEST + 16, 0); put(REQUEST, moved[POPUPS[given]] or POPUPS[given])
      L.log(string.format("POPUP %d f%d %x", given, L.frame, POPUPS[given]))
    elseif slot == (POPUP_AT or 62) and shots * PER < given then
      shots = shots + 1
      L.shot(string.format("P%04d.png", shots))
    elseif slot == EVERY - 1 and given == #POPUPS then
      L.log("POPUPS_END")
      L.stop()
    end
  end)
end
