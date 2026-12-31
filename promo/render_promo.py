#!/usr/bin/env python3
"""Agent Office 抖音宣传片：PIL 逐帧渲染 + ffmpeg 合成，音乐脚本合成。"""
import math, os, random, subprocess, wave, struct
from PIL import Image, ImageDraw, ImageFont

W, H, FPS, DUR = 1080, 1920, 30, 30
HERE = os.path.dirname(os.path.abspath(__file__))
SANS = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
SERIF = "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc"
def F(size, serif=False): return ImageFont.truetype(SERIF if serif else SANS, size)

STAFF = [
 dict(name="小策", role="产品经理", skin=(255,217,179), hair=(59,43,32), shirt=(255,159,67), pants=(74,58,255), desk=(150,398), meet=(392,352)),
 dict(name="阿强", role="程序员", skin=(242,199,155), hair=(20,20,28), shirt=(56,182,165), pants=(45,52,54), desk=(360,398), meet=(470,340)),
 dict(name="米娅", role="设计师", skin=(255,224,199), hair=(142,68,173), shirt=(255,107,157), pants=(95,39,205), desk=(570,398), meet=(548,340)),
 dict(name="严严", role="测试", skin=(232,185,141), hair=(109,76,47), shirt=(84,160,255), pants=(34,47,62), desk=(780,398), meet=(626,352)),
]
# (start, end, speaker, bubble, act, subtitle, progress)
SEG = [
 (0.0, 3.0, -1, "", "idle", "我雇了4个AI员工", 0.0),
 (3.0, 6.0, -1, "", "input", "一句话派活：做个贪吃蛇游戏", 0.04),
 (6.0, 8.0, 0, "老板派活了，开会！", "meet", "他们先开会分工", 0.14),
 (8.0, 9.6, 1, "先说好，不许加需求。", "meet", "他们先开会分工", 0.22),
 (9.6, 11.2, 2, "配色我定，拒绝默认蓝！", "meet", "他们先开会分工", 0.30),
 (11.2, 14.0, 1, "键盘冒烟了…写完了！", "work", "然后埋头敲代码", 0.48),
 (14.0, 16.0, 2, "界面画好，像素对齐！", "work", "然后埋头敲代码", 0.60),
 (16.0, 18.0, 3, "等等，这里有个 bug！", "argue", "结果吵起来了", 0.68),
 (18.0, 20.0, 1, "那不是 bug，是隐藏功能！", "argue", "结果吵起来了", 0.75),
 (20.0, 22.0, 3, "隐藏功能会崩溃？？", "argue", "结果吵起来了", 0.81),
 (22.0, 24.0, 0, "别吵，咖啡我请，今晚修完。", "fix", "改完 bug，审查通过", 0.89),
 (24.0, 26.0, 3, "复测通过，勉强过关。", "fix", "改完 bug，审查通过", 0.96),
 (26.0, 30.0, -1, "", "end", "", 1.0),
]
TASK = "做一个贪吃蛇小游戏"
random.seed(7)
CONFETTI = [(random.random(), random.random(), random.choice([(255,209,102),(255,107,157),(110,231,183),(84,160,255),(197,108,240)]), random.uniform(2,4)) for _ in range(150)]

def seg_at(t):
    for s in SEG:
        if s[0] <= t < s[1]: return s
    return SEG[-1]

def targets(act):
    if act == "meet" or act == "argue": return [s["meet"] for s in STAFF]
    return [s["desk"] for s in STAFF]

def actor_pos(i, t):
    s = seg_at(t); idx = SEG.index(s)
    cur = targets(s[4])[i]
    prev = targets(SEG[idx-1][4])[i] if idx > 0 else cur
    f = min(1.0, (t - s[0]) / 0.9)
    f = f*f*(3-2*f)
    return (prev[0]+(cur[0]-prev[0])*f, prev[1]+(cur[1]-prev[1])*f, f < 1)

def sky(p):
    stops = [(135,206,250),(255,183,120),(30,34,80),(160,210,240)]
    seg = min(2, int(p*3)); f = p*3-seg
    return tuple(round(stops[seg][i]+(stops[seg+1][i]-stops[seg][i])*f) for i in range(3))

# 场景坐标：960x600 逻辑画布 -> 屏幕
OX, OY, SC = 0, 470, 1080/960
def X(v): return OX + v*SC
def Y(v): return OY + v*SC
def rect(d, x, y, w, h, c): d.rectangle([X(x), Y(y), X(x+w), Y(y+h)], fill=c)

