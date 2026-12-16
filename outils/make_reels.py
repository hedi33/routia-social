import glob, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
BG, AMB, WHITE, RED = (4, 6, 8), (255, 170, 0), (255, 255, 255), (255, 51, 51)
BLOB = "/tmp/claude-tool-results/2c0401ff-bc72-5777-9646-a1c0c0c45e13/mcp-Speko-blob-*-%s.wav"
FB = "node_modules/@fontsource/bebas-neue/files/bebas-neue-latin-400-normal.woff"
F8 = "node_modules/@fontsource/barlow/files/barlow-latin-800-normal.woff"
F6 = "node_modules/@fontsource/barlow/files/barlow-latin-600-normal.woff"
w, a, r = WHITE, AMB, RED

# (badge, [(big lines, colour, size)], spoken paragraph used as subtitle)
REELS = {
 "quai": ("9fc95a2b", [
  ("LA GALÈRE", [("À QUAI", w, 260), ("ET T'ATTENDS", a, 170)], "T'es à quai. T'attends. Et là, on te dit : « Le cariste est en pause, tu peux décharger toi-même ? »"),
  ("LA GALÈRE", [("TES HEURES", w, 210), ("SONT DÉJÀ LÀ", a, 160)], "Toi, t'as déjà tes heures dans les pattes."),
  ("LA GALÈRE", [("TU DIS NON ?", w, 190), ("PAS ARRANGEANT", r, 150)], "Et si tu dis non, c'est toi le mec pas arrangeant."),
  ("À TOI", [("TU FAIS", w, 260), ("QUOI ?", a, 300)], "Sois honnête : tu fais quoi dans ce cas-là ?")]),
 "pause": ("dc08d3f0", [
  ("T'AS LE DROIT ?", [("30 MIN", a, 290), ("PUIS 15 ?", w, 270)], "Quarante-cinq minutes de pause. T'as le droit de faire trente, puis quinze ?"),
  ("T'AS LE DROIT ?", [("RÉPONDS", w, 250), ("AVANT LA FIN", a, 170)], "Réponds avant la fin."),
  ("LA RÉPONSE", [("NON", r, 480)], "Eh bah non."),
  ("LA RÈGLE", [("15 D'ABORD", a, 220), ("30 ENSUITE", w, 220)], "Si tu la coupes, c'est quinze d'abord, et trente ensuite. Jamais l'inverse."),
  ("À TOI", [("DÉJÀ FAIT", w, 220), ("AVOIR ?", a, 270)], "Allez, sois honnête : tu t'es déjà fait avoir ?")]),
 "phrases": ("6547ccad", [
  ("TU L'AS ENTENDU", [("LES PHRASES", w, 200), ("DE ROUTIER", a, 210)], "Les phrases que t'as forcément entendues quand t'es routier."),
  ("N° 1", [("« T'EN AS POUR", w, 160), ("5 MINUTES »", a, 210)], "« T'en as pour cinq minutes. » Trois heures après, t'es toujours là."),
  ("N° 2", [("« T'ES EN AVANCE,", w, 135), ("REVIENS PLUS TARD »", a, 125)], "« T'es en avance, reviens cet après-midi. »"),
  ("N° 3", [("« T'ES EN", w, 220), ("RETARD… »", r, 230)], "« T'es en retard, on va voir si on te prend. »"),
  ("N° 4", [("« C'EST PAS", w, 200), ("MOI ! »", a, 280)], "« C'est pas moi qui ai passé la commande. »"),
  ("À TOI", [("LAQUELLE", w, 250), ("T'ÉNERVE ?", a, 210)], "Laquelle tu peux plus entendre ?")]),
 "famille": ("b61c845d", [
  ("POV ROUTIER", [("TA FAMILLE", w, 220), ("VS LA RÉALITÉ", a, 165)], "Ce que ta famille croit que tu fais, et la réalité."),
  ("ILS CROIENT", [("LA FRANCE", w, 230)], "Ils croient : tu visites la France."),
  ("LA RÉALITÉ", [("LES ZONES", a, 230), ("INDUSTRIELLES", a, 160)], "La réalité : tu visites des zones industrielles."),
  ("ILS CROIENT", [("TU DORS", w, 260), ("TRANQUILLE", w, 210)], "Ils croient : tu dors tranquille."),
  ("LA RÉALITÉ", [("LE FRIGO", a, 260), ("D'À CÔTÉ", a, 260)], "La réalité : le frigo d'à côté tourne toute la nuit."),
  ("ILS CROIENT", [("AU RESTO", w, 260)], "Ils croient : tu manges au resto."),
  ("LA RÉALITÉ", [("SANDWICH", a, 270), ("À L'ARRÊT", a, 220)], "La réalité : sandwich sur le volant, à l'arrêt."),
  ("À TOI", [("ILS CROIENT", w, 200), ("QUOI ?", a, 310)], "Toi, ils croient quoi ?")]),
 "carte": ("1f3f1049", [
  ("LA GALÈRE", [("CARTE CHRONO", w, 180), ("PERDUE ?", r, 260)], "Carte conducteur perdue, à quatre cents bornes du dépôt. Tu fais quoi ?"),
  ("ÉTAPE 1", [("DÉCLARE", a, 270), ("VOL = POLICE", w, 170)], "Tu déclares la perte, et en cas de vol, tu préviens la police."),
  ("ÉTAPE 2", [("NOUVELLE CARTE", w, 150), ("SOUS 7 JOURS", a, 185)], "Tu demandes une nouvelle carte sous sept jours."),
  ("ÉTAPE 3", [("15 JOURS", a, 300), ("MAXIMUM SANS", w, 160)], "Tu peux rouler quinze jours maximum sans elle."),
  ("ÉTAPE 4", [("TICKET DÉPART", w, 165), ("ET ARRIVÉE", a, 200), ("NOM + SIGNATURE", w, 130)], "Et tu sors un ticket au départ et à l'arrivée, avec ton nom et ta signature."),
  ("À GARDER", [("GARDE CETTE", w, 200), ("VIDÉO", a, 330)], "Garde cette vidéo, on sait jamais.")]),
 "cabine": ("33af4927", [
  ("T'AS LE DROIT ?", [("45 H", a, 420), ("EN CABINE ?", w, 190)], "Ton repos de quarante-cinq heures. T'as le droit de le passer en cabine ?"),
  ("T'AS LE DROIT ?", [("RÉFLÉCHIS", w, 240), ("BIEN", a, 340)], "Réfléchis bien."),
  ("LA RÉPONSE", [("NON", r, 480)], "Non."),
  ("LA RÈGLE", [("REPOS NORMAL", w, 180), ("45 H ET PLUS", a, 190), ("PAS DANS LE CAMION", w, 120)], "Le repos hebdo normal, quarante-cinq heures ou plus, ça se prend pas dans le camion."),
  ("À TOI", [("L'HÔTEL,", w, 260), ("ON TE LE PAYE ?", a, 150)], "Et toi, on te le paye, l'hôtel ?")]),
 "dixheures": ("06b98b84", [
  ("T'AS LE DROIT ?", [("10 H", a, 420), ("3 FOIS ?", w, 250)], "Dix heures de conduite. T'as le droit de le faire trois fois dans la semaine ?"),
  ("T'AS LE DROIT ?", [("T'EN PENSES", w, 210), ("QUOI ?", a, 310)], "Alors, t'en penses quoi ?"),
  ("LA RÉPONSE", [("NON", r, 480)], "Non."),
  ("LA RÈGLE", [("9 H PAR JOUR", w, 190), ("10 H : 2 FOIS", a, 190), ("PAR SEMAINE", w, 160)], "Neuf heures par jour, et dix heures deux fois par semaine. Pas trois."),
  ("À TOI", [("TU LES GARDES", w, 170), ("POUR QUAND ?", a, 180)], "Et toi, tu les gardes pour quel jour, tes dix heures ?")]),
}

