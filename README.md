# MakerHex örnekleri

[makerhex.com/ornekler](https://makerhex.com/ornekler) sayfasındaki örneklerin kataloğu, görselleri ve derlenmiş program dosyaları.

- **Kod:** Örneklerin kaynak kodu [MakerHex Arduino kütüphanesinde](https://github.com/MakerHex/makerhex-arduino) (`examples/`). Hangi kütüphane sürümünün derleneceği `kutuphane.txt` dosyasında yazar.
- **Katalog:** `katalog/katalog.json`. Başlık, açıklama, malzemeler, karta göre bağlantı tablosu, panelde ne görüneceği.
- **Görseller:** `katalog/kapak/` (kapaklar) ve `katalog/sema/` (karta göre bağlantı şemaları).

## Derleme ve sürüm

GitHub Actions her değişiklikte bütün örnekleri dört kartta derler:

| Kart | FQBN | Dosya |
|---|---|---|
| ESP32 | `esp32:esp32:esp32` | `.bin` (birleşik, 0x0'a yazılır) |
| ESP32-C3 | `esp32:esp32:esp32c3:CDCOnBoot=cdc` | `.bin` (birleşik, 0x0'a yazılır) |
| ESP8266 | `esp8266:esp8266:nodemcuv2` | `.bin` |
| Raspberry Pi Pico 2 W | `rp2040:rp2040:rpipico2w` | `.uf2` |

`v` ile başlayan bir etiket gönderilince (ör. `v2026.12.1`) `firmware.tar.gz` sürüm eki olarak yayınlanır. İçinde `firmware/katalog.json` (dosya yolları ve SHA-256 değerleri dolu), `bin/`, `kod/`, `kapak/` ve `sema/` bulunur. MakerHex sunucusu bu paketi `scripts/fetch-firmware.sh` ile indirir ve doğrular; tarayıcıdaki "Kartıma yükle" sihirbazı programı buradan yükler.

Yerelde paketlemek için: `python3 scripts/derle.py --help`.

## Lisans

MIT. Örnekler eğitim içindir; MakerHex hayati veya kritik güvenlik gerektiren sistemlerin kontrolünde kullanılamaz.
