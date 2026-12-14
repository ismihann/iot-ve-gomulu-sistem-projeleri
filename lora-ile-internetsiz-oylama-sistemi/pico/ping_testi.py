# İlk telsiz testi — site olmadan, Thonny'de çalıştırın.
# İki Pico'da da aynı anda çalıştırın. Her biri 3 saniyede bir "ping" yollar
# ve karşıdan gelenleri RSSI ile birlikte yazar.
# İyi sonuç: her iki ekranda da karşı tarafın ping'leri görünür.
import time, random, machine, binascii
from machine import Pin, SPI
from sx1278 import SX1278

led = Pin("LED", Pin.OUT)
spi = SPI(0, baudrate=5_000_000, polarity=0, phase=0, sck=Pin(18), mosi=Pin(19), miso=Pin(16))
radyo = SX1278(spi, cs=Pin(17, Pin.OUT, value=1), rst=Pin(20, Pin.OUT))
ad = binascii.hexlify(machine.unique_id()[-2:]).decode()
print("Ra-01 bulundu, surum 0x%02x. Bu Pico:" % radyo.surum, ad)

sayi = 0
sonraki = time.ticks_add(time.ticks_ms(), random.randint(0, 1500))
while True:
    p = radyo.al()
    if p:
        led.on()
        print("<- %-20s RSSI %4d dBm  SNR %5.1f dB" % (p.decode(), radyo.rssi, radyo.snr))
        led.off()
    if time.ticks_diff(time.ticks_ms(), sonraki) >= 0:
        sayi += 1
        mesaj = "ping %s #%d" % (ad, sayi)
        led.on()
        ok = radyo.gonder(mesaj.encode())
        led.off()
        print("-> " + mesaj + ("" if ok else "  (GONDERILEMEDI)"))
        sonraki = time.ticks_add(time.ticks_ms(), 3000 + random.randint(0, 500))
