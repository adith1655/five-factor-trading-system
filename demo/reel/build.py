import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REEL = Path(__file__).resolve().parent
TOTAL = 42.0

RESULTS = json.loads((ROOT / "reports" / "results.json").read_text(encoding="utf-8"))


def series(period, column):
    with open(ROOT / "reports" / f"equity_{period}.csv", newline="", encoding="utf-8") as handle:
        return [float(row[column]) for row in csv.DictReader(handle)]


def total(period, name="System"):
    block = RESULTS[period]
    value = block["system"]["return"] if name == "System" else block["benchmarks"][name]["return"]
    return value * 100


NIFTY = "NIFTYBEES buy and hold (no costs)"
EQUAL = "Equal-weight universe (no costs)"


def path(values, width, height, low=None, high=None):
    low = min(values) if low is None else low
    high = max(values) if high is None else high
    step = width / (len(values) - 1)
    points = [f"{i * step:.1f},{height - (v - low) / (high - low) * height:.1f}" for i, v in enumerate(values)]
    return "M" + " L".join(points)


def chart(period, ident, color, width=768, height=330, with_nifty=False):
    mine = series(period, "System")
    other = series(period, NIFTY)
    pool = mine + other if with_nifty else mine
    low, high = min(pool), max(pool)
    extra = ""
    if with_nifty:
        extra = f'<path class="line ghost" pathLength="100" d="{path(other, width, height, low, high)}"/>'
    return (
        f'<svg id="{ident}" viewBox="-10 -10 {width + 20} {height + 20}" width="{width + 20}" height="{height + 20}">'
        f"{extra}"
        f'<path class="line" pathLength="100" stroke="{color}" d="{path(mine, width, height, low, high)}"/></svg>'
    )


def trades():
    with open(ROOT / "reports" / "trades_test.csv", newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))[:6]
    cards = []
    for row in rows:
        score = row["entry_reason"].split(";")[0]
        gain = float(row["return"]) * 100
        tone = "up" if gain >= 0 else "down"
        reason = row["exit_reason"].replace("_", " ")
        cards.append(
            f'<div class="trade"><div class="head"><b>{row["symbol"]}</b><span class="{tone}">{gain:+.1f}%</span></div>'
            f'<div>in: {score.split(" (")[0]}</div><div>out: {reason}</div></div>'
        )
    return "".join(cards)


LINES = [
    (0.15, 1.86, "Our trading system lost money."),
    (2.40, 5.76, "Down 11.8% on unseen data. The index fund lost 2.4%."),
    (8.50, 3.53, "In development, it made 56.9%. Looked great."),
    (12.35, 3.11, "Then 2024. Down 7.1%."),
    (15.80, 3.58, "Five factors. The unusual one: insider disclosures."),
    (19.70, 5.06, "Every trade logs its reason. A review caught look-ahead bias before we coded."),
    (25.10, 4.27, "On unseen data, it beat only 9 of 20 random scores."),
    (29.70, 4.74, "April 7th, 2025. Hard stop. Trading halted."),
    (34.80, 3.99, "Rules never tuned after the test. That is an honest backtest."),
]


def weight(word):
    digits = sum(c.isdigit() for c in word)
    pause = 4 if word[-1] in ".:" else 2 if word[-1] == "," else 0
    return len(word) + digits * 3 + pause + 1


def captions():
    html, moves, index = [], [], 0
    for start, duration, text in LINES:
        words = text.split()
        chunks, current = [], []
        for word in words:
            current.append(word)
            if len(current) == 4 or word[-1] in ".:":
                chunks.append(current)
                current = []
        if current:
            chunks.append(current)
        whole = sum(weight(w) for w in words)
        clock = start
        for chunk in chunks:
            begin = clock
            spans = []
            for word in chunk:
                ident = f"w{index}"
                index += 1
                spans.append(f'<span id="{ident}">{word}</span>')
                moves.append(f'tl.fromTo("#{ident}",{{opacity:.35,scale:.92}},{{opacity:1,scale:1,duration:.12,ease:"back.out(3)"}},{clock:.3f});')
                clock += duration * weight(word) / whole
            html.append(
                f'<div id="c{len(html)}" class="clip cap" data-start="{begin:.3f}" data-duration="{clock - begin:.3f}" data-track-index="3">'
                f'<p>{" ".join(spans)}</p></div>'
            )
    return "".join(html), moves


