"""Write build/attacks.json and build/legit.json for check.test.js."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "tests")]
from attacks import A, parse
from verify_marks import texts

save = lambda name, data: (ROOT / "build" / name).write_text(json.dumps(data, ensure_ascii=False), "utf-8")
save("attacks.json", [{"id": k, "kind": t, "text": parse(s)[0], "want": len(parse(s)[1])} for k, t, s in A])
save("legit.json", texts())
