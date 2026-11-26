(function () {
  "use strict";

  var colors = {
    "Free flow": "#2f9e44",
    Moderate: "#f59f00",
    Heavy: "#e8590c",
    Severe: "#c92a2a",
    "No data": "#adb5bd"
  };

  var statusElement = document.getElementById("status");

  function showError(message) {
    statusElement.textContent = message;
    statusElement.classList.add("visible");
  }

  function escapeHtml(value) {
    return String(value).replace(/[&<>"']/g, function (character) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[character];
    });
  }

  function hourlyObservation(data, hour, id) {
    if (!hour || !data.hourly[hour]) return null;
    return data.hourly[hour][id] || null;
  }

  function styleFor(data, hour) {
    return function (feature) {
      var observation = hourlyObservation(data, hour, feature.properties.id);
      var label = observation ? observation.class : feature.properties.class;
      if (hour && !observation) label = "No data";
      return {
        color: colors[label] || colors["No data"],
        weight: hour && !observation ? 1.5 : 3,
        opacity: hour && !observation ? 0.35 : 0.8,
        dashArray: hour && !observation ? "4 4" : null
      };
    };
  }

  function popupContent(feature, data, hour) {
    var properties = feature.properties;
    var observation = hourlyObservation(data, hour, properties.id);
    var speed = observation ? observation.speed : properties.speed;
    var index = observation ? observation.index : properties.index;
    var samples = observation ? observation.samples : properties.samples;
    return "<strong>" + escapeHtml(properties.name) + "</strong><br>" +
      escapeHtml(properties.highway) + "<br>" +
      "Median speed: " + speed + " km/h<br>" +
      "Congestion index: " + index + "<br>" +
      "Samples: " + samples;
  }

  function renderLegend() {
    var legend = document.getElementById("legend");
    Object.keys(colors).forEach(function (label) {
      var item = document.createElement("span");
      var swatch = document.createElement("i");
      swatch.style.background = colors[label];
      item.appendChild(swatch);
      item.appendChild(document.createTextNode(label));
      legend.appendChild(item);
    });
  }

  function renderKpis(data) {
    var meta = data.meta;
    var total = meta.matched_trips + meta.unmatched_trips;
    var meanIndex = data.roads.reduce(function (sum, road) { return sum + road.index; }, 0) / (data.roads.length || 1);
    document.getElementById("kpi-roads").textContent = meta.roads_with_observations.toLocaleString();
    document.getElementById("kpi-trips").textContent = meta.matched_trips.toLocaleString();
    document.getElementById("kpi-match").textContent = (total ? (meta.matched_trips / total * 100) : 0).toFixed(1) + "%";
    document.getElementById("kpi-index").textContent = meanIndex.toFixed(3);
    document.getElementById("generated").textContent = meta.generated_at_utc || "unknown";
  }

  function renderCorridors(data) {
    var body = document.querySelector("#corridors tbody");
    data.corridors.slice()
      .sort(function (a, b) { return b.mean_congestion_index - a.mean_congestion_index; })
      .slice(0, 10)
      .forEach(function (corridor) {
        var row = document.createElement("tr");
        [corridor.name, corridor.median_speed_kmh + " km/h", corridor.mean_congestion_index.toFixed(3), corridor.sample_count.toLocaleString()]
          .forEach(function (value) {
            var cell = document.createElement("td");
            cell.textContent = value;
            row.appendChild(cell);
          });
        body.appendChild(row);
      });
  }

  function renderNotes(data) {
    var sources = document.getElementById("sources");
    data.meta.data_sources.forEach(function (source) {
      var item = document.createElement("li");
      item.textContent = source.name + " - " + source.license + " (" + source.provider + ")";
      sources.appendChild(item);
    });
    var limits = document.getElementById("limits");
    data.meta.limitations.concat(data.meta.assumptions).forEach(function (text) {
      var item = document.createElement("li");
      item.textContent = text;
      limits.appendChild(item);
    });
  }

  function render(data) {
    var meta = data.meta;
    var bbox = meta.study_area && meta.study_area.bbox_wgs84;
    var map = L.map("map", { preferCanvas: true });
    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      subdomains: "abc",
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
    }).addTo(map);
    if (bbox) {
      map.fitBounds([[bbox[1], bbox[0]], [bbox[3], bbox[2]]]);
    } else {
      map.setView([-1.285, 36.83], 12);
    }

    var features = data.roads.map(function (road) {
      return {
        type: "Feature",
        properties: road,
        geometry: { type: "LineString", coordinates: road.coordinates }
      };
    });
    var layer = L.geoJSON({ type: "FeatureCollection", features: features }, {
      style: styleFor(data, ""),
      onEachFeature: function (feature, element) {
        element.bindPopup(popupContent(feature, data, ""));
      }
    }).addTo(map);

    var select = document.getElementById("hour");
    var count = document.getElementById("hour-count");
    Object.keys(data.hourly).sort().forEach(function (hour) {
      var option = document.createElement("option");
      option.value = hour;
      option.textContent = hour + ":00";
      select.appendChild(option);
    });
    select.addEventListener("change", function () {
      var hour = select.value;
      layer.setStyle(styleFor(data, hour));
      layer.eachLayer(function (element) {
        element.bindPopup(popupContent(element.feature, data, hour));
      });
      if (!hour) {
        count.textContent = "All observed hours";
      } else {
        count.textContent = Object.keys(data.hourly[hour] || {}).length + " roads with observations";
      }
    });
    count.textContent = "All observed hours";

    renderLegend();
    renderKpis(data);
    renderCorridors(data);
    renderNotes(data);
  }

  fetch("data/dashboard.json")
    .then(function (response) {
      if (!response.ok) throw new Error("HTTP " + response.status);
      return response.json();
    })
    .then(render)
    .catch(function (error) {
      showError("Dashboard data could not be loaded (" + error.message + "). Run 'python pipeline.py publish-web', then serve the repository root with 'python -m http.server 8000' and open http://localhost:8000/web/.");
    });
})();
