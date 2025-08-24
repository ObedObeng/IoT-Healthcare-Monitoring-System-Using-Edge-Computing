from machine import Pin, SoftI2C
import dht
import time
import ssd1306

i2c = SoftI2C(scl=Pin(22), sda=Pin(21))

oled = ssd1306.SSD1306_I2C(128,64, i2c)

sensor_data = dht.DHT11(Pin(15))

def call_dht():
    sensor_data.measure()
    global temp
    global hum
    temp = sensor_data.temperature()
    hum = sensor_data.humidity()
    print('Temperature', temp, 'Humidity', hum)

while True:
    call_dht()
    oled.text('Temperature:', 0,0)
    oled.text(str(temp),110,0)
    oled.text('Humidity:',0,10)
    oled.text(str(hum),110,10)
    oled.show()
    time.sleep(1)