"""Pictures for the days of the example, put together from flat shapes. The same day always gets the same one."""
import math
import random

NIGHTS = [('#12203f', '#1d3a63', '#2f6283', '#f7c65b'), ('#241a45', '#43296b', '#7a4a8c', '#ffb86b'), ('#0e2b33', '#17505a', '#2e7f7c', '#ffd98a')]
DAYS = [('#f6d9a8', '#ec9a6a', '#b8543f', '#fff3d9'), ('#cfe6ea', '#7fb8c4', '#2f6f86', '#fff6df'), ('#f3e3c3', '#d9a05b', '#8a5a34', '#fffaf0')]


def wave(y, height, length, shift, colour, bottom=800):
    points = [f'M0 {y + math.sin(shift) * height:.0f}']
    for x in range(40, 1240, 40):
        points.append(f'L{x} {y + math.sin(x / length + shift) * height + math.sin(x / length * 2.3 + shift) * height * .35:.0f}')
    return f'<path d="{" ".join(points)}V{bottom}H0Z" fill="{colour}"/>'


def river(r):
    a, b, c, glow = r.choice(NIGHTS)
    out = [f'<rect width="1200" height="800" fill="{a}"/><circle cx="{r.randint(150, 1000)}" cy="150" r="64" fill="{glow}" opacity=".9"/>']
    out += [f'<circle cx="{r.randint(0, 1200)}" cy="{r.randint(20, 300)}" r="{r.choice((2, 3, 4))}" fill="#fff" opacity=".7"/>' for _ in range(40)]
    out += [wave(330, 46, 170, r.random() * 6, b, 520), wave(430, 14, 120, r.random() * 6, c)]
    for i in range(6):
        x, y = 90 + i * 200 + r.randint(-50, 50), 520 + r.randint(-60, 170)
        s = .7 + (y - 460) / 330
        out.append(f'<g transform="translate({x} {y}) scale({s:.2f})"><ellipse cy="92" rx="70" ry="10" fill="{glow}" opacity=".35"/><circle cy="30" r="90" fill="{glow}" opacity=".16"/>'
                   f'<path d="M-34 -10H34L42 70H-42Z" fill="{glow}"/><path d="M-34 -10H34L30 -24H-30Z" fill="#8c3b2e"/><path d="M-12 -10L-15 70M12 -10L15 70" stroke="#d8843a" stroke-width="4"/><path d="M-50 70H50L40 86H-40Z" fill="#5b2a27"/></g>')
    for _ in range(26):
        x = r.choice((r.randint(0, 260), r.randint(940, 1200)))
        out.append(f'<path d="M{x} 800Q{x + 10} 660 {x + r.randint(20, 70)} {r.randint(560, 660)}" stroke="{a}" stroke-width="9" fill="none" stroke-linecap="round"/>')
    return out


def moth(r):
    a, b, c, glow = r.choice(NIGHTS)
    out = [f'<rect width="1200" height="800" fill="{a}"/>'] + [f'<circle cx="600" cy="330" r="{s}" fill="{glow}" opacity="{o}"/>' for s, o in ((430, .07), (300, .1), (180, .18))]
    out.append(f'<path d="M560 0H640V210H560Z" fill="{b}"/><path d="M500 210H700L740 270H460Z" fill="{c}"/><circle cx="600" cy="330" r="78" fill="{glow}"/>')
    wings = ['#e8d3a9', '#d98c5f', '#f2efe2', '#9fb7a0', '#c9a0b4']
    for i in range(r.randint(9, 13)):
        turn, far = i * 2.4 + r.random(), 210 + r.random() * 330
        x, y, s, w = 600 + math.cos(turn) * far * 1.25, 360 + math.sin(turn) * far * .85, .5 + r.random() * .9, r.choice(wings)
        out.append(f'<g transform="translate({x:.0f} {y:.0f}) rotate({math.degrees(turn) - 90:.0f}) scale({s:.2f})"><path d="M0 -8C-30 -66 -104 -62 -96 -14C-92 18 -40 26 0 14C40 26 92 18 96 -14C104 -62 30 -66 0 -8Z" fill="{w}"/>'
                   f'<path d="M0 8C-18 30 -58 62 -58 28C-58 12 -30 8 0 8C30 8 58 12 58 28C58 62 18 30 0 8Z" fill="{w}" opacity=".75"/><circle cx="-60" cy="-24" r="12" fill="{a}"/><circle cx="60" cy="-24" r="12" fill="{a}"/>'
                   f'<ellipse rx="8" ry="32" fill="#3a2a2a"/><path d="M-3 -30Q-16 -54 -28 -56M3 -30Q16 -54 28 -56" stroke="#3a2a2a" stroke-width="4" fill="none"/></g>')
    return out


