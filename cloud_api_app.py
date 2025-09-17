from flask import Flask, request, jsonify
from datetime import datetime
app = Flask(__name__)

# In-memory storage for demonstration (replace with DB in production)
registered_routers = {}
router_statuses = {}
connected_devices_store = {}
alerts_store = [
    {"alert_id": 1, "router_id": "router123", "type": "offline", "message": "Router offline for 10 minutes."},
    {"alert_id": 2, "router_id": "router456", "type": "high_cpu", "message": "CPU usage exceeded 90%."}
]

@app.route('/api/router/register', methods=['POST'])
def register_router():
    data = request.get_json()
    router_id = data.get('router_id')
    site_id = data.get('site_id')
    if not router_id or not site_id:
        return jsonify({"status": "error", "message": "Missing required field: router_id or site_id."}), 400

    registered_routers[router_id] = {
        "site_id": site_id,
        "firmware_version": data.get('firmware_version', ''),
        "ip_address": data.get('ip_address', ''),
        "metadata": data.get('metadata', {})
    }
    return jsonify({"status": "success", "message": "Router registered successfully."})


@app.route('/api/authenticate', methods=['POST'])
def authenticate_user():
    data = request.get_json()
    router_id = data.get('router_id')
    user_email = data.get('user_email')
    device_mac = data.get('device_mac')

    if not router_id or not user_email or not device_mac:
        return jsonify({
            "status": "error",
            "message": "Missing required fields: router_id, user_email, or device_mac."
        }), 400

    # Store the device info under router_id
    if router_id not in connected_devices_store:
        connected_devices_store[router_id] = []

    connected_devices_store[router_id].append({
        "user_email": user_email,
        "mac": device_mac,
        "authenticated_at": str(datetime.now())
    })

    # Return dummy token for now
    session_token = "dummy_session_token_123"

    return jsonify({
        "status": "success",
        "message": "User authenticated.",
        "session_token": session_token
    })


@app.route('/api/router/status', methods=['POST'])
def router_status():
    data = request.get_json()
    router_id = data.get('router_id')
    uptime = data.get('uptime')
    cpu_load = data.get('cpu_load')
    mem_usage = data.get('mem_usage')

    if not router_id or uptime is None:
        return jsonify({
            "status": "error",
            "message": "Missing required fields: router_id or uptime."
        }), 400

    router_statuses[router_id] = {
        "uptime": uptime,
        "cpu_load": cpu_load,
        "mem_usage": mem_usage
    }
    return jsonify({
        "status": "success",
        "message": f"Status updated for router {router_id}."
    })

@app.route('/api/devices/connected', methods=['GET'])
def connected_devices():
    router_id = request.args.get('router_id')

    if not router_id:
        return jsonify({
            "status": "error",
            "message": "Missing required parameter: router_id."
        }), 400

    # Fetch from store or return dummy data
    devices = connected_devices_store.get(router_id, [
        {"mac": "00:11:22:33:44:55", "ip": "192.168.1.100", "hostname": "device1"},
        {"mac": "66:77:88:99:AA:BB", "ip": "192.168.1.101", "hostname": "device2"}
    ])

    return jsonify({
        "status": "success",
        "router_id": router_id,
        "connected_devices": devices
    })

@app.route('/api/alerts', methods=['GET', 'POST'])
def alerts():
    if request.method == 'GET':
        return jsonify({
            "status": "success",
            "alerts": alerts_store
        })

    elif request.method == 'POST':
        data = request.get_json()
        router_id = data.get("router_id")
        alert_type = data.get("type")
        message = data.get("message")

        if not router_id or not alert_type or not message:
            return jsonify({"status": "error", "message": "Missing required fields."}), 400

        alert_id = len(alerts_store) + 1
        alerts_store.append({
            "alert_id": alert_id,
            "router_id": router_id,
            "type": alert_type,
            "message": message
        })

        return jsonify({
            "status": "success",
            "message": f"Alert {alert_id} recorded."
        })


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)

