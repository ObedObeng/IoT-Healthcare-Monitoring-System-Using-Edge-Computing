from machine import Pin
import network
import time
from BlynkLib import Blynk
#BLYNK_TEMPLATE_ID "TMPL3_Z1hoFsE"
#BLYNK_TEMPLATE_NAME "LED1"

BLYNK_AUTH_TOKEN ="o2wVS_TMkhuogPAr7moynU6TE3HcPtOo"

led=Pin(2,Pin.OUT)

wifi= network.WLAN(network.STA_IF)
wifi.active(True)
wifi.connect("Malik","Meerut12")

while not wifi.isconnected():
    pass
print("Wifi Connected Successfully")

blynk= Blynk(BLYNK_AUTH_TOKEN)

def led_control(value):
    if int(value[0])==1:
        led.on()
    else:
        led.off()
blynk.on("V0",led_control)

while True:
    blynk.run()
    time.sleep(0.1)