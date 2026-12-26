-- pcsample.lua: log pc and the code addresses on the stack every PC_EVERY frames, to see where a black or frozen
-- boot is stuck. pc alone usually sits in VSync(); the stack names the callers.
--   emu.py ROM.cue --out D --frames 2400 --script tools/lua/pcsample.lua [--var PC_EVERY=50]
local ffi = require("ffi")
L.on_frame(function(n)
  if n % (PC_EVERY or 50) ~= 0 then return end
  local r = PCSX.getRegisters()
  local mem = ffi.cast("uint32_t*", PCSX.getMemPtr())
  local sp = tonumber(r.GPR.n.sp) % 0x200000
  local out = {}
  for i = 0, 255 do
    local at = math.floor(sp / 4) + i
    if at >= 0x80000 then break end
    local v = tonumber(mem[at])
    -- a return address: in the EXE, preceded (8 bytes back) by jal or jalr
    if v >= 0x80010008 and v < 0x80130000 and v % 4 == 0 then
      local op = tonumber(mem[(v - 0x80000000) / 4 - 2])
      if math.floor(op / 0x4000000) == 3 or (op < 0x4000000 and op % 64 == 9) then
        out[#out + 1] = string.format("%08x", v)
      end
    end
  end
  L.log(string.format("n=%d pc=%08x sp=%08x stack: %s", n, tonumber(r.pc), tonumber(r.GPR.n.sp), table.concat(out, " ")))
end)