def sounds():
    cues = [("impact", 0.0, 0.9), ("glitch", 2.25, 0.5), ("whoosh", 8.25, 0.7), ("impact", 10.85, 0.6),
            ("glitch", 12.15, 0.45), ("whoosh", 15.55, 0.7), ("whoosh", 19.45, 0.6), ("impact", 23.0, 0.45),
            ("whoosh", 24.85, 0.7), ("glitch", 29.45, 0.6), ("impact", 31.5, 0.9), ("whoosh", 34.55, 0.7),
            ("impact", 37.4, 0.6)]
    cues += [("pop", 16.0 + i * 0.22, 0.6) for i in range(5)]
    cues += [("pop", 26.0 + i * 0.16, 0.35) for i in range(9)]
    lengths = {"impact": 1.2, "glitch": 0.6, "whoosh": 0.8, "pop": 0.48}
    tags = [
        f'<audio id="fx{i}" src="assets/{name}.mp3" data-start="{at:.2f}" data-duration="{lengths[name]}" data-track-index="5" data-volume="{vol}"></audio>'
        for i, (name, at, vol) in enumerate(cues)
    ]
    tags += [
        f'<audio id="vo{i + 1}" src="assets/vo{i + 1}.mp3" data-start="{start}" data-duration="{duration}" data-track-index="4" data-volume="1"></audio>'
        for i, (start, duration, _) in enumerate(LINES)
    ]
    for ident, at, length, offset, vol in [("bed1", 0, 29.6, 0, 0.12), ("bed2", 29.6, 1.9, 29.6, 0.04), ("bed3", 31.5, 10.5, 31.5, 0.12)]:
        tags.append(f'<audio id="{ident}" src="assets/music.mp3" data-start="{at}" data-duration="{length}" data-media-start="{offset}" data-track-index="6" data-volume="{vol}"></audio>')
    return "".join(tags)


def scene(number, start, end, body, ground):
    return (
        f'<section id="s{number}" class="clip scene" data-start="{start}" data-duration="{round(end - start, 2)}" data-track-index="{1 + number % 2}" style="z-index:{number}">'
        f'<div class="pane {ground}" id="p{number}">{body}</div></section>'
    )


dots = "".join(f'<i id="d{i}" class="{"win" if i < 9 else "lose"}"></i>' for i in range(20))
factors = "".join(
    f'<div class="factor{" own" if name == "Insider disclosures" else ""}" id="f{i}">{name}</div>'
    for i, name in enumerate(["Momentum", "Volume", "Delivery", "Foreign flows", "Insider disclosures"])
)

