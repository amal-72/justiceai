from pathlib import Path

p = Path("app/pages/3_Explorer_le_Code.py")
t = p.read_text(encoding="utf-8-sig")
r = [
    ('res = h[ch] if h and ch is not None and ch < len(h) else None',
     'res = h[ch] if h and ch is not None and ch < len(h) else (h[0] if h else None)'),
    ('PALETTE = ["#0F5C57", "#B8893B", "#5B7FA6", "#B5483A", "#7A9A6B", "#8B6BA6", "#C2703D", "#4A6B6B", "#9A8F5C"]',
     'PALETTE = ["#0F5C57", "#5B7FA6", "#B5483A", "#7A9A6B", "#8B6BA6", "#4A6B6B", "#A06A7A", "#3E7CB1", "#6B7A8F"]'),
]
for a, b in r:
    print("OK " if t.count(a) == 1 else "ATTENTION ", a[:45])
    t = t.replace(a, b, 1)
p.write_text(t, encoding="utf-8")
