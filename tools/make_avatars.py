"""Generates the imaginary profile portraits (flat illustrated SVG, no real people). Run: python tools/make_avatars.py"""
import os
OUT = os.path.join(os.path.dirname(__file__), "..", "frontend", "avatars")
SKIN = ["#F2C9A5", "#E6B58E", "#D9A07A", "#C58B63", "#EBCBB0"]
HAIR = ["#1F1A17", "#3B2A20", "#5A3A27", "#17120F", "#6B4A32", "#2A2320"]
BG = [("#DBE7FF", "#B9D0FF"), ("#E5E7EB", "#CBD2DC"), ("#D6F0E8", "#B3E3D3"), ("#FDE9D4", "#F8D2AB"), ("#E7DEFB", "#CFC0F5"), ("#DDEBF7", "#BCD6EE")]
CLOTH = ["#2563EB", "#111827", "#374151", "#1D4ED8", "#0F766E", "#7C3AED", "#B45309", "#9F1239"]
# id: (gender, skin, hair, bg, cloth, style, extras)
SPEC = {
 1: ("m", 1, 3, 1, 1, "short", {"glasses": 1, "suit": 1, "grey": 1}),
 2: ("f", 0, 1, 0, 3, "bun", {"suit": 1, "earring": 1}),
 3: ("m", 2, 0, 5, 1, "short", {"suit": 1, "stubble": 1}),
 4: ("f", 3, 3, 3, 5, "hijab", {}),
 20: ("f", 4, 2, 2, 4, "long", {"glasses": 1, "suit": 1}),
 5: ("m", 1, 0, 0, 0, "doppi", {}),
 6: ("f", 0, 1, 4, 5, "braids", {}),
 7: ("m", 3, 3, 2, 4, "short", {}),
 8: ("f", 4, 4, 3, 7, "long", {}),
 9: ("m", 2, 5, 5, 2, "curly", {"glasses": 1}),
 10: ("f", 1, 0, 0, 0, "bob", {}),
 11: ("m", 0, 2, 1, 6, "short", {}),
 12: ("f", 2, 3, 4, 7, "bun", {}),
 13: ("m", 4, 4, 2, 0, "curly", {}),
 14: ("f", 3, 0, 5, 4, "long", {"glasses": 1}),
 15: ("m", 1, 5, 3, 2, "doppi", {}),
 16: ("f", 0, 2, 0, 6, "braids", {}),
 17: ("m", 2, 0, 1, 3, "short", {}),
 18: ("f", 1, 1, 4, 0, "bob", {}),
}

