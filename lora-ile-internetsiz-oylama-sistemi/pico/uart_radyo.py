# Kablolu yedek bağlantı — Ra-01 yokken iki Pico'yu UART ile bağlar.
# SX1278 sınıfıyla aynı gonder()/al() arayüzünü sunar, böylece dugum.py hiç değişmez
# (Adapter / Strategy: üst katman radyonun mu kablonun mu olduğunu bilmez).
#
# Kablolama (çapraz):  Pico A GP0 (pin 1) -> Pico B GP1 (pin 2)
#                      Pico A GP1 (pin 2) -> Pico B GP0 (pin 1)
#                      Pico A GND (pin 3) -> Pico B GND (pin 3)
# Çerçeve: [0x7E][uzunluk 1B][veri]

BASLANGIC = 0x7E


class UartRadyo:
    def __init__(self, uart):
        self.u = uart
        self.tampon = b""
        self.rssi = None          # kabloda sinyal gücü yok
        self.snr = None

    def gonder(self, veri):
        if len(veri) > 255:
            raise ValueError("paket en fazla 255 bayt")
        self.u.write(bytes([BASLANGIC, len(veri)]) + bytes(veri))
        return True

    def dinle(self):
        pass

    def al(self):
        n = self.u.any()
        if n:
            self.tampon += self.u.read(n)
        while self.tampon:
            if self.tampon[0] != BASLANGIC:          # çerçeve başına kadar atla
                i = self.tampon.find(bytes([BASLANGIC]))
                self.tampon = self.tampon[i:] if i >= 0 else b""
                continue
            if len(self.tampon) < 2:
                return None
            uzunluk = self.tampon[1]
            if len(self.tampon) < 2 + uzunluk:
                return None                           # paketin geri kalanı yolda
            veri = self.tampon[2:2 + uzunluk]
            self.tampon = self.tampon[2 + uzunluk:]
            return veri
        return None