def draw_office(d, t, prog):
    rect(d, 0, 0, 960, 430, (58,49,104)); rect(d, 0, 430, 960, 170, (91,70,54))
    for i in range(12): rect(d, i*80, 430, 3, 170, (76,56,42))
    rect(d, 0, 424, 960, 8, (44,36,80))
    rect(d, 56, 52, 250, 190, (36,30,69)); rect(d, 66, 62, 230, 170, sky(prog))
    sx, sy = 90+prog*180, 190-math.sin(prog*math.pi)*105
    night = .55 < prog < .85
    r = 15 if night else 20
    d.ellipse([X(sx-r), Y(sy-r), X(sx+r), Y(sy+r)], fill=(245,243,206) if night else (255,217,59))
    if .5 < prog < .9:
        for i in range(26): rect(d, 74+(i*37) % 214, 70+(i*53) % 140, 3, 3, (255,255,255))
    rect(d, 66, 196, 230, 36, (127,106,168))
    for bx, by, bw, bh in [(84,168,42,64),(150,178,56,54),(228,160,38,72)]: rect(d, bx, by, bw, bh, (106,87,150))
    for i in range(14): rect(d, 90+(i*29) % 180, 180+(i*17) % 42, 6, 8, (255,209,102) if prog > .45 else (207,216,255))
    rect(d, 176, 62, 8, 170, (36,30,69)); rect(d, 66, 140, 230, 8, (36,30,69))
    # 白板
    rect(d, 356, 56, 300, 168, (141,141,168)); rect(d, 364, 64, 284, 152, (253,253,248))
    d.text((X(506), Y(88)), "任务：" + TASK if t >= 3 else "今日任务：等老板派活", font=F(25), fill=(43,33,64), anchor="mm")
    for i, s in enumerate(["小策：定需求", "阿强：写代码", "米娅：做界面", "严严：挑 bug"]):
        d.text((X(506), Y(122+i*26)), s, font=F(20), fill=(85,85,85), anchor="mm")
    # 海报/时钟/咖啡机/绿植
    rect(d, 700, 60, 96, 128, (255,209,102)); rect(d, 708, 68, 80, 112, (255,243,214))
    d.text((X(748), Y(112)), "不加班", font=F(30), fill=(192,57,43), anchor="mm")
    d.text((X(748), Y(146)), "（AI除外）", font=F(17), fill=(122,90,0), anchor="mm")
    d.ellipse([X(832), Y(70), X(900), Y(138)], fill=(253,253,248), outline=(43,33,64), width=4)
    ang = -math.pi/2 + prog*math.pi*4
    d.line([X(866), Y(104), X(866+math.cos(ang)*22), Y(104+math.sin(ang)*22)], fill=(43,33,64), width=5)
    rect(d, 872, 300, 62, 96, (45,52,54)); rect(d, 882, 314, 42, 30, (99,110,114)); rect(d, 894, 356, 18, 16, (255,255,255))
    rect(d, 900+math.sin(t*4)*3, 338, 4, 12, (220,220,235))
    rect(d, 24, 352, 44, 44, (181,101,29))
    for i in range(7):
        a = -.9+i*.3; rect(d, 42+math.sin(a)*26, 330-math.cos(a)*34, 10, 38, (46,204,113))
    rect(d, 330, 392, 300, 20, (138,90,51)); rect(d, 356, 412, 14, 44, (110,69,37)); rect(d, 590, 412, 14, 44, (110,69,37))
    d.ellipse([X(260), Y(434), X(700), Y(522)], fill=(122,74,104))
    # 工位
    for i, s in enumerate(STAFF):
        x, y = s["desk"]
        rect(d, x-62, y+38, 124, 14, (122,78,42)); rect(d, x-54, y+52, 10, 44, (93,59,31)); rect(d, x+44, y+52, 10, 44, (93,59,31))
        rect(d, x-34, y-16, 68, 46, (20,20,28)); rect(d, x-29, y-11, 58, 36, (14,42,58))
        for r in range(4):
            ln = 14 + ((i*13+r*17+int(t*6)) % 34)
            rect(d, x-25, y-6+r*8, ln, 4, [(110,231,183),(255,209,102),(255,143,171),(125,211,252)][(r+i) % 4])
        rect(d, x-26, y+34, 52, 7, (45,52,54))
        rect(d, x+40, y+22, 13, 16, [(255,107,157),(255,209,102),(84,160,255),(110,231,183)][i])

