"""Apply the prepared gallery patch on the existing Ubuntu deployment."""
import sqlite3, subprocess, tarfile
from datetime import datetime, timezone
from pathlib import Path

root = Path('/home/ubuntu/competition-lab/visitrelay')
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
with sqlite3.connect(root / 'data/visitrelay.db') as source:
    with sqlite3.connect(root / ('data/before-gallery-' + stamp + '.db')) as backup:
        source.backup(backup)
with tarfile.open('/tmp/visitrelay-gallery-update.tar.gz') as archive:
    archive.extractall(root, filter='data')
subprocess.run(['/usr/bin/python3', '-m', 'unittest', 'discover', '-s', 'tests', '-v'], cwd=root, check=True)
subprocess.run(['sudo', 'systemctl', 'restart', 'visitrelay'], check=True)
subprocess.run(['systemctl', 'is-active', 'visitrelay'], check=True)
subprocess.run(['systemctl', 'show', 'visitrelay', '-p', 'MemoryCurrent', '-p', 'MemoryMax'], check=True)
