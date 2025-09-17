
# OCF Virtual Device + Onboarding Tool

This project simulates an Open Connectivity Foundation (OCF)-style virtual IoT device using the CoAP protocol. It includes a test client for registering and controlling the device.

---

##  Files

- `OCF_simpleserver.py`: The main CoAP server simulating OCF resources (like binaryswitch, light, etc.)
- `test_ocf_client.py`: A CLI-based test client to interact with the server
- `ocf_flow_diagram.png`: Visual flow showing how the components interact

---

##  How to Use

### 1. Start the virtual device (CoAP server)

```bash
python3 OCF_simpleserver.py
```

This will start a local CoAP server with the following resources:
- `/binaryswitch`
- `/a/light`
- `/register`
- `/virtual1` ... `/virtual5`

### 2. Run the test client

```bash
python3 test_ocf_client.py
```

You'll be prompted with options:
- GET `/binaryswitch`
- POST to `/binaryswitch`
- GET `/a/light`
- POST to `/a/light`
- POST to `/register` with device info

---

##  Flow Diagram

Refer to `ocf_flow_diagram.png` for the full control and communication sequence between:
- Test Client
- OCF Virtual Server
- (Future) Cloud API Integration

---


