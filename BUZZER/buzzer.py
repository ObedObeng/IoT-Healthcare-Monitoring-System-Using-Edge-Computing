from machine import Pin, PWM
import time

buzzer = PWM(Pin(14, Pin.OUT))

def buzzer_sound():
    buzzer.value(1)
    time.sleep(0.3)
    buzzer.value(0)
    time.sleep(0.3)
    buzzer.value(1)
    time.sleep(0.1)
    buzzer.value(0)
    buzzer.value(1)
    time.sleep(0.1)
    buzzer.value(0)
    buzzer.value(1)
    time.sleep(0.3)
    buzzer.value(0)
    
    
while True:
    buzzer_sound()