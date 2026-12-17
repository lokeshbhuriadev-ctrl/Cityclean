/* CleanCity Leaflet map helpers, feed sync, and Before/After comparison slider */

const DEFAULT_CENTER = [12.9716, 77.5946];

const STATUS_COLORS = {
  Reported: "#d9383a",
  Assigned: "#d97706",
  Cleaned: "#107c41",
};

let overviewMapInstance = null;
const markersByComplaintId = {};

function escapeHtml(value) {
  if (value === null || value === undefined) return "";
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function addTileLayer(map) {
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: "&copy; OpenStreetMap contributors",
  }).addTo(map);
}

function highlightFeedCard(complaintId) {
  document.querySelectorAll(".feed-item").forEach((el) => {
    const isMatch = Number(el.dataset.complaintId) === Number(complaintId);
    el.classList.toggle("is-focused", isMatch);
    if (isMatch) {
      el.scrollIntoView({ behavior: "smooth", block: "nearest" });
    }
  });
}

function initOverviewMap(containerId, complaints) {
  const mapEl = document.getElementById(containerId);
  if (!mapEl || typeof L === "undefined") return;

  const map = L.map(containerId).setView(DEFAULT_CENTER, 14);
  overviewMapInstance = map;
  addTileLayer(map);

  const bounds = [];

  complaints.forEach((item) => {
    const color = STATUS_COLORS[item.status] || "#107c41";
    const marker = L.circleMarker([item.latitude, item.longitude], {
      radius: 9,
      fillColor: color,
      color: "#ffffff",
      weight: 2.5,
      opacity: 1,
      fillOpacity: 0.94,
    }).addTo(map);

    const teamLine = item.team_name
      ? `<br><small>Team: ${escapeHtml(item.team_name)}</small>`
      : "";

    const popupHtml = `
      <div style="min-width:195px">
        <strong>${escapeHtml(item.title)}</strong><br>
        <small>Status: <strong>${escapeHtml(item.status)}</strong></small>${teamLine}
        <img
          src="/uploads/${encodeURIComponent(item.before_photo)}"
          alt="Complaint photo"
          class="popup-thumb"
        />
        <a href="/complaints/${Number(item.id)}">Inspect report &rarr;</a>
      </div>
    `;

    marker.bindPopup(popupHtml);
    marker.on("click", () => highlightFeedCard(item.id));
    markersByComplaintId[item.id] = marker;
    bounds.push([item.latitude, item.longitude]);
  });

  if (bounds.length > 0) {
    map.fitBounds(bounds, { padding: [45, 45], maxZoom: 15 });
  }

  // Sync clicking on feed cards (except direct title link) with map marker
  document.querySelectorAll(".feed-item").forEach((card) => {
    card.addEventListener("click", (event) => {
      if (event.target.closest("a")) return;
      const id = Number(card.dataset.complaintId);
      const marker = markersByComplaintId[id];
      if (!marker || !overviewMapInstance) return;
      highlightFeedCard(id);
      overviewMapInstance.flyTo(marker.getLatLng(), 16, { duration: 0.45 });
      marker.openPopup();
    });
  });
}

function initLocationPicker(mapId, latInputId, lngInputId, gpsBtnId, statusId) {
  const mapEl = document.getElementById(mapId);
  const latInput = document.getElementById(latInputId);
  const lngInput = document.getElementById(lngInputId);
  const gpsBtn = document.getElementById(gpsBtnId);
  const statusEl = document.getElementById(statusId);

  if (!mapEl || typeof L === "undefined") return;

  const initialLat = parseFloat(latInput.value);
  const initialLng = parseFloat(lngInput.value);
  const hasInitial = Number.isFinite(initialLat) && Number.isFinite(initialLng);

  const startCenter = hasInitial ? [initialLat, initialLng] : DEFAULT_CENTER;
  const map = L.map(mapId).setView(startCenter, hasInitial ? 16 : 13);
  addTileLayer(map);

  let pin = hasInitial ? L.marker(startCenter).addTo(map) : null;

  function setLocation(lat, lng, message) {
    latInput.value = Number(lat).toFixed(6);
    lngInput.value = Number(lng).toFixed(6);

    if (pin) {
      pin.setLatLng([lat, lng]);
    } else {
      pin = L.marker([lat, lng]).addTo(map);
    }
    if (statusEl && message) {
      statusEl.textContent = message;
    }
  }

  map.on("click", (event) => {
    const { lat, lng } = event.latlng;
    setLocation(lat, lng, `Pinned location: ${lat.toFixed(5)}, ${lng.toFixed(5)}`);
  });

  if (gpsBtn) {
    gpsBtn.addEventListener("click", () => {
      if (!navigator.geolocation) {
        if (statusEl) {
          statusEl.textContent = "GPS is not supported by your browser. Click the map instead.";
        }
        return;
      }
      if (statusEl) statusEl.textContent = "Fetching your GPS location...";
      navigator.geolocation.getCurrentPosition(
        (pos) => {
          const { latitude, longitude } = pos.coords;
          map.setView([latitude, longitude], 16);
          setLocation(
            latitude,
            longitude,
            `GPS location captured: ${latitude.toFixed(5)}, ${longitude.toFixed(5)}`
          );
        },
        () => {
          if (statusEl) {
            statusEl.textContent =
              "Could not access GPS permission. Please click directly on the map.";
          }
        },
        { enableHighAccuracy: true, timeout: 8000 }
      );
    });
  }
}

function initDetailMap(mapId, lat, lng, status, title) {
  const mapEl = document.getElementById(mapId);
  if (!mapEl || typeof L === "undefined") return;

  const map = L.map(mapId).setView([lat, lng], 16);
  addTileLayer(map);

  const color = STATUS_COLORS[status] || "#107c41";
  const marker = L.circleMarker([lat, lng], {
    radius: 10,
    fillColor: color,
    color: "#ffffff",
    weight: 2.5,
    opacity: 1,
    fillOpacity: 0.95,
  }).addTo(map);

  marker.bindPopup(`<strong>${escapeHtml(title)}</strong><br>${escapeHtml(status)}`).openPopup();
}

function initPhotoPreview(inputId, previewId) {
  const input = document.getElementById(inputId);
  const preview = document.getElementById(previewId);
  if (!input || !preview) return;

  input.addEventListener("change", () => {
    const file = input.files && input.files[0];
    if (!file) {
      preview.classList.add("hidden");
      preview.removeAttribute("src");
      return;
    }
    const reader = new FileReader();
    reader.onload = (e) => {
      preview.src = e.target.result;
      preview.classList.remove("hidden");
    };
    reader.readAsDataURL(file);
  });
}

function initBeforeAfterSlider(containerId) {
  const wrap = document.getElementById(containerId);
  if (!wrap) return;

  const range = wrap.querySelector(".ba-range");
  const afterLayer = wrap.querySelector(".ba-after-layer");
  const divider = wrap.querySelector(".ba-divider");
  const handle = wrap.querySelector(".ba-handle");
  if (!range || !afterLayer || !divider || !handle) return;

  function updateSlider(val) {
    const pct = Math.min(100, Math.max(0, Number(val)));
    afterLayer.style.clipPath = `inset(0 0 0 ${pct}%)`;
    divider.style.left = `${pct}%`;
    handle.style.left = `${pct}%`;
  }

  range.addEventListener("input", () => updateSlider(range.value));
  updateSlider(range.value || 50);
}
