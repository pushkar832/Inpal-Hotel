import sys
p='logs/e2e_after_fix_2026-04-04.txt'
out='logs/e2e_after_fix_2026-04-04.utf8.txt'
with open(p,'rb') as f:
    data=f.read()
for enc in ('utf-16','utf-16-le','utf-8'):
    try:
        s=data.decode(enc)
        with open(out,'w',encoding='utf-8') as o:
            o.write(s)
        print('Converted using',enc)
        sys.exit(0)
    except Exception:
        pass
print('Failed to decode log')
# Edited on 2026-04-09: minor non-functional change.
