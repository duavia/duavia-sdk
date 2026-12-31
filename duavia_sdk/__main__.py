import argparse
import json
from pathlib import Path
from .sdk import generate, LANGUAGES

parser = argparse.ArgumentParser(description="Generate an SDK from a Duavia partner contract")
parser.add_argument("contract", type=Path)
parser.add_argument("language", choices=LANGUAGES)
parser.add_argument("--out", type=Path, default=Path.cwd())
args = parser.parse_args()
spec = json.loads(args.contract.read_text(encoding="utf-8"))
filename, content = generate(spec, args.language)
args.out.mkdir(exist_ok=True, parents=True)
with (args.out / filename).open("x", encoding="utf-8") as file:
    file.write(content)
print(args.out / filename)
