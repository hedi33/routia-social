import glob, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
BG, AMB, WHITE, RED = (4, 6, 8), (255, 170, 0), (255, 255, 255), (255, 51, 51)
WAVDIR = "/tmp/claude-0/-home-claude-routia-social/602ecc21-ec54-584b-83b6-a8f5cd21d0de/scratchpad/a"  # voix Marc (Speko), un WAV par reel
FB = "node_modules/@fontsource/bebas-neue/files/bebas-neue-latin-400-normal.woff"
F8 = "node_modules/@fontsource/barlow/files/barlow-latin-800-normal.woff"
F6 = "node_modules/@fontsource/barlow/files/barlow-latin-600-normal.woff"
w, a, r = WHITE, AMB, RED

# Semaine du 23 au 29/12/2026 (les reels du 16 au 22/12 sont dans l'historique git)
DATES = {"gps": "2026-12-23", "noel": "2026-12-24", "noelpov": "2026-12-25", "h56": "2026-12-26",
 "cabine": "2026-12-27", "neuf": "2026-12-28", "cafe": "2026-12-29"}

# (badge, [(ligne, couleur, taille)], texte parlé = sous-titre)
REELS = {
 "gps": [
  ("LA GALÈRE", [("LE GPS DIT :", w, 170), ("« À DROITE »", a, 230)], "Le GPS te dit : « Tournez à droite. » Sauf que toi, t'es en semi."),
  ("LA GALÈRE", [("RUE ÉTROITE", w, 210), ("VOITURES GARÉES", a, 150)], "Et à droite, c'est une petite rue, avec des voitures garées des deux côtés."),
  ("LA GALÈRE", [("PONT TROP BAS", r, 190), ("ET TU PRIES", w, 170)], "Là, tu avances doucement en espérant qu'il n'y ait pas un pont trop bas."),
  ("À TOI", [("TON PIRE", w, 260), ("DEMI-TOUR ?", a, 230)], "Raconte : c'est quoi ton pire demi-tour en camion ?")],
 "noel": [
  ("T'AS LE DROIT ?", [("ROULER LE", w, 200), ("25 DÉCEMBRE ?", a, 170)], "Veille de Noël. T'as le droit de rouler avec ton poids lourd le 25 décembre ?"),
  ("T'AS LE DROIT ?", [("RÉFLÉCHIS", w, 240), ("BIEN", a, 340)], "Réfléchis bien."),
  ("LA RÉPONSE", [("EN GÉNÉRAL", w, 200), ("NON", r, 420)], "En général, non."),
  ("LA RÈGLE", [("+ DE 7,5 T", a, 290), ("POIDS LOURDS", w, 190)], "Au-dessus de 7,5 tonnes,"),
  ("LA RÈGLE", [("INTERDIT DÈS 22 H", a, 150), ("LA VEILLE", w, 150), ("JUSQU'À 22 H", a, 150), ("LE JOUR FÉRIÉ", w, 150)], "c'est interdit à partir de 22 h la veille, jusqu'à 22 h le jour férié."),
  ("ATTENTION", [("SAUF", w, 220), ("DÉROGATION", a, 200)], "Sauf dérogation."),
  ("À TOI", [("TON NOËL,", w, 250), ("T'ES OÙ ?", a, 260)], "Et toi, ton Noël, t'es où cette année ?")],
 "noelpov": [
  ("POV ROUTIER", [("C'EST NOËL", w, 220), ("T'ES ROUTIER", a, 190)], "POV : c'est Noël, et toi, t'es routier."),
  ("LES AUTRES", [("À TABLE", w, 300), ("EN FAMILLE", a, 230)], "Tout le monde est à table, avec la famille."),
  ("TOI", [("GARÉ", a, 300), ("TON PLAT", w, 220), ("DANS LA CABINE", w, 150)], "Toi, t'es garé sur un parking, avec ton plat dans la cabine."),
  ("MAIS", [("VISIO", a, 330), ("AVEC LES TIENS", w, 150)], "Mais t'as quand même un appel en visio avec tous les tiens."),
  ("À TOI", [("TON NOËL,", w, 250), ("T'ES OÙ ?", a, 260)], "Et toi, ton Noël, t'es où ?"),
  ("JOYEUX NOËL", [("BON NOËL", a, 280), ("AUX COLLÈGUES", w, 170)], "Bon Noël à tous les collègues.")],
 "h56": [
  ("T'AS LE DROIT ?", [("56 H", a, 420), ("2 SEMAINES ?", w, 190)], "56 heures de conduite. T'as le droit de les faire deux semaines de suite ?"),
  ("T'AS LE DROIT ?", [("FAIS LE", w, 240), ("CALCUL", a, 330)], "Fais le calcul."),
  ("LA RÉPONSE", [("NON", r, 480)], "Non."),
  ("LA RÈGLE", [("56 H MAX", a, 330), ("PAR SEMAINE", w, 200)], "56 heures maximum par semaine,"),
  ("LA RÈGLE", [("90 H MAX", a, 330), ("SUR 2 SEMAINES", w, 170), ("DE SUITE", w, 170)], "et 90 heures maximum sur deux semaines de suite."),
  ("À TOI", [("TA SEMAINE,", w, 220), ("ELLE FAIT", w, 220), ("COMBIEN ?", a, 280)], "Et toi, ta semaine, elle se termine à combien d'heures ?")],
 "cabine": [
  ("POV ROUTIER", [("SEUL", w, 330), ("EN CABINE", a, 230)], "Ce que tu dis tout seul dans ta cabine."),
  ("N° 1", [("« VAS-Y,", w, 240), ("PASSE ! »", a, 280)], "« Vas-y, passe ! » Au gars qui ne t'entend pas."),
  ("N° 2", [("« MAIS", w, 240), ("CLIGNOTE ! »", a, 220)], "« Mais clignote ! » Au conducteur devant toi."),
  ("N° 3", [("« ALLEZ,", w, 230), ("PASSE AU VERT ! »", a, 150)], "« Allez, passe au vert ! » Au feu qui est encore rouge."),
  ("N° 4", [("« OUI, OUI,", w, 200), ("J'AI ENTENDU,", w, 170), ("GPS ! »", a, 280)], "« Oui, oui, je t'ai entendu, GPS. »"),
  ("À TOI", [("TA PHRASE", w, 230), ("À TOI ?", a, 300)], "Et toi, c'est quoi la phrase que tu dis tout seul ?")],
 "neuf": [
  ("T'AS LE DROIT ?", [("REPOS DE 9 H,", a, 200), ("4 FOIS ?", w, 330)], "Repos de 9 heures au lieu du repos normal. T'as le droit de le faire quatre fois avant ton repos hebdo ?"),
  ("T'AS LE DROIT ?", [("COMPTE", w, 300), ("BIEN", a, 340)], "Compte bien."),
  ("LA RÉPONSE", [("NON", r, 480)], "Non."),
  ("LA RÈGLE", [("ENTRE 2 REPOS", w, 180), ("HEBDOMADAIRES", a, 150)], "Entre deux repos hebdomadaires,"),
  ("LA RÈGLE", [("REPOS RÉDUIT", w, 180), ("À 9 H", a, 300), ("3 FOIS MAX", w, 200)], "tu peux réduire ton repos journalier à 9 heures trois fois maximum."),
  ("LA RÈGLE", [("PAS", w, 250), ("QUATRE", r, 330)], "Pas quatre."),
  ("À TOI", [("TU Y RECOURS", w, 160), ("SOUVENT ?", a, 280)], "Et toi, tu y recours souvent, au repos réduit ?")],
 "cafe": [
  ("QUESTION IMPORTANTE", [("TON CAFÉ", w, 260), ("DU MATIN ?", a, 220)], "Question importante : ton café du matin, tu le prends où ?"),
  ("N° 1", [("LE THERMOS", a, 240), ("PRÉPARÉ AVANT", w, 130), ("DE PARTIR", w, 130)], "Numéro un, le thermos, préparé avant de partir."),
  ("N° 2", [("LA STATION", a, 240), ("SERVICE", a, 240), ("EN ROUTE", w, 160)], "Numéro deux, le café de la station-service, en route."),
  ("N° 3", [("LA MACHINE", a, 240), ("DU DÉPÔT", a, 240), ("JAMAIS LE MÊME GOÛT", w, 100)], "Numéro trois, la machine du dépôt, qui n'a jamais le même goût deux fois."),
  ("À TOI", [("VOTE EN", w, 220), ("COMMENTAIRE", a, 170), ("1, 2 OU 3 ?", w, 220)], "Allez, vote en commentaire : un, deux ou trois ?")],
}

