-- seekfix.lua: get past the black boot in PCSX-Redux. The file loader at 0x80081f7c sends CdlSeekL (0x15) without
-- waiting for it, then CdRead; the emulator then never delivers the read. CdlSetloc (2) sets the same position and
-- lets the read do its own seek. RAM only: neither the disc nor a release carries this.
local ffi = require("ffi")
local SITES = { 0x80082054, 0x80082068 }  -- addiu a0, zero, 0x15 (first try, retry in the delay slot)
local done = false
L.on_frame(function(n)
  if done then return end
  local mem = ffi.cast("uint32_t*", PCSX.getMemPtr())
  for _, a in ipairs(SITES) do
    if tonumber(mem[(a - 0x80000000) / 4]) ~= 0x24040015 then return end
  end
  for _, a in ipairs(SITES) do mem[(a - 0x80000000) / 4] = 0x24040002 end
  done = true
  L.log("seekfix applied at frame " .. n)
end)
