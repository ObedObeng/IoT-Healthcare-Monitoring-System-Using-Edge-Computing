from machine import Pin, I2C
import time
import ssd1306


# Define the I2C pins on the ESP32
i2c = I2C(scl=Pin(22), sda=Pin(21))

oled = ssd1306.SSD1306_I2C(128,64, i2c)

# MPU-6050 address
MPU6050_ADDR = 0x68

# Configure the MPU-6050
i2c.writeto_mem(MPU6050_ADDR, 0x6B, b'\x00')  # Power management register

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

# Main loop to read and print sensor data
while True:
    accel_x, accel_y, accel_z, gyro_x, gyro_y, gyro_z = read_data()
    print("Accelerometer: X={}, Y={}, Z={}".format(accel_x, accel_y, accel_z))
    oled.text("Accelerometer:", 0, 0)
    oled.text("X={}, Y={}, Z={}".format(accel_x, accel_y, accel_z), 0, 10)
    
    print("Gyroscope: X={}, Y={}, Z={}".format(gyro_x, gyro_y, gyro_z))
    oled.text("Gyroscope:", 0, 30)
    oled.text("X={}, Y={}, Z={}".format(gyro_x, gyro_y, gyro_z), 0, 40)
    
    oled.show()
    
    time.sleep(1)  
