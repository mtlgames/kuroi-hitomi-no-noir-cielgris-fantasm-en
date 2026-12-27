-- humanqa_text.lua: names the strings on screen in human QA reports (humanqa.py play --hook). Logs the address of each
-- string handed to the text engine; build/strings.tsv maps it to its id. Load after seekfix.lua. The routines hooked are
-- those of tools/debug/tour.lua. Optional: SYMFILE, the symbols of the build played (default build/noir_en.symbols.lua).
local ffi = require("ffi")
local SYMS = dofile(SYMFILE or ((ROOT or "") .. "build/noir_en.symbols.lua"))
local PARTY, PARTY_END, MEMBER, MONSTERS = 0x8012a9ae, 0x8012b4ae, 0x2c, 0x800c5578
local LISTS = 0x800fc434  -- string of each list window, by window number
local function in_ram(a) return a >= 0x80010000 and a < 0x80200000 end
local mem = PCSX.getMemPtr()
local function u16(a) return mem[a - 0x80000000] + 256 * mem[a - 0x7fffffff] end
local function u32(a) return u16(a) + 65536 * u16(a + 2) end
local seen = {}
local function drew(a)
  if not in_ram(a) then return end
  -- a party monster keeps a copy of its name, behind its kind: report the name it stands for
  if a > PARTY and a < PARTY_END and (a - PARTY) % MEMBER == 2 then
    a = u32(MONSTERS + MEMBER * mem[a - 2 - 0x80000000])
    if not in_ram(a) then return end
  end
  if L.text then L.text(a)
  elseif not seen[a] then seen[a] = true; L.log(string.format("TEXT %x", a)) end
end
local function reg(name) return tonumber(ffi.cast("uint32_t", PCSX.getRegisters().GPR.n[name])) end
for name, r in pairs({ t_layout = "a0", t_register = "a0", s_text = "a1", t_append = "a1" }) do
  L.on_exec(SYMS[name], function() drew(reg(r)) end)
end
L.on_exec(SYMS.n_open, function()
  local at = LISTS + 4 * reg("a0")
  if in_ram(at) and at % 4 == 0 then drew(u32(at)) end
end)