# Début de chaque scène (s) depuis la transcription Speko (word_timestamps), sans la scène 1
CUTS = {"gps": [6.5, 11.0, 16.0],
 "noel": [5.0, 6.1, 7.5, 9.0, 14.0, 16.6],
 "noelpov": [3.9, 7.0, 11.5, 15.6, 19.2],
 "h56": [4.5, 5.9, 8.3, 10.5, 14.2],
 "cabine": [2.2, 5.6, 8.7, 12.1, 15.8],
 "neuf": [6.7, 8.1, 9.5, 11.7, 17.1, 19.0],
 "cafe": [4.3, 7.8, 11.0, 14.9]}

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
    scenes = REELS[name]
    wav = f"{WAVDIR}/{name}.wav"
    cuts = [0.0] + CUTS[name] + [boundaries(wav, [s[2] for s in scenes])[-1]]
    assert len(cuts) == len(scenes) + 1
    big = [scene_layer(s[0], s[1]) for s in scenes]; subs = [sub_layer(s[2]) for s in scenes]
    total = cuts[-1]
    p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", wav, "-af", "loudnorm=I=-15:TP=-1.5,apad", "-shortest", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-ar", "48000", "-b:a", "128k", "-movflags", "+faststart", "-t", f"{total:.2f}", f"reels/{DATES[name]}.mp4"], stdin=subprocess.PIPE)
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
