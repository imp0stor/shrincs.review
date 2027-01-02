#!/usr/bin/env python3
# Repro for LEAD-auto-FND-385271-1 / TASK-1014839 (FND-392692).
# Pin: anthropics/crypto-notes @ a9d52cd52f439085d5bcb306a8c318cd258878e9
#   notes/000002-fast-p521-p384/code/small/tools/order/parts.py
#   notes/000002-fast-p521-p384/code/small/tools/order/climb.py
#   notes/000002-fast-p521-p384/code/small/tools/order/search.c
# Both repros reproduce the EXACT expressions from the pinned source; no
# taskset/search binary needed because the defects are pure-Python indexing
# and pure-Python string ordering.

print("== Defect 1: parts.py L16+L19-20 indexes cores[k] with no bound ==")
# climb.py L7-15 idle() (pulled into parts.py by the exec at parts.py L6)
# returns ONE cpu per physical-core sibling group: len(idle()) == #physical cores.
# parts.py L19-20 builds one Popen per part and pins it to cores[k]:
#     ws = [sp.Popen([... 'taskset','-c', cores[k], ...]) for k in range(parts)]
# `parts` comes straight from argv (parts.py L4/L7) with no check vs len(cores).
def demo(parts, physical_cores):
    cores = [str(i) for i in range(physical_cores)]   # what idle() returns
    try:
        _ = [cores[k] for k in range(parts)]           # exact L19-20 indexing
        return "no error"
    except IndexError as e:
        return "IndexError: %s" % e
print("  8 physical cores, PARTS=8  ->", demo(8, 8))
print("  8 physical cores, PARTS=9  ->", demo(9, 8))
print("  4 physical cores, PARTS=5  ->", demo(5, 4))

print()
print("== Defect 2: parts.py L28 ranks search ratios lexicographically ==")
# search.c L303: for each candidate file print("%.4f %s\n", ratio, file)
#   ratio = time(candidate)/time(plain) (search.c L119-129), unbounded;
#   get() load failure -> the 9.0 sentinel (search.c L303, L167-173).
# parts.py L28: t, f = min(<those lines>).split()  -> min() over STRINGS.
def demo2(ratios):
    lines = ["%.4f /d/p%d" % (r, i) for i, r in enumerate(ratios)]
    lex = min(lines).split()                                  # parts.py L28
    num = min(lines, key=lambda s: float(s.split()[0])).split()  # intended
    return lex, num
for ratios in ([2.1, 10.5], [9.0, 10.5], [0.5, 2.1]):
    lex, num = demo2(ratios)
    flag = "MISMATCH" if lex != num else "ok"
    print("  ratios=%-14s lex-min=%-16s numeric-min=%-16s %s"
          % (ratios, " ".join(lex), " ".join(num), flag))
