# Some ports need to import 'sleep' from 'time' module
from machine import sleep, SoftI2C, Pin, ADC, PWM
from utime import ticks_diff, ticks_us, ticks_ms
from max30102 import MAX30102, MAX30105_PULSE_AMP_MEDIUM
import ssd1306
import freesans20
import writer

buzzer = PWM(Pin(14, Pin.OUT))

# Initialize the ADC
adc = ADC(Pin(4))
adc.atten(ADC.ATTN_11DB)

# Initialize the ADC for the ECG sensor
adc_2 = ADC(Pin(32))
adc_2.atten(ADC.ATTN_11DB) 

# Set the number of samples for the moving average filter
num_samples = 10

# Initialize the moving average filter
filtered_value = 0
filtered_values = [0] * num_samples
index = 0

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


def read_lm35_temperature():
    # Read the raw ADC value
    raw_adc = adc.read()
    
    # Convert ADC value to voltage
    voltage = (raw_adc / 4095.0) * 3.3
    
    # Convert voltage to temperature in Celsius
    temperature = voltage / 0.03
    
    # Convert Celsius to Fahrenheit
    temperature_f = (temperature * 9/5) + 32
    
    return temperature, temperature_f

# MPU-6050 address
MPU6050_ADDR = 0x68

# Read accelerometer and gyroscope data
def read_data():
    data = i2c.readfrom_mem(MPU6050_ADDR, 0x3B, 14)  # Read 14 bytes starting from register 0x3B
    accel_x = (data[0] << 8) | data[1]
    accel_y = (data[2] << 8) | data[3]
    accel_z = (data[4] << 8) | data[5]
    gyro_x = (data[8] << 8) | data[9]
    gyro_y = (data[10] << 8) | data[11]
    gyro_z = (data[12] << 8) | data[13]
    return accel_x, accel_y, accel_z, gyro_x, gyro_y, gyro_z

def calculate_spo2(red_signal, ir_signal):
    # This is a simplified formula and should be calibrated with real-world data
    # for serious medical applications.
    R = (max(red_signal) - min(red_signal)) / (max(ir_signal) - min(ir_signal))
    spo2 = -45.060 * R + 110.354  # Example empirical formula
    return spo2

# Define the I2C pins on the ESP32
i2c = SoftI2C(
    sda=Pin(21),  # Here, use your I2C SDA pin
    scl=Pin(22),  # Here, use your I2C SCL pin
    freq=400000,
)  # Fast: 400kHz, slow: 100kHz

# Configure the MPU-6050
i2c.writeto_mem(MPU6050_ADDR, 0x6B, b'\x00')  # Power management register

# Initialize the OLED display
oled = ssd1306.SSD1306_I2C(128, 64, i2c)
font_writer = writer.Writer(oled, freesans20)

