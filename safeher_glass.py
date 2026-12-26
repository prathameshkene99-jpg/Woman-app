"""SafeHer - women's safety GPS app.
Run:  python safeher.py
Then open http://127.0.0.1:8000 and allow location.
"""
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST, PORT = "127.0.0.1", 8000

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SafeHer</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
<style>
*{box-sizing:border-box;margin:0;padding:0;font-family:Inter,system-ui,sans-serif}
body{background:#e8ebf0;color:#14141a;height:100dvh;overflow:hidden}
main{max-width:430px;margin:auto;height:100dvh;position:relative;overflow:hidden}
#map{position:absolute;inset:0 0 300px;display:grid;place-items:center;color:#8a8f99;font-size:13px;isolation:isolate;
  background:#e8ebf0 linear-gradient(#fff 3px,transparent 3px) 0 0/100% 90px}
#map.leaflet-container{display:block}
header{position:absolute;top:14px;left:14px;right:14px;z-index:10}
.search{display:flex;background:#fff;border-radius:30px;padding:5px;box-shadow:0 6px 24px #0002}
.search input{flex:1;min-width:0;border:0;outline:0;padding:0 16px;font-size:15px}
.search button{border:0;border-radius:24px;background:#6d28d9;color:#fff;padding:12px 20px;font-weight:700}
#status{display:inline-block;background:#fff;border-radius:20px;padding:6px 12px;margin-top:8px;font-size:12px;box-shadow:0 2px 10px #0001}
.sheet{position:absolute;left:0;right:0;bottom:0;max-height:75%;overflow:auto;z-index:10;background:#fff;
  border-radius:28px 28px 0 0;padding:10px 18px 20px;box-shadow:0 -8px 30px #0002}
.bar{width:40px;height:5px;border-radius:5px;background:#ddd;margin:0 auto 16px}
#sos{width:100%;border:0;border-radius:18px;padding:16px;background:linear-gradient(135deg,#ff4d5e,#d90429);color:#fff;
  font-size:19px;font-weight:800;box-shadow:0 8px 20px #d904294d;user-select:none;-webkit-user-select:none;touch-action:none}
#sos:active{transform:scale(.97)}
#sos small{display:block;font-size:12px;font-weight:400}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin:16px 0}
.tile{border:0;background:none;font-size:12px;font-weight:600;color:#14141a}
.tile i{display:grid;place-items:center;width:56px;height:56px;margin:0 auto 6px;border-radius:18px;background:#f3effc;font-style:normal;font-size:24px}
.row{display:flex;gap:8px;margin-bottom:10px}
.btn{flex:1;display:block;width:100%;border:0;border-radius:14px;padding:13px;background:#f3f3f6;color:#14141a;
  font-size:14px;font-weight:700;text-align:center;text-decoration:none}
summary{font-size:14px;font-weight:700;padding:8px 0}
details input{width:100%;padding:13px;border:1px solid #e3e3e8;border-radius:14px;margin-top:8px;font-size:15px}
details .btn{margin-top:8px;background:#6d28d9;color:#fff}
#call{display:none;position:fixed;inset:0;background:#111;color:#fff;z-index:9999;text-align:center;padding:90px 30px}
#call h2{font-size:34px}
#call .btn{margin-top:200px;background:#e5484d;color:#fff}

/* glass theme */
#map{inset:0}
.leaflet-bottom{bottom:325px}
#map{background:linear-gradient(160deg,#2b1055,#7b2ff7,#f107a3);color:#fff}
.search,#status,.sheet{background:rgba(255,255,255,.55);backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);border:1px solid rgba(255,255,255,.7)}
.search input{background:transparent;color:#14141a}
.search input::placeholder{color:#444}
.tile i,.btn,details input{background:rgba(255,255,255,.6);border:1px solid rgba(255,255,255,.8)}
details .btn{background:#6d28d9}
.sheet{background:linear-gradient(160deg,rgba(255,255,255,.65),rgba(216,180,254,.55))}
</style>
</head>
<body>
<main>
  <div id="map">Loading map...</div>
  <header>
    <form class="search" onsubmit="go(event)"><input id="dest" placeholder="Where are you going?"><button>Go</button></form>
    <p id="status">Finding your location...</p>
  </header>
  <div class="sheet">
    <div class="bar"></div>
    <button id="sos">SOS<small>Hold for 2 seconds</small></button>
    <div class="grid">
      <button class="tile" onclick="share()"><i>📍</i>Share</button>
      <button class="tile" onclick="fakeCall()"><i>📞</i>Fake call</button>
      <button class="tile" onclick="nearby('police station')"><i>👮</i>Police</button>
      <button class="tile" onclick="nearby('hospital')"><i>🏥</i>Hospital</button>
    </div>
    <div class="row"><a class="btn" href="tel:112">Call 112</a><a class="btn" href="tel:181">Call 181</a></div>
    <details><summary>Trusted contact</summary>
      <input id="name" placeholder="Name">
      <input id="phone" type="tel" placeholder="Phone, e.g. 919876543210">
      <input type="button" class="btn" value="Save contact" onclick="save()">
    </details>
  </div>
</main>

<div id="call">
  <h2>Papa</h2><p>Incoming call...</p>
  <button class="btn" onclick="endCall()">End call</button>
</div>

<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script>
const $ = id => document.getElementById(id);
let pos = null, map = null, marker = null, holdTimer = null, ring = null;

if (window.L) {
  $('map').textContent = '';
  map = L.map('map', {zoomControl: false}).setView([20.59, 78.96], 4);
  L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png',
    {attribution: '&copy; OpenStreetMap'}).addTo(map);
} else {
  $('map').textContent = 'Map needs internet.';
}

if (navigator.geolocation) {
  navigator.geolocation.watchPosition(p => {
    const first = !pos;
    pos = [p.coords.latitude, p.coords.longitude];
    $('status').textContent = 'Live location (accuracy ' + Math.round(p.coords.accuracy) + ' m)';
    if (!map) return;
    if (!marker) marker = L.circleMarker(pos, {radius: 10, color: '#fff', fillColor: '#2563eb', fillOpacity: 1}).addTo(map);
    marker.setLatLng(pos);
    if (first) map.setView(pos, 16); else map.panTo(pos);
  }, e => $('status').textContent = 'Location error: ' + e.message,
  {enableHighAccuracy: true});
} else {
  $('status').textContent = 'This browser has no location support.';
}

function load() {
  try { return JSON.parse(localStorage.getItem('contact')) || {}; }
  catch (e) { return {}; }
}
function save() {
  const c = {name: $('name').value.trim(), phone: $('phone').value.replace(/\D/g, '')};
  if (c.phone.length < 10) return alert('Enter a valid phone number.');
  localStorage.setItem('contact', JSON.stringify(c));
  alert('Contact saved.');
}
$('name').value = load().name || '';
$('phone').value = load().phone || '';

function message(sos) {
  const head = sos ? 'SOS! I need help.' : 'Here is my location.';
  return pos ? head + ' https://maps.google.com/?q=' + pos[0] + ',' + pos[1]
             : head + ' (Location not available, please call me.)';
}
function share(sos) {
  const phone = load().phone || '';
  location.href = 'https://wa.me/' + phone + '?text=' + encodeURIComponent(message(sos));
}
function nearby(place) {
  const at = pos ? '/@' + pos[0] + ',' + pos[1] + ',15z' : '';
  location.href = 'https://www.google.com/maps/search/' + encodeURIComponent(place) + at;
}

const sos = $('sos');
sos.onpointerdown = () => holdTimer = setTimeout(() => {
  if (navigator.vibrate) navigator.vibrate([300, 100, 300]);
  share(true);
}, 2000);
sos.onpointerup = sos.onpointerleave = sos.onpointercancel = () => clearTimeout(holdTimer);
sos.oncontextmenu = e => e.preventDefault();

function go(e) {
  e.preventDefault();
  const d = $('dest').value.trim();
  if (d) location.href = 'https://www.google.com/maps/dir/?api=1&destination=' + encodeURIComponent(d);
}

function fakeCall() {
  setTimeout(() => {
    $('call').style.display = 'block';
    ring = setInterval(() => navigator.vibrate && navigator.vibrate(600), 1200);
  }, 3000);
}
function endCall() { $('call').style.display = 'none'; clearInterval(ring); }
</script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        body = PAGE.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    url = f"http://{HOST}:{PORT}"
    server = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"SafeHer running at {url}  (Ctrl+C to stop)")
    threading.Timer(1, webbrowser.open, [url]).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        server.server_close()
