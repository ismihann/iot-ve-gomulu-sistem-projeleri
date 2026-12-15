# LoRa ile İnternetsiz Haberleşen Oylama ve Forum Sistemi

### Raspberry Pi Pico 2 + Ra-01 (SX1278, 433 MHz) · MicroPython · Web Serial

**İki bilgisayarın internet olmadan, yalnızca 433 MHz LoRa radyo üzerinden haberleştiği oylamalı bir forum.**
Donanımı (lehim dahil), LoRa sürücüsünü, güvenilir iletim katmanını ve web arayüzünü sıfırdan kendimiz yaptık.

![İki bilgisayar ve iki Pico + Ra-01 düğümüyle çalışan sistem](docs/gorseller/iki-bilgisayar-kurulum.jpeg)

---

## İçindekiler

- [Ne yapıyor?](#ne-yapıyor)
- [Sistem mimarisi](#sistem-mimarisi)
- [Donanım](#donanım)
- [Kablolama](#kablolama)
- [Yazılım](#yazılım)
- [Haberleşme protokolü](#haberleşme-protokolü)
- [Kurulum ve çalıştırma](#kurulum-ve-çalıştırma)
- [Ekran görüntüleri](#ekran-görüntüleri)
- [Karşılaştığımız sorunlar ve çözümler](#karşılaştığımız-sorunlar-ve-çözümler)

---

## Ne yapıyor?

Bu sistem, konuların oylamayla açıldığı ve kimsenin tek başına silemediği bir forumdur. Forum iki ayrı bilgisayarda çalışır. Bilgisayarlar internete ya da aynı ağa bağlı değildir. Aralarındaki tek bağlantı, her birine USB ile takılı bir **Raspberry Pi Pico 2** ve **Ra-01 (SX1278) LoRa** modülüdür.

- Bir bilgisayarda açılan konu ya da öneri radyo ile karşı bilgisayara ulaşır, oraki kullanıcı da oy verebilir.
- Konu açmak ve düzenlemek için iki bilgisayardaki **tüm kayıtlı kullanıcıların salt çoğunluğu**, silmek için **üçte iki çoğunluk** gerekir.
- **Sonuç radyoyla gönderilmez.** Her bilgisayar oyları kendisi sayar ve aynı sonuca kendisi ulaşır.
- Her olay **SHA-256 hash zinciriyle** birbirine bağlanan, değiştirilemez bir defterde tutulur. Sonradan değiştirilen kayıt hemen fark edilir.
- Ad, adres, doğum tarihi ve şifre kayıt olunan bilgisayardan çıkmaz. Radyoda yalnızca takma ad dolaşır.

## Sistem mimarisi

```
Bilgisayar A (site) ⇄ USB ⇄ Pico 2 A ⇄ SPI ⇄ Ra-01 ~~~ 433 MHz ~~~ Ra-01 ⇄ SPI ⇄ Pico 2 B ⇄ USB ⇄ Bilgisayar B (site)
```

| Katman | Nerede | Görevi |
| --- | --- | --- |
| Web arayüzü | `index.html` (tarayıcı) | Olay üretir, defteri tutar, oyları sayar. Pico ile **Web Serial** üzerinden konuşur |
| Telsiz modemi | `pico/main.py` | USB'den gelen her satırı radyoya, radyodan geleni USB'ye aktarır |
| Güvenilir iletim | `pico/dugum.py` | Onay (ACK), tekrar gönderme, tekrar gelen paketi eleme |
| Radyo sürücüsü | `pico/sx1278.py` | Ra-01'i doğrudan yazmaç seviyesinde sürer (harici kütüphane yok) |
| Kablolu yedek | `pico/uart_radyo.py` | Ra-01 yokken iki Pico'yu UART kablosuyla bağlar |

Forumun tamamı değil, yalnızca **olaylar** aktarılır:

| Olay | Anlamı |
| --- | --- |
| `KYT` | Kullanıcı kaydı (yalnızca takma ad) |
| `UZM` | Kullanıcıya uzmanlık alanı ekleme |
| `KON` | Konu / alt konu önerisi |
| `DUZ` | Düzenleme önerisi |
| `SIL` | Konu ya da mesaj silme önerisi |
| `OY` | Bir öneriye evet / hayır oyu |
| `MSJ` | Konuya mesaj |
| `SNK` | Eksik olayları karşı taraftan geri isteme (senkron) |

## Donanım

Malzemeleri kendimiz aldık. Ra-01 modülleri kablosuz, çıplak pinlerle geldi. Pico'ya bağlayabilmek için kabloları pinlere kendimiz **lehimledik**.

| Parça | Adet |
| --- | --- |
| Raspberry Pi Pico 2 (RP2350) | 2 |
| Ai-Thinker Ra-01 LoRa modülü (SX1278, 433 MHz) | 2 |
| 433 MHz yay anten | 2 |
| Breadboard | 2 |
| Jumper kablo, lehim teli, havya | — |
| Micro-USB kablo | 2 |

<p align="center">
  <img src="docs/gorseller/ra01-lehim.png" alt="Kabloları lehimlenmiş Ra-01 modülü" width="300">
</p>
<p align="center"><em>Pinlerine kabloları kendimiz lehimlediğimiz Ra-01 modülü.</em></p>

Her bilgisayarın kendi düğümü var: bir Pico 2, bir Ra-01 ve bir 433 MHz anten.

<table align="center">
  <tr>
    <td align="center"><img src="docs/gorseller/dugum-benim-bilgisayarim.jpeg" alt="Birinci düğüm: Pico 2 ve Ra-01" width="380"></td>
    <td align="center"><img src="docs/gorseller/dugum-arkadasimin-bilgisayari.jpeg" alt="İkinci düğüm: Pico 2 ve Ra-01" width="380"></td>
  </tr>
  <tr>
    <td align="center"><em>1. düğüm: benim bilgisayarıma bağlı Pico 2 + Ra-01</em></td>
    <td align="center"><em>2. düğüm: arkadaşımın bilgisayarına bağlı Pico 2 + Ra-01</em></td>
  </tr>
</table>

## Kablolama

İki düğümde de aynı:

| Ra-01 | Pico 2 | Pin no |
| --- | --- | --- |
| VCC (3.3V) | 3V3(OUT) | 36 |
| GND | GND | 23 |
| SCK | GP18 | 24 |
| MOSI | GP19 | 25 |
| MISO | GP16 | 21 |
| NSS | GP17 | 22 |
| RESET | GP20 | 26 |
| DIO0 | GP21 | 27 |

> ⚠️ Ra-01'i **asla 5 V'a bağlamayın** ve **anten takılı değilken gönderim yapmayın**, modül zarar görebilir.

### Kablolu yedek bağlantı (lehim gerekmez)

`main.py` açılışta Ra-01'i bulamazsa kendiliğinden kablolu UART bağlantısına geçer ve `# hazir · KABLOLU UART` yazar. Bu durumda iki Pico çapraz bağlanır:

| Pico A | Pico B |
| --- | --- |
| GP0 (pin 1) | GP1 (pin 2) |
| GP1 (pin 2) | GP0 (pin 1) |
| GND (pin 3) | GND (pin 3) |

Protokol, onay ve tekrar gönderme aynen çalışır. `UartRadyo`, `SX1278` ile aynı `gonder()` / `al()` arayüzünü sunduğu için `dugum.py` hiç değişmez. Ra-01'ler takılınca hiçbir dosya değişmeden LoRa kullanılır.

## Yazılım

```
ortak-kursu-lora/
├── index.html          # Forum sitesi (tek dosya, kütüphane yok)
├── pico/
│   ├── main.py         # Pico açılınca çalışan telsiz modemi
│   ├── dugum.py        # Güvenilir iletim katmanı (donanımdan bağımsız)
│   ├── sx1278.py       # Ra-01 / SX1278 sürücüsü
│   ├── uart_radyo.py   # Kablolu yedek bağlantı
│   └── ping_testi.py   # Site olmadan ilk telsiz testi
└── docs/gorseller/     # README görselleri
```

- **Pico tarafı:** MicroPython. SX1278 sürücüsünü veri sayfasındaki yazmaç adreslerinden kendimiz yazdık.
- **Site tarafı:** Saf HTML + JavaScript. SHA-256 dahil hiçbir dış kütüphane kullanılmadı. Tarayıcı, Pico'nun seri portuna **Web Serial API** ile bağlanır.
- `dugum.py` donanımdan bağımsızdır: radyo, saat ve çıktı dışarıdan verildiği için bilgisayarda da test edilebilir.

## Haberleşme protokolü

**Site → Pico:** Her olay tek satır JSON'dur.

```json
{"t":"OY","d":"A","s":17,"l":42,"h":"3f9a","v":{"o":"A-5","u":"A2","e":1}}
```

**Radyo paketi:**

```
[tür 1B][gönderen kimliği 2B][sıra no 1B][JSON veri ...]     tür 1 = VERİ, tür 2 = ONAY
```

- Her VERİ paketine ONAY gelir. Onay **1,5 sn + rastgele 0–0,4 sn** içinde gelmezse paket tekrar yollanır. Rastgele ek süre, iki tarafın aynı anda tekrar gönderip çakışmasını önler.
- En çok **4 deneme** yapılır. Kaybolan olayı site, defterdeki boşluğu görünce senkron isteğiyle (`SNK`) geri ister.
- Alıcı aynı paketi ikinci kez alırsa tekrar onay yollar ama satırı bilgisayara tekrar iletmez (son 32 paket hatırlanır).
- Sıra numarası açılışta rastgele başlar. Böylece yeniden başlatılan Pico'nun paketleri "tekrar" sanılmaz.
- LoRa paketi en çok 255 bayt olduğu için site 240 baytı aşan olayları göndermez.

**Radyo ayarları:** 433 MHz · SF7 · 125 kHz · CR 4/5 · CRC açık · senkron kelimesi `0x12` · 17 dBm

## Kurulum ve çalıştırma

1. **MicroPython:** Pico 2'nin BOOTSEL tuşuna basılıyken USB'ye takın. [micropython.org](https://micropython.org/download/RPI_PICO2/) adresinden **RPI_PICO2** için olan `.uf2` dosyasını açılan RP2350 sürücüsüne sürükleyin.
2. **Dosyalar:** Thonny'yi açın (Yorumlayıcı: *MicroPython (Raspberry Pi Pico)*). `pico/` klasöründeki `main.py`, `dugum.py`, `sx1278.py` ve `uart_radyo.py` dosyalarını Pico'ya kaydedin. Aynısını ikinci Pico için tekrarlayın.
3. **Telsiz testi:** İki Pico'da `ping_testi.py`'yi aynı anda çalıştırın. İki ekranda da karşı tarafın `ping` satırları RSSI değeriyle görünmeli.
4. **Site:** Pico'yu yeniden takın (`main.py` kendiliğinden başlar). Thonny'yi kapatın, çünkü seri port aynı anda tek programa açılabilir. Proje klasöründe:
   ```bash
   python -m http.server
   ```
   çalıştırın ve **Chrome** ya da **Edge**'de `http://localhost:8000` adresini açın (Web Serial yalnızca Chromium tabanlı tarayıcılarda var).
5. Bir bilgisayarda düğüm **A**, diğerinde **B** seçin. Bağlantı türünü **Pico (USB seri)** yapın, **Bağlan**'a basın ve Pico'nun portunu seçin.

**Donanım olmadan denemek için:** Bağlantı türünü **Simülasyon** yapın ve siteyi aynı tarayıcıda iki sekmede açın (biri A, biri B).

## Ekran görüntüleri

**Düğüm A:** @betul "kampüse ağaç dikmeliyiz" önerisini açtı. Öneri, oy beklerken radyoyla B'ye ulaştı.

![Düğüm A ekranı](docs/gorseller/site-dugum-a.jpeg)

**Düğüm B:** Aynı öneri, gönderen düğümü (`DÜĞÜM A`) etiketiyle burada da görünüyor ve oylanabiliyor. B'de @ismihan'ın açtığı festival önerisi iki oyla kabul edilmiş. İki bilgisayar sonucu ayrı ayrı sayıp aynı sonuca ulaştı.

![Düğüm B ekranı](docs/gorseller/site-dugum-b.jpeg)

Üst bardaki `Bağlı · Pico` ve `gönderilen 6 · alınan 3` sayaçları radyo trafiğini gösterir.

## Karşılaştığımız sorunlar ve çözümler

| Sorun | Çözüm |
| --- | --- |
| Ra-01 modülleri kablosuz, çıplak pinlerle geldi | Pico'ya bağlamak için her pine kendimiz kablo lehimledik |
| Modül cevap vermiyor mu, kablo mu yanlış, ayırt etmek zor | Sürücü açılışta sürüm yazmacını (`0x42`) okur. `0x12` değilse "kablolamayı kontrol edin" hatası verir |
| Radyo paketleri kaybolabiliyor | ACK + tekrar gönderme + senkron isteği (`SNK`) |
| İki taraf aynı anda gönderince çakışma | Tekrar süresine rastgele 0–400 ms ekleme |
| Thonny açıkken site Pico'ya bağlanamıyor | Seri port tek programa açılır. Siteyi kullanmadan önce Thonny kapatılmalı |
| Ra-01 hazır değilken geliştirmeye devam etmek | Aynı arayüzü sunan kablolu UART yedeği |

---

## Ekip

<!-- İsimlerinizi ve GitHub kullanıcı adlarınızı buraya ekleyin -->
- Ismihan Türkmenoğlu ([@ismihann](https://github.com/ismihann))
- Rabia Betül Polat ([@bettwk](https://github.com/bettwk))