SCENES = [
    scene(1, 0, 2.65, '<div class="safe" id="shake"><h2 style="top:390px">Our trading system</h2><h1 id="lost">LOST<br>MONEY.</h1></div>', "ink"),
    scene(2, 2.25, 8.75, f'''<div class="safe"><h2 style="top:300px">On unseen data</h2><div class="big" id="n2" style="top:380px">0.0%</div>
        <div class="bar" id="bar-a" style="left:0;top:660px;height:330px"></div><div class="tag" style="left:0;top:1005px">Our system<br><b>{total("test"):.1f}%</b></div>
        <div class="bar thin" id="bar-b" style="left:404px;top:660px;height:{330 * total("test", NIFTY) / total("test"):.0f}px"></div><div class="tag" id="tag-b" style="left:404px;top:1005px">Nifty index fund<br><b>{total("test", NIFTY):.1f}%</b></div></div>''', "red"),
    scene(3, 8.3, 12.5, f'''<div class="safe"><h2 style="top:300px">While building it</h2><div class="big green" id="n3" style="top:380px">+0.0%</div>
        <div style="position:absolute;top:640px;left:-10px">{chart("development", "g3", "#0a8f5b")}</div>
        <div class="note" style="top:1000px">Buying every stock equally: +{total("development", EQUAL):.1f}%</div>
        <div class="stamp" id="stamp">NOT THE TEST</div></div>''', "paper"),
    scene(4, 12.2, 16.0, f'''<div class="safe"><h1 class="year" id="year">2024</h1><div class="big red-ink" id="n4" style="top:600px">0.0%</div>
        <div style="position:absolute;top:830px;left:-10px">{chart("validation", "g4", "#e8261c", height=200)}</div>
        <div class="note" style="top:1060px">Nifty index fund: +{total("validation", NIFTY):.1f}%</div></div>''', "paper"),
    scene(5, 15.6, 19.95, f'<div class="safe"><h2 style="top:300px">Five factors</h2><div class="stack">{factors}</div></div>', "gold"),
    scene(6, 19.5, 25.4, f'''<div class="safe"><h2 style="top:290px">Real trades, real reasons</h2><div class="log"><div id="scroll">{trades()}</div></div>
        <div class="caught" id="caught" data-layout-allow-occlusion data-layout-allow-overlap>Look-ahead bias caught<br>before coding</div></div>''', "ink"),
    scene(7, 24.9, 29.9, f'''<div class="safe"><h2 style="top:300px">Vs 20 random scores</h2><div class="big" id="n7" style="top:390px">0 / 20</div>
        <div class="dots">{dots}</div><div class="note" style="top:1050px">No better than chance on unseen data</div></div>''', "paper"),
    scene(8, 29.5, 35.0, f'''<div class="safe" id="jolt"><h2 id="date" style="top:300px">7 April 2025</h2><h1 class="stop" id="stop">HARD<br>STOP</h1>
        <div style="position:absolute;top:780px;left:-10px">{chart("test", "g8", "#ffffff", height=250, with_nifty=True)}</div>
        <div class="note" style="top:1060px">Solid: our system. Faint: Nifty fund.</div></div>''', "ink"),
    scene(9, 34.6, TOTAL, '''<div class="safe"><h1 class="end" id="end1">An honest<br>backtest.</h1>
        <div class="rule" id="rule"></div>
        <ul id="proof"><li>Costs and slippage included</li><li>Every trade has its reason</li><li>Tested once on unseen data, then left alone</li></ul>
        <div class="repo" id="repo">five-factor-trading-system</div><div class="note" style="top:1070px">Not investment advice</div></div>''', "paper"),
]

