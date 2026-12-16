"""Generate a pull-only, single-service competition Compose from a verified digest."""
import argparse
import re
from pathlib import Path


def render(image: str) -> str:
    if not re.fullmatch(r'garnacho29s6/ai4industry@sha256:[0-9a-f]{64}', image):
        raise ValueError('Expected immutable garnacho29s6/ai4industry@sha256:<64 hex>')
    return f'''services:
  ai4industry:
    image: "{image}"
    platform: linux/amd64
    restart: unless-stopped
    ports:
      - "9010:8000"
    environment:
      AI4I_DEV34_MODE: "trial"
      AI4I_DEV40_MODE: "trial"
      AI4I_DEV51_COMPAT: "trial"
      AI4I_DEV52_MODE: "trial"
      AI4I_DEV30_QA: "off"
      AI4I_DEV34_QA: "off"
      AI4I_DEV40_QA: "off"
      AI4I_DEV51_QA: "off"
      AI4I_DEV40_GC_QA: "off"
      AI4I_DEV40_GC_FREEZE: "off"
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
    shm_size: "2gb"
'''


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', required=True)
    parser.add_argument('--out', type=Path, default=Path('docker-compose.btc6.pull.yml'))
    args = parser.parse_args()
    args.out.write_text(render(args.image), encoding='utf-8')
    print(args.out)
