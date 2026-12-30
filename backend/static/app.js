// Dashboard: asks the backend for new data every 2 seconds.
const REFRESH_MS = 2000;
const $ = (id) => document.getElementById(id);
const waiting = {}; // room id -> fan state we asked for and are waiting to see
let threshold = 32;
let points = [];

const clock = (seconds) => new Date(seconds * 1000).toLocaleTimeString();

async function getJson(url, options) {
  const response = await fetch(url, options);
  const body = await response.json();
  if (!response.ok) throw new Error(body.error || "Request failed");
  return body;
}

function makeCard(room) {
  const card = document.createElement("article");
  card.id = room.id;
  card.innerHTML = `
    <h3></h3>
    <p class="id"></p>
    <p class="temperature"></p>
    <p class="humidity"></p>
    <p class="status"></p>
    <p class="detail"></p>
    <button type="button"></button>`;
  card.querySelector("h3").textContent = room.name;
  card.querySelector("button").addEventListener("click", (event) => {
    sendCommand(room, event.currentTarget.dataset.fan);
  });
  $("rooms").append(card);
  $("chart-room").add(new Option(`${room.id} ${room.name}`, room.id));
  return card;
}

function updateCard(room) {
  const card = $(room.id) || makeCard(room);
  const hasData = room.temperature !== null;
  const set = (selector, text) => { card.querySelector(selector).textContent = text; };

  card.className = `room ${room.online ? room.status : ""}`;
  set(".id", hasData ? `${room.id}, data from ${room.source}` : room.id);
  set(".temperature", hasData ? `${room.temperature.toFixed(1)} °C` : "–");
  set(".humidity", hasData ? `Humidity ${Math.round(room.humidity)}%` : "");

  if (!hasData) set(".status", "No data yet");
  else if (!room.online) set(".status", "Offline");
  else set(".status", room.status);
  set(".detail", hasData ? `Fan ${room.fan}, last seen ${clock(room.last_seen)}` : "Start the Wokwi simulation");

  if (waiting[room.id] === room.fan) {
    $("message").textContent = `${room.name}: fan is now ${room.fan}.`;
    delete waiting[room.id];
  }
  const button = card.querySelector("button");
  button.dataset.fan = room.fan === "on" ? "off" : "on";
  button.textContent = room.fan === "on" ? "Turn fan off" : "Turn fan on";
  button.disabled = !room.online;
}

async function sendCommand(room, fan) {
  try {
    await getJson(`api/rooms/${room.id}/command`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ fan }),
    });
    waiting[room.id] = fan;
    $("message").textContent = `${room.name}: command sent, waiting for the room to confirm…`;
  } catch (error) {
    $("message").textContent = `${room.name}: ${error.message}`;
  }
}

