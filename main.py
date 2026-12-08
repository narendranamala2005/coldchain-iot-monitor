import network
import time
import ujson
import dht
from machine import Pin, ADC, PWM
from umqtt.simple import MQTTClient

# 1. Configuration
DEVICE_ID = "NARENDRA69"
MQTT_BROKER = "broker.hivemq.com"
TOPIC_TELEMETRY = f"{DEVICE_ID}/telemetry"
TOPIC_COMMAND = f"{DEVICE_ID}/command"

# 2. Initialize Sensors & Buzzer
dht_sensor = dht.DHT22(Pin(15))
ldr = ADC(Pin(34))
ldr.atten(ADC.ATTN_11DB)  # Full 0 - 3.3V reading range (0 to 4095)

buzzer = PWM(Pin(13))
buzzer.duty(0)  # Start silent

cloud_alert = False


def beep(frequency=1000, duration=0.2):
    buzzer.freq(frequency)
    buzzer.duty(512)
    time.sleep(duration)
    buzzer.duty(0)


# 3. Handle Incoming Commands from Python Cloud App
def on_message(topic, msg):
    global cloud_alert
    command = msg.decode("utf-8")
    print("Cloud Command Received:", command)
    if command == "PRE_ALERT":
        cloud_alert = True
    elif command == "CLEAR":
        cloud_alert = False


# 4. Connect to Wokwi Virtual Wi-Fi
print("Connecting to Wi-Fi...", end="")
wifi = network.WLAN(network.STA_IF)
wifi.active(True)
wifi.connect("Wokwi-GUEST", "")
while not wifi.isconnected():
    print(".", end="")
    time.sleep(0.2)
print(" Connected!")

# 5. Connect to MQTT Broker
client = MQTTClient(DEVICE_ID + "_esp", MQTT_BROKER)
client.set_callback(on_message)
client.connect()
client.subscribe(TOPIC_COMMAND)
print("Connected to MQTT Broker:", MQTT_BROKER)

# 6. Main Sensor Loop
while True:
    try:
        client.check_msg()  # Check for incoming cloud commands

        dht_sensor.measure()
        temp = dht_sensor.temperature()
        hum = dht_sensor.humidity()

        # In Wokwi LDR module, lower ADC value = brighter light (door open)
        light_raw = ldr.read()
        door_open = light_raw < 1500

        payload = ujson.dumps({
            "temp": temp,
            "humidity": hum,
            "light_raw": light_raw,
            "door_open": door_open
        })

        client.publish(TOPIC_TELEMETRY, payload)
        print("Published:", payload)

        # Local safety alarm OR cloud predictive alarm
        if temp > 8.0 or temp < 2.0:
            beep(2000, 0.3)  # Urgent high-pitch alarm
        elif cloud_alert:
            beep(900, 0.15)  # Early warning beep from cloud

    except Exception as e:
        print("Sensor/Network error:", e)

    time.sleep(2)
