#!/usr/bin/env python3
"""MakerHex örneklerini derler ve sitenin indirdiği firmware paketini hazırlar.

  derle.py derle   --kart esp32 --lib _lib/MakerHex --out out
  derle.py paketle --lib _lib/MakerHex --bin out --dist dist

Kaynak katalog: katalog/katalog.json (files alanı boş). Paketleme, derlenen dosyaların
yolunu ve SHA-256 değerini files alanına yazar. Site (scripts/fetch-firmware.sh) bu
paketi indirip frontend/public/firmware/ altına koyar.
"""
import argparse, glob, hashlib, json, os, shutil, subprocess, sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KARTLAR = {
    "esp32":   {"fqbn": "esp32:esp32:esp32:PartitionScheme=min_spiffs", "uzanti": "bin", "desen": "*.ino.merged.bin"},
    "esp32c3": {"fqbn": "esp32:esp32:esp32c3:CDCOnBoot=cdc,PartitionScheme=min_spiffs", "uzanti": "bin", "desen": "*.ino.merged.bin"},
    "esp8266": {"fqbn": "esp8266:esp8266:nodemcuv2", "uzanti": "bin", "desen": "*.ino.bin"},
    # Deneme kartı: katalogda "beta.boards" içinde; site yalnız deneme modunda gösterir.
    "esp32s3": {"fqbn": "esp32:esp32:esp32s3:FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB", "uzanti": "bin", "desen": "*.ino.merged.bin"},
    "rp2350":  {"fqbn": "rp2040:rp2040:rpipico2w", "uzanti": "uf2", "desen": "*.ino.uf2"},
}