function drawChart() {
  const box = $("chart");
  if (points.length < 2) {
    box.innerHTML = '<p class="empty">Not enough readings yet.</p>';
    return;
  }
  const width = box.clientWidth;
  const height = box.clientHeight;
  const area = { left: 44, right: width - 48, top: 28, bottom: height - 26 };
  const x = (i) => area.left + (i / (points.length - 1)) * (area.right - area.left);
  // The axis covers all readings and the HOT line, rounded out to 5 degrees
  const values = points.map((p) => p.temperature).concat(threshold);
  const low = Math.floor((Math.min(...values) - 1) / 5) * 5;
  const high = Math.ceil((Math.max(...values) + 1) / 5) * 5;
  const y = (value) => area.bottom - ((value - low) / (high - low)) * (area.bottom - area.top);
  const line = points.map((p, i) => `${x(i).toFixed(1)},${y(p.temperature).toFixed(1)}`).join(" ");
  const last = points[points.length - 1];

  const grid = [low, (low + high) / 2, high].map((value) => `
    <line x1="${area.left}" x2="${area.right}" y1="${y(value)}" y2="${y(value)}" stroke="#dce1e6"/>
    <text x="${area.left - 8}" y="${y(value) + 4}" text-anchor="end">${value}°</text>`).join("");

  box.innerHTML = `
    <svg width="${width}" height="${height}" role="img" aria-label="Temperature over time, now ${last.temperature} °C">
      ${grid}
      <line x1="${area.left}" x2="${area.right}" y1="${y(threshold)}" y2="${y(threshold)}"
            stroke="#59616a" stroke-width="1.5" stroke-dasharray="6 4"/>
      <text x="${area.left + 4}" y="${y(threshold) - 6}">Hot at ${threshold} °C</text>
      <polyline points="${line}" fill="none" stroke="#257de0" stroke-width="2" stroke-linejoin="round"/>
      <circle cx="${area.right}" cy="${y(last.temperature)}" r="5" fill="#257de0" stroke="#fff" stroke-width="2"/>
      <text class="value" x="${area.right + 9}" y="${y(last.temperature) + 4}">${last.temperature.toFixed(1)}°</text>
      <text x="${area.left}" y="${height - 6}">${clock(points[0].created_at)}</text>
      <text x="${area.right}" y="${height - 6}" text-anchor="end">${clock(last.created_at)}</text>
      <line id="cursor" y1="${area.top}" y2="${area.bottom}" stroke="#191919" visibility="hidden"/>
    </svg>
    <div class="tip" hidden></div>`;

  box.onpointermove = (event) => {
    const position = event.clientX - box.getBoundingClientRect().left;
    const share = (position - area.left) / (area.right - area.left);
    const i = Math.max(0, Math.min(points.length - 1, Math.round(share * (points.length - 1))));
    const cursor = $("cursor");
    cursor.setAttribute("x1", x(i));
    cursor.setAttribute("x2", x(i));
    cursor.setAttribute("visibility", "visible");
    const tip = box.querySelector(".tip");
    tip.hidden = false;
    tip.textContent = `${points[i].temperature} °C, humidity ${points[i].humidity}% at ${clock(points[i].created_at)}`;
    tip.style.left = `${Math.min(x(i), width - tip.offsetWidth)}px`;
  };
  box.onpointerleave = drawChart;
}

function drawTable() {
  $("chart-table").replaceChildren(...points.slice(-10).reverse().map((p) => {
    const row = document.createElement("tr");
    [clock(p.created_at), `${p.temperature} °C`, `${p.humidity}%`, p.fan].forEach((text) => { row.insertCell().textContent = text; });
    return row;
  }));
}

function drawAlerts(alerts) {
  if (alerts.length === 0) {
    $("alerts").innerHTML = '<li class="empty">No room has been hot yet.</li>';
    return;
  }
  $("alerts").replaceChildren(...alerts.map((alert) => {
    const item = document.createElement("li");
    const detail = document.createElement("span");
    item.textContent = `${alert.name} is hot`;
    detail.textContent = `${alert.temperature} °C at ${clock(alert.created_at)}`;
    item.append(detail);
    return item;
  }));
}

async function refreshChart() {
  points = await getJson(`api/rooms/${$("chart-room").value}/history`);
  if (!$("chart").matches(":hover")) drawChart(); // keep the tooltip still
  drawTable();
}

async function refresh() {
  try {
    const rooms = await getJson("api/rooms");
    const firstLoad = $("chart-room").options.length === 0;
    threshold = rooms[0].threshold;
    rooms.forEach(updateCard);
    if (firstLoad) $("chart-room").value = "room-02"; // always has simulated data
    drawAlerts(await getJson("api/alerts"));
    await refreshChart();
    $("connection").textContent = `Live, updated ${new Date().toLocaleTimeString()}`;
  } catch (error) {
    $("connection").textContent = "Cannot reach the backend, retrying…";
  }
  setTimeout(refresh, REFRESH_MS);
}

$("chart-room").addEventListener("change", refreshChart);
window.addEventListener("resize", drawChart);
refresh();
