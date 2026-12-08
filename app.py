import json
import time
from collections import deque
import pandas as pd
import paho.mqtt.client as mqtt
import streamlit as st

# Must match your Wokwi DEVICE_ID
DEVICE_ID = "NARENDRA69"
MQTT_BROKER = "broker.hivemq.com"
TOPIC_TELEMETRY = f"{DEVICE_ID}/telemetry"
TOPIC_COMMAND = f"{DEVICE_ID}/command"

st.set_page_config(page_title="Cold-Chain Vaccine Monitor", layout="wide")


@st.cache_resource
def init_mqtt():
    history = deque(maxlen=60)  # Stores last 60 readings (~2 mins)

    def on_connect(client, userdata, flags, reason_code, properties):
        client.subscribe(TOPIC_TELEMETRY)

    def on_message(client, userdata, msg):
        try:
            data = json.loads(msg.payload.decode("utf-8"))
            data["timestamp"] = time.time()
            data["time_str"] = time.strftime("%H:%M:%S")
            history.append(data)
        except Exception:
            pass

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(MQTT_BROKER, 1883, 60)
    client.loop_start()
    return client, history


mqtt_client, history = init_mqtt()

st.title("Smart Cold-Chain & Vaccine Spoilage Monitor")
st.caption(f"Live Telemetry Stream | Topic: `{TOPIC_TELEMETRY}` | Safe Range: 2.0°C – 8.0°C")

if len(history) == 0:
    st.info("Waiting for telemetry from Wokwi ESP32... Make sure your Wokwi simulation is running.")
    time.sleep(2)
    st.rerun()

df = pd.DataFrame(list(history))
latest = df.iloc[-1]

# --- Predictive Spoilage Analytics ---
status = "HEALTHY"
prediction_msg = "Temperature stable within safe cold-chain limits."
command_to_send = "CLEAR"

if latest["temp"] > 8.0 or latest["temp"] < 2.0:
    status = "CRITICAL BREACH"
    prediction_msg = f"IMMEDIATE SPOILAGE RISK: Temperature ({latest['temp']}°C) outside 2–8°C!"
    command_to_send = "PRE_ALERT"
elif len(df) >= 5:
    recent = df.tail(5)
    dt_minutes = (recent["timestamp"].iloc[-1] - recent["timestamp"].iloc[0]) / 60.0
    temp_change = recent["temp"].iloc[-1] - recent["temp"].iloc[0]

    if dt_minutes > 0:
        rate_per_min = temp_change / dt_minutes
        if rate_per_min > 0.15 and latest["temp"] > 4.5:
            mins_to_breach = (8.0 - latest["temp"]) / rate_per_min
            if mins_to_breach <= 5.0:
                status = "PREDICTIVE WARNING"
                prediction_msg = (
                    f"Rising at +{rate_per_min:.2f}°C/min — estimated breach of 8.0°C "
                    f"in {mins_to_breach:.1f} minutes!"
                )
                command_to_send = "PRE_ALERT"

# Send closed-loop command back to ESP32
mqtt_client.publish(TOPIC_COMMAND, command_to_send)

# --- Top KPI Metrics ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("Box Temperature", f"{latest['temp']:.1f} °C")
col2.metric("Humidity", f"{latest['humidity']:.1f} %")
col3.metric("Door Status", "OPEN" if latest["door_open"] else "CLOSED")
col4.metric("System Status", status)

# --- Alert Banners ---
if status == "CRITICAL BREACH":
    st.error(prediction_msg)
elif status == "PREDICTIVE WARNING":
    st.warning(prediction_msg)
else:
    st.success(prediction_msg)

if latest["door_open"]:
    st.warning("Container door is OPEN (light detected). Cold air escaping!")

# --- Live Temperature Trend Chart ---
st.subheader("Real-Time Temperature & Moving Average")
df["Moving Avg (5)"] = df["temp"].rolling(window=5, min_periods=1).mean()
chart_df = df.set_index("time_str")[["temp", "Moving Avg (5)"]]
st.line_chart(chart_df)

# --- Audit Log Export ---
csv_data = df[["time_str", "temp", "humidity", "door_open"]].to_csv(index=False).encode("utf-8")
st.download_button(
    label="Download Cold-Chain Compliance Log (CSV)",
    data=csv_data,
    file_name="coldchain_telemetry_log.csv",
    mime="text/csv",
)

# Auto-refresh dashboard every 2 seconds
time.sleep(2)
st.rerun()
