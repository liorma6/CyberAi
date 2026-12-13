"""Offline RC checks. Run from the extracted project directory with Node and ML dependencies."""
from pathlib import Path
import json,sys,platform,subprocess,importlib.metadata,hashlib,zipfile
def run(*args):
    print('$',*args,flush=True)
    subprocess.run(args,check=True)
if sys.flags.optimize:
    raise SystemExit('Do not use optimized Python for verification')
if Path('SHA256SUMS').exists():
    lines=Path('SHA256SUMS').read_text().splitlines()
    for line in lines:
        digest,name=line.split('  ',1)
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest:
            raise SystemExit('File differs from RC1: '+name)
    print('Integrity verified',len(lines),'files')
print(platform.system(),platform.python_version())
for name in ('numpy','scipy','scikit-learn','joblib','threadpoolctl'):
    print(name,importlib.metadata.version(name))
py=sys.executable
run('node','--version')
run('node','--check','evidencesoc.js')
run(py,'-m','unittest','discover','-v')
run(py,'verify_evaluation.py')
run(py,'replay.py')
run('node','replay.cjs')
run(py,'prepare_vercel.py','--public-only')
with zipfile.ZipFile('submission/EvidenceSOC-slides.pptx') as z:
    assert z.testzip() is None
    for i in range(1,8):
        assert z.read(f'ppt/slides/slide{i}.xml') and z.read(f'ppt/notesSlides/notesSlide{i}.xml')
assert all(f'LINE {i}' in Path('submission/EvidenceSOC-demo.html').read_text(encoding='utf-8') for i in range(92,97))
print('PASS release checks')
