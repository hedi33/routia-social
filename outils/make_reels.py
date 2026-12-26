import glob, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
BG, AMB, WHITE, RED = (4, 6, 8), (255, 170, 0), (255, 255, 255), (255, 51, 51)
WAVDIR = "/tmp/claude-0/-home-claude-routia-social/f6bce4a7-3091-551f-ab0c-4e6c0de390a2/scratchpad/a"  # voix Marc (Speko), un WAV par reel
FB = "node_modules/@fontsource/bebas-neue/files/bebas-neue-latin-400-normal.woff"
F8 = "node_modules/@fontsource/barlow/files/barlow-latin-800-normal.woff"
F6 = "node_modules/@fontsource/barlow/files/barlow-latin-600-normal.woff"
w, a, r = WHITE, AMB, RED

# Semaine du 30/12/2026 au 05/01/2027 (les reels précédents sont dans l'historique git)
DATES = {"aire": "2026-12-30", "reveillon": "2026-12-31", "voeux": "2027-01-01", "split": "2027-01-02",
 "quai": "2027-01-03", "hebdo": "2027-01-04", "givre": "2027-01-05"}

# (badge, [(ligne, couleur, taille)], texte parlé = sous-titre)
REELS = {
 "aire": [
  ("LA GALÈRE", [("AIRE DE REPOS", w, 190), ("COMPLÈTE", a, 230)], "Tu arrives sur l'aire de repos. Complète."),
  ("LA GALÈRE", [("CAMIONS EN", w, 200), ("DOUBLE FILE", a, 220)], "Des camions garés en double file, jusque sur la bretelle."),
  ("LA GALÈRE", [("TU TOURNES,", w, 230), ("TU TOURNES...", a, 220)], "Alors tu tournes, tu tournes, en espérant qu'un collègue démarre."),
  ("À TOI", [("TA PIRE AIRE", w, 220), ("POUR UNE PLACE ?", a, 160)], "Dis-moi : c'est laquelle, ta pire aire pour trouver une place ?")],
 "reveillon": [
  ("POV ROUTIER", [("31 DÉCEMBRE", w, 220), ("T'ES EN ROUTE", a, 190)], "POV : c'est le trente-et-un décembre, et toi, t'es en route."),
  ("LES AUTRES", [("APÉRO", a, 330), ("CHAMPAGNE", w, 230)], "Les autres préparent l'apéro, et le champagne."),
  ("TOI", [("THERMOS", a, 300), ("ET RADIO", w, 260)], "Toi, t'as ton thermos, et ta radio."),
  ("MINUIT", [("MINUIT", a, 330), ("MESSAGE AUX TIENS", w, 130)], "Et à minuit, tu envoies un message à tous les tiens."),
  ("À TOI", [("TON RÉVEILLON,", w, 170), ("T'ES OÙ ?", a, 280)], "Et toi, ton réveillon, t'es où cette année ?")],
 "voeux": [
  ("BONNE ANNÉE", [("BONNE", w, 280), ("ANNÉE 2027", a, 230)], "Bonne année à tous les routiers."),
  ("À TOI DE RÉPONDRE", [("UN SEUL VŒU", w, 210), ("CÔTÉ BOULOT", a, 200)], "Un seul vœu pour cette année, côté boulot."),
  ("N° 1", [("MOINS", a, 240), ("D'ATTENTE", a, 240), ("AU QUAI", w, 200)], "Numéro un, moins d'attente au quai."),
  ("N° 2", [("DES PARKINGS", a, 220), ("AVEC DE", w, 170), ("LA PLACE", w, 200)], "Numéro deux, des parkings avec de la place."),
  ("N° 3", [("DES TRAJETS", a, 220), ("SANS BOUCHON", w, 200)], "Numéro trois, des trajets sans bouchon."),
  ("À TOI", [("VOTE EN", w, 220), ("COMMENTAIRE", a, 170), ("1, 2 OU 3 ?", w, 220)], "Vote en commentaire : un, deux ou trois ?")],
 "split": [
  ("T'AS LE DROIT ?", [("REPOS DE 11 H", a, 200), ("EN DEUX FOIS ?", w, 190)], "Ton repos de onze heures. T'as le droit de le couper en deux ?"),
  ("T'AS LE DROIT ?", [("RÉFLÉCHIS", w, 240), ("BIEN", a, 340)], "Réfléchis bien."),
  ("LA RÉPONSE", [("OUI", a, 480)], "Oui."),
  ("LA RÈGLE", [("3 H D'AFFILÉE", a, 190), ("PUIS", w, 200), ("9 H D'AFFILÉE", a, 190)], "Une première partie d'au moins trois heures d'affilée, puis une deuxième d'au moins neuf heures d'affilée."),
  ("ATTENTION", [("AU TOTAL :", w, 200), ("12 H", r, 420), ("PAS 11", w, 200)], "Mais au total, ça fait douze heures, pas onze."),
  ("À TOI", [("TU FAIS", w, 230), ("COMMENT ?", a, 280)], "Et toi, tu fais comment, d'habitude ?")],
 "quai": [
  ("TU L'AS ENTENDU", [("AU QUAI :", w, 200), ("« PRÊT DANS", a, 190), ("10 MINUTES »", a, 190)], "Au quai, tu l'as forcément entendu : « Ça sera prêt dans dix minutes. »"),
  ("EN VRAI", [("10 MINUTES", a, 260), ("EN VRAI", w, 260)], "Dix minutes, en vrai."),
  ("UNE HEURE APRÈS", [("1 H", a, 400), ("PLUS TARD", w, 220), ("T'ES TOUJOURS LÀ", w, 120)], "Une heure plus tard, t'es toujours là."),
  ("LA SUITE", [("« REVENEZ", w, 220), ("DEMAIN MATIN »", a, 170)], "Et la suite, c'est : « Revenez demain matin. »"),
  ("À TOI", [("TA PLUS LONGUE", w, 170), ("ATTENTE ?", a, 280)], "Raconte : ta plus longue attente au quai, c'était combien d'heures ?")],
 "hebdo": [
  ("T'AS LE DROIT ?", [("REPOS HEBDO", w, 210), ("RÉDUIT À 24 H ?", a, 170)], "Ton repos hebdomadaire : t'as le droit de le réduire à vingt-quatre heures ?"),
  ("T'AS LE DROIT ?", [("RÉFLÉCHIS", w, 240), ("BIEN", a, 340)], "Réfléchis bien."),
  ("LA RÉPONSE", [("OUI,", a, 380), ("MAIS PAS", w, 190), ("TOUT LE TEMPS", w, 150)], "Oui, mais pas tout le temps."),
  ("LA RÈGLE", [("NORMAL :", w, 220), ("45 H", a, 420)], "Le repos normal, c'est quarante-cinq heures."),
  ("LA RÈGLE", [("RÉDUIT :", w, 220), ("24 H MINI", a, 300)], "Le repos réduit, vingt-quatre heures minimum."),
  ("LA RÈGLE", [("SUR 2 SEMAINES", w, 160), ("AU MOINS 1", a, 220), ("REPOS NORMAL", w, 160)], "Mais sur deux semaines de suite, il te faut au moins un repos normal."),
  ("ATTENTION", [("CE QUI MANQUE", w, 200), ("SE RÉCUPÈRE", a, 200)], "Et ce que t'as perdu, tu dois le récupérer."),
  ("À TOI", [("TON REPOS HEBDO,", w, 170), ("ÇA FAIT", w, 220), ("COMBIEN ?", a, 280)], "Et toi, ton repos hebdo, il fait combien d'heures ?")],
 "givre": [
  ("POV ROUTIER", [("6 H DU MATIN", w, 210), ("-5 °C", a, 400)], "POV : six heures du matin, il fait moins cinq."),
  ("TOI", [("PARE-BRISE", a, 240), ("GELÉ", w, 360)], "Le pare-brise est complètement gelé."),
  ("TOI", [("TU GRATTES...", w, 230), ("TU REGRATTES", a, 220)], "Tu grattes, et dix secondes plus tard, tu regrattes."),
  ("LE CHAUFFAGE", [("MET UNE", w, 220), ("ÉTERNITÉ", a, 270), ("À DÉMARRER", w, 190)], "Le chauffage, lui, met une éternité à démarrer."),
  ("À TOI", [("TON ASTUCE", w, 230), ("CONTRE LE GEL ?", a, 170)], "Et toi, c'est quoi ton astuce contre le gel ?")],
}

# Début de chaque scène (s) depuis la transcription Speko (word_timestamps), sans la scène 1
CUTS = {"aire": [3.9, 8.0, 12.6],
 "reveillon": [5.7, 9.0, 12.5, 16.2],
 "voeux": [2.5, 6.6, 9.6, 12.6, 16.4],
 "split": [4.9, 6.7, 7.9, 14.9, 18.3],
 "quai": [4.7, 7.3, 11.0, 15.7],
 "hebdo": [4.5, 5.9, 7.9, 10.6, 13.2, 17.3, 20.1],
 "givre": [3.8, 7.3, 10.5, 14.9]}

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
