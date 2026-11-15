"""Cold-boot route to the birthday entry screen (defaults typed through name/reading/nickname/hometown):
python tools/debug/entry_route.py OUT.txt, then emu.py build/tmgk-en-disc1.cue --route OUT.txt (~63k frames)."""
import sys
out = []
total = 0


def add(n, k='-'):
    global total
    out.append(f'{n} {k}')
    total += n


def mash(frames):
    for _ in range(frames // 40):
        add(6, 'r1'); add(34)


def entry():
    for n, k in ((60, '-'), (6, 'start'), (60, '-'), (6, 'circle'), (90, '-'), (6, 'left'), (60, '-'),
                 (6, 'circle'), (300, '-')):
        add(n, k)


for line in open('tools/routes/boot.txt'):
    if line.strip() and not line.startswith('#'):
        n, k = line.split()
        add(int(n), k)
add(9000)
mash(26400 - total)     # name screen
for _ in range(4):      # name + reading
    entry()
mash(14400)             # nickname
entry()
mash(12000)             # hometown
entry()
mash(3000)
entry()
mash(3000)              # birthday
add(300)
open(sys.argv[1], 'w').write('\n'.join(out) + '\n')
print(total)