CUTS = {"quai":[7.05,10.0,13.1], "pause":[5.05,7.55,9.05,15.55], "phrases":[4.6,11.75,15.05,18.35,21.25],
 "famille":[3.45,6.65,11.35,14.45,18.55,21.35,25.85], "carte":[3.85,7.35,9.55,12.05,16.15], "cabine":[4.05,5.05,5.95,10.35],
 "dixheures":[7.65,9.45,10.55,16.15]}

def font(p, s): return ImageFont.truetype(p, s)

def fit(text, path, size, maxw=900):
    while font(path, size).getlength(text) > maxw: size -= 4
    return font(path, size)

def scene_layer(badge, lines):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = font(F8, 48); tw = f.getlength(badge)
    d.rounded_rectangle([W/2-tw/2-40, 300, W/2+tw/2+40, 390], 45, fill=AMB)
    d.text((W/2, 345), badge, font=f, fill=BG, anchor="mm")
    fonts = [fit(t, FB, s) for t, _, s in lines]
    hs = [int(x.size * .92) for x in fonts]
    y = 830 - sum(hs) // 2
    for (t, c, _), fo, h in zip(lines, fonts, hs):
        d.text((W/2, y + h/2), t, font=fo, fill=c, anchor="mm"); y += h
    return np.array(im)

