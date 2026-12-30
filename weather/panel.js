// Part of EDX Live Weather, (c) EDX_X11. Open source under the GNU GPL v3.0: see LICENSE.
// Thistle's own weather panel: your places under your names for them, where you really are if you allow it, and the
// six places from the board. Forecasts come from Open-Meteo; the board's places come from EDX Live Weather's file.
"use strict";
const PAGES = "https://edx-x11.github.io/E_DX-s-weather-script/weather.json";
const SKY = { clear: "#f0a359", night: "#8c6bc7", cloud: "#9e8c99", rain: "#6694d9", snow: "#e0e6f5", storm: "#c45478", fog: "#b3aba8" };
const CODES = { 0: ["Clear", "clear"], 1: ["Mostly clear", "clear"], 2: ["Partly cloudy", "cloud"], 3: ["Overcast", "cloud"], 45: ["Fog", "fog"], 48: ["Freezing fog", "fog"], 51: ["Light drizzle", "rain"], 53: ["Drizzle", "rain"], 55: ["Heavy drizzle", "rain"], 56: ["Freezing drizzle", "rain"], 57: ["Freezing drizzle", "rain"], 61: ["Light rain", "rain"], 63: ["Rain", "rain"], 65: ["Heavy rain", "rain"], 66: ["Freezing rain", "rain"], 67: ["Freezing rain", "rain"], 71: ["Light snow", "snow"], 73: ["Snow", "snow"], 75: ["Heavy snow", "snow"], 77: ["Snow grains", "snow"], 80: ["Light showers", "rain"], 81: ["Showers", "rain"], 82: ["Heavy showers", "rain"], 85: ["Snow showers", "snow"], 86: ["Heavy snow showers", "snow"], 95: ["Thunderstorm", "storm"], 96: ["Thunder and hail", "storm"], 99: ["Thunder and hail", "storm"] };
const $ = (id) => document.getElementById(id), api = globalThis.browser ?? globalThis.chrome;
const clean = (v, max = 40) => (typeof v === "string" ? v.replace(/[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u202a-\u202e\u2066-\u2069]/g, "").trim().slice(0, max) : "");
const num = (v) => (typeof v === "number" && Number.isFinite(v) && Math.abs(v) < 10000 ? v : null);
const sky = (v) => (Object.hasOwn(SKY, v) && v !== "night" ? v : "cloud");
const fromFile = (c) => (c && typeof c === "object" ? { name: clean(c.name) || "Unknown", country: clean(c.country, 3), temp: num(c.temp_c), feels: num(c.feels_c), hum: num(c.humidity), wind: num(c.wind_kph), desc: clean(c.desc), icon: sky(c.icon), day: c.is_day !== false, hi: num(c.high_c), lo: num(c.low_c),
  days: Array.isArray(c.forecast) ? c.forecast.slice(0, 3).filter((d) => d && typeof d === "object").map((d) => ({ day: clean(d.day, 3), desc: clean(d.desc), hi: num(d.high_c), lo: num(d.low_c) })) : [] } : null);
