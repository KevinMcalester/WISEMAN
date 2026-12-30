"""Quick checks with no setup: does every script, settings file and project file at least read correctly?"""
import ast, json, re, subprocess, sys
from pathlib import Path

SKIP = {"logs", "data", "node_modules", ".git", "__pycache__", ".godot", "target", "addons"}
bad, notes, seen = [], [], {}
names = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True).stdout.decode().split("\0")
have = {n.lower(): n for n in names}
roots = [n[:-len("project.godot")] for n in names if n.endswith("project.godot")]
for name in filter(None, names):
    p = Path(name)
    if SKIP & set(p.parts) or not p.is_file():
        continue
    kind, why = p.suffix.lower(), ""
    try:
        if kind == ".py":
            ast.parse(p.read_bytes(), name)
        elif kind in (".json", ".ipynb") and not p.read_bytes().strip():
            notes.append(f"{name} is empty")
        elif kind in (".json", ".ipynb"):
            json.loads(p.read_text("utf-8-sig"))
        elif kind == ".sh":
            r = subprocess.run(["bash", "-n", p.as_posix()], capture_output=True, text=True)
            why = r.stderr.strip() if r.returncode else ""
        elif kind in (".gd", ".tscn", ".tres") and roots:
            root = max((r for r in roots if name.startswith(r)), key=len, default=None)
            for ref in set(re.findall(r'"res://([^"%{}]+\.\w+)"', p.read_text("utf-8", "replace"))) if root is not None else ():
                real = have.get((root + ref).lower())
                if real != root + ref:
                    why += f"uses {ref}, which is " + (f"spelled {real[len(root):]}" if real else "missing") + "; "
        else:
            continue
    except (SyntaxError, ValueError) as e:
        why = str(e)
    seen[kind] = seen.get(kind, 0) + 1
    if why:
        bad.append(f"{name}: {why}")
print("checked", ", ".join(f"{n} {k}" for k, n in sorted(seen.items())) or "nothing")
print("\n".join(["note: " + n for n in notes] + bad))
sys.exit(bool(bad))
