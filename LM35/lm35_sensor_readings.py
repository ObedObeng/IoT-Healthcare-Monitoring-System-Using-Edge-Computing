from machine import Pin, ADC, SoftI2C
import time
import ssd1306

i2c = SoftI2C(scl=Pin(22), sda=Pin(21))
oled = ssd1306.SSD1306_I2C(128, 64, i2c)

# Initialize the ADC
adc = ADC(Pin(4))
adc.atten(ADC.ATTN_11DB)  # Adjust if necessary based on your setup

def read_lm35_temperature():
    # Read the raw ADC value
    raw_adc = adc.read()
    
    # Convert ADC value to voltage
    voltage = (raw_adc / 4095.0) * 3.3
    
    # Convert voltage to temperature in Celsius
    temperature = voltage / 0.03 
    
    return temperature

def main():
    while True:
        temperature = read_lm35_temperature()
        print("Temperature: %.2f C" % temperature)
        oled.text('Temp:', 0, 10)
        oled.text('{:.2f} C'.format(temperature), 60, 10)
        oled.show()
        time.sleep(1)

if __name__ == "__main__":
    main()