def draw_actor(d, i, t, act, speaker):
    s = STAFF[i]
    x, y, walking = actor_pos(i, t)
    if act == "argue" and i in (1, 3): x += math.sin(t*22+i)*2.5
    bob = abs(math.sin(t*11+i*2))*5 if walking else (abs(math.sin(t*7+i))*14 if act == "end" else math.sin(t*2+i)*1.5)
    yy = y - bob
    leg = math.sin(t*11+i*2)*9 if walking else 0
    d.ellipse([X(x-24), Y(y+45), X(x+24), Y(y+59)], fill=(40,30,40))
    rect(d, x-13+leg, yy+26, 10, 26, s["pants"]); rect(d, x+3-leg, yy+26, 10, 26, s["pants"])
    rect(d, x-15+leg, yy+50, 13, 6, (20,20,28)); rect(d, x+2-leg, yy+50, 13, 6, (20,20,28))
    rect(d, x-17, yy-6, 34, 34, s["shirt"])
    arm = math.sin(t*16+i)*4 if act in ("work", "fix") and not walking else (-20 if act == "end" else 2)
    rect(d, x-25, yy+2-arm*.4, 9, 24, s["shirt"]); rect(d, x+16, yy+2+arm*.4, 9, 24, s["shirt"])
    rect(d, x-15, yy-40, 30, 34, s["skin"])
    rect(d, x-15, yy-40, 30, 11, s["hair"]); rect(d, x-15, yy-40, 6, 22, s["hair"])
    # 眼睛/嘴
    rect(d, x-8, yy-22, 4, 6, (30,25,40)); rect(d, x+5, yy-22, 4, 6, (30,25,40))
    if act == "argue" and i in (1, 3):
        d.line([X(x-10), Y(yy-28), X(x-3), Y(yy-24)], fill=(30,25,40), width=3)
        d.line([X(x+10), Y(yy-28), X(x+3), Y(yy-24)], fill=(30,25,40), width=3)
        d.ellipse([X(x-5), Y(yy-14), X(x+5), Y(yy-4)], outline=(160,60,60), width=3)
        d.line([X(x+20),Y(yy-58),X(x+34),Y(yy-44)],fill=(255,80,80),width=5); d.line([X(x+34),Y(yy-58),X(x+20),Y(yy-44)],fill=(255,80,80),width=5)
    elif i == speaker or act == "end":
        d.arc([X(x-7), Y(yy-18), X(x+7), Y(yy-4)], 15, 165, fill=(160,60,60), width=3)
    else:
        rect(d, x-4, yy-11, 9, 3, (160,90,90))
    label = s["name"] if act in ("meet","argue") else f'{s["name"]}·{s["role"]}'
    tw = d.textlength(label, font=F(17)) + 18
    d.rounded_rectangle([X(x)-tw/2, Y(y+60), X(x)+tw/2, Y(y+60)+30], 8, fill=(16,13,34))
    d.text((X(x), Y(y+60)+15), label, font=F(17), fill=(255,255,255), anchor="mm")
    return x, yy

def bubble(d, x, y, text, shown):
    txt = text[:shown]
    if not txt: return
    fnt = F(30)
    tw = d.textlength(txt, font=fnt) + 44
    bx = max(16, min(W-tw-16, X(x)-tw/2)); by = Y(y-58) - 74
    d.rounded_rectangle([bx, by, bx+tw, by+70], 20, fill=(255,255,255), outline=(43,33,64), width=3)
    d.polygon([(X(x)-10, by+68), (X(x)+10, by+68), (X(x), by+86)], fill=(255,255,255))
    d.text((bx+tw/2, by+36), txt, font=fnt, fill=(43,33,64), anchor="mm")

def center_text(d, y, text, size, fill, serif=False, stroke=0):
    d.text((W/2, y), text, font=F(size, serif), fill=fill, anchor="mm",
           stroke_width=stroke, stroke_fill=(23,18,48))

