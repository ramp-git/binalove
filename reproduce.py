from pathlib import Path
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parent
if not list((root / 'attachments').rglob('HISTDATA_COM_ASCII_USDJPY_M1*.zip')):
    raise SystemExit('README.md に従い、HistData ZIPを配置してください。')
for folder, scripts in [('review', ['prepare', 'run', 'report']),
                        ('five', ['study', 'eval5', 'make']),
                        ('stable', ['train', 'test', 'report', 'consensus', 'compare_expiry'])]:
    if folder != 'review':
        for minutes in (1, 5, 15):
            shutil.copy(root / 'review' / f'M{minutes}.csv.gz', root / folder)
    for script in scripts:
        subprocess.run([sys.executable, f'{folder}/{script}.py'], cwd=root, check=True)
