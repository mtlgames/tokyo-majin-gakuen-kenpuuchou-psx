-- Log the first frame a byte string shows up in main RAM (checked every EVERY frames), with its address.
-- --var NEEDLE='"\x81\x79..."' (Lua string) [--var EVERY=60]; shot named found.png at that frame.
local needle = assert(NEEDLE, "set --var NEEDLE=<lua string>")
local every = EVERY or 60
local mem = PCSX.getMemPtr()
local ffi = require("ffi")
local done = false
L.on_frame(function(n)
  if done or n % every ~= 0 then return end
  local ram = ffi.string(mem, 0x200000)
  local at = ram:find(needle, 1, true)
  if at then
    done = true
    L.log(string.format("f%d found at 0x%08X", n, 0x80000000 + at - 1))
    L.shot("found")
  end
end)
