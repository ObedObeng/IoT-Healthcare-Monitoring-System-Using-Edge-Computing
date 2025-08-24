# Import necessary modules
import machine
import time
from machine import ADC, Pin
import ssd1306

# Initialize the OLED display
i2c = machine.SoftI2C(scl=Pin(22), sda=Pin(21))
oled = ssd1306.SSD1306_I2C(128, 64, i2c)

# Initialize the ADC for the ECG sensor
adc = ADC(Pin(32))
adc.atten(ADC.ATTN_11DB) 

# Calibrate the ECG sensor
print("Calibrating ECG sensor...")
max_val = 0
min_val = 65535
for i in range(500):
    val = adc.read()
    if val > max_val:
        max_val = val
    if val < min_val:
        min_val = val
    time.sleep_ms(10)
print("Calibration complete. Max value:", max_val, "Min value:", min_val)

# Display the min and max values on the OLED screen
oled.fill(0)  # Clear the display
oled.text("Min value: {}".format(min_val), 0, 0)
oled.text("Max value: {}".format(max_val), 0, 10)
oled.show()

# Main loop to plot the ECG waveform
while True:
    # Read the ECG sensor value
    ecg_value = adc.read()

    # Update min and max values if necessary
    if ecg_value > max_val:
        max_val = ecg_value
    if ecg_value < min_val:
        min_val = ecg_value

    # Display the min and max values on the OLED screen
    oled.fill(0)  # Clear the display
    oled.text("Min value: {}".format(min_val), 0, 0)
    oled.text("Max value: {}".format(max_val), 0, 10)

    # Map the ECG value to the OLED display
    oled_x = 0
    oled_y = 32 - int((ecg_value - min_val) / (max_val - min_val) * 32)
    oled.pixel(oled_x, oled_y, 1)

    # Shift the display to the left by 1 pixel
    for y in range(64):
        for x in range(127):
            oled.pixel(x, y, oled.pixel(x + 1, y))

    # Clear the last column
    for y in range(64):
        oled.pixel(127, y, 0)

    oled.show()

    # Wait for the next sample
    time.sleep_ms(2)
