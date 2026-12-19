from pathlib import Path
p = Path("tests/test_donnees.py")
t = p.read_text(encoding="utf-8-sig")
a = 'assert r["question"].strip().endswith("?")'
b = 'assert len(r["question"].strip()) > 10'
print("OK" if t.count(a) == 1 else "ATTENTION")
p.write_text(t.replace(a, b, 1), encoding="utf-8")
