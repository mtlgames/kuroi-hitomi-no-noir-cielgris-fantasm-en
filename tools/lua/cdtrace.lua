-- cdtrace.lua: log libcd calls and the state of the first file load (needs --debugger).
--   emu.py ROM.cue --out D --frames 1600 --debugger --script tools/lua/cdtrace.lua
local ffi = require("ffi")
local frame, count = 0, {}
local function u32(a) return tonumber(ffi.cast("uint32_t*", PCSX.getMemPtr())[(a % 0x200000) / 4]) end
local function hook(addr, name)
  L.on_exec(addr, function()
    count[name] = (count[name] or 0) + 1
    if count[name] > 12 then return end
    local n = PCSX.getRegisters().GPR.n
    L.log(string.format("n=%d %s a0=%x a1=%x a2=%x ra=%x", frame, name, tonumber(n.a0), tonumber(n.a1),
      tonumber(n.a2), tonumber(n.ra)))
  end)
end
hook(0x800b7c74, "CdControl")
hook(0x800b7c2c, "CdSync")
hook(0x800baa28, "CdRead")
hook(0x800bacc8, "CdReadCallback")
hook(0x800ba6a0, "cd_read_retry")
hook(0x8008211c, "read_done_cb")
hook(0x80082064, "seek_ret")
L.on_frame(function(n)
  frame = n
  if n % 100 == 0 then
    local gp = tonumber(PCSX.getRegisters().GPR.n.gp)
    local f = gp >= 0x80000000 and gp < 0x80200000 and u32(gp + 0x794) or -1
    local c = {}
    for k, v in pairs(count) do c[#c + 1] = k .. "=" .. v end
    L.log(string.format("n=%d busy=%d file: name=%x lba=%d sectors=%d | %s", n, f, u32(0x800f8b18), u32(0x800f8b1c),
      u32(0x800f8b20), table.concat(c, " ")))
  end
end)
