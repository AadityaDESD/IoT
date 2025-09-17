from pymodbus.client import ModbusSerialClient

SERIAL_PORT = "/dev/ttyS0"
BAUDRATE = 9600
SLAVE_ID = 1

def write_to_plc(address, value):
    client = ModbusSerialClient(
        port=SERIAL_PORT,
        baudrate=BAUDRATE,
        parity='N',
        stopbits=1,
        bytesize=8,
        timeout=1
    )

    client.unit_id = SLAVE_ID

    if not client.connect():
        print("[ERROR] Could not connect to PLC on serial port.")
        return

    try:
        result = client.write_coil(address, value)
        if result.isError():
            print(f"[ERROR] Modbus write failed at address {address}")
        else:
            print(f"[REAL] Successfully wrote value {value} to PLC coil at address {address}")
    finally:
        client.close()
