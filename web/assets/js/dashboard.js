(function () {
  "use strict";

  var colors = {
    "Free flow": "#2f9e44",
    Moderate: "#f59f00",
    Heavy: "#e8590c",
    Severe: "#c92a2a",
    "No data": "#adb5bd"
  };

  var planningColors = {
    corridor: "#7048e8",
    route: "#1098ad",
    stop: "#f76707"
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

  function planningFeatures(items, kind) {
    return {
      type: "FeatureCollection",
      features: items.map(function (item) {
        return {
          type: "Feature",
          properties: Object.assign({}, item.properties, { planning_kind: kind }),
          geometry: item.geometry
        };
      })
    };
  }

  function planningPopup(feature) {
    var properties = feature.properties;
    if (properties.planning_kind === "corridor") {
      return "<strong>" + escapeHtml(properties.name) + "</strong><br>" +
        "Priority rank: " + properties.priority_rank + "<br>" +
        "Mean congestion index: " + properties.mean_congestion_index + "<br>" +
        "Bus stops within 300 m: " + properties.bus_stops_within_300m + "<br>" +
        "Samples: " + properties.sample_count.toLocaleString();
    }
    if (properties.planning_kind === "route") {
      return "<strong>" + escapeHtml(properties.road_name || properties.blocked_way_id) + "</strong><br>" +
        "Observed index: " + properties.observed_congestion_index + "<br>" +
        "Direct time: " + properties.direct_time_min + " min<br>" +
        "Alternative time: " + properties.alternative_time_min + " min<br>" +
        "Measured difference: " + properties.time_saved_min + " min";
    }
    return "<strong>" + escapeHtml(properties.name || properties.osm_type) + "</strong><br>" +
      "OSM " + escapeHtml(properties.osm_type) + " " + properties.osm_id;
  }

  function renderLegend(mode) {
    var legend = document.getElementById("legend");
    legend.textContent = "";
    var entries = mode === "planning"
      ? [
          ["BRT candidate", planningColors.corridor],
          ["Alternative route", planningColors.route],
          ["Bus stop", planningColors.stop]
        ]
      : Object.keys(colors).map(function (label) { return [label, colors[label]]; });
    entries.forEach(function (entry) {
      var item = document.createElement("span");
      var swatch = document.createElement("i");
      swatch.style.background = entry[1];
      item.appendChild(swatch);
      item.appendChild(document.createTextNode(entry[0]));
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

  function renderFramework(planning) {
    var framework = planning.framework || {};
    var steps = document.getElementById("framework-steps");
    (framework.sequence || []).forEach(function (step) {
      var item = document.createElement("li");
      item.textContent = step.name + ": " + step.action;
      steps.appendChild(item);
    });
    var indicators = document.getElementById("framework-indicators");
    (framework.indicators || []).forEach(function (indicator) {
      var item = document.createElement("li");
      item.textContent = indicator.name + " (" + indicator.unit + ") - " + indicator.baseline_source;
      indicators.appendChild(item);
    });
    document.getElementById("framework-note").textContent =
      "Evidence only: no costs, schedules or predicted impacts. " + (framework.excluded || []).join("; ") + ".";
  }

  function render(data, planning) {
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
    var observedLayer = L.geoJSON({ type: "FeatureCollection", features: features }, {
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
      observedLayer.setStyle(styleFor(data, hour));
      observedLayer.eachLayer(function (element) {
        element.bindPopup(popupContent(element.feature, data, hour));
      });
      if (!hour) {
        count.textContent = "All observed hours";
      } else {
        count.textContent = Object.keys(data.hourly[hour] || {}).length + " roads with observations";
      }
    });
    count.textContent = "All observed hours";

    var corridorLayer = L.geoJSON(planningFeatures(planning.corridors || [], "corridor"), {
      style: { color: planningColors.corridor, weight: 6, opacity: 0.75 },
      onEachFeature: function (feature, element) { element.bindPopup(planningPopup(feature)); }
    });
    var routeLayer = L.geoJSON(planningFeatures(planning.routes || [], "route"), {
      style: { color: planningColors.route, weight: 4, opacity: 0.9, dashArray: "6 4" },
      onEachFeature: function (feature, element) { element.bindPopup(planningPopup(feature)); }
    });
    var stopLayer = L.geoJSON(planningFeatures(planning.bus_stops || [], "stop"), {
      pointToLayer: function (feature, latlng) {
        return L.circleMarker(latlng, { radius: 4, color: "#fff", weight: 1, fillColor: planningColors.stop, fillOpacity: 0.9 });
      },
      onEachFeature: function (feature, element) { element.bindPopup(planningPopup(feature)); }
    });
    var planningGroup = L.layerGroup([corridorLayer, routeLayer, stopLayer]);

    var planningControls = document.getElementById("planning-controls");
    var toolbar = document.querySelector(".map-toolbar");
    var observedCard = document.getElementById("observed-card");
    var planningCard = document.getElementById("planning-card");

    function syncPlanningLayers() {
      planningGroup.clearLayers();
      if (document.getElementById("layer-corridors").checked) planningGroup.addLayer(corridorLayer);
      if (document.getElementById("layer-routes").checked) planningGroup.addLayer(routeLayer);
      if (document.getElementById("layer-stops").checked) planningGroup.addLayer(stopLayer);
    }

    ["layer-corridors", "layer-routes", "layer-stops"].forEach(function (id) {
      document.getElementById(id).addEventListener("change", syncPlanningLayers);
    });
    syncPlanningLayers();

    document.querySelectorAll(".tab").forEach(function (button) {
      button.addEventListener("click", function () {
        var mode = button.dataset.tab;
        document.querySelectorAll(".tab").forEach(function (item) {
          item.classList.toggle("active", item === button);
        });
        var planningMode = mode === "planning";
        toolbar.hidden = planningMode;
        planningControls.hidden = !planningMode;
        observedCard.hidden = planningMode;
        planningCard.hidden = !planningMode;
        if (planningMode) {
          map.removeLayer(observedLayer);
          if (!map.hasLayer(planningGroup)) map.addLayer(planningGroup);
        } else {
          map.removeLayer(planningGroup);
          if (!map.hasLayer(observedLayer)) map.addLayer(observedLayer);
        }
        renderLegend(mode);
      });
    });

    renderLegend("observed");
    renderKpis(data);
    renderCorridors(data);
    renderNotes(data);
    renderFramework(planning);
  }

  function fetchJson(path) {
    return fetch(path).then(function (response) {
      if (!response.ok) throw new Error("HTTP " + response.status);
      return response.json();
    });
  }

  Promise.all([
    fetchJson("data/dashboard.json"),
    fetchJson("data/planning.json").catch(function () { return {}; })
  ])
    .then(function (results) { render(results[0], results[1]); })
    .catch(function (error) {
      showError("Dashboard data could not be loaded (" + error.message + "). Run 'python pipeline.py publish-web', then serve the repository root with 'python -m http.server 8000' and open http://localhost:8000/web/.");
    });
})();