CSS = """
*{margin:0;padding:0;box-sizing:border-box}
html,body{width:1080px;height:1920px;overflow:hidden;background:#0d1533}
#root{position:relative;width:1080px;height:1920px;font-family:Inter,sans-serif}
.scene{position:absolute;inset:0}
.pane{position:absolute;inset:0;overflow:hidden}
.ink{background:#0d1533;color:#fff}.paper{background:#fff;color:#0d1533}.red{background:#e8261c;color:#fff}.gold{background:#ffc21a;color:#0d1533}
.safe{position:absolute;left:120px;top:0;width:768px;height:1920px}
h1,h2,.big,.stamp,.factor,.caught{font-family:'Archivo Black',sans-serif;font-weight:400}
h2{position:absolute;width:768px;font-size:54px;line-height:1.1}
h1{position:absolute;font-size:168px;line-height:.98;letter-spacing:-3px}
#lost{top:500px;font-size:190px;color:#ff4a3d}
.big{position:absolute;width:768px;font-size:178px;line-height:1.1;letter-spacing:-6px;white-space:nowrap}
.green{color:#0a8f5b}.red-ink{color:#e8261c}
.bar{position:absolute;width:364px;background:#fff;transform-origin:top}
.thin{background:#0d1533}
.tag{position:absolute;width:364px;font-size:34px;line-height:1.35;font-weight:700}
.tag b{font-size:62px;font-weight:900}
.note{position:absolute;width:768px;font-size:36px;font-weight:700}
svg .line{fill:none;stroke-width:9;stroke-linejoin:round;stroke-linecap:round;stroke-dasharray:100 120;stroke-dashoffset:110}
svg .ghost{stroke:#7d89b5;stroke-width:5}
.stamp{position:absolute;top:780px;left:60px;font-size:78px;color:#e8261c;border:10px solid #e8261c;padding:18px 28px;background:#fff;white-space:nowrap}
.year{top:310px;font-size:260px}
.stack{position:absolute;top:390px;width:768px;display:flex;flex-direction:column;gap:18px}
.factor{font-size:54px;background:#fff;padding:24px 40px;border-radius:14px}
.factor.own{background:#0d1533;color:#ffc21a}
.log{position:absolute;top:390px;width:768px;height:700px;overflow:hidden}
.trade{font-family:'IBM Plex Mono',monospace;font-size:36px;line-height:1.5;background:#1a2450;border-radius:14px;padding:24px 34px;margin-bottom:22px}
.head{display:flex;justify-content:space-between;font-size:44px}
.up{color:#3ddc97}.down{color:#ff6b60}
.caught{position:absolute;top:760px;width:768px;background:#ffc21a;color:#0d1533;font-size:50px;line-height:1.25;padding:40px 30px;text-align:center}
.dots{position:absolute;top:630px;width:768px;display:grid;grid-template-columns:repeat(5,120px);justify-content:space-between;row-gap:28px}
.dots i{width:120px;height:80px;border-radius:40px;background:#d7dbea}
.stop{top:390px;font-size:210px;color:#ff4a3d}
.end{top:310px;font-size:124px}
.rule{position:absolute;top:610px;width:768px;height:14px;background:#e8261c;transform-origin:left}
ul{position:absolute;top:640px;width:768px;list-style:none;font-size:40px;font-weight:700;line-height:1.3}
li{padding:12px 0;border-bottom:3px solid #d7dbea}
.repo{position:absolute;top:975px;font-family:'IBM Plex Mono',monospace;font-size:40px;background:#0d1533;color:#fff;padding:22px 26px}
.cap{position:absolute;left:120px;top:1135px;width:768px;height:112px;z-index:30;display:flex;align-items:center;justify-content:center}
.cap p{background:#000;color:#fff;font-weight:900;font-size:40px;line-height:1.2;padding:14px 24px;border-radius:12px;text-align:center}
.cap span{display:inline-block}
"""

