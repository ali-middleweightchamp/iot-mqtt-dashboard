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
canvas{width:100%;height:46px;display:block;margin-top:4px}.lbl{font-size:12px;color:#555;margin-top:6px}
</style></head><body>
<h1>IoT Monitoring Dashboard <span id="status">MQTT: connecting</span></h1>
<p class="muted" id="broker"></p>
<div class="grid" id="cards"></div>
<script>
const TOPICS = %TOPICS%;
function draw(cv, pts) {
  const w = cv.width = cv.clientWidth * 2, h = cv.height = 92, g = cv.getContext('2d');
  g.clearRect(0, 0, w, h);
  if (pts.length < 2) return;
  const min = Math.min(...pts), max = Math.max(...pts), span = (max - min) || 1;
  g.strokeStyle = '#2980b9'; g.lineWidth = 3; g.beginPath();
  pts.forEach((v, i) => {
    const x = i / (pts.length - 1) * (w - 6) + 3, y = h - 6 - (v - min) / span * (h - 12);
    i ? g.lineTo(x, y) : g.moveTo(x, y);
  });
  g.stroke();
}
async function refresh() {
  try {
    const [s, d, hist] = await Promise.all([
      fetch('/api/status').then(r=>r.json()), fetch('/api/sensors').then(r=>r.json()),
      fetch('/api/history').then(r=>r.json())]);
    const st = document.getElementById('status');
    st.textContent = 'MQTT: ' + (s.mqtt_connected ? 'connected' : 'disconnected');
    st.className = s.mqtt_connected ? 'ok' : '';
    document.getElementById('broker').textContent = 'Broker ' + s.broker + ' | ignored messages: ' + s.ignored_messages;
    const charts = [];
    document.getElementById('cards').innerHTML = TOPICS.map(t => {
      const item = d[t];
      if (!item) return '<div class="card"><h3>'+t+'</h3><span class="muted">No data yet</span></div>';
      const rows = Object.entries(item.values).map(([k,v]) => '<tr><td>'+k+'</td><td><b>'+v+'</b></td></tr>').join('');
      const graphs = Object.entries(item.values).filter(([k,v]) => typeof v === 'number').map(([k]) => {
        const id = 'c' + charts.length;
        charts.push([id, (hist[t] || []).map(p => p.values[k]).filter(v => typeof v === 'number')]);
        return '<div class="lbl">'+k+' (last '+(hist[t]||[]).length+' samples)</div><canvas id="'+id+'"></canvas>';
      }).join('');
      const age = Math.round(Date.now()/1000 - item.updated);
      return '<div class="card"><h3>'+t+'</h3><table>'+rows+'</table>'+graphs+'<div class="muted">updated '+age+' s ago</div></div>';
    }).join('');
    charts.forEach(([id, pts]) => draw(document.getElementById(id), pts));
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


@app.route("/api/history")
def history():
    return jsonify(store.history())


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
