// Part of EDX Live Weather, (c) EDX_X11. Open source under the GNU GPL v3.0: see LICENSE.
// Made by vrchat/build.py from desktop-app/index.html: edit that page, not this file.
{
  // Same sources as the VRChat board
  const WORKER = "https://edx-weather.m-simpson-unix.workers.dev/";
  const PAGES = "https://edx-x11.github.io/E_DX-s-weather-script/weather.json";
  // Used straight from Open-Meteo if weather.json isn't published yet (same order as cities.txt)
  const FALLBACK = [
    ["Glasgow", "GB", 55.8642, -4.2518], ["London", "GB", 51.5074, -0.1278], ["New York", "US", 40.7128, -74.006],
    ["Tokyo", "JP", 35.6762, 139.6503], ["Sydney", "AU", -33.8688, 151.2093], ["Los Angeles", "US", 34.0522, -118.2437],
  ];
  const WMO = {0:["Clear sky","clear"],1:["Mostly clear","clear"],2:["Partly cloudy","cloud"],3:["Overcast","cloud"],
    45:["Fog","fog"],48:["Freezing fog","fog"],51:["Light drizzle","rain"],53:["Drizzle","rain"],55:["Heavy drizzle","rain"],
    56:["Freezing drizzle","rain"],57:["Freezing drizzle","rain"],61:["Light rain","rain"],63:["Rain","rain"],65:["Heavy rain","rain"],
    66:["Freezing rain","rain"],67:["Freezing rain","rain"],71:["Light snow","snow"],73:["Snow","snow"],75:["Heavy snow","snow"],
    77:["Snow grains","snow"],80:["Light showers","rain"],81:["Showers","rain"],82:["Violent showers","rain"],
    85:["Snow showers","snow"],86:["Heavy snow showers","snow"],95:["Thunderstorm","storm"],96:["Thunderstorm, hail","storm"],
    97:["Heavy thunderstorm","storm"],99:["Thunderstorm, hail","storm"]};
  // The board's colours (EDXWeatherBoard.cs defaults)
  const COLOURS = { clear: "#f0a359", night: "#8c6bc7", cloud: "#9e8c99", rain: "#6694d9", snow: "#e0e6f5", storm: "#c45478", fog: "#b3aba8" };
  // the same weather colours in Rose Dawn, deep enough to show on the light board
  const COLOURS_DAWN = { clear: "#c07a1a", night: "#6b47a6", cloud: "#8a7180", rain: "#3461ad", snow: "#6a7890", storm: "#b0365e", fog: "#8f8580" };
  const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  const REFRESH_MINUTES = 15;

  const $ = (id) => document.getElementById(id);
  const store = {
    get(k, d) { try { const v = localStorage.getItem("edx-weather:" + k); return v === null ? d : JSON.parse(v); } catch { return d; } },
    set(k, v) { try { localStorage.setItem("edx-weather:" + k, JSON.stringify(v)); } catch {} },
  };

  const lightMedia = window.matchMedia ? window.matchMedia("(prefers-color-scheme: light)") : null;
  function isLight() { const t = store.get("theme", null); return t ? t === "light" : !!(lightMedia && lightMedia.matches); }
  function applyTheme() {
    const t = store.get("theme", null), root = document.documentElement;
    if (t === "light" || t === "dark") root.dataset.theme = t; else delete root.dataset.theme;
    const light = isLight(), label = light ? "Switch to the dark theme" : "Switch to the light theme";
    $("theme").classList.toggle("is-light", light); $("theme").setAttribute("aria-label", label); $("theme").title = label;
  }

  let cities = [], updated = "", source = "";
  let my = null, myFailed = false;
  const validSel = (v) => v === "me" || (Number.isInteger(v) && v >= 0 && v < 6);
  let sel = store.get("sel", "me");          // "me" or a city index
  if (!validSel(sel)) sel = "me";
  let fahrenheit = store.get("fahrenheit", false) === true;

  // ---- scale the 1200 x 840 board to the window
  const board = $("board");
  const fit = () => { const s = Math.min(innerWidth / 1200, innerHeight / 840); board.style.transform = `translate(-50%, -50%) scale(${s})`; };
  addEventListener("resize", fit); fit();

  // ---- build the forecast cards and place buttons (same positions as the Unity tool)
  $("forecast").innerHTML = [0, 1, 2].map((i) => `
    <div class="card" style="position:absolute;left:${40 + i * 380}px;top:412px;width:360px;height:180px">
      <div class="bar" id="fbar${i}"></div>
      <p class="t" id="fday${i}" style="left:20px;top:18px;width:320px;height:44px;font-size:34px;font-weight:700;color:var(--rose)"></p>
      <p class="t" id="ftemp${i}" style="left:20px;top:66px;width:320px;height:54px;font-size:42px"></p>
      <p class="t" id="fdesc${i}" style="left:20px;top:124px;width:320px;height:40px;font-size:28px;color:var(--dim)"></p>
    </div>`).join("");
  $("cities").innerHTML = [0, 1, 2, 3, 4, 5].map((i) =>
    `<button id="city${i}" data-i="${i}" hidden style="left:${40 + i * 188}px;top:614px;width:180px;height:66px;font-size:28px"></button>`).join("");

  // ---- data
  const r1 = (x) => (x === null || x === undefined ? null : Math.round(x * 10) / 10);
  function fromOpenMeteo(om, name, country) {
    const cur = om.current || {}, d = om.daily || {};
    const [desc, icon] = WMO[cur.weather_code] || ["Unknown", "cloud"];
    const forecast = [];
    for (let i = 1; i < Math.min((d.time || []).length, 4); i++) {
      const [fd, fi] = WMO[d.weather_code[i]] || ["Unknown", "cloud"];
      forecast.push({ day: DAYS[new Date(d.time[i] + "T12:00:00Z").getUTCDay()], desc: fd, icon: fi,
                      high_c: r1(d.temperature_2m_max[i]), low_c: r1(d.temperature_2m_min[i]) });
    }
    return { name, country, temp_c: r1(cur.temperature_2m), feels_c: r1(cur.apparent_temperature),
      humidity: Math.round(cur.relative_humidity_2m || 0), wind_kph: r1(cur.wind_speed_10m), desc, icon,
      is_day: cur.is_day !== 0, utc_offset_min: Math.round((om.utc_offset_seconds || 0) / 60),
      high_c: r1((d.temperature_2m_max || [])[0]), low_c: r1((d.temperature_2m_min || [])[0]), forecast };
  }

  const TIMEOUT_MS = 15000, MAX_CHARS = 256 * 1024;
  async function getJson(url) {
    const stop = new AbortController();
    const timer = setTimeout(() => stop.abort(), TIMEOUT_MS);   // a hung server can't freeze the app
    try {
      const res = await fetch(url, { cache: "no-store", credentials: "omit", redirect: "error", referrerPolicy: "no-referrer", signal: stop.signal });
      if (!res.ok) throw new Error("HTTP " + res.status);
      const body = await res.text();
      if (body.length > MAX_CHARS) throw new Error("reply too large");
      return JSON.parse(body);
    } finally {
      clearTimeout(timer);
    }
  }

  // Everything from the network is checked before use: strings lose control and
  // text-direction characters and are length-capped; numbers must be real and sane.
  const ICONS = new Set(["clear", "cloud", "rain", "snow", "storm", "fog"]);
  const clean = (v, max = 40) => (typeof v === "string" ? v.replace(/[\u0000-\u001f\u007f-\u009f\u200b-\u200f\u202a-\u202e\u2066-\u2069]/g, "").trim().slice(0, max) : "");
  const num = (v) => (typeof v === "number" && Number.isFinite(v) && Math.abs(v) < 10000 ? v : null);
  const offset = (v) => (Number.isInteger(v) && Math.abs(v) <= 900 ? v : null);
  const day = (f) => (f && typeof f === "object" ? { day: clean(f.day, 3), desc: clean(f.desc), icon: ICONS.has(f.icon) ? f.icon : "cloud", high_c: num(f.high_c), low_c: num(f.low_c) } : null);
  function cleanCity(c) {
    if (!c || typeof c !== "object") return null;
    return { name: clean(c.name) || "Unknown", country: clean(c.country, 3), temp_c: num(c.temp_c), feels_c: num(c.feels_c),
      humidity: num(c.humidity), wind_kph: num(c.wind_kph), desc: clean(c.desc), icon: ICONS.has(c.icon) ? c.icon : "cloud",
      is_day: c.is_day !== false, utc_offset_min: offset(c.utc_offset_min), high_c: num(c.high_c), low_c: num(c.low_c),
      forecast: Array.isArray(c.forecast) ? c.forecast.slice(0, 3).map(day).filter(Boolean) : [] };
  }

  async function loadCities() {
    try {
      const data = await getJson(PAGES);
      const list = Array.isArray(data.cities) ? data.cities.slice(0, 48).map(cleanCity).filter(Boolean) : [];
      if (!list.length) throw new Error("no places");
      cities = list; updated = clean(data.updated); source = clean(data.source);
    } catch {
      // weather.json not published yet (or GitHub down): ask Open-Meteo for the 6 places in one call
      const p = new URLSearchParams({
        latitude: FALLBACK.map((c) => c[2]).join(","), longitude: FALLBACK.map((c) => c[3]).join(","),
        current: "temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code,is_day",
        daily: "weather_code,temperature_2m_max,temperature_2m_min", forecast_days: "4", timezone: "auto" });
      const list = await getJson("https://api.open-meteo.com/v1/forecast?" + p);
      cities = (Array.isArray(list) ? list : [list]).slice(0, FALLBACK.length)
        .map((om, i) => cleanCity(fromOpenMeteo(om && typeof om === "object" ? om : {}, FALLBACK[i][0], FALLBACK[i][1]))).filter(Boolean);
      source = "Weather data by Open-Meteo.com";   // CC BY 4.0 credit
      updated = stamp(new Date());
    }
  }

  async function loadMe() {
    if (globalThis.edxLocationAllowed && !(await globalThis.edxLocationAllowed())) { myFailed = true; return; }
    try {
      const data = await getJson(WORKER);
      const place = Array.isArray(data.cities) ? cleanCity(data.cities[0]) : null;
      if (!place) throw new Error("no place");
      my = place; myFailed = false;
    } catch {
      myFailed = true;
    }
  }

  function stamp(d) {
    const m = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"][d.getUTCMonth()];
    return `${String(d.getUTCDate()).padStart(2, "0")} ${m} ${String(d.getUTCHours()).padStart(2, "0")}:${String(d.getUTCMinutes()).padStart(2, "0")} UTC`;
  }

  // Same rule as the board: the place whose UTC offset is closest to this PC's clock
  function nearestIndex() {
    const mine = -new Date().getTimezoneOffset();
    let best = 0, bestDiff = Infinity, bestRaw = Infinity;
    cities.forEach((c, i) => {
      if (typeof c.utc_offset_min !== "number") return;
      const raw = Math.abs(c.utc_offset_min - mine); let diff = raw % 1440; if (diff > 720) diff = 1440 - diff;
      if (diff < bestDiff || (diff === bestDiff && raw < bestRaw)) { best = i; bestDiff = diff; bestRaw = raw; }
    });
    return best;
  }

  // ---- display (same text formats as EDXWeatherBoard.cs)
  const temp = (c) => (typeof c !== "number" ? "--" : Math.round(fahrenheit ? c * 9 / 5 + 32 : c) + "°");
  const text = (id, s) => { $(id).textContent = s; };

  function current() {
    if (sel === "me" && my) return my;
    if (typeof sel === "number" && cities[sel]) return cities[sel];
    return null;
  }

  function render() {
    const c = current();
    for (let i = 0; i < 6; i++) {
      const b = $("city" + i), city = cities[i];
      b.hidden = !city;
      if (city) { b.textContent = city.name; b.classList.toggle("on", sel === i); }
    }
    text("units", fahrenheit ? "°F" : "°C");
    // Open-Meteo's data is CC BY 4.0: the credit links to them, next to the data
    text("updtext", updated ? `Updated ${updated}  ·  ` : "");
    text("credit", updated ? (source.includes("Open-Meteo") ? source : "Weather data by Open-Meteo.com") : "");
    if (!c) return;
    text("place", c.name + (c.country ? ", " + c.country : ""));
    text("temp", temp(c.temp_c));
    text("desc", c.desc || "");
    const wind = typeof c.wind_kph !== "number" ? "--" : fahrenheit ? Math.round(c.wind_kph * 0.621371) + " mph" : Math.round(c.wind_kph) + " km/h";
    text("details", `Feels ${temp(c.feels_c)}   Humidity ${typeof c.humidity === "number" ? Math.round(c.humidity) + "%" : "--"}   Wind ${wind}`);
    text("hilo", `H ${temp(c.high_c)}   L ${temp(c.low_c)}`);
    const COL = isLight() ? COLOURS_DAWN : COLOURS;
    $("accent").style.background = c.icon === "clear" && c.is_day === false ? COL.night : COL[c.icon] || COL.cloud;
    for (let i = 0; i < 3; i++) {
      const f = (c.forecast || [])[i];
      text("fday" + i, f ? f.day : ""); text("fdesc" + i, f ? f.desc : "");
      text("ftemp" + i, f ? `${temp(f.high_c)} / ${temp(f.low_c)}` : "");
      $("fbar" + i).style.background = f ? COL[f.icon] || COL.cloud : "var(--rose)";
    }
    text("note", sel === "me" && my ? "My location: your area, worked out from your IP address by E_DX's weather server. Nothing is stored." : "");
    tick();
  }

  function tick() {
    const c = current();
    if (!c || typeof c.utc_offset_min !== "number") return text("clock", "");
    const t = new Date(Date.now() + c.utc_offset_min * 60000);
    text("clock", `Local time ${String(t.getUTCHours()).padStart(2, "0")}:${String(t.getUTCMinutes()).padStart(2, "0")}`);
  }

  function choose(s) {
    sel = s; store.set("sel", s);
    render();
  }

  async function refresh() {
    text("status", "Refreshing...");
    const [citiesResult] = await Promise.allSettled([loadCities(), loadMe()]);
    if (store.get("sel", "me") === "me" && my) sel = "me";              // (stored value already validated on use)              // location is back: use it again
    if (sel === "me" && !my) sel = cities.length ? nearestIndex() : 0;   // fall back, but keep "me" saved for next time
    if (typeof sel === "number" && sel >= cities.length) sel = 0;
    if (citiesResult.status === "rejected" && !my) {
      text("status", "Can't reach the weather services. Check your internet connection.");
      if (!cities.length) text("place", "No connection");
    }
    else if (store.get("sel", "me") === "me" && myFailed) text("status", "Couldn't find your location, showing the place in your time zone.");
    else text("status", "");
    render();
  }

  // ---- buttons
  $("cities").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) choose(Number(b.dataset.i)); });
  $("me").addEventListener("click", async () => {
    if (my) { choose("me"); return; }
    store.set("sel", "me"); sel = "me";
    await refresh();
  });
  $("refresh").addEventListener("click", refresh);
  $("units").addEventListener("click", () => { fahrenheit = !fahrenheit; store.set("fahrenheit", fahrenheit); render(); });
  // E_DX Rose (dark) or Rose Dawn (light): follows the computer until picked; picking the same as the computer follows it again
  $("theme").addEventListener("click", () => {
    const next = isLight() ? "dark" : "light";
    store.set("theme", next === (lightMedia && lightMedia.matches ? "light" : "dark") ? null : next);
    applyTheme(); render();
  });
  if (lightMedia && lightMedia.addEventListener) lightMedia.addEventListener("change", () => { applyTheme(); render(); });
  applyTheme();

  // ---- app icon (a blood moon behind a cloud), used for the window and taskbar
  const ic = document.createElement("canvas"); ic.width = ic.height = 64;
  const g = ic.getContext("2d");
  g.fillStyle = "#160c12"; g.beginPath(); g.roundRect(0, 0, 64, 64, 14); g.fill();
  g.fillStyle = "#c46b78"; g.beginPath(); g.arc(38, 26, 15, 0, Math.PI * 2); g.fill();
  g.fillStyle = "#f1dfe3"; g.beginPath();
  g.arc(22, 42, 10, 0, Math.PI * 2); g.arc(34, 38, 12, 0, Math.PI * 2); g.arc(45, 44, 8, 0, Math.PI * 2); g.rect(22, 42, 23, 10); g.fill();
  $("favicon").href = ic.toDataURL("image/png");

  refresh();
  setInterval(refresh, REFRESH_MINUTES * 60000);
  setInterval(tick, 30000);
}
