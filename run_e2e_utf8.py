import subprocess, os, sys
LOGDIR = 'logs'
LOGPATH = os.path.join(LOGDIR, 'e2e_final_2026-04-04.json')
if not os.path.exists(LOGDIR):
    os.makedirs(LOGDIR)
# Run the e2e_checks.py script
proc = subprocess.run([sys.executable, 'e2e_checks.py'], capture_output=True)
raw = proc.stdout + proc.stderr
# Try common encodings
for enc in ('utf-8','utf-16','utf-16-le','utf-16-be','cp1252'):
    try:
        text = raw.decode(enc)
        break
    except Exception:
        text = None
if text is None:
    # fallback: replace errors
    text = raw.decode('utf-8', errors='replace')
with open(LOGPATH, 'w', encoding='utf-8') as f:
    f.write(text)
print('WROTE', LOGPATH)
# exit with the same return code as the child
sys.exit(proc.returncode)
