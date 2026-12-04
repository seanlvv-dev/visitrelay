from pathlib import Path
unit='''[Unit]
Description=VisitRelay synthetic appointment preparation demo
After=network.target
[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/competition-lab/visitrelay
Environment=VISIT_PORT=8777
Environment=VISIT_PREFIX=/visitrelay
Environment=VOSK_PYTHON=/home/ubuntu/fieldworks/.venv/bin/python
Environment=VOSK_MODEL=/home/ubuntu/fieldworks/models/vosk-model-small-en-us-0.15
Environment=PYTHONDONTWRITEBYTECODE=1
Environment=OMP_NUM_THREADS=1
Environment=OPENBLAS_NUM_THREADS=1
ExecStart=/usr/bin/python3 server.py
Restart=on-failure
MemoryHigh=320M
MemoryMax=448M
CPUQuota=100%
TasksMax=48
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=read-only
ReadWritePaths=/home/ubuntu/competition-lab/visitrelay/data
[Install]
WantedBy=multi-user.target
'''
Path('/etc/systemd/system/visitrelay.service').write_text(unit)
p=Path('/etc/nginx/sites-enabled/fieldworks-https');s=p.read_text()
if 'location /visitrelay/' not in s:
 Path('/home/ubuntu/competition-lab/nginx-before-visitrelay.conf').write_text(s)
 pos=s.rfind('}');s=s[:pos]+''' location = /visitrelay { return 301 /visitrelay/; }
 location /visitrelay/ {
  proxy_pass http://127.0.0.1:8777/;
  proxy_set_header Host $host;
  proxy_set_header X-Forwarded-Proto $scheme;
  client_max_body_size 1m;
  proxy_read_timeout 75;
  access_log off;
 }
'''+s[pos:];p.write_text(s)
