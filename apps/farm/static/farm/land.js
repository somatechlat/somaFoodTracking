// SPDX-License-Identifier: Apache-2.0
// Land & Map page script: Leaflet + OpenStreetMap + Leaflet.draw, saved-shape
// editing, target-area engine, Nominatim place search, sensor layer + read modal.
// Extracted from templates/farm/land.html (REQ-QUAL-04, 650-line file cap) with
// zero behavior change. Localized strings come from window.LAND_I18N (rendered
// inline in the template, keyed by gettext msgid) and the tenant.area.edit gate
// from window.LAND_CFG.canEdit — both are rendered into the page before this
// file runs; the JSON data blocks (#geo-data etc.) stay inline in the template.
(function () {
  var cfg = window.LAND_CFG || {};
  var canEdit = !!cfg.canEdit;

  // Look up a localized string by its gettext msgid (falls back to the key).
  function tr(key) {
    var strings = window.LAND_I18N || {};
    return Object.prototype.hasOwnProperty.call(strings, key) ? strings[key] : key;
  }

  var parcels = JSON.parse(document.getElementById("geo-data").textContent);
  var areaLegend = JSON.parse(document.getElementById("area-legend-data").textContent);
  var farmGeo = JSON.parse(document.getElementById("farm-geo-data").textContent);
  var sensorGeo = JSON.parse(document.getElementById("sensor-geo-data").textContent);
  var byId = {};
  parcels.forEach(function (p) { byId[p.id] = p; });

  // --- base layer: OpenStreetMap only (no third-party map, no API key) ----
  var osm = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '© <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
  });
  var map = L.map("map", { zoomControl: true, layers: [osm] });

  function ringAreaHa(ring) {
    if (ring.length < 3) return 0;
    var R = 6378137, lat0 = 0, i;
    for (i = 0; i < ring.length; i++) lat0 += ring[i][0];
    lat0 = (lat0 / ring.length) * Math.PI / 180;
    var k = R * Math.cos(lat0), s = 0;
    for (i = 0; i < ring.length; i++) {
      var a = ring[i], b = ring[(i + 1) % ring.length];
      var x1 = a[1] * Math.PI / 180 * k, y1 = a[0] * Math.PI / 180 * R;
      var x2 = b[1] * Math.PI / 180 * k, y2 = b[0] * Math.PI / 180 * R;
      s += x1 * y2 - x2 * y1;
    }
    return Math.abs(s) / 2 / 10000;
  }

  // --- saved shapes (read-only display) ----------------------------------
  var savedLayer = L.layerGroup().addTo(map);
  var savedShapes = {};
  var fitItems = [];
  if (farmGeo.boundary && farmGeo.boundary.type) {
    var farmLayer = L.geoJSON({ type: "Feature", properties: {}, geometry: farmGeo.boundary },
      { color: "#FF4D00", weight: 3, fillOpacity: 0.08, dashArray: "2 6" });
    farmLayer.bindPopup("<b>" + farmGeo.name + "</b><br>" + tr("Whole farm") + " · " +
      (farmGeo.area ? farmGeo.area + " ha" : tr("area computed on save")));
    farmLayer.eachLayer(function (l) { savedLayer.addLayer(l); });
    fitItems.push(farmLayer);
  }
  var typeShapes = {};
  parcels.forEach(function (p) {
    var group = [];
    var typed = typeShapes[p.area_type] = typeShapes[p.area_type] || [];
    if (p.lat !== null && p.lng !== null) {
      var marker = L.circleMarker([p.lat, p.lng],
        { radius: 7, color: p.color, weight: 2, fillColor: p.color, fillOpacity: 0.35 })
        .bindPopup("<b>" + p.name + "</b><br>" + p.type_label + "<br>" + p.code + " · " + p.sector +
                   "<br>" + (p.area ? p.area + " ha" : tr("no area yet")));
      savedLayer.addLayer(marker);
      fitItems.push(marker);
      group.push(marker);
      typed.push(marker);
    }
    if (p.boundary && p.boundary.type) {
      var layer = L.geoJSON({ type: "Feature", properties: {}, geometry: p.boundary },
        { color: p.color, weight: 2, fillColor: p.color, fillOpacity: 0.16 });
      layer.bindPopup("<b>" + p.name + "</b><br>" + p.type_label + " · " +
                      p.code + " " + tr("boundary") + " · " + (p.area ? p.area + " ha" : tr("area on save")));
      layer.eachLayer(function (l) { savedLayer.addLayer(l); group.push(l); typed.push(l); });
      fitItems.push(layer);
    }
    savedShapes[p.id] = group;
  });

  // --- legend + type filter (FR-SFT-113: one map, colour by area type) ----
  var legendBox = document.getElementById("area-legend");
  areaLegend.forEach(function (t) {
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "chip";
    btn.setAttribute("aria-pressed", "true");
    btn.title = tr("Show/hide areas") + " · " + t.label;
    btn.innerHTML = '<span style="display:inline-block;width:10px;height:10px;border-radius:3px;' +
      'background:' + t.color + ';margin-right:5px;"></span>' + t.icon + " " + t.label;
    btn.addEventListener("click", function () {
      var show = btn.getAttribute("aria-pressed") !== "true";
      btn.setAttribute("aria-pressed", show ? "true" : "false");
      btn.style.opacity = show ? "1" : "0.45";
      (typeShapes[t.code] || []).forEach(function (l) {
        if (show) { if (!map.hasLayer(l)) savedLayer.addLayer(l); }
        else { savedLayer.removeLayer(l); }
      });
    });
    legendBox.appendChild(btn);
  });
  if (fitItems.length) {
    map.fitBounds(L.featureGroup(fitItems).getBounds().pad(0.2));
  } else {
    map.setView([20, 0], 2);
  }

  // --- Leaflet.draw: one editable working layer + full toolbar -----------
  var drawnItems = new L.FeatureGroup().addTo(map);
  var drawControl = new L.Control.Draw({
    position: "topleft",
    edit: { featureGroup: drawnItems, remove: true },
    draw: {
      polygon: { shapeOptions: { color: "#FF4D00", weight: 2, fillOpacity: 0.12 },
                 showArea: true, allowIntersection: false, metric: true },
      rectangle: { shapeOptions: { color: "#FF4D00", weight: 2, fillOpacity: 0.12 } },
      marker: true,
      polyline: false, circle: false, circlemarker: false
    }
  });
  if (canEdit) { map.addControl(drawControl); }

  var hint = document.getElementById("mode-hint");
  var saveBtn = document.getElementById("save-geo");
  var clearBtn = document.getElementById("clear-draw");
  var removeBtn = document.getElementById("remove-shape");
  var deleteBtn = document.getElementById("delete-shape");
  var cancelBtn = document.getElementById("cancel-geo");
  var areaReadout = document.getElementById("area-readout");
  var targetLabel = document.getElementById("target-label");
  var target = null;                    // { kind:'farm'|'section', id, name }
  var pending = { lat: null, lng: null, boundary: null };

  function csrftoken() {
    // CSRF_COOKIE_HTTPONLY=True keeps the cookie out of JS reach, so the token
    // is read from the DOM instead: a <meta name="csrf-token"> tag, else the
    // the csrfmiddlewaretoken hidden input rendered with every form (FIX-1).
    var meta = document.querySelector('meta[name="csrf-token"]');
    if (meta && meta.content) { return meta.content; }
    var input = document.querySelector('input[name="csrfmiddlewaretoken"]');
    if (input && input.value) { return input.value; }
    var m = document.cookie.match(/csrftoken=([^;]+)/);
    return m ? m[1] : "";
  }

  // Recursively shift nested LatLng arrays (polygon rings / holes).
  function shiftRing(latlngs, dLat, dLng) {
    return latlngs.map(function (ll) {
      return Array.isArray(ll) ? shiftRing(ll, dLat, dLng)
                               : L.latLng(ll.lat + dLat, ll.lng + dLng);
    });
  }

  // Drag a polygon's BODY to move the whole shape to a new coordinate.
  function enableShapeTranslate(layer) {
    if (layer._translateBound) return layer;
    layer._translateBound = true;
    layer.on("mousedown", function (e) {
      if (pointMode || !layer._map) return;
      var map = layer._map;
      var start = e.latlng;
      var orig = layer.getLatLngs();
      map.dragging.disable();
      function move(ev) {
        layer.setLatLngs(shiftRing(orig, ev.latlng.lat - start.lat, ev.latlng.lng - start.lng));
      }
      function up() {
        map.off("mousemove", move).off("mouseup", up);
        map.dragging.enable();
        if (layer.editing && layer.editing.enabled()) layer.editing.updateMarkers();
        syncPending();
      }
      map.on("mousemove", move).on("mouseup", up);
      L.DomEvent.stop(e.originalEvent || e);
    });
    return layer;
  }

  // Make a polygon's corners draggable (vertex editing) + body movable + keep pending in sync.
  function enableVertexEdit(layer) {
    if (layer.editing) {
      layer.editing.enable();
      layer.on("edit", syncPending);
    }
    if (layer instanceof L.Polygon || layer instanceof L.Rectangle) {
      enableShapeTranslate(layer);
    }
    return layer;
  }

  // Hide/show a record's read-only saved copy while it is loaded for editing.
  function setSavedVisible(id, visible) {
    (savedShapes[id] || []).forEach(function (l) {
      if (visible) { if (!map.hasLayer(l)) savedLayer.addLayer(l); }
      else { savedLayer.removeLayer(l); }
    });
  }

  function currentPolygon() {
    var poly = null;
    drawnItems.eachLayer(function (l) {
      if (l instanceof L.Polygon || l instanceof L.Rectangle) { poly = l; }
    });
    return poly;
  }
  function currentMarker() {
    var mk = null;
    drawnItems.eachLayer(function (l) { if (l instanceof L.Marker) { mk = l; } });
    return mk;
  }

  function syncPending() {
    var poly = currentPolygon(), marker = currentMarker();
    if (poly) {
      enableVertexEdit(poly);
      var ring = poly.getLatLngs()[0];
      if (ring && ring.length >= 3) {
        var pts = ring.map(function (ll) { return [ll.lat, ll.lng]; });
        pending.boundary = { type: "Polygon", coordinates: [pts.concat([pts[0]])] };
        pending.lat = pts.reduce(function (a, p) { return a + p[0]; }, 0) / pts.length;
        pending.lng = pts.reduce(function (a, p) { return a + p[1]; }, 0) / pts.length;
        if (areaReadout) areaReadout.style.display = "inline";
        if (areaReadout) areaReadout.textContent = "≈ " + ringAreaHa(pts).toFixed(4) + " ha · " +
          (ringAreaHa(pts) * 10000).toFixed(1) + " m² (" + tr("computed from shape") + ")";
      }
    } else if (marker) {
      var ll = marker.getLatLng();
      pending.lat = ll.lat; pending.lng = ll.lng; pending.boundary = null;
      if (areaReadout) areaReadout.style.display = "none";
    } else {
      pending = { lat: null, lng: null, boundary: null };
      if (areaReadout) areaReadout.style.display = "none";
    }
    var hasShape = !!pending.boundary || pending.lat !== null;
    if (saveBtn) {
      saveBtn.disabled = !(hasShape && target);
      removeBtn.disabled = !target;
      clearBtn.disabled = drawnItems.getLayers().length === 0;
      deleteBtn.disabled = !(currentPolygon() || currentMarker());
    }
  }

  function clearDrawing() {
    drawnItems.clearLayers();
    pending = { lat: null, lng: null, boundary: null };
    syncPending();
  }

  // Bring the map to a record's real position/area (point or boundary).
  function flyToTarget(t) {
    var geom = null, lat = null, lng = null;
    if (t.kind === "farm") {
      geom = farmGeo.boundary; lat = farmGeo.lat; lng = farmGeo.lng;
    } else {
      var rec = byId[t.id];
      if (rec) { geom = rec.boundary; lat = rec.lat; lng = rec.lng; }
    }
    if (geom && geom.type) {
      var gl = L.geoJSON({ type: "Feature", properties: {}, geometry: geom });
      map.fitBounds(gl.getBounds().pad(0.3), { maxZoom: 18 });
    } else if (lat !== null && lng !== null) {
      map.flyTo([lat, lng], 18);
    }
  }

  var editingSavedId = null;   // record whose read-only saved copy is hidden while editing
  function setTarget(t) {
    // switching targets: re-show the previously hidden read-only copy first
    if (editingSavedId !== null) { setSavedVisible(editingSavedId, true); editingSavedId = null; }
    target = t;
    if (targetLabel) targetLabel.textContent = t.name + (t.kind === "farm" ? " (" + tr("whole farm") + ")" : " (" + tr("section") + ")");
    clearDrawing();
    var geom = null, lat = null, lng = null;
    if (t.kind === "farm") {
      geom = farmGeo.boundary; lat = farmGeo.lat; lng = farmGeo.lng;
    } else {
      var rec = byId[t.id];
      if (rec) { geom = rec.boundary; lat = rec.lat; lng = rec.lng; }
    }
    if (geom && geom.type) {
      L.geoJSON({ type: "Feature", properties: {}, geometry: geom })
        .eachLayer(function (l) { enableVertexEdit(l); drawnItems.addLayer(l); });
    } else if (lat !== null && lng !== null) {
      var m = L.marker([lat, lng], { draggable: true }).on("drag", syncPending).on("dragend", syncPending);
      drawnItems.addLayer(m);
    }
    // hide the read-only saved copy — it is now loaded editable in the working layer
    if (t.kind === "section" && savedShapes[t.id] && savedShapes[t.id].length) {
      setSavedVisible(t.id, false);
      editingSavedId = t.id;
    }
    syncPending();
    return { geom: geom, lat: lat, lng: lng };
  }

  // Direct point mode: click the map to drop/move a single draggable pin.
  var pointMode = false;
  function enterPointMode(t) {
    setTarget(t);
    // point mode edits a pin only — drop any polygon
    var rm = [];
    drawnItems.eachLayer(function (l) { if (l instanceof L.Polygon || l instanceof L.Rectangle) rm.push(l); });
    rm.forEach(function (l) { drawnItems.removeLayer(l); });
    flyToTarget(t);
    pointMode = true;
    map.getContainer().style.cursor = "crosshair";
    syncPending();
    hint.innerHTML = "📍 " + tr("SET POSITION") + " — <b>" + t.name + tr("</b>: <b>click on the map</b> to drop the pin (drag it to fine-tune).") + " 💾 " + tr("Save when done.");
  }
  function enterBoundaryMode(t) {
    setTarget(t);
    // boundary mode edits an area only — drop any stray pin
    var rm = [];
    drawnItems.eachLayer(function (l) { if (l instanceof L.Marker) rm.push(l); });
    rm.forEach(function (l) { drawnItems.removeLayer(l); });
    flyToTarget(t);
    pointMode = false;
    map.getContainer().style.cursor = "";
    syncPending();
    hint.innerHTML = "⬡ " + tr("DRAW BOUNDARY") + " — <b>" + t.name + tr("</b>: <b>click to add corners, double-click to close</b> the area (drag corners to reshape).") + " 💾 " + tr("Save when done.");
    var poly = new L.Draw.Polygon(map, {
      shapeOptions: { color: "#FF4D00", weight: 2, fillOpacity: 0.12 },
      showArea: true, allowIntersection: false, metric: true
    });
    poly.enable();
  }

  // Map click = drop the pin when in point mode (no toolbar hunting needed).
  map.on("click", function (e) {
    if (!pointMode || !target) return;
    var drop = [];
    drawnItems.eachLayer(function (l) { if (l instanceof L.Marker) drop.push(l); });
    drop.forEach(function (l) { drawnItems.removeLayer(l); });
    var m = L.marker(e.latlng, { draggable: true }).on("drag", syncPending).on("dragend", syncPending);
    drawnItems.addLayer(m);
    syncPending();
    hint.innerHTML = "📍 " + tr("Pin set for") + " <b>" + target.name + tr("</b> — drag it to fine-tune, then") + " 💾 " + tr("Save.");
  });

  map.on(L.Draw.Event.CREATED, function (e) {
    if (e.layerType === "marker") { pointMode = false; map.getContainer().style.cursor = ""; }
    var isMarker = e.layerType === "marker";
    var drop = [];
    drawnItems.eachLayer(function (l) {
      if (isMarker ? (l instanceof L.Marker) : (l instanceof L.Polygon || l instanceof L.Rectangle)) drop.push(l);
    });
    drop.forEach(function (l) { drawnItems.removeLayer(l); });
    if (isMarker) {
      var mk = L.marker(e.layer.getLatLng(), { draggable: true }).on("drag", syncPending).on("dragend", syncPending);
      drawnItems.addLayer(mk);
    } else {
      enableVertexEdit(e.layer);
      drawnItems.addLayer(e.layer);
    }
    syncPending();
    if (!target) hint.textContent = tr("Shape drawn — now pick where to save it (a row’s") + " 📍 " + tr("Set position") + " / ⬡ " + tr("Draw boundary") + ", or " + tr("Draw farm boundary") + "), " + tr("then") + " 💾 " + tr("Save.");
  });
  map.on(L.Draw.Event.EDITED, function () { syncPending(); });
  map.on(L.Draw.Event.DELETED, function () { syncPending(); });
  map.on(L.Draw.Event.EDITMOVE, function () { syncPending(); });
  map.on(L.Draw.Event.EDITVERTEX, function () { syncPending(); });

  // 🎯 "Show on map": fly to the row, load its saved shape EDITABLE (drag to move,
  //    corners to reshape) and set it as the save target.
  document.querySelectorAll(".show-geo").forEach(function (btn) {
    btn.onclick = function () {
      var t = { kind: "section", id: btn.dataset.id, name: btn.dataset.name };
      pointMode = false;
      map.getContainer().style.cursor = "";
      var rec = byId[t.id] || {};
      setTarget(t);                 // loads the saved shape editable + sets target
      flyToTarget(t);
      var has = (rec.boundary && rec.boundary.type) || rec.lat !== null;
      hint.innerHTML = has
        ? "🎯 <b>" + btn.dataset.name + tr("</b> loaded — <b>drag the shape to move it</b>, drag the corners to reshape, or") + " 📐 " + tr("type an area.") + " 💾 " + tr("Save when done.")
        : "🎯 <b>" + btn.dataset.name + tr("</b> — no saved shape yet.") + " 📍 " + tr("Set position") + " or ⬡ " + tr("Draw boundary") + ", " + tr("then") + " 💾 " + tr("Save.");
    };
  });

  var drawFarmBtn = document.getElementById("draw-farm");
  if (drawFarmBtn) drawFarmBtn.onclick = function () {
    enterBoundaryMode({ kind: "farm", id: farmGeo.id, name: farmGeo.name });
  };
  document.querySelectorAll(".set-pos").forEach(function (btn) {
    btn.onclick = function () {
      enterPointMode({ kind: "section", id: btn.dataset.id, name: btn.dataset.name });
    };
  });
  document.querySelectorAll(".draw-bnd").forEach(function (btn) {
    btn.onclick = function () {
      enterBoundaryMode({ kind: "section", id: btn.dataset.id, name: btn.dataset.name });
    };
  });

  // --- target-area engine: draw or correct a shape to an exact area --------
  function areaToSquare(center, areaM2) {
    // A square of areaM2 centred at center → ring [ [lat,lng] ... ]
    var side = Math.sqrt(areaM2);                       // metres per side
    var dLat = side / 111320;                            // m → degrees lat
    var dLng = side / (111320 * Math.cos(center.lat * Math.PI / 180)); // m → degrees lng
    var hLat = dLat / 2, hLng = dLng / 2;
    return [
      [center.lat - hLat, center.lng - hLng],
      [center.lat - hLat, center.lng + hLng],
      [center.lat + hLat, center.lng + hLng],
      [center.lat + hLat, center.lng - hLng]
    ];
  }

  function scaleRingToArea(ring, areaM2) {
    // Uniformly scale a ring about its centroid so its computed area == areaM2.
    var pts = ring.map(function (ll) { return [ll.lat, ll.lng]; });
    var cur = ringAreaHa(pts) * 10000;                   // current area in m²
    if (cur <= 0) return ring;
    var k = Math.sqrt(areaM2 / cur);                     // area scales with k²
    var clat = 0, clng = 0, i;
    for (i = 0; i < pts.length; i++) { clat += pts[i][0]; clng += pts[i][1]; }
    clat /= pts.length; clng /= pts.length;
    return ring.map(function (ll) {
      return L.latLng(clat + (ll.lat - clat) * k, clng + (ll.lng - clng) * k);
    });
  }

  function applyArea() {
    var val = parseFloat(document.getElementById("target-area").value);
    if (!isFinite(val) || val <= 0) {
      alert(tr("Enter a positive area first (e.g. 50), then pick m² or ha."));
      return;
    }
    var unit = document.getElementById("target-area-unit").value;
    var areaM2 = unit === "ha" ? val * 10000 : val;

    var poly = currentPolygon();
    if (poly) {
      // Correct the existing selected shape to exactly this area (keeps its centre).
      var ring = poly.getLatLngs()[0];
      poly.setLatLngs([scaleRingToArea(ring, areaM2)]);
      enableVertexEdit(poly);
      syncPending();
      hint.innerHTML = "📐 " + tr("Area set to") + " <b>" + val + " " + (unit === "ha" ? "ha" : "m²") +
        tr("</b> for") + " " + (target ? target.name : tr("the shape")) + tr(" — drag corners to fine-tune, then") + " 💾 " + tr("Save.");
      return;
    }

    // No shape yet → draw a square of this area at the target's position.
    var center = null;
    var mk = currentMarker();
    if (mk) { center = mk.getLatLng(); }
    else if (target) {
      var g = null, lat = null, lng = null;
      if (target.kind === "farm") { g = farmGeo.boundary; lat = farmGeo.lat; lng = farmGeo.lng; }
      else { var rec = byId[target.id]; if (rec) { g = rec.boundary; lat = rec.lat; lng = rec.lng; } }
      if (lat !== null && lng !== null) center = L.latLng(lat, lng);
      else if (g && g.type) { center = L.geoJSON({ type: "Feature", properties: {}, geometry: g }).getBounds().getCenter(); }
    }
    if (!center) {
      alert(tr("No position yet — click") + " 📍 " + tr("Set position") + " (or 🎯 " + tr("Show on map") + ") " + tr("for a row first, or drop a point, then apply the area."));
      return;
    }
    var sq = L.polygon(areaToSquare(center, areaM2), { color: "#FF4D00", weight: 2, fillOpacity: 0.12 });
    // replace any stray shape, then register the square as the working shape
    drawnItems.clearLayers();
    enableVertexEdit(sq);
    drawnItems.addLayer(sq);
    syncPending();
    hint.innerHTML = "📐 " + tr("Drew a") + " <b>" + val + " " + (unit === "ha" ? "ha" : "m²") + tr("</b> shape") +
      (target ? " " + tr("for") + " " + target.name : "") + tr(" — drag corners to reshape, then") + " 💾 " + tr("Save.");
    if (!target) {
      hint.innerHTML += " " + tr("Now pick where to save it (a row’s") + " 📍 " + tr("Set position") + " / ⬡ " + tr("Draw boundary") + ", or " + tr("Draw farm boundary") + ").";
    }
  }

  var applyAreaBtn = document.getElementById("apply-area");
  if (applyAreaBtn) applyAreaBtn.onclick = applyArea;
  var targetAreaInput = document.getElementById("target-area");
  if (targetAreaInput) targetAreaInput.addEventListener("keydown", function (e) {
    if (e.key === "Enter") { e.preventDefault(); applyArea(); }
  });

  function post(body, okMsg) {
    fetch(location.pathname + location.search, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrftoken() },
      body: JSON.stringify(body)
    }).then(function (r) { return r.json().catch(function () { return { ok: false, detail: "HTTP " + r.status }; }); }).then(function (res) {
      if (res.ok) { setTimeout(function () { location.reload(); }, 500); }
      else { alert((okMsg || tr("Save")) + " " + tr("failed:") + " " + (res.detail || tr("unknown error"))); }
    }).catch(function () { alert((okMsg || tr("Save")) + " " + tr("failed (network).")); });
  }

  if (saveBtn) {
  saveBtn.onclick = function () {
    if (!target) { alert(tr("Pick where to save first (a row’s Set position / Draw boundary, or Draw farm boundary).")); return; }
    var body = { action: "geo_save", lat: pending.lat, lng: pending.lng, boundary: pending.boundary };
    if (target.kind === "farm") body.organization_id = target.id;
    else body.facility_id = target.id;
    post(body, tr("Save"));
  };

  clearBtn.onclick = function () { clearDrawing(); };

  // 🗑 Delete the currently selected/working shape (pin or polygon) immediately.
  deleteBtn.onclick = function () {
    var poly = currentPolygon(), mk = currentMarker(), removed = false;
    if (poly) { drawnItems.removeLayer(poly); removed = true; }
    if (mk) { drawnItems.removeLayer(mk); removed = true; }
    syncPending();
    hint.innerHTML = removed
      ? "🗑 " + tr("Working shape removed.") + " <b>" + tr("The saved shape on the record is untouched") + "</b> " + tr("— use") + " ⌫ " + tr("Remove saved shape") + " " + tr("to clear that from the record.")
      : tr("No shape selected to delete — draw or load a shape first.");
  };

  removeBtn.onclick = function () {
    if (!target) return;
    if (!confirm(tr("Remove the saved shape/position for") + " “" + target.name + tr("”? The record is kept — only the map geometry is cleared."))) return;
    var body = { action: "geo_clear" };
    if (target.kind === "farm") body.organization_id = target.id;
    else body.facility_id = target.id;
    post(body, tr("Remove"));
  };

  cancelBtn.onclick = function () {
    if (editingSavedId !== null) { setSavedVisible(editingSavedId, true); editingSavedId = null; }
    clearDrawing();
    target = null;
    pointMode = false;
    map.getContainer().style.cursor = "";
    targetLabel.textContent = tr("none selected");
    removeBtn.disabled = true;
    hint.textContent = tr("Pick a save target (a row’s") + " 📍 " + tr("Set position") + " / ⬡ " + tr("Draw boundary") + ", or 🎯 " + tr("Show on map") + "), " + tr("then draw · edit · delete with the map toolbar.");
  };
  }

  // --- locate me ---------------------------------------------------------
  var meMarker = null;
  document.getElementById("locate-me").onclick = function () {
    if (!navigator.geolocation) { alert(tr("Geolocation is not available in this browser.")); return; }
    navigator.geolocation.getCurrentPosition(function (pos) {
      var ll = [pos.coords.latitude, pos.coords.longitude];
      if (meMarker) map.removeLayer(meMarker);
      meMarker = L.marker(ll, { title: tr("My location") }).addTo(map)
        .bindPopup("<b>" + tr("You are here") + "</b><br>" + ll[0].toFixed(6) + ", " + ll[1].toFixed(6));
      map.flyTo(ll, 16);
      meMarker.openPopup();
    }, function () {
      alert(tr("Could not read your location (permission denied or unavailable)."));
    }, { enableHighAccuracy: true, timeout: 10000 });
  };

  // --- Nominatim place search -------------------------------------------
  function search() {
    var q = document.getElementById("place-search").value.trim();
    if (!q) return;
    fetch("https://nominatim.openstreetmap.org/search?format=json&limit=5&q=" + encodeURIComponent(q), {
      headers: { "Accept": "application/json" }
    }).then(function (r) { return r.json(); }).then(function (results) {
      var box = document.getElementById("search-results");
      box.style.display = "block";
      box.innerHTML = "";
      var list = document.createElement("div");
      list.className = "card tight";
      list.style.cssText = "position:absolute;z-index:1200;margin-top:6px;min-width:300px;";
      results.forEach(function (res) {
        var b = document.createElement("button");
        b.className = "btn sm ghost";
        b.style.cssText = "display:block;width:100%;text-align:left;margin:3px 0;";
        b.textContent = res.display_name;
        b.onclick = function () {
          map.flyTo([parseFloat(res.lat), parseFloat(res.lon)], 16);
          box.style.display = "none";
        };
        list.appendChild(b);
      });
      if (!results.length) list.textContent = tr("No results.");
      box.appendChild(list);
    }).catch(function () { alert(tr("Place search failed (network). The map itself keeps working.")); });
  }
  document.getElementById("search-btn").onclick = search;
  document.getElementById("place-search").addEventListener("keydown", function (e) {
    if (e.key === "Enter") { e.preventDefault(); search(); }
  });

  // --- sensors layer: toggle + click-to-read + remove pin ---------------
  var sensorLayer = L.layerGroup();
  sensorGeo.forEach(function (s) {
    var latestText = Object.keys(s.latest).map(function (m) {
      return m + ": " + s.latest[m] + " " + s.unit;
    }).join("<br>") || tr("no readings yet");
    var marker = L.circleMarker([s.lat, s.lng], {
      radius: 8, color: "#FF4D00", weight: 2,
      fillColor: s.online ? "#FF4D00" : "#8A6BFF", fillOpacity: 0.85
    }).bindPopup("<b>" + s.name + "</b><br>" + s.metric + " · " + s.section +
                 "<br><span class='soft'>" + latestText + "</span>" +
                 "<br><button class='btn sm' onclick=\"window.__readSensor('" + s.id + "','" + s.name + "')\">📈 " + tr("Read") + "</button> " +
                 (canEdit ? "<button class='btn sm ghost' onclick=\"window.__removeSensorPin('" + s.id + "','" + s.name + "')\">📍 " + tr("Remove pin") + "</button>" : ""));
    marker._sensor = s;
    sensorLayer.addLayer(marker);
  });
  var sensorsOn = false;
  document.getElementById("toggle-sensors").onclick = function () {
    if (sensorsOn) { map.removeLayer(sensorLayer); this.textContent = "📡 " + tr("Show sensors"); }
    else {
      sensorLayer.addTo(map);
      this.textContent = "📡 " + tr("Hide sensors");
      if (sensorGeo.length) map.fitBounds(L.featureGroup(sensorLayer.getLayers()).getBounds().pad(0.3));
    }
    sensorsOn = !sensorsOn;
  };

  window.__removeSensorPin = function (id, name) {
    if (!confirm(tr("Remove the map pin for") + " “" + name + tr("”? The sensor is kept — only its position is cleared."))) return;
    post({ action: "sensor_clear_pos", sensor_id: id }, tr("Remove pin"));
  };

  // --- read modal --------------------------------------------------------
  var smModal = document.getElementById("sensor-modal");
  var smBody = document.getElementById("sensor-modal-body");
  var smTitle = document.getElementById("sensor-modal-title");
  document.getElementById("sensor-modal-close").onclick = function () { smModal.style.display = "none"; };
  smModal.addEventListener("click", function (e) { if (e.target === smModal) smModal.style.display = "none"; });
  window.__readSensor = function (id, name) {
    smTitle.textContent = name;
    smBody.innerHTML = '<p class="soft">' + tr("Loading readings…") + '</p>';
    smModal.style.display = "block";
    fetch("/farm/sensors/" + id + "/readings?limit=50")
      .then(function (r) { return r.json(); })
      .then(function (d) {
        if (!d.readings || !d.readings.length) {
          smBody.innerHTML = '<p class="soft">' + tr("No readings captured yet.") + '</p>'; return;
        }
        var html = "<table class='data'><thead><tr><th>" + tr("At") + "</th><th>" + tr("Metric") + "</th><th>" + tr("Value") + "</th><th>" + tr("Quality") + "</th></tr></thead><tbody>";
        d.readings.forEach(function (r) {
          html += "<tr><td class='soft'>" + r.ts + "</td><td>" + r.metric + "</td><td class='mono'>" + r.value + "</td><td>" + r.quality + "</td></tr>";
        });
        smBody.innerHTML = html + "</tbody></table>";
      })
      .catch(function () { smBody.innerHTML = '<p style="color:var(--alert);">' + tr("Could not load readings.") + '</p>'; });
  };

  // Shape-tooling entry points published for the #map-api-data contract; the
  // inline tail script in land.html binds the declared subset to window.LAND_MAP_API.
  window.LAND_MAP_IMPL = { "L.Control.Draw": drawControl, enableVertexEdit: enableVertexEdit,
    enableShapeTranslate: enableShapeTranslate, shiftRing: shiftRing };
})();