MOVES = """
const show=(id,v,dec,pre,suf,at,dur)=>{const o={v:0},el=document.querySelector(id);tl.fromTo(o,{v:0},{v:v,duration:dur,ease:"power3.out",immediateRender:false,onUpdate:()=>{el.textContent=pre+o.v.toFixed(dec)+suf}},at)};
const pop=(sel,at,from)=>tl.fromTo(sel,Object.assign({opacity:0},from),{opacity:1,x:0,y:0,scale:1,rotation:0,duration:.4,ease:"back.out(1.7)"},at);
const draw=(sel,at,dur)=>tl.fromTo(sel,{strokeDashoffset:110},{strokeDashoffset:0,duration:dur,ease:"power1.inOut",autoRound:false},at);
tl.fromTo("#lost",{scale:1.45},{scale:1,duration:.35,ease:"power4.in"},0);
[[.35,26],[.41,-20],[.47,14],[.53,-8],[.59,0]].forEach(([t,x])=>tl.to("#shake",{x:x,duration:.06},t));
tl.fromTo("#p2",{clipPath:"circle(0% at 50% 40%)"},{clipPath:"circle(130% at 50% 40%)",duration:.4,ease:"power3.in"},2.25);
show("#n2",%TEST%,1,"","%",2.6,1.2);
tl.fromTo("#bar-a",{scaleY:0},{scaleY:1,duration:.7,ease:"expo.out"},3.0);
tl.fromTo("#bar-b",{scaleY:0},{scaleY:1,duration:.5,ease:"back.out(2)"},6.0);
pop("#tag-b",6.0,{y:40});
tl.fromTo("#p3",{y:1920,filter:"blur(30px)"},{y:0,filter:"blur(0px)",duration:.4,ease:"expo.out"},8.3);
show("#n3",%DEV%,1,"+","%",8.6,1.5);
draw("#g3 .line",8.7,2);
tl.fromTo("#stamp",{opacity:0,scale:3,rotation:-30},{opacity:1,scale:1,rotation:-9,duration:.22,ease:"power4.in"},10.85);
tl.fromTo("#p4",{clipPath:"inset(50% 0 50% 0)"},{clipPath:"inset(0% 0 0% 0)",duration:.25,ease:"power4.out"},12.2);
tl.fromTo("#year",{scale:2.2,opacity:0},{scale:1,opacity:1,duration:.3,ease:"power4.in"},12.25);
show("#n4",%VAL%,1,"","%",13.6,.8);
draw("#g4 .line",12.7,2.2);
tl.fromTo("#p5",{x:1080,filter:"blur(30px)"},{x:0,filter:"blur(0px)",duration:.4,ease:"expo.out"},15.6);
for(let i=0;i<5;i++)pop("#f"+i,16.0+i*.22,{x:i%2?500:-500});
tl.to("#f4",{scale:1.08,rotation:-2,duration:.3,ease:"back.out(3)"},17.9);
tl.fromTo("#p6",{scale:.15,opacity:0,borderRadius:"200px"},{scale:1,opacity:1,borderRadius:"0px",duration:.45,ease:"power3.inOut"},19.5);
tl.fromTo("#scroll",{y:230},{y:-560,duration:5,ease:"none"},20.0);
pop("#caught",22.9,{scale:.3});
tl.fromTo("#p7",{clipPath:"inset(0 50% 0 50%)"},{clipPath:"inset(0 0% 0 0%)",duration:.35,ease:"power4.inOut"},24.9);
for(let i=0;i<9;i++)tl.to("#d"+i,{backgroundColor:"#0a8f5b",scale:1.12,duration:.12},26.0+i*.16);
for(let i=9;i<20;i++)tl.to("#d"+i,{backgroundColor:"#e8261c",duration:.2},27.7);
{const o={v:0},el=document.querySelector("#n7");tl.fromTo(o,{v:0},{v:9,duration:1.44,ease:"none",immediateRender:false,onUpdate:()=>{el.textContent=Math.floor(o.v+.001)+" / 20"}},26.0)}
[[29.5,-90,"inset(0 0 66% 0)"],[29.58,70,"inset(33% 0 33% 0)"],[29.66,-40,"inset(60% 0 0 0)"],[29.74,0,"inset(0 0 0 0)"]].forEach(([t,x,c])=>tl.set("#p8",{x:x,clipPath:c},t));
pop("#date",29.8,{y:-60});
draw("#g8 .line",29.9,2.6);
tl.fromTo("#stop",{opacity:0,scale:2.6},{opacity:1,scale:1,duration:.2,ease:"power4.in"},31.35);
[[31.55,30],[31.61,-24],[31.67,16],[31.73,-9],[31.79,0]].forEach(([t,x])=>tl.to("#jolt",{x:120*0+x,duration:.06},t));
tl.fromTo("#p9",{clipPath:"circle(0% at 50% 50%)"},{clipPath:"circle(130% at 50% 50%)",duration:.45,ease:"power3.inOut"},34.6);
pop("#end1",34.9,{y:80});
tl.fromTo("#rule",{scaleX:0},{scaleX:1,duration:.6,ease:"expo.out"},35.3);
document.querySelectorAll("#proof li").forEach((li,i)=>pop(li,35.6+i*.45,{x:-60}));
pop("#repo",37.4,{scale:.5});
"""


def build():
    cap_html, cap_moves = captions()
    moves = MOVES.replace("%TEST%", f"{total('test'):.1f}").replace("%DEV%", f"{total('development'):.1f}").replace("%VAL%", f"{total('validation'):.1f}")
    html = (
        '<!doctype html><html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=1080, height=1920">'
        '<script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>'
        f"<style>{CSS}</style></head><body>"
        f'<div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="1080" data-height="1920">\n'
        + "\n".join(SCENES) + "\n" + cap_html + "\n" + sounds() +
        "</div><script>window.__timelines=window.__timelines||{};const tl=gsap.timeline({paused:true});\n"
        + moves + "\n".join(cap_moves) +
        '\nwindow.__timelines["main"]=tl;tl.seek(0);</script></body></html>'
    )
    (REEL / "index.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    build()
