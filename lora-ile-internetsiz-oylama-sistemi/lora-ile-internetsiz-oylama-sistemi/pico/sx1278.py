# Ra-01 (SX1278) için küçük LoRa sürücüsü — Ortak Kürsü
# Harici kütüphane gerektirmez. Yazmaç adresleri SX1276/77/78 veri sayfasından.
from time import sleep_ms, ticks_ms, ticks_diff

# Yazmaçlar
FIFO, OP_MODE = 0x00, 0x01
FRF_MSB, FRF_MID, FRF_LSB = 0x06, 0x07, 0x08
PA_CONFIG, LNA = 0x09, 0x0C
FIFO_ADDR_PTR, FIFO_TX_BASE, FIFO_RX_BASE, FIFO_RX_CURRENT = 0x0D, 0x0E, 0x0F, 0x10
IRQ_FLAGS, RX_NB_BYTES = 0x12, 0x13
PKT_SNR, PKT_RSSI = 0x19, 0x1A
MODEM_CONFIG1, MODEM_CONFIG2, MODEM_CONFIG3 = 0x1D, 0x1E, 0x26
PREAMBLE_MSB, PREAMBLE_LSB, PAYLOAD_LENGTH = 0x20, 0x21, 0x22
SYNC_WORD, VERSION = 0x39, 0x42

# Çalışma kipleri (LoRa biti açık)
UYKU, BEKLE, GONDER, DINLE = 0x80, 0x81, 0x83, 0x85
# Kesme bayrakları
TX_DONE, CRC_HATA, RX_DONE = 0x08, 0x20, 0x40


class SX1278:
    def __init__(self, spi, cs, rst, frekans=433_000_000, guc=17, sf=7, sync=0x12):
        self.spi, self.cs, self.rst = spi, cs, rst
        self.rssi = self.snr = 0
        self.cs.value(1)
        rst.value(0); sleep_ms(10); rst.value(1); sleep_ms(10)

        self.surum = self._oku(VERSION)
        if self.surum != 0x12:
            raise OSError("Ra-01 cevap vermiyor (surum=0x%02x, 0x12 olmali). Kablolamayi kontrol edin." % self.surum)

        self._yaz(OP_MODE, UYKU)                 # LoRa ayarları yalnızca uykuda değişir
        sleep_ms(10)
        frf = (frekans << 19) // 32_000_000      # 433 MHz -> 0x6C4000
        self._yaz(FRF_MSB, (frf >> 16) & 0xFF)
        self._yaz(FRF_MID, (frf >> 8) & 0xFF)
        self._yaz(FRF_LSB, frf & 0xFF)
        self._yaz(FIFO_TX_BASE, 0)
        self._yaz(FIFO_RX_BASE, 0)
        self._yaz(LNA, self._oku(LNA) | 0x03)    # alıcı yükseltecini güçlendir
        self._yaz(MODEM_CONFIG3, 0x04)           # otomatik kazanç
        self._yaz(PA_CONFIG, 0x80 | (max(2, min(guc, 17)) - 2))   # Ra-01 PA_BOOST çıkışını kullanır
        self._yaz(MODEM_CONFIG1, 0x72)           # 125 kHz bant, 4/5 kodlama, açık başlık
        self._yaz(MODEM_CONFIG2, (sf << 4) | 0x04)   # yayılma faktörü + CRC açık
        self._yaz(PREAMBLE_MSB, 0)
        self._yaz(PREAMBLE_LSB, 8)
        self._yaz(SYNC_WORD, sync)               # iki modülde aynı olmalı
        self._yaz(OP_MODE, BEKLE)
        self.dinle()

    # --- SPI ---
    def _yaz(self, adres, deger):
        self.cs.value(0)
        self.spi.write(bytes([adres | 0x80, deger]))
        self.cs.value(1)

    def _oku(self, adres):
        self.cs.value(0)
        self.spi.write(bytes([adres & 0x7F]))
        v = self.spi.read(1)[0]
        self.cs.value(1)
        return v

    # --- Gönderme / alma ---
    def dinle(self):
        """Sürekli alma kipine geç."""
        self._yaz(OP_MODE, BEKLE)
        self._yaz(FIFO_ADDR_PTR, 0)
        self._yaz(IRQ_FLAGS, 0xFF)
        self._yaz(OP_MODE, DINLE)

    def gonder(self, veri, zaman_asimi=2000):
        """Paketi gönderir, bitince yeniden dinlemeye geçer. Başarılıysa True."""
        if len(veri) > 255:
            raise ValueError("LoRa paketi en fazla 255 bayt")
        self._yaz(OP_MODE, BEKLE)
        self._yaz(FIFO_ADDR_PTR, 0)
        self.cs.value(0)
        self.spi.write(bytes([FIFO | 0x80]))
        self.spi.write(veri)
        self.cs.value(1)
        self._yaz(PAYLOAD_LENGTH, len(veri))
        self._yaz(IRQ_FLAGS, 0xFF)
        self._yaz(OP_MODE, GONDER)
        t0 = ticks_ms()
        tamam = True
        while not (self._oku(IRQ_FLAGS) & TX_DONE):
            if ticks_diff(ticks_ms(), t0) > zaman_asimi:
                tamam = False
                break
            sleep_ms(1)
        self.dinle()
        return tamam

    def al(self):
        """Paket geldiyse baytlarını, gelmediyse None döndürür."""
        irq = self._oku(IRQ_FLAGS)
        if not irq & RX_DONE:
            return None
        self._yaz(IRQ_FLAGS, 0xFF)
        if irq & CRC_HATA:
            return None                          # bozuk paket: gönderen onay alamaz, tekrar yollar
        n = self._oku(RX_NB_BYTES)
        self._yaz(FIFO_ADDR_PTR, self._oku(FIFO_RX_CURRENT))
        self.cs.value(0)
        self.spi.write(bytes([FIFO & 0x7F]))
        veri = self.spi.read(n)
        self.cs.value(1)
        self.rssi = self._oku(PKT_RSSI) - 164     # 433 MHz (düşük frekans portu) için
        snr = self._oku(PKT_SNR)
        self.snr = (snr - 256 if snr > 127 else snr) / 4
        return veri
