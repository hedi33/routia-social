import glob, os, re, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
BG, AMB, WHITE, RED = (4, 6, 8), (255, 170, 0), (255, 255, 255), (255, 51, 51)
WAVDIR = os.environ.get("ROUTIA_WAVDIR", "/tmp/claude-0/-home-claude-routia-social/4c8987f0-a257-5fc6-9e66-01c238b0b86d/scratchpad/a")  # voix Marc (Speko), un WAV par reel
FB = "node_modules/@fontsource/bebas-neue/files/bebas-neue-latin-400-normal.woff"
F8 = "node_modules/@fontsource/barlow/files/barlow-latin-800-normal.woff"
F6 = "node_modules/@fontsource/barlow/files/barlow-latin-600-normal.woff"
w, a, r = WHITE, AMB, RED

# Semaine du 06/01/2027 au 12/01/2027 (les reels précédents sont dans l'historique git)
DATES = {"ferry": "2027-01-06", "ville": "2027-01-07", "avance": "2027-01-08", "lit": "2027-01-09",
 "equipage": "2027-01-10", "repas": "2027-01-11", "plein": "2027-01-12"}

# (badge, [(ligne, couleur, taille)], texte parlé = sous-titre)
REELS = {
 "ferry": [
  ("T'AS LE DROIT ?", [("REPOS INTERROMPU", w, 170), ("SUR LE FERRY ?", a, 190)], "Tu prends le ferry avec ton camion. T'as le droit d'interrompre ton repos ?"),
  ("T'AS LE DROIT ?", [("RÉFLÉCHIS", w, 240), ("BIEN", a, 340)], "Réfléchis bien."),
  ("LA RÉPONSE", [("OUI", a, 480), ("REPOS JOURNALIER", w, 130), ("NORMAL", w, 130)], "Oui, pour un repos journalier normal."),
  ("LA RÈGLE", [("2 INTERRUPTIONS", a, 170), ("MAXIMUM", w, 230)], "Deux interruptions au maximum."),
  ("LA RÈGLE", [("1 H", a, 420), ("AU TOTAL", w, 220)], "Et une heure au total, pas plus."),
  ("ATTENTION", [("IL TE FAUT", w, 200), ("UNE COUCHETTE", a, 170), ("OU UNE CABINE", w, 150)], "Et il te faut une couchette ou une cabine."),
  ("À TOI", [("TA PLUS LONGUE", w, 170), ("TRAVERSÉE ?", a, 280)], "Et toi, ta plus longue traversée en ferry, c'était où ?")],
 "ville": [
  ("LA GALÈRE", [("LIVRAISON EN", w, 190), ("CENTRE-VILLE", a, 210)], "Livraison en centre-ville, dans une petite rue."),
  ("LA GALÈRE", [("CAMIONNETTE", a, 200), ("EN DOUBLE FILE", w, 180), ("JUSTE DEVANT", w, 170)], "Et une camionnette garée en double file, juste devant toi."),
  ("TOI", [("TU ATTENDS", w, 250), ("TU RESPIRES", a, 250)], "Tu attends, tu respires, et tu regardes l'heure passer."),
  ("LE PIRE", [("LE CHAUFFEUR", w, 200), ("REVIENT ENFIN", a, 190)], "Et le chauffeur revient enfin, comme si de rien n'était."),
  ("À TOI", [("TA PIRE VILLE", w, 220), ("POUR LIVRER ?", a, 200)], "Et toi, c'est quelle ville, ta pire pour livrer ?")],
 "avance": [
  ("TU L'AS ENTENDU", [("« T'ES EN AVANCE,", w, 160), ("REVIENS PLUS", a, 190), ("TARD »", a, 190)], "Tu arrives à l'heure, et on te dit : « T'es en avance, reviens plus tard. »"),
  ("EN VRAI", [("TU ROULES POUR", w, 190), ("ÊTRE À L'HEURE", a, 190)], "Tu roules pour être à l'heure, et c'est encore trop tôt."),
  ("LE LENDEMAIN", [("UN PEU APRÈS :", w, 190), ("« T'ES EN", a, 200), ("RETARD ! »", a, 240)], "Le lendemain, tu arrives un peu après, et là : « T'es en retard ! »"),
  ("À TOI", [("PLUTÔT EN AVANCE", w, 170), ("OU EN RETARD ?", a, 180)], "Et toi, t'es plutôt en avance, ou en retard ?")],
 "lit": [
  ("POV ROUTIER", [("VENDREDI SOIR", w, 200), ("TU RENTRES", a, 240)], "POV : vendredi soir, tu rentres enfin chez toi."),
  ("TOI", [("UNE VRAIE", w, 230), ("DOUCHE", a, 330), ("CHEZ TOI", w, 200)], "D'abord, une vraie douche, chez toi."),
  ("TOI", [("TON VRAI LIT", a, 250), ("PAS LA COUCHETTE", w, 150)], "Ensuite, ton vrai lit, pas la couchette."),
  ("LE LENDEMAIN", [("6 H DU MATIN", a, 230), ("TU TE RÉVEILLES", w, 190), ("QUAND MÊME", w, 190)], "Et le lendemain, six heures du matin, tu te réveilles quand même."),
  ("À TOI", [("TON PREMIER", w, 230), ("RÉFLEXE", a, 300), ("EN RENTRANT ?", w, 190)], "Et toi, c'est quoi ton premier réflexe en rentrant ?")],
 "equipage": [
  ("T'AS LE DROIT ?", [("DOUBLE ÉQUIPAGE :", w, 160), ("REPOS DE 9 H ?", a, 200)], "Tu roules en double équipage. T'as le droit à un repos de neuf heures, au lieu de onze ?"),
  ("T'AS LE DROIT ?", [("RÉFLÉCHIS", w, 240), ("BIEN", a, 340)], "Réfléchis bien."),
  ("LA RÉPONSE", [("OUI", a, 480)], "Oui."),
  ("LA RÈGLE", [("CHAQUE CONDUCTEUR", w, 150), ("9 H MINI", a, 300), ("DE REPOS", w, 220)], "Chaque conducteur doit prendre au moins neuf heures de repos."),
  ("LA RÈGLE", [("DANS LES 30 H", a, 230), ("APRÈS TON REPOS", w, 170), ("PRÉCÉDENT", w, 170)], "À prendre dans les trente heures après son repos précédent."),
  ("À TOI", [("T'AS DÉJÀ ROULÉ", w, 190), ("EN DOUBLE ?", a, 280)], "Et toi, t'as déjà roulé en double équipage ?")],
 "repas": [
  ("À TOI DE RÉPONDRE", [("TON REPAS", w, 230), ("DE MIDI", a, 280), ("TU MANGES QUOI ?", w, 150)], "Ton repas de midi sur la route. Tu manges quoi ?"),
  ("N° 1", [("LA GAMELLE", a, 240), ("DE LA MAISON", w, 200)], "Numéro un, la gamelle préparée à la maison."),
  ("N° 2", [("LE RESTO", a, 260), ("ROUTIER", w, 260)], "Numéro deux, le resto routier."),
  ("N° 3", [("LE SANDWICH", a, 230), ("DE LA STATION", w, 200)], "Numéro trois, le sandwich de la station."),
  ("À TOI", [("VOTE EN", w, 220), ("COMMENTAIRE", a, 170), ("1, 2 OU 3 ?", w, 220)], "Vote en commentaire : un, deux ou trois ?")],
 "plein": [
  ("POV ROUTIER", [("TU FAIS", w, 240), ("LE PLEIN", a, 300)], "POV : tu fais le plein du camion."),
  ("TOI", [("LE COMPTEUR", a, 230), ("TOURNE, TOURNE,", w, 190), ("TOURNE...", w, 260)], "Le compteur de la pompe tourne, et tourne, et tourne."),
  ("TOI", [("TU REGARDES", w, 230), ("AILLEURS", a, 300)], "Tu regardes ailleurs, pour pas voir le montant."),
  ("À TOI", [("TU REGARDES", w, 220), ("LE COMPTEUR ?", a, 190), ("OU AILLEURS ?", w, 190)], "Et toi, tu regardes le compteur, ou tu regardes ailleurs ?")],
}

# Début de chaque scène (s) depuis la transcription Speko (word_timestamps), sans la scène 1
CUTS = {"ferry": [3.7, 5.0, 7.0, 9.1, 12.4, 15.9],
 "ville": [3.6, 7.8, 12.6, 16.5],
 "avance": [6.1, 10.1, 15.1],
 "lit": [5.5, 8.8, 11.4, 15.7],
 "equipage": [6.1, 7.4, 8.5, 13.9, 18.1],
 "repas": [5.7, 9.8, 12.9, 16.2],
 "plein": [2.3, 7.8, 11.0]}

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