class HeartRateMonitor:
    """A simple heart rate monitor that uses a moving window to smooth the signal and find peaks."""

    def __init__(self, sample_rate=100, window_size=10, smoothing_window=5):
        self.sample_rate = sample_rate
        self.window_size = window_size
        self.smoothing_window = smoothing_window
        self.samples = []
        self.timestamps = []
        self.filtered_samples = []

    def add_sample(self, sample):
        """Add a new sample to the monitor."""
        timestamp = ticks_ms()
        self.samples.append(sample)
        self.timestamps.append(timestamp)

        # Apply smoothing
        if len(self.samples) >= self.smoothing_window:
            smoothed_sample = (
                sum(self.samples[-self.smoothing_window :]) / self.smoothing_window
            )
            self.filtered_samples.append(smoothed_sample)
        else:
            self.filtered_samples.append(sample)

        # Maintain the size of samples and timestamps
        if len(self.samples) > self.window_size:
            self.samples.pop(0)
            self.timestamps.pop(0)
            self.filtered_samples.pop(0)

    def find_peaks(self):
        """Find peaks in the filtered samples."""
        peaks = []

        if len(self.filtered_samples) < 3:  # Need at least three samples to find a peak
            return peaks

        # Calculate dynamic threshold based on the min and max of the recent window of filtered samples
        recent_samples = self.filtered_samples[-self.window_size :]
        min_val = min(recent_samples)
        max_val = max(recent_samples)
        threshold = (
            min_val + (max_val - min_val) * 0.5
        )  # 50% between min and max as a threshold

        for i in range(1, len(self.filtered_samples) - 1):
            if (
                self.filtered_samples[i] > threshold
                and self.filtered_samples[i - 1] < self.filtered_samples[i]
                and self.filtered_samples[i] > self.filtered_samples[i + 1]
            ):
                peak_time = self.timestamps[i]
                peaks.append((peak_time, self.filtered_samples[i]))

        return peaks

    def calculate_heart_rate(self):
        """Calculate the heart rate in beats per minute (BPM)."""
        peaks = self.find_peaks()

        if len(peaks) < 2:
            return None  # Not enough peaks to calculate heart rate

        # Calculate the average interval between peaks in milliseconds
        intervals = []
        for i in range(1, len(peaks)):
            interval = ticks_diff(peaks[i][0], peaks[i - 1][0])
            intervals.append(interval)

        average_interval = sum(intervals) / len(intervals)

        # Convert intervals to heart rate in beats per minute (BPM)
        heart_rate = (
            60000 / average_interval
        )  # 60 seconds per minute * 1000 ms per second

        return heart_rate
    
    