let me = { name: "", f: false, places: [], sel: null }, board = [], updated = "", source = "";
const cache = new Map(), code = (n) => CODES[n] || ["", "cloud"];
async function getJson(url) {
  const stop = new AbortController(), t = setTimeout(() => stop.abort(), 15000);
  try { const r = await fetch(url, { cache: "no-store", credentials: "omit", redirect: "error", referrerPolicy: "no-referrer", signal: stop.signal }); if (!r.ok) throw new Error("HTTP " + r.status); const b = await r.text(); if (b.length > 256 * 1024) throw new Error("too large"); return JSON.parse(b); } finally { clearTimeout(t); }
}
async function forecast(p) {
  const q = new URLSearchParams({ latitude: p.lat, longitude: p.lon, current: "temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code,is_day", daily: "weather_code,temperature_2m_max,temperature_2m_min", forecast_days: "4", timezone: "auto" });
  const d = await getJson("https://api.open-meteo.com/v1/forecast?" + q), c = d.current || {}, y = d.daily || {}, at = (a, i) => num((a || [])[i]);
  return { name: p.name, country: "", temp: num(c.temperature_2m), feels: num(c.apparent_temperature), hum: num(c.relative_humidity_2m), wind: num(c.wind_speed_10m), desc: code(c.weather_code)[0], icon: code(c.weather_code)[1], day: c.is_day !== 0, hi: at(y.temperature_2m_max, 0), lo: at(y.temperature_2m_min, 0),
    days: [1, 2, 3].filter((i) => (y.time || [])[i]).map((i) => ({ day: new Date(y.time[i] + "T12:00:00Z").toLocaleDateString([], { weekday: "short", timeZone: "UTC" }), desc: code(y.weather_code[i])[0], hi: at(y.temperature_2m_max, i), lo: at(y.temperature_2m_min, i) })) };
}
const temp = (v) => (v === null || v === undefined ? "--" : Math.round(me.f ? v * 9 / 5 + 32 : v) + "\u00b0");
const chosen = () => me.places.find((p) => p.id === me.sel) || null;
const now = () => { const p = chosen(); return p ? cache.get(p.id) && { ...cache.get(p.id), name: p.name } : Number.isInteger(me.sel) ? board[me.sel] : null; };
function hello(c) {
  const h = new Date().getHours(), part = h < 5 ? "Still up" : h < 12 ? "Good morning" : h < 18 ? "Good afternoon" : "Good evening";
  const tip = !c ? "" : c.icon === "storm" ? "Best stay in for a bit." : c.icon === "snow" ? "Wrap up, it's snowing." : c.icon === "rain" ? "Take a jacket." : c.feels !== null && c.feels <= 2 ? "It's bitter out." : c.icon === "fog" ? "Go canny on the roads." : c.icon === "clear" && c.day && c.temp >= 16 ? "Get outside if you can." : "";
  $("hello").textContent = me.name ? `${part}, ${me.name}. ${tip}`.trim() : tip;
}
const button = (t, f, on) => { const b = document.createElement("button"); b.type = "button"; b.textContent = t; b.onclick = f; if (on !== undefined) b.setAttribute("aria-pressed", on); return b; };
function draw() {
  $("units").textContent = me.f ? "Show \u00b0C" : "Show \u00b0F"; const c = now(); hello(c);
  $("places").replaceChildren(...me.places.map((p) => button(p.name, () => pick(p.id), me.sel === p.id)), ...board.slice(0, 6).map((b, i) => button(b.name, () => pick(i), me.sel === i)));
  if (!$("saved").contains(document.activeElement)) $("saved").replaceChildren( // never redraw a name while it's being typed
    ...me.places.map((p) => { const li = document.createElement("li"), i = document.createElement("input"); i.value = p.name; i.maxLength = 30; i.setAttribute("aria-label", "Your name for " + p.name); i.onchange = () => { p.name = clean(i.value, 30) || p.name; save(); draw(); }; li.append(i, button("Remove", () => { me.places = me.places.filter((x) => x !== p); if (me.sel === p.id) me.sel = me.places[0]?.id ?? null; document.activeElement.blur(); save(); show(); })); return li; }));
  document.querySelector("main").hidden = !c; if (!c) return;
  document.body.style.setProperty("--sky", SKY[c.icon === "clear" && !c.day ? "night" : c.icon]);
  $("place").textContent = c.name + (c.country ? ", " + c.country : ""); $("temp").textContent = temp(c.temp); $("desc").textContent = c.desc; $("hilo").textContent = `High ${temp(c.hi)}, low ${temp(c.lo)}`; $("feels").textContent = temp(c.feels); $("hum").textContent = c.hum === null ? "--" : Math.round(c.hum) + "%"; $("wind").textContent = c.wind === null ? "--" : me.f ? Math.round(c.wind * 0.621371) + " mph" : Math.round(c.wind) + " km/h";
  $("days").replaceChildren(...c.days.map((d) => { const li = document.createElement("li"); for (const [t, k] of [[d.day, "d"], [d.desc, ""], [`${temp(d.hi)} / ${temp(d.lo)}`, ""]]) { const s = document.createElement("span"); s.textContent = t; s.className = k; li.append(s); } return li; }));
  $("upd").textContent = chosen() ? "" : updated ? `Updated ${updated}.` : ""; $("credit").textContent = chosen() ? "Weather data by Open-Meteo.com" : source || "Weather data by Open-Meteo.com";
}
const save = () => api.storage.local.set({ panel: me });
async function show(again) { const p = chosen(); draw(); if (p && (again || !cache.has(p.id))) { try { cache.set(p.id, await forecast(p)); $("msg").textContent = ""; } catch { $("msg").textContent = "Can't reach the weather service right now."; } draw(); } else if (!p && me.sel === null) $("msg").textContent = "Add where you are, or pick a place."; }
function pick(k) { me.sel = k; $("msg").textContent = ""; save(); show(); }
async function add(p) { const old = me.places.find((x) => p.here ? x.here : x.lat === p.lat && x.lon === p.lon); if (old) { Object.assign(old, p, { name: old.name }); cache.delete(old.id); } else me.places.unshift({ id: crypto.randomUUID(), ...p }); me.places.length = Math.min(me.places.length, 8); pick(old ? old.id : me.places[0].id); }
// the device's own position: the system asks, and it's only looked up on this click
$("here").onclick = () => { $("msg").textContent = "Finding you\u2026"; navigator.geolocation.getCurrentPosition((g) => { const r = (x) => Math.round(x * 100) / 100; add({ name: "Here", here: true, lat: r(g.coords.latitude), lon: r(g.coords.longitude) }); if (g.coords.accuracy > 20000) $("msg").textContent = "Your device only knows roughly where you are. Searching for your town will be more exact."; }, (e) => { $("msg").textContent = e.code === 1 ? "Location is switched off for Thistle. You can search for your town instead." : "Your device couldn't work out where it is. Try searching for your town."; }, { enableHighAccuracy: true, timeout: 20000, maximumAge: 60000 }); };
$("find").onsubmit = async (e) => { e.preventDefault(); const q = $("town").value.trim(); if (q.length < 2) return; try { const [town, ...rest] = q.split(",").map((x) => x.trim()), d = await getJson("https://geocoding-api.open-meteo.com/v1/search?" + new URLSearchParams({ name: town, count: "20", language: "en", format: "json" })); let l = (Array.isArray(d.results) ? d.results : []).filter((r) => num(r.latitude) !== null && num(r.longitude) !== null).map((r) => ({ name: clean(r.name), where: [r.admin2, r.admin1, r.country].map((x) => clean(x)).filter((x, i, a) => x && a.indexOf(x) === i).join(", "), lat: r.latitude, lon: r.longitude })); const w = rest.join(" ").toLowerCase(); if (w) l = l.sort((a, b) => b.where.toLowerCase().includes(w) - a.where.toLowerCase().includes(w));
  $("found").replaceChildren(...(l.length ? l.slice(0, 6).map((r) => { const li = document.createElement("li"); li.append(button(`${r.name}, ${r.where}`, () => { $("found").replaceChildren(); $("town").value = ""; add({ name: r.name, lat: r.lat, lon: r.lon }); })); return li; }) : ["No town by that name."])); } catch { $("msg").textContent = "Couldn't search right now."; } };
$("edit").onclick = () => { $("mine").hidden = !$("mine").hidden; $("edit").setAttribute("aria-expanded", !$("mine").hidden); };
$("who").oninput = () => { me.name = clean($("who").value, 30); save(); hello(now()); };
$("units").onclick = () => { me.f = !me.f; save(); draw(); };
async function load() { try { const d = await getJson(PAGES), l = Array.isArray(d.cities) ? d.cities.slice(0, 48).map(fromFile).filter(Boolean) : []; if (l.length) { board = l; updated = clean(d.updated); source = clean(d.source, 90); } } catch {} $("msg").textContent = ""; await show(true); }
$("refresh").onclick = load;
(async () => { const s = (await api.storage.local.get("panel")).panel; if (s && Array.isArray(s.places)) me = { ...me, ...s }; $("who").value = me.name; if (!me.places.length) $("edit").click(); await load(); setInterval(load, 30 * 60000); })();
