# Ortak Kürsü — Pico 2 telsiz modemi
# USB'den gelen her satırı karşı Pico'ya gönderir, karşıdan gelen her paketi USB'ye satır olarak yazar.
# '#' ile başlayan satırlar bilgi satırıdır; site bunları trafik günlüğünde gösterir.
#
# Ra-01 takılıysa LoRa kullanılır. Bulunamazsa kendiliğinden kablolu UART bağlantısına geçer.
#
# Ra-01 kablolaması (iki Pico'da aynı):
#   VCC -> 3V3(OUT) pin 36   GND -> GND pin 23
#   SCK -> GP18 (pin 24)   MOSI -> GP19 (pin 25)   MISO -> GP16 (pin 21)
#   NSS -> GP17 (pin 22)   RESET -> GP20 (pin 26)  DIO0 -> GP21 (pin 27, şimdilik kullanılmıyor)
# Kablolu yedek (çapraz): A GP0 -> B GP1, A GP1 -> B GP0, GND -> GND
import sys, select, time, random, machine, binascii
from machine import Pin, SPI, UART
from sx1278 import SX1278
from uart_radyo import UartRadyo
from dugum import Dugum

led = Pin("LED", Pin.OUT)


def yaz(s):
    sys.stdout.write(s + "\n")


try:
    spi = SPI(0, baudrate=5_000_000, polarity=0, phase=0, sck=Pin(18), mosi=Pin(19), miso=Pin(16))
    radyo = SX1278(spi, cs=Pin(17, Pin.OUT, value=1), rst=Pin(20, Pin.OUT))
    baglanti = "LoRa 433 MHz SF7 125 kHz (Ra-01 surum 0x%02x)" % radyo.surum
except OSError:
    radyo = UartRadyo(UART(0, baudrate=115200, tx=Pin(0), rx=Pin(1)))
    baglanti = "KABLOLU UART (GP0/GP1) - Ra-01 bulunamadi"

kimlik = machine.unique_id()[-2:]
dugum = Dugum(radyo, kimlik, yaz, time.ticks_ms, random.randint, fark=time.ticks_diff,
              led=led, ilk_sira=random.getrandbits(8))
yaz("# hazir · %s · kimlik %s" % (baglanti, binascii.hexlify(kimlik).decode()))

usb = select.poll()
usb.register(sys.stdin, select.POLLIN)

while True:
    if usb.poll(0):
        satir = sys.stdin.readline().strip()
        if satir:
            dugum.satir_geldi(satir)
    dugum.adim()
