from flask import Flask, request, jsonify, render_template
from datetime import datetime
from flask_cors import CORS
import os
import json


WHITELIST_FILE = "whitelist.json"
ROUTERS_FILE = "routers.json"
CONNECTED_FILE = "connected_devices.json"


# Load existing whitelist from file


app = Flask(__name__)
CORS(app)
router_statuses = {}
# In-memory storage (replace with DB for production)
if os.path.exists(WHITELIST_FILE):
    with open(WHITELIST_FILE, "r") as f:
        whitelisted_users = json.load(f)
else:
    whitelisted_users = {}

if os.path.exists(ROUTERS_FILE):
    with open(ROUTERS_FILE, "r") as f:
        registered_routers = json.load(f)
else:
    registered_routers = {}

if os.path.exists(CONNECTED_FILE):
    with open(CONNECTED_FILE, "r") as f:
        connected_devices_store = json.load(f)
else:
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
    with open(ROUTERS_FILE, "w") as f:
        json.dump(registered_routers, f, indent=2)
    return jsonify({"status": "success", "message": "Router registered successfully."})

@app.route('/api/users', methods=['POST'])
def add_user():
    data = request.get_json()
    email = data.get("email")
    if not email:
        return jsonify({"status": "error", "message": "Email is required."}), 400
    whitelisted_users[email] = True
    with open(WHITELIST_FILE, "w") as f:
        json.dump(whitelisted_users, f, indent=2)
    return jsonify({"status": "success", "message": f"{email} added to whitelist."})

@app.route('/api/users/toggle', methods=['PATCH'])
def toggle_user():
    data = request.get_json()
    email = data.get("email")
    is_enabled = data.get("is_enabled")
    if email not in whitelisted_users:
        return jsonify({"status": "error", "message": "User not found."}), 404
    whitelisted_users[email] = bool(is_enabled)
    with open(WHITELIST_FILE, "w") as f:
        json.dump(whitelisted_users, f, indent=2)
    return jsonify({"status": "success", "message": f"{email} updated."})

@app.route('/api/users', methods=['GET'])
def list_users():
    return jsonify({
        "status": "success",
        "users": [{"email": email, "is_enabled": status} for email, status in whitelisted_users.items()]
    })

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

    # 1. Validate email
    if user_email not in whitelisted_users:
        return jsonify({"status": "error", "message": "User not registered."}), 403
    if not whitelisted_users[user_email]:
        return jsonify({"status": "error", "message": "User access disabled."}), 403

    # 2. Lookup router IP
    router_info = registered_routers.get(router_id)
    if not router_info or not router_info.get("ip_address"):
        return jsonify({"status": "error", "message": "Router not found or missing IP."}), 404

    router_ip = router_info["ip_address"]

    connected_devices_store.setdefault(router_id, []).append({
    "user_email": user_email,
    "mac": device_mac,
    "authenticated_at": datetime.utcnow().isoformat()
})

    # 3. Remotely allow MAC address via SSH
    #try:
        #subprocess.run([
            #"ssh", f"root@{router_ip}",
            #f"nft add element inet filter auth_users {{ {device_mac} }}"
        #], check=True)
    #except subprocess.CalledProcessError:
        #return jsonify({"status": "error", "message": "Failed to update firewall on router."}), 500
    with open(CONNECTED_FILE, "w") as f:
        json.dump(connected_devices_store, f, indent=2)

    return jsonify({
        "status": "success",
        "message": "User authenticated and access granted.",
        "session_token": "dummy_session_token_123"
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

    devices = connected_devices_store.get(router_id, [])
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

@app.route('/')
def dashboard():
    return render_template('dashboard.html')


@app.route('/api/routers', methods=['GET'])
def get_registered_routers():
    return jsonify({
        "status": "success",
        "routers": [
            {"router_id": r_id, **info}
            for r_id, info in registered_routers.items()
        ]
    })

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