def sea(r):
    a, b, c, light = r.choice(DAYS)
    out = [f'<rect width="1200" height="800" fill="{a}"/><circle cx="{r.randint(250, 950)}" cy="{r.randint(190, 280)}" r="96" fill="{light}"/>']
    out += [f'<rect x="{r.randint(0, 900)}" y="{r.randint(80, 330)}" width="{r.randint(140, 320)}" height="16" rx="8" fill="{light}" opacity=".6"/>' for _ in range(5)]
    out += [wave(420 + i * 62, 12 + i * 3, 90 + i * 24, r.random() * 6, colour) for i, colour in enumerate((b, c, b, c))]
    x = r.randint(720, 900)
    out.append(f'<path d="M{x} 250H{x + 60}L{x + 78} 520H{x - 18}Z" fill="{light}"/><path d="M{x - 6} 330H{x + 66}L{x + 71} 400H{x - 11}Z" fill="{c}"/><path d="M{x - 6} 250H{x + 66}V210H{x - 6}Z" fill="{c}"/><path d="M{x - 6} 210L{x + 30} 176L{x + 66} 210Z" fill="{b}"/><path d="M{x - 160} 520Q{x + 30} 470 {x + 240} 520L{x + 330} 800H{x - 260}Z" fill="#4b3a35"/>')
    out += [f'<rect x="{60 + i * 92}" y="{640 + i % 2 * 6}" width="78" height="26" rx="4" fill="#7a5a42"/><rect x="{84 + i * 92}" y="660" width="12" height="140" fill="#5d4433"/>' for i in range(6)]
    return out


def bread(r):
    a, b, c, light = r.choice(DAYS)
    out = [f'<rect width="1200" height="800" fill="{a}"/><rect x="120" y="70" width="330" height="330" fill="{light}"/><path d="M285 70V400M120 235H450" stroke="{b}" stroke-width="14"/><rect y="560" width="1200" height="240" fill="{c}"/><rect y="560" width="1200" height="18" fill="{b}"/>']
    for x, s in ((400, 1), (r.randint(760, 820), 1.25)):
        cuts = ''.join(f'<path d="M{k} -118Q{k + 26} -86 {k + 14} -40" stroke="#f5dcae" stroke-width="15" fill="none" stroke-linecap="round"/>' for k in (-90, -30, 30, 90))
        out.append(f'<g transform="translate({x} 590) scale({s})"><ellipse cy="6" rx="196" ry="16" fill="#3b2418" opacity=".35"/><path d="M-180 0C-200 -190 200 -190 180 0Z" fill="#b8692f"/><path d="M-180 0C-172 -30 172 -30 180 0Z" fill="#8c4a20"/>{cuts}</g>')
    out += [f'<path d="M{x} 330Q{x - 26} 280 {x} 236T{x} 140" stroke="{light}" stroke-width="13" fill="none" stroke-linecap="round" opacity=".85"/>' for x in (720, 790, 860)]
    out.append(f'<g transform="translate(1030 610)">{"".join(f"<ellipse cx={chr(34)}{(-1) ** i * 14}{chr(34)} cy={chr(34)}{-40 - i * 24}{chr(34)} rx={chr(34)}9{chr(34)} ry={chr(34)}20{chr(34)} fill={chr(34)}#e3b04f{chr(34)} transform={chr(34)}rotate({(-1) ** i * 28} 0 {-40 - i * 24}){chr(34)}/>" for i in range(9))}<path d="M0 0V-250" stroke="#a87a2c" stroke-width="6"/></g>')
    return out


def attic(r):
    a, b, c, light = r.choice(DAYS)
    x = r.randint(520, 640)
    out = [f'<rect width="1200" height="800" fill="{b}"/><path d="M0 800V430L600 40L1200 430V800Z" fill="{a}"/><path d="M0 430L600 40L1200 430V500L600 110L0 500Z" fill="{c}"/>',
           f'<g transform="rotate(33 {x + 270} 330)"><rect x="{x + 150}" y="240" width="220" height="170" fill="{c}"/><rect x="{x + 166}" y="256" width="188" height="138" fill="#bfe0ea"/><path d="M{x + 260} 256V394" stroke="{c}" stroke-width="10"/></g>',
           f'<path d="M{x + 130} 420L{x - 60} 800H{x + 330}L{x + 330} 520Z" fill="{light}" opacity=".5"/><rect y="700" width="1200" height="100" fill="{c}"/>',
           f'<rect x="130" y="470" width="300" height="230" fill="{light}"/><path d="M130 545H430M130 622H430" stroke="{b}" stroke-width="12"/>']
    for row in range(3):
        at = 144
        while at < 400:
            w, h = r.randint(14, 30), r.randint(40, 58)
            out.append(f'<rect x="{at}" y="{539 + row * 77 - h}" width="{w}" height="{h}" fill="{r.choice(("#b8453a", "#2f6f86", "#e0a63e", "#5d7f58", "#3d2f3f"))}"/>')
            at += w + 3
    out.append('<rect x="640" y="590" width="330" height="18" fill="#6b452c"/><path d="M670 608V700M940 608V700" stroke="#6b452c" stroke-width="14"/><path d="M730 590V520L780 490" stroke="#33312e" stroke-width="8" fill="none"/><path d="M764 470L816 488L792 524Z" fill="#d95c3f"/><path d="M860 590h52l-6-44h-40Z" fill="#fff"/>')
    return out


def draw(scene, seed):
    made = {'river': river, 'moth': moth, 'sea': sea, 'bread': bread, 'attic': attic}[scene](random.Random(seed))
    return '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 800">' + ''.join(made) + '</svg>'
