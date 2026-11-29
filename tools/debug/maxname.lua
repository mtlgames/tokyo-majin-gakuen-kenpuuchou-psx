-- Max-length typed name stress case (docs/stress.md): pokes the hero record (character table [0x80105454],
-- entry 0) with full typed names in the name-pair codes of tools/namepairs.asm: surname +1 and given +8 (3 cells
-- = 6 letters each), nickname +0x21 (6 cells = 12 letters). Code k = L*53 + R (A-Z 1-26, a-z 27-52, R 0 = empty),
-- SJIS lead 0xEB + k/188, trail 0x40 + k%188 skipping 0x7F. Use on a formation state (01_formation-fresh):
-- emu.py build/tmgk-en-disc1.cue --state-in work/states/01_formation-fresh.sstate --script tools/debug/maxname.lua
local SUR, GIVEN, NICK = SUR or "Abcdef", GIVEN or "Ghijkl", NICK or "Mnopqrstuvwx"
local mem = PCSX.getMemPtr()
local function idx(c)
  local b = string.byte(c)
  if b >= 65 and b <= 90 then return b - 64 end
  return b - 96 + 26
end
local function put(a, s, cells)
  for c = 0, cells - 1 do
    local l, r = s:sub(2 * c + 1, 2 * c + 1), s:sub(2 * c + 2, 2 * c + 2)
    if l == "" then mem[a + 2 * c] = 0; mem[a + 2 * c + 1] = 0
    else
      local k = idx(l) * 53 + (r == "" and 0 or idx(r))
      local t = 0x40 + k % 188
      if t >= 0x7F then t = t + 1 end
      mem[a + 2 * c] = 0xEB + math.floor(k / 188); mem[a + 2 * c + 1] = t
    end
  end
  mem[a + 2 * cells] = 0
end
-- Every frame from AT on (New Game rebuilds the table), once it holds a RAM pointer.
local logged = false
L.on_frame(function(n)
  if n < (AT or 30) then return end
  if mem[0x105457] ~= 0x80 or mem[0x105456] >= 0x20 then return end
  local t = (mem[0x105454] | (mem[0x105455] << 8) | (mem[0x105456] << 16)) & 0x1FFFFF
  put(t + 1, SUR, 3); put(t + 8, GIVEN, 3); put(t + 0x21, NICK, 6)
  if not logged then logged = true; L.log(string.format("maxname at %X: %s %s / %s", t, SUR, GIVEN, NICK)) end
end)
