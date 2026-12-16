import argparse,re
from pathlib import Path

def render(image,port,gpu=None):
 if not re.fullmatch(r'[a-z0-9][a-z0-9._-]*/[a-z0-9][a-z0-9._/-]*(?::[A-Za-z0-9_.-]+|@sha256:[0-9a-f]{64})',image):raise ValueError('Use Docker Hub namespace/repo:immutable-tag or digest')
 if not 1<=port<=65535:raise ValueError('Invalid port')
 if gpu is not None and not re.fullmatch(r'(?:[0-9]+|GPU-[a-fA-F0-9-]+)',gpu):raise ValueError('Invalid GPU ID')
 device=f'              device_ids: ["{gpu}"]' if gpu is not None else '              count: 1'
 return f'''services:
  ai4industry:
    image: "{image}"
    platform: linux/amd64
    restart: unless-stopped
    ports:
      - "{port}:8000"
    environment:
      AI4I_FULLBOOK_MODE: "shadow"
      HF_HUB_OFFLINE: "1"
      TRANSFORMERS_OFFLINE: "1"
      HF_DATASETS_OFFLINE: "1"
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
{device}
              capabilities: [gpu]
    shm_size: "2gb"
'''
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--image',required=True);p.add_argument('--port',required=True,type=int);p.add_argument('--gpu');p.add_argument('--out',type=Path,default=Path('docker-compose.yml'));a=p.parse_args();a.out.write_text(render(a.image,a.port,a.gpu));print(a.out)
