import json,sys
from pathlib import Path
d=json.loads(Path(sys.argv[1]).read_text())
Path(sys.argv[2]).write_text(''.join(f'{k}=={v}\n' for k,v in sorted(d.items())))