def kirp_ve_yaz(kaynak, hedef):
    """Birleşik ESP32 görüntüsü flash boyutuna (4 MB) 0xFF ile doldurulmuş gelir.
    Sondaki boş kısım kırpılır (4 KB sınırına yuvarlanır): indirme ve yazma 3 kat kısalır.
    Kırpılan bölge yalnız boş dosya sistemi alanıdır; uygulama, bölüm tablosu ve önyükleyici aynen kalır."""
    with open(kaynak, "rb") as f:
        veri = f.read()
    uzunluk = len(veri.rstrip(b"\xff"))
    uzunluk = min(len(veri), (uzunluk + 4095) // 4096 * 4096)
    with open(hedef, "wb") as f:
        f.write(veri[:uzunluk])


def katalog_oku():
    with open(os.path.join(KOK, "katalog", "katalog.json"), encoding="utf-8") as f:
        return json.load(f)


def kart_var(ex, kart):
    return kart in ex.get("boards", []) or kart in (ex.get("beta") or {}).get("boards", [])


def derlenecekler(katalog, kart):
    for ex in katalog["examples"]:
        if ex.get("custom") or not ex.get("arduino") or not kart_var(ex, kart):
            continue
        yield ex


def derle(args):
    k = KARTLAR[args.kart]
    katalog = katalog_oku()
    cikis = os.path.join(args.out, args.kart)
    os.makedirs(cikis, exist_ok=True)
    hatalar, rapor = [], []
    for ex in derlenecekler(katalog, args.kart):
        taslak = os.path.join(args.lib, "examples", ex["arduino"]["example"])
        gecici = os.path.join(args.out, "_tmp", args.kart, ex["id"])
        os.makedirs(gecici, exist_ok=True)
        komut = ["arduino-cli", "compile", "--fqbn", k["fqbn"], "--library", args.lib,
                 "--output-dir", gecici, "--warnings", "default", taslak]
        sonuc = subprocess.run(komut, capture_output=True, text=True)
        if sonuc.returncode != 0:
            hatalar.append(ex["id"])
            print(f"HATA {ex['id']}\n{sonuc.stdout[-3000:]}\n{sonuc.stderr[-3000:]}", flush=True)
            continue
        bulunan = glob.glob(os.path.join(gecici, k["desen"]))
        if not bulunan:
            hatalar.append(ex["id"])
            print(f"HATA {ex['id']}: {k['desen']} üretilmedi: {os.listdir(gecici)}", flush=True)
            continue
        hedef = os.path.join(cikis, f"{ex['id']}.{k['uzanti']}")
        if bulunan[0].endswith(".merged.bin"):
            kirp_ve_yaz(bulunan[0], hedef)
        else:
            shutil.copyfile(bulunan[0], hedef)
        boyut = next((s for s in sonuc.stdout.splitlines() if "Sketch uses" in s), "")
        rapor.append(f"{ex['id']}\t{os.path.getsize(hedef)}\t{boyut.strip()}")
        print(f"OK   {ex['id']}  {boyut.strip()}", flush=True)
    shutil.rmtree(os.path.join(args.out, "_tmp"), ignore_errors=True)
    with open(os.path.join(cikis, "rapor.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(rapor) + "\n")
    if hatalar:
        print(f"\n{args.kart}: {len(hatalar)} örnek derlenemedi: {', '.join(hatalar)}", file=sys.stderr)
        sys.exit(1)


def sha256(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for parca in iter(lambda: f.read(65536), b""):
            h.update(parca)
    return h.hexdigest()


def paketle(args):
    katalog = katalog_oku()
    hedef = os.path.join(args.dist, "firmware")
    shutil.rmtree(args.dist, ignore_errors=True)
    for alt in ("kapak", "sema"):
        shutil.copytree(os.path.join(KOK, "katalog", alt), os.path.join(hedef, alt))
    os.makedirs(os.path.join(hedef, "kod"), exist_ok=True)
    eksik = []
    for ex in katalog["examples"]:
        ornek = (ex.get("arduino") or {}).get("example")
        if ornek:
            ino = os.path.join(args.lib, "examples", ornek, f"{ornek}.ino")
            if os.path.isfile(ino):
                shutil.copyfile(ino, os.path.join(hedef, "kod", f"{ex['id']}.ino"))
            else:
                eksik.append(f"kod: {ornek}")
        dosyalar = {}
        if not ex.get("custom"):
            for kart, k in KARTLAR.items():
                if not kart_var(ex, kart):
                    continue
                kaynak = os.path.join(args.bin, kart, f"{ex['id']}.{k['uzanti']}")
                if not os.path.isfile(kaynak):
                    eksik.append(f"{kart}/{ex['id']}")
                    continue
                yol = f"bin/{kart}/{ex['id']}.{k['uzanti']}"
                os.makedirs(os.path.dirname(os.path.join(hedef, yol)), exist_ok=True)
                shutil.copyfile(kaynak, os.path.join(hedef, yol))
                dosyalar[kart] = {"path": yol, "sha256": sha256(kaynak)}
        ex["files"] = dosyalar
    surum = os.environ.get("SURUM", "")
    if surum:
        katalog["release"] = surum
    with open(os.path.join(KOK, "kutuphane.txt"), encoding="utf-8") as f:
        katalog["library"] = f.read().strip()
    with open(os.path.join(hedef, "katalog.json"), "w", encoding="utf-8") as f:
        json.dump(katalog, f, ensure_ascii=False, indent=2)
    if eksik:
        print("Eksik:\n  " + "\n  ".join(eksik), file=sys.stderr)
        sys.exit(1)
    print(f"Paket hazır: {hedef} ({len(katalog['examples'])} örnek)")


def main():
    p = argparse.ArgumentParser()
    alt = p.add_subparsers(dest="komut", required=True)
    d = alt.add_parser("derle")
    d.add_argument("--kart", required=True, choices=list(KARTLAR))
    d.add_argument("--lib", required=True)
    d.add_argument("--out", required=True)
    k = alt.add_parser("paketle")
    k.add_argument("--lib", required=True)
    k.add_argument("--bin", required=True)
    k.add_argument("--dist", required=True)
    args = p.parse_args()
    {"derle": derle, "paketle": paketle}[args.komut](args)


if __name__ == "__main__":
    main()
