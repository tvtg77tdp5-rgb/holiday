const form = document.getElementById("propagation-form");
const runButton = document.getElementById("run");
const statusBox = document.getElementById("status");
const legend = document.getElementById("legend");
const healthBox = document.getElementById("health");

const map = L.map("map").setView([36.05, -4.95], 10);
L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxZoom: 19,
  attribution: "&copy; OpenStreetMap contributors"
}).addTo(map);

const resultLayer = L.featureGroup().addTo(map);
const markers = {};

function value(id) {
  return document.getElementById(id).value;
}

function readCoordinate(role) {
  return [
    Number(value(`${role}-latitude`)),
    Number(value(`${role}-longitude`))
  ];
}

function validCoordinate(coordinate) {
  const [latitude, longitude] = coordinate;
  return Number.isFinite(latitude) && Number.isFinite(longitude) &&
    Math.abs(latitude) <= 90 && Math.abs(longitude) <= 180;
}

function writeCoordinate(role, latitude, longitude) {
  document.getElementById(`${role}-latitude`).value = latitude.toFixed(6);
  document.getElementById(`${role}-longitude`).value = longitude.toFixed(6);
}

function createMarker(role, color) {
  const marker = L.marker(readCoordinate(role), {
    draggable: true,
    title: role === "source" ? "Source" : "Receiver"
  }).addTo(map);

  const icon = L.divIcon({
    className: "",
    html: `<span style="display:block;width:18px;height:18px;border-radius:50%;background:${color};border:3px solid white;box-shadow:0 1px 5px #333"></span>`,
    iconSize: [18, 18],
    iconAnchor: [9, 9]
  });
  marker.setIcon(icon);
  marker.bindTooltip(role === "source" ? "Source" : "Receiver");
  marker.on("dragend", () => {
    const position = marker.getLatLng();
    writeCoordinate(role, position.lat, position.lng);
    clearResults();
  });
  return marker;
}

markers.source = createMarker("source", "#086c74");
markers.receiver = createMarker("receiver", "#d95f02");

function clearResults() {
  resultLayer.clearLayers();
  legend.hidden = true;
}

map.on("click", event => {
  const role = document.querySelector("input[name='marker-role']:checked").value;
  writeCoordinate(role, event.latlng.lat, event.latlng.lng);
  markers[role].setLatLng(event.latlng);
  clearResults();
  setStatus(`${role === "source" ? "Source" : "Receiver"} moved. Run the model to update the results.`);
});

form.addEventListener("input", event => {
  const role = event.target.id.startsWith("source") ? "source" : "receiver";
  if (event.target.id.endsWith("latitude") || event.target.id.endsWith("longitude")) {
    const coordinate = readCoordinate(role);
    if (validCoordinate(coordinate)) {
      markers[role].setLatLng(coordinate);
    }
  }
  clearResults();
  setStatus("Inputs changed. Run the model to update the results.");
});

function setStatus(message, isError = false) {
  statusBox.textContent = message;
  statusBox.className = isError ? "status error" : "status";
}

function payloadFromForm() {
  return {
    source: {
      latitude: Number(value("source-latitude")),
      longitude: Number(value("source-longitude"))
    },
    receiver: {
      latitude: Number(value("receiver-latitude")),
      longitude: Number(value("receiver-longitude"))
    },
    source_depth_m: Number(value("source-depth")),
    receiver_depth_m: Number(value("receiver-depth")),
    frequency_hz: Number(value("frequency")),
    water_depth_m: Number(value("water-depth")),
    sound_speed_mps: Number(value("sound-speed")),
    sample_count: Number(value("sample-count"))
  };
}

function detailMessage(detail) {
  if (typeof detail === "string") {
    return detail;
  }
  if (Array.isArray(detail)) {
    return detail.map(item => item.msg).join("; ");
  }
  return "The propagation request failed.";
}

function colorForLoss(loss, minimum, maximum) {
  if (!Number.isFinite(loss)) {
    return "#7b8790";
  }
  const fraction = maximum === minimum ? 0 : (loss - minimum) / (maximum - minimum);
  const constrained = Math.max(0, Math.min(1, fraction));
  return `hsl(${120 * (1 - constrained)}, 70%, 45%)`;
}

function renderResults(data) {
  clearResults();
  const segments = data.features.filter(
    feature => feature.properties.role === "transmission_loss"
  );
  const finiteValues = segments
    .map(feature => feature.properties.transmission_loss_db)
    .filter(Number.isFinite);
  const minimum = Number.isFinite(data.properties.minimum_loss_db)
    ? data.properties.minimum_loss_db
    : Math.min(...finiteValues);
  const maximum = Number.isFinite(data.properties.maximum_loss_db)
    ? data.properties.maximum_loss_db
    : Math.max(...finiteValues);

  segments.forEach(feature => {
    const properties = feature.properties;
    const loss = properties.transmission_loss_db;
    const coordinates = feature.geometry.coordinates.map(
      coordinate => [coordinate[1], coordinate[0]]
    );
    const lossText = Number.isFinite(loss) ? `${loss.toFixed(1)} dB` : "No finite value";
    L.polyline(coordinates, {
      color: colorForLoss(loss, minimum, maximum),
      weight: 5,
      opacity: 0.85
    }).addTo(resultLayer).bindTooltip(
      `${lossText}<br>${properties.range_start_m.toFixed(0)}–${properties.range_end_m.toFixed(0)} m`
    );
  });

  const bounds = resultLayer.getBounds();
  Object.values(markers).forEach(marker => bounds.extend(marker.getLatLng()));
  if (bounds.isValid()) {
    map.fitBounds(bounds, { padding: [35, 35] });
  }

  if (finiteValues.length > 0) {
    document.getElementById("legend-min").textContent = `${minimum.toFixed(1)} dB (lower loss)`;
    document.getElementById("legend-max").textContent = `${maximum.toFixed(1)} dB (higher loss)`;
    legend.hidden = false;
  }
  return segments.length;
}

form.addEventListener("submit", async event => {
  event.preventDefault();
  runButton.disabled = true;
  setStatus("Running Bellhop through UACPY…");

  try {
    const response = await fetch("/api/propagation", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payloadFromForm())
    });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(detailMessage(data.detail));
    }
    const count = renderResults(data);
    setStatus(`Rendered ${count} transmission-loss segments.`);
  } catch (error) {
    setStatus(error.message, true);
  } finally {
    runButton.disabled = false;
  }
});

fetch("/api/health")
  .then(response => response.json())
  .then(data => {
    if (data.uacpy_available) {
      healthBox.textContent = "UACPY is available";
      healthBox.className = "health ready";
    } else {
      healthBox.textContent = "UACPY is not installed in the backend environment";
      healthBox.className = "health missing";
    }
  })
  .catch(() => {
    healthBox.textContent = "Could not check UACPY availability";
    healthBox.className = "health missing";
  });
