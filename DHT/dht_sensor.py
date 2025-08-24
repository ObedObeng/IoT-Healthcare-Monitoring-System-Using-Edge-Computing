from machine import Pin
import dht
import time

sensor_value = dht.DHT22(Pin(2))

def call_dht():
    sensor_value.measure()
    temp = sensor_value.temperature()
    hum = sensor_value.humidity()
    print('Temperature: ', temp, 'Humidity: ', hum)
    
while True:
    call_dht()
    time.sleep(1)