def render(t):
    img = Image.new("RGB", (W, H), (23,20,43))
    d = ImageDraw.Draw(img)
    # 背景光晕
    for r in range(520, 0, -40):
        d.ellipse([W/2-r, -r//2, W/2+r, r//2+220], fill=(35,28,72))
    s = seg_at(t); start, end, speaker, txt, act, sub, prog = s
    # 进度平滑
    idx = SEG.index(s)
    prev_p = SEG[idx-1][6] if idx else 0
    p = prev_p + (prog-prev_p) * min(1, (t-start)/max(.1, end-start))
    draw_office(d, t, p)
    pos = [draw_actor(d, i, t, act, speaker) for i in range(4)]
    if speaker >= 0 and txt:
        shown = int((t-start)*14)
        bubble(d, pos[speaker][0], pos[speaker][1], txt, shown)
    # 顶部标题
    if t < 3:
        scale = 1 + .12*math.exp(-t*3)*math.sin(t*10)
        center_text(d, 210, "我雇了4个AI员工", int(96*scale), (255,209,102), stroke=3)
        center_text(d, 330, "他们开会吵起来了", 72, (255,255,255), stroke=3)
    elif t < 26:
        center_text(d, 190, "Agent Office", 64, (255,209,102), serif=True)
        center_text(d, 275, "AI员工办公室", 44, (244,241,255))
    # 输入任务卡
    if 3 <= t < 6:
        d.rounded_rectangle([90, 1220, 990, 1340], 28, fill=(255,255,255))
        typed = TASK[:int((t-3.4)*7)] if t > 3.4 else ""
        d.text((140, 1280), typed + ("▌" if int(t*2) % 2 else ""), font=F(46), fill=(43,33,64), anchor="lm")
        d.rounded_rectangle([790, 1248, 950, 1312], 18, fill=(255,209,102))
        d.text((870, 1281), "派活！", font=F(38), fill=(36,26,0), anchor="mm")
    # 交付卡 + 结尾
    if t >= 26:
        for cx, cy, c, v in CONFETTI:
            yy = ((cy*900 + (t-26)*260*v) % 1100)
            d.rectangle([cx*W, yy, cx*W+16, yy+10], fill=c)
        a = min(1, (t-26)/.6)
        cy = 1330 - (1-a)*80
        d.rounded_rectangle([110, cy-150, 970, cy+190], 36, fill=(255,248,234))
        center_text(d, cy-78, "贪吃蛇小游戏 · 交付啦！", 52, (43,33,64))
        center_text(d, cy+2, "开会 · 分工 · 吵架 · 改 bug · 交付", 38, (90,80,110))
        center_text(d, cy+82, "你只管当老板", 44, (192,57,43))
        center_text(d, 170, "Agent Office", 92, (255,209,102), serif=True, stroke=2)
        center_text(d, 285, "AI员工办公室", 52, (255,255,255))
        center_text(d, 1650, "github.com/jiucheng6/agent-office", 46, (110,231,183))
        center_text(d, 1745, "开源免费 · MIT · 打开就能玩", 42, (244,241,255))
    # 字幕 + 进度条
    if sub and t >= 3:
        center_text(d, 1330, sub, 68, (255,255,255), stroke=4)
    if 3 <= t < 26:
        d.rounded_rectangle([90, 1440, 990, 1472], 16, fill=(255,255,255))
        d.rounded_rectangle([90, 1440, 90+max(34, 900*p), 1472], 16, fill=(110,231,183))
        center_text(d, 1545, f"项目进度 {int(p*100)}%", 40, (200,195,230))
    center_text(d, 1855, "模拟演示 · 无需注册 · 免费", 32, (150,145,190))
    return img

def make_music(path):
    sr = 44100; n = sr*DUR
    notes = [523.25, 659.25, 783.99, 1046.5, 783.99, 659.25, 587.33, 783.99]
    bass = [130.81, 98.0, 110.0, 87.31]
    frames = bytearray()
    for i in range(n):
        tt = i/sr
        step = int(tt*4)              # 0.25s 一步
        f = notes[step % 8] * (2 if step % 16 >= 12 else 1)
        env = math.exp(-(tt*4 % 1)*3)
        v = .20*math.sin(2*math.pi*f*tt)*env + .08*math.sin(2*math.pi*f*2*tt)*env
        v += .16*math.sin(2*math.pi*bass[int(tt//2) % 4]*tt)
        if step % 2 == 0: v += .05*math.sin(2*math.pi*6000*tt)*math.exp(-(tt*4 % 1)*18)
        fade = min(1, tt/.3, (DUR-tt)/1.2)
        s16 = max(-32767, min(32767, int(v*fade*32767)))
        frames += struct.pack("<hh", s16, s16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(bytes(frames))

def main():
    music = os.path.join(HERE, "music.wav"); make_music(music)
    cover = render(19.7)
    d = ImageDraw.Draw(cover)
    d.rectangle([0, 0, W, 430], fill=(23,20,43))
    center_text(d, 150, "我雇了4个AI员工", 104, (255,209,102), stroke=3)
    center_text(d, 290, "他们开会吵起来了", 80, (255,255,255), stroke=3)
    d.rectangle([0, 1180, W, H], fill=(23,20,43))
    center_text(d, 1360, "一句话派活 · 开会分工 · 吵架交付", 54, (255,255,255))
    center_text(d, 1500, "Agent Office · 开源免费", 58, (110,231,183))
    cover.save(os.path.join(HERE, "cover.jpg"), quality=92)
    render(8.8).save(os.path.join(HERE, "shot-meet.jpg"), quality=90)
    render(18.6).save(os.path.join(HERE, "shot-argue.jpg"), quality=90)
    render(27.5).save(os.path.join(HERE, "shot-end.jpg"), quality=90)
    out = os.path.join(HERE, "agent-office-douyin.mp4")
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-", "-i", music, "-c:v", "libx264", "-pix_fmt", "yuv420p",
           "-crf", "19", "-preset", "medium", "-c:a", "aac", "-b:a", "160k",
           "-shortest", "-movflags", "+faststart", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    for fr in range(FPS*DUR):
        proc.stdin.write(render(fr/FPS).tobytes())
        if fr % 150 == 0: print(f"frame {fr}/{FPS*DUR}", flush=True)
    proc.stdin.close(); proc.wait()
    print("done", out)

if __name__ == "__main__":
    main()