def main():
    global max_val, min_val  # Declare max_val and min_val as global variables

    red_samples = []
    ir_samples = []
    spo2 = None  # Initialize spo2 with None or a suitable default value

    # Sensor instance
    sensor = MAX30102(i2c=i2c)  # An I2C instance is required

    # Scan I2C bus to ensure that the sensor is connected
    if sensor.i2c_address not in i2c.scan():
        print("Sensor not found.")
        return
    elif not (sensor.check_part_id()):
        # Check that the targeted sensor is compatible
        print("I2C device ID not corresponding to MAX30102 or MAX30105.")
        return
    else:
        print("Sensor connected and recognized.")

    # Load the default configuration
    print("Setting up sensor with default configuration.", "\n")
    sensor.setup_sensor()

    # Set the sample rate to 400: 400 samples/s are collected by the sensor
    sensor_sample_rate = 400
    sensor.set_sample_rate(sensor_sample_rate)

    # Set the number of samples to be averaged per each reading
    sensor_fifo_average = 8
    sensor.set_fifo_average(sensor_fifo_average)

    # Set LED brightness to a medium value
    sensor.set_active_leds_amplitude(MAX30105_PULSE_AMP_MEDIUM)

    # Expected acquisition rate: 400 Hz / 8 = 50 Hz
    actual_acquisition_rate = int(sensor_sample_rate / sensor_fifo_average)

    sleep(1)

    print(
        "Starting data acquisition from RED & IR registers...",
        "press Ctrl+C to stop.",
        "\n",
    )
    sleep(1)

    # Initialize the heart rate monitor
    hr_monitor = HeartRateMonitor(
        # Select a sample rate that matches the sensor's acquisition rate
        sample_rate=actual_acquisition_rate,
        # Select a significant window size to calculate the heart rate (2-5 seconds)
        window_size=int(actual_acquisition_rate * 3),
    )

    # Setup to calculate the heart rate every 2 seconds
    hr_compute_interval = 2  # seconds
    ref_time = ticks_ms()  # Reference time
    display_mode = 0  # Start with the first mode
    last_switch_time = ticks_ms()  # Record the time when we last switched the display
    display_interval = 3000  # Change display every 2000 milliseconds (2 seconds)

    # Define the emergency melody and durations
    emergency_melody = [1000, 1200, 1400, 1600, 1800, 2000]  # Frequencies in Hz
    emergency_durations = [100, 100, 100, 100, 100, 100]  # Durations in milliseconds

    while True:
        current_time = ticks_ms()
        
        # Read temperature in Celsius and Fahrenheit
        temperature, temperature_f = read_lm35_temperature()
        
        accel_x, accel_y, accel_z, gyro_x, gyro_y, gyro_z = read_data()
        
        # Read the ECG sensor value
        ecg_value = adc_2.read()
        
        # Update min and max values if necessary
        if ecg_value > max_val:
            max_val = ecg_value
        if ecg_value < min_val:
            min_val = ecg_value
   
        # Check sensor data
        sensor.check()

        if sensor.available():
            # Gather the readings
            red_reading = sensor.pop_red_from_storage()
            ir_reading = sensor.pop_ir_from_storage()
            red_samples.append(red_reading)
            ir_samples.append(ir_reading)

            # Add the IR reading to the heart rate monitor
            hr_monitor.add_sample(ir_reading)
            
            # Calculate SpO2 periodically
            if len(red_samples) > 100 and len(ir_samples) > 100:  # Ensure enough samples
                spo2 = calculate_spo2(red_samples, ir_samples)
                red_samples.clear()  # Clear samples after calculation
                ir_samples.clear()

        # Periodically calculate the heart rate every `hr_compute_interval` seconds
        if ticks_diff(ticks_ms(), ref_time) / 1000 > hr_compute_interval:
            # Calculate the heart rate
            heart_rate = hr_monitor.calculate_heart_rate()

            # Check if it's time to switch the display mode
            if ticks_diff(current_time, last_switch_time) > display_interval:
                display_mode = (display_mode + 1) % 4  # Cycle through 0, 1, 2, 3 modes
                last_switch_time = current_time  # Update the last switch time

                oled.fill(0)  # Clear the display for new data
                if display_mode == 0:
                    # Display temperature
                    oled.text('Body Temperature', 0, 0)                  
                    font_writer.set_textpos(30, 15)
                    font_writer.printstring('{:.2f} C'.format(temperature))
                    font_writer.set_textpos(30, 40)
                    font_writer.printstring('{:.2f} F'.format(temperature_f))
                elif display_mode == 1:
                    # Display heart rate and SpO2
                    if heart_rate is not None:
                        oled.text('Hrt Rate & SpO2', 0, 0)                        
                        font_writer.set_textpos(30, 15)
                        font_writer.printstring('{:.0f} BPM'.format(heart_rate))
                        if spo2 is not None:
                            font_writer.set_textpos(30, 40)
                            font_writer.printstring('{:.1f}%'.format(spo2))
                        else:
                            oled.text('Hrt Rate & SpO2', 0, 0)  
                            font_writer.set_textpos(30, 20)
                            font_writer.printstring('N/A')
                    else:
                        oled.text('Hrt Rate & SpO2', 0, 0)  
                        font_writer.set_textpos(30, 20)
                        font_writer.printstring('N/A')
                elif display_mode == 2:
                    font_writer.set_textpos(40, 0)
                    font_writer.printstring("ECG")
                    oled.text("Min value: {}".format(min_val), 0, 30)
                    oled.text("Max value: {}".format(max_val), 0, 50)
                elif display_mode == 3:
                    # Display accelerometer and gyroscope data
                    oled.text("Fall Parameters", 0, 0)
                    oled.text("Gyro: X={}".format(gyro_x), 0, 20)
                    oled.text("Y={}, Z={}".format(gyro_y, gyro_z), 0, 40)
                    
                oled.show()  # Update the display with new data

                # Check emergency conditions and activate buzzer if necessary
                if (spo2 is not None and (spo2 < 75 or spo2 > 100)) or \
                   (temperature < 35 or temperature > 37.4) or \
                   (gyro_x < 65000 or gyro_x > 65200 and gyro_y > 200 and gyro_z > 200):
                    # Activate the buzzer with the emergency melody
                    for freq, duration in zip(emergency_melody, emergency_durations):
                        buzzer.freq(freq)  # Set frequency
                        buzzer.duty(512)   # Set duty cycle to 50%
                        sleep(duration)  # Play the tone for the specified duration in ms
                    buzzer.duty(0)  # Deactivate the buzzer after the melody
                else:
                    # Deactivate the buzzer
                    buzzer.duty(0)

            # Reset the reference time
            ref_time = ticks_ms()

        sleep(1)  # Add a small delay to reduce CPU usage


if __name__ == "__main__":
    main()