def sub_layer(text):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    f = font(F6, 46); out = [""]
    for word in text.split():
        t = (out[-1] + " " + word).strip()
        if f.getlength(t) <= 860 or word in ("?", "!", ":", "»"): out[-1] = t
        else: out.append(word)
    y = 1270
    for line in out:
        d.text((W/2, y), line, font=f, fill=WHITE, anchor="mm", stroke_width=5, stroke_fill=BG); y += 62
    return np.array(im)

def over(dst, layer, scale=1.0, alpha=1.0):
    if scale != 1.0:
        M = np.float32([[scale, 0, W/2*(1-scale)], [0, scale, 830*(1-scale)]])
        layer = cv2.warpAffine(layer, M, (W, H), flags=cv2.INTER_LINEAR)
    x, y, ww, hh = cv2.boundingRect(layer[:, :, 3])
    if not ww: return
    s = layer[y:y+hh, x:x+ww]; d = dst[y:y+hh, x:x+ww]
    al = (s[:, :, 3:4].astype(np.uint16) * int(alpha*256)) >> 8
    d[:] = ((s[:, :, :3].astype(np.uint16)*al + d.astype(np.uint16)*(255-al)) // 255).astype(np.uint8)

def boundaries(wav, paras):
    log = subprocess.run(["ffmpeg", "-i", wav, "-af", "silencedetect=n=-35dB:d=0.18", "-f", "null", "-"], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", log)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    dur = float(subprocess.run(["ffprobe", "-v", "0", "-show_entries", "format=duration", "-of", "csv=p=0", wav], capture_output=True, text=True).stdout)
    sil = [((s+e)/2, e-s) for s, e in zip(st, en) if s > .2 and e < dur - .2]
    n = [len(p) for p in paras]; cuts = [0.0]; total = sum(n)
    for i in range(1, len(paras)):
        guess = dur * sum(n[:i]) / total
        cand = [(abs(m-guess) - 1.5*l, m) for m, l in sil if m > cuts[-1] + .4]
        cuts.append(min(cand)[1] if cand else guess)
    return cuts + [dur + .8]

base = np.zeros((H, W, 3), np.uint8); base[:] = BG
noise = np.random.default_rng(1).integers(0, 9, (H, W, 1), np.uint8)
base = cv2.add(base, np.repeat(noise, 3, axis=2))

for name in (sys.argv[1:] or REELS):
    wid, scenes = REELS[name]
    wav = glob.glob(BLOB % wid)[0]
    cuts = [0.0] + CUTS[name] + [boundaries(wav, [s[2] for s in scenes])[-1]]
    assert len(cuts) == len(scenes) + 1
    big = [scene_layer(s[0], s[1]) for s in scenes]; subs = [sub_layer(s[2]) for s in scenes]
    total = cuts[-1]
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", wav, "-af", "loudnorm=I=-15:TP=-1.5,apad", "-shortest", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-b:a", "128k", "-movflags", "+faststart", "-t", f"{total:.2f}", f"reel-{name}.mp4"], stdin=subprocess.PIPE)
    k = 0
    for i in range(int(total*FPS)):
        t = i / FPS
        while t >= cuts[k+1]: k += 1
        local = t - cuts[k]
        fr = base.copy()
        off = int(t*260) % 160
        for x in (38, W-50):
            for y in range(-160 + off, H, 160):
                fr[max(y, 0):max(y+90, 0), x:x+12] = AMB
        pop = 1.18 - .18*min(local/.18, 1) if local < .18 else 1 + .012*local
        over(fr, big[k], pop)
        over(fr, subs[k])
        if t > total - 1.2:
            im = Image.fromarray(fr); d = ImageDraw.Draw(im); f = font(FB, 90)
            x = W/2 - f.getlength("ROUTIA")/2
            d.text((x, 1520), "ROUT", font=f, fill=WHITE); d.text((x + f.getlength("ROUT"), 1520), "IA", font=f, fill=AMB)
            fr = np.array(im)
        p.stdin.write(fr.tobytes())
    p.stdin.close(); p.wait()
    print(name, round(total, 1), [round(c, 1) for c in cuts])
