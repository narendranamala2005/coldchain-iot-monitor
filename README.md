# Smart Cold-Chain & Vaccine Spoilage Monitor (End-to-End IoT)

A real-time, bidirectional IoT telemetry and predictive alerting system built entirely in Python. Simulated edge hardware (ESP32 + sensors) streams environmental data over MQTT to a cloud Python analytics dashboard that detects thermal drift before vaccine spoilage occurs and triggers closed-loop hardware alarms.

## Live Demo


https://github.com/user-attachments/assets/1f371b2c-d8d1-4a3e-b071-bea19372cea2








## System Architecture

```text
[ESP32 + DHT22 + LDR + Buzzer (MicroPython)]
              │  JSON Telemetry (MQTT)
              ▼
   [HiveMQ Cloud MQTT Broker]
              │  Bidirectional Pub/Sub
              ▼
[Python Analytics & Streamlit Dashboard] ──(PRE_ALERT Command)──► [ESP32 Buzzer]
```

## Key Engineering Highlights
* **Predictive vs. Reactive Alerting:** Instead of waiting for temperature to cross the `8.0°C` spoilage limit, the backend computes sliding-window rate-of-rise ($\Delta T / \Delta t$) and moving averages to forecast breaches early and issue `PRE_ALERT` warnings.
* **Bidirectional Cloud-to-Device Control:** Uses persistent MQTT pub/sub topics (`/telemetry` and `/command`) so cloud anomalies immediately trigger audible buzzer alerts on the edge microcontroller.
* **Hardware-Aware Pin Mapping:** Routes the analog photoresistor (door-open light detector) to **ESP32 GPIO 34 (ADC1)** to avoid ADC2 hardware conflicts with the Wi-Fi driver during active wireless streaming.
* **Audit Compliance Export:** Generates downloadable CSV telemetry logs for cold-chain quality verification.

## Tech Stack
* **Edge Firmware:** MicroPython, ESP32 (`umqtt.simple`, `dht`, `machine.ADC`, `machine.PWM`)
* **Hardware Simulation:** Wokwi (ESP32 DevKit v4, DHT22, Photoresistor LDR, Piezo Buzzer)
* **Messaging Protocol:** MQTT via HiveMQ Broker
* **Cloud Backend & UI:** Python, Paho-MQTT, Pandas, Streamlit

## How to Run Locally

1. **Start the Edge Simulation:**
   * Open [Wokwi](https://wokwi.com) and start a **MicroPython on ESP32** project.
   * Copy the contents of `wokwi/diagram.json` and `wokwi/main.py` into the Wokwi editor and click **Start Simulation**.

2. **Launch the Cloud Dashboard:**
   ```bash
   pip install -r requirements.txt
   python -m streamlit run app.py
   ```