def svg(uid, g, sk, hr, bg, cl, style, ex):
    skin, hair, (b1, b2), cloth = SKIN[sk], HAIR[hr], BG[bg], CLOTH[cl]
    if ex.get("grey"): hair = "#8A9099"
    dark = "#111827"
    back = front = ""
    if style == "long":
        back = f'<path d="M62 118 C50 60 70 38 100 38 C130 38 150 60 138 118 L140 170 L60 170Z" fill="{hair}"/>'
        front = f'<path d="M64 100 C62 58 84 44 100 44 C118 44 138 58 136 100 C130 76 118 62 100 62 C84 62 70 76 64 100Z" fill="{hair}"/>'
    elif style == "bob":
        back = f'<path d="M60 110 C54 60 74 38 100 38 C126 38 146 60 140 110 L136 132 L64 132Z" fill="{hair}"/>'
        front = f'<path d="M66 96 C64 62 84 48 100 48 C118 48 136 62 134 96 C126 74 114 64 100 64 C86 64 74 74 66 96Z" fill="{hair}"/>'
    elif style == "bun":
        back = f'<circle cx="100" cy="34" r="15" fill="{hair}"/>'
        front = f'<path d="M64 98 C62 58 82 46 100 46 C118 46 138 58 136 98 C128 74 116 64 100 64 C84 64 72 74 64 98Z" fill="{hair}"/>'
    elif style == "braids":
        back = f'<path d="M62 100 C56 56 76 40 100 40 C124 40 144 56 138 100Z" fill="{hair}"/><rect x="58" y="96" width="14" height="70" rx="7" fill="{hair}"/><rect x="128" y="96" width="14" height="70" rx="7" fill="{hair}"/>'
        front = f'<path d="M64 98 C62 58 82 46 100 46 C118 46 138 58 136 98 C128 76 116 66 100 66 C84 66 72 76 64 98Z" fill="{hair}"/>'
    elif style == "hijab":
        back = f'<path d="M54 150 C44 70 64 34 100 34 C136 34 156 70 146 150Z" fill="#E5E7EB"/>'
        front = f'<path d="M70 96 C70 66 84 54 100 54 C116 54 130 66 130 96 C122 80 112 72 100 72 C88 72 78 80 70 96Z" fill="#E5E7EB"/><path d="M58 150 C70 168 130 168 142 150 L140 176 L60 176Z" fill="#E5E7EB"/>'
    elif style == "curly":
        front = "".join(f'<circle cx="{x}" cy="{y}" r="13" fill="{hair}"/>' for x, y in [(72, 70), (86, 56), (102, 52), (118, 56), (130, 68), (136, 84), (64, 86)])
    elif style == "doppi":
        front = f'<path d="M66 84 C66 54 84 46 100 46 C116 46 134 54 134 84 C126 72 114 66 100 66 C86 66 74 72 66 84Z" fill="{hair}"/>' \
                f'<path d="M68 76 C70 50 86 38 100 38 C114 38 130 50 132 76 L132 82 L68 82Z" fill="#111827"/><path d="M68 82 L132 82" stroke="#fff" stroke-width="2.4"/>' \
                f'<path d="M80 74 l6 -8 l6 8 M100 74 l6 -8 l6 8" stroke="#fff" stroke-width="1.6" fill="none" opacity=".85"/>'
    else:  # short
        front = f'<path d="M66 92 C62 56 82 44 100 44 C120 44 138 56 134 92 C128 72 116 62 100 62 C84 62 72 72 66 92Z" fill="{hair}"/>'
    # body / clothes
    body = f'<path d="M30 200 C30 160 62 148 100 148 C138 148 170 160 170 200Z" fill="{cloth}"/>'
    if ex.get("suit"):
        body += '<path d="M86 150 L100 178 L114 150Z" fill="#fff"/><path d="M82 150 L100 186 L74 200 L58 168Z M118 150 L100 186 L126 200 L142 168Z" fill="#0B1220" opacity=".35"/>'
    elif style != "hijab":
        body += f'<path d="M84 150 C88 164 112 164 116 150Z" fill="{skin}"/>'
    neck = f'<rect x="88" y="124" width="24" height="30" rx="10" fill="{skin}"/><path d="M88 138 C96 146 104 146 112 138 L112 130 L88 130Z" fill="#000" opacity=".08"/>' if style != "hijab" else f'<rect x="88" y="124" width="24" height="30" rx="10" fill="{skin}"/>'
    head = f'<ellipse cx="68" cy="100" rx="6" ry="9" fill="{skin}"/><ellipse cx="132" cy="100" rx="6" ry="9" fill="{skin}"/><ellipse cx="100" cy="98" rx="33" ry="38" fill="{skin}"/>'
    brow = f'<path d="M80 86 q8 -5 16 -1 M104 85 q8 -4 16 1" stroke="{hair if style!="hijab" else "#3B2A20"}" stroke-width="3.2" fill="none" stroke-linecap="round"/>'
    eyes = f'<ellipse cx="88" cy="97" rx="3.6" ry="4.2" fill="{dark}"/><ellipse cx="112" cy="97" rx="3.6" ry="4.2" fill="{dark}"/><circle cx="89.2" cy="95.6" r="1.1" fill="#fff"/><circle cx="113.2" cy="95.6" r="1.1" fill="#fff"/>'
    nose = f'<path d="M100 100 q-4 10 0 12 q3 1 5 -1" stroke="#000" stroke-opacity=".18" stroke-width="2.2" fill="none" stroke-linecap="round"/>'
    mouth = f'<path d="M89 120 q11 9 22 0" stroke="#9F3A3A" stroke-width="3" fill="none" stroke-linecap="round"/>'
    blush = '<circle cx="80" cy="113" r="6" fill="#F28B82" opacity=".22"/><circle cx="120" cy="113" r="6" fill="#F28B82" opacity=".22"/>'
    extra = ""
    if ex.get("stubble"): extra += f'<path d="M72 112 C76 140 124 140 128 112 C120 128 80 128 72 112Z" fill="{hair}" opacity=".35"/>'
    if ex.get("glasses"): extra += f'<g fill="none" stroke="{dark}" stroke-width="2.6"><rect x="75" y="88" width="23" height="18" rx="7"/><rect x="102" y="88" width="23" height="18" rx="7"/><path d="M98 96 h4"/></g>'
    if ex.get("earring"): extra += '<circle cx="67" cy="112" r="2.8" fill="#F5B301"/><circle cx="133" cy="112" r="2.8" fill="#F5B301"/>'
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200" role="img" aria-label="Illustrated portrait"><defs><linearGradient id="g{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{b1}"/><stop offset="1" stop-color="{b2}"/></linearGradient><clipPath id="c{uid}"><rect width="200" height="200"/></clipPath></defs>
<g clip-path="url(#c{uid})"><rect width="200" height="200" fill="url(#g{uid})"/><circle cx="160" cy="40" r="46" fill="#fff" opacity=".18"/>{back}{body}{neck}{head}{front}{blush}{brow}{eyes}{nose}{mouth}{extra}</g></svg>'''

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for uid, (g, sk, hr, bg, cl, style, ex) in SPEC.items():
        open(os.path.join(OUT, f"u{uid}.svg"), "w").write(svg(uid, g, sk, hr, bg, cl, style, ex))
    print("wrote", len(SPEC))
