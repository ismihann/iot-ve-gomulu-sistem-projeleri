# Güvenilir iletim katmanı — Ortak Kürsü
# Donanımdan bağımsızdır: radyo, saat ve çıktı dışarıdan verilir (bilgisayarda da test edilebilir).
#
# Radyo paketi:  [tür 1B][gönderen kimliği 2B][bağlantı sıra no 1B][veri ...]
#   tür 1 = VERİ (sitenin gönderdiği JSON satırı), tür 2 = ONAY (ACK)
# Kurallar: her VERİ'ye ONAY gelir. Gelmezse bekleme + rastgele süre sonra tekrar
# gönderilir (toplam en çok 4 deneme). Alıcı aynı paketi ikinci kez alırsa yine ONAY
# yollar ama satırı bilgisayara tekrar iletmez.

VERI, ONAY = 1, 2
MAKS_VERI = 251          # 255 - 4 bayt başlık


class Dugum:
    def __init__(self, radyo, kimlik, cikis, saat, rastgele, fark=lambda a, b: a - b,
                 led=None, bekleme=1500, deneme=4, ilk_sira=0):
        self.r = radyo
        self.kimlik = bytes(kimlik)[:2]
        self.cikis = cikis            # bilgisayara bir satır yazar
        self.saat = saat              # milisaniye
        self.fark = fark
        self.rastgele = rastgele      # rastgele(a, b) -> a..b arası tamsayı
        self.led = led
        self.bekleme = bekleme
        self.deneme = deneme
        self.sira = ilk_sira & 0xFF   # açılışta rastgele başlar: yeniden başlatılan Pico'nun paketleri tekrar sanılmasın
        self.kuyruk = []
        self.bekleyen = None          # (sira, veri, son gönderim zamanı, deneme sayısı)
        self.ek = 0
        self.gorulen = []             # son 32 (gönderen, sıra) ikilisi
        self.led_kapat = None
        self.sayac = {"giden": 0, "gelen": 0, "tekrar": 0, "kayip": 0}

    # Bilgisayardan gelen satır
    def satir_geldi(self, satir):
        veri = satir.encode()
        if len(veri) > MAKS_VERI:
            self.cikis("# paket cok uzun (%d bayt), gonderilmedi" % len(veri))
            return
        self.kuyruk.append(veri)

    # Ana döngüde sürekli çağrılır
    def adim(self):
        paket = self.r.al()
        if paket:
            self._paket_geldi(paket)

        simdi = self.saat()
        if self.bekleyen:
            sira, veri, t, n = self.bekleyen
            if self.fark(simdi, t) > self.bekleme + self.ek:
                if n >= self.deneme:
                    self.sayac["kayip"] += 1
                    self.cikis("# paket %d, %d denemede onaylanmadi; site senkronla tamamlayacak" % (sira, n))
                    self.bekleyen = None
                else:
                    self._yolla(VERI, sira, veri)
                    self.bekleyen = (sira, veri, self.saat(), n + 1)
                    self.ek = self.rastgele(0, 400)   # iki taraf aynı anda tekrar etmesin
        elif self.kuyruk:
            veri = self.kuyruk.pop(0)
            self.sira = (self.sira + 1) & 0xFF
            self._yolla(VERI, self.sira, veri)
            self.bekleyen = (self.sira, veri, self.saat(), 1)
            self.ek = self.rastgele(0, 400)
            self.sayac["giden"] += 1

        if self.led and self.led_kapat is not None and self.fark(simdi, self.led_kapat) >= 0:
            self.led.value(0)
            self.led_kapat = None

    def _yak(self, ms=80):
        if self.led:
            self.led.value(1)
            self.led_kapat = self.saat() + ms

    def _yolla(self, tur, sira, veri=b""):
        self._yak()
        self.r.gonder(bytes([tur]) + self.kimlik + bytes([sira]) + veri)

    def _paket_geldi(self, p):
        if len(p) < 4:
            return
        tur, kimden, sira, veri = p[0], bytes(p[1:3]), p[3], bytes(p[4:])
        if kimden == self.kimlik:
            return
        if tur == ONAY:
            if self.bekleyen and self.bekleyen[0] == sira:
                self.bekleyen = None
            return
        if tur != VERI:
            return
        self._yolla(ONAY, sira)                       # tekrar gelse bile onayla
        anahtar = (kimden, sira)
        if anahtar in self.gorulen:
            self.sayac["tekrar"] += 1
            self.cikis("# tekrar gelen paket %d atlandi" % sira)
            return
        self.gorulen.append(anahtar)
        if len(self.gorulen) > 32:
            self.gorulen.pop(0)
        try:
            satir = veri.decode()
        except Exception:
            self.cikis("# cozulemeyen paket atlandi")
            return
        self.sayac["gelen"] += 1
        self.cikis(satir)
        rssi = getattr(self.r, "rssi", None)
        if rssi is not None:
            self.cikis("# %d bayt alindi, RSSI %d dBm, SNR %s dB" % (len(p), rssi, getattr(self.r, "snr", "?")))
