import json
from paho.mqtt import client as mqtt_client
import modbus_writer_real as modbus_writer

# Configuration
MQTT_BROKER = "125.6.44.125"
MQTT_PORT = 1883
MQTT_TOPIC = "yaim/master"
MQTT_USERNAME = "admin1"
MQTT_PASSWORD = "admin1"

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        print("MQTT listener connected successfully.")
        client.subscribe(MQTT_TOPIC)
    else:
        print("MQTT connection failed with code", rc)

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload.decode())
        print("Received cloud command:")
        print(json.dumps(payload, indent=2))

        payload_data = payload.get("data", {})

        valuetype = payload_data.get("valuetype")
        value = payload_data.get("contaminantvalue")

        if not valuetype or not value:
            print("Skipping: valuetype or contaminantvalue is empty.")
            return

        coil_address = int(valuetype) + 63
        modbus_writer.write_to_plc(coil_address, int(value))

    except json.JSONDecodeError:
        print("Invalid JSON received.")
    except Exception as e:
        print("Error processing message:", str(e))

def main():
    client = mqtt_client.Client()
    client.username_pw_set(MQTT_USERNAME, MQTT_PASSWORD)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(MQTT_BROKER, MQTT_PORT)
    client.loop_forever()

if __name__ == "__main__":
    main()
