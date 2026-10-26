-- strcpy (0x800B2AA8) / strcat (0x800B2988) calls: "COPY fn ra dst src dstlen srclen sp", each distinct one once.
-- python -X utf8 $SKILL/scripts/emu.py CUE --debugger --script tools/lua/copylog.lua --state-in S --frames N --out D
-- tools/debug/copysites.py --log D/log.txt maps the sources to EXE strings / tables.
local ffi = require("ffi")
local seen = {}

local function strlen(a)
  local m = ffi.cast("uint8_t*", PCSX.getMemPtr())    -- re-fetched per call (the pointer can move)
  local o, n = bit.band(a, 0x1FFFFF), 0
  while m[o + n] ~= 0 and n < 512 do n = n + 1 end
  return n
end

local function hook(addr, name)
  L.on_exec(addr, function()
    local r = PCSX.getRegisters().GPR.n
    local a0, a1 = tonumber(r.a0), tonumber(r.a1)
    local line = string.format("COPY %s %08X %08X %08X %d %d %08X", name, tonumber(r.ra) % 2^32, a0 % 2^32,
                               a1 % 2^32, strlen(a0), strlen(a1), tonumber(r.sp) % 2^32)
    local key = line:sub(1, -10)       -- without sp
    if not seen[key] then seen[key] = true; L.log(line) end
  end)
end

hook(0x800B2AA8, "strcpy")
hook(0x800B2988, "strcat")
