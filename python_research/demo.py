"""Run the refactored Python research workflow on public synthetic inputs."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
SAMPLE = ROOT.parent/'sql_extension/sample_data'
OUTPUT = ROOT/'outputs/synthetic_demo'

if __name__ == '__main__':
    subprocess.run([sys.executable,str(ROOT/'scripts/match_windows.py'),
        '--events',str(SAMPLE/'events.csv'),'--returns',str(SAMPLE/'index_returns.csv'),
        '--output',str(OUTPUT/'event_windows.csv')],check=True)
    subprocess.run([sys.executable,str(ROOT/'scripts/analyze_returns.py'),
        '--input',str(OUTPUT/'event_windows.csv'),'--output-dir',str(OUTPUT),
        '--synthetic','--naive-tests'],check=True)
