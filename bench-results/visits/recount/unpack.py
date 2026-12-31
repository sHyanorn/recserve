import sys, py7zr
src, out = sys.argv[1:]
with py7zr.SevenZipFile(src) as z:
    names = z.getnames(); print(names)
    want = [n for n in names if n.endswith(("clicks.dat", "buys.dat"))]
    z.extract(path=out, targets=want)
