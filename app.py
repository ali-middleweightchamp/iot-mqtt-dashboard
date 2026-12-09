"""Real-time IoT dashboard: MQTT -> Flask JSON API -> auto-updating page."""
import logging
import os
import time

from flask import Flask, jsonify

import config
from mqtt_service import MqttService
from sensor_store import SensorStore

app = Flask(__name__)
store = SensorStore()
service = MqttService(store)

PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><title>IoT Monitoring Dashboard</title>
<style>
body{font-family:Arial,sans-serif;margin:24px;background:#f4f6f8;color:#222}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}
.card{background:#fff;border-radius:8px;padding:16px;box-shadow:0 1px 3px #0003}
.card h3{margin:0 0 8px}td{padding:2px 12px 2px 0}.muted{color:#888}
#status{padding:4px 10px;border-radius:12px;color:#fff;background:#c0392b}
#status.ok{background:#27ae60}
</style></head><body>
<h1>IoT Monitoring Dashboard <span id="status">MQTT: connecting</span></h1>
<p class="muted" id="broker"></p>
<div class="grid" id="cards"></div>
<script>
const TOPICS = %TOPICS%;
async function refresh() {
  try {
    const [s, d] = await Promise.all([fetch('/api/status').then(r=>r.json()), fetch('/api/sensors').then(r=>r.json())]);
    const st = document.getElementById('status');
    st.textContent = 'MQTT: ' + (s.mqtt_connected ? 'connected' : 'disconnected');
    st.className = s.mqtt_connected ? 'ok' : '';
    document.getElementById('broker').textContent = 'Broker ' + s.broker + ' | ignored messages: ' + s.ignored_messages;
    document.getElementById('cards').innerHTML = TOPICS.map(t => {
      const item = d[t];
      if (!item) return '<div class="card"><h3>'+t+'</h3><span class="muted">No data yet</span></div>';
      const rows = Object.entries(item.values).map(([k,v]) => '<tr><td>'+k+'</td><td><b>'+v+'</b></td></tr>').join('');
      const age = Math.round(Date.now()/1000 - item.updated);
      return '<div class="card"><h3>'+t+'</h3><table>'+rows+'</table><div class="muted">updated '+age+' s ago</div></div>';
    }).join('');
  } catch (e) {
    document.getElementById('status').textContent = 'Server unreachable';
  }
}
refresh(); setInterval(refresh, 1000);
</script></body></html>"""


@app.route("/")
def index():
    import json
    return PAGE.replace("%TOPICS%", json.dumps(config.TOPICS))


@app.route("/api/sensors")
def sensors():
    return jsonify(store.snapshot())


@app.route("/api/status")
def status():
    return jsonify({
        "mqtt_connected": service.connected,
        "broker": f"{config.MQTT_HOST}:{config.MQTT_PORT}",
        "topics": config.TOPICS,
        "ignored_messages": service.errors,
        "time": time.time(),
    })


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    service.start()
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), threaded=True)
