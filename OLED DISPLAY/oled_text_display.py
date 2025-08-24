from machine import Pin, SoftI2C
import time
import ssd1306

i2c = SoftI2C(scl=Pin(22), sda=Pin(21))

oled = ssd1306.SSD1306_I2C(128,64,i2c)

while True:
    oled.text('Obeng', 0,0)
    oled.text('Obed', 0,10)
    oled.show()
    time.sleep(1)
