(() => {
  'use strict';

  const dataUrl = new URL('geoguessr-data.json?v=local-photos-3', document.baseURI);
  const roundsPerGame = 5;
  const elements = Object.fromEntries([
    'start', 'round-count', 'project-photo', 'photo-placeholder', 'photo-frame', 'image-count',
    'round-label', 'round-pill', 'photo-source-label', 'map-heading', 'map-hint', 'guess',
    'result', 'result-place', 'result-distance', 'result-points', 'continue', 'finish',
    'total-score', 'score-copy', 'again',
  ].map(id => [id, document.getElementById(id)]));
  const rounds = [];
  let map, guessMarker, answerMarker, line, mapClick;
  let roundIndex = 0, score = 0, placed = null, revealed = false;
  let candidates = [], currentProject = null, gameSize = 0;

  function takeRandom(items) {
    return items.splice(Math.floor(Math.random() * items.length), 1)[0];
  }

  const number = value => new Intl.NumberFormat('en-PH').format(value);

  function distanceKm(a, b) {
    const radians = degree => degree * Math.PI / 180;
    const lat1 = radians(a[0]), lat2 = radians(b[0]);
    const dLat = radians(b[0] - a[0]), dLon = radians(b[1] - a[1]);
    const h = Math.sin(dLat / 2) ** 2 + Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLon / 2) ** 2;
    return 6371 * 2 * Math.atan2(Math.sqrt(h), Math.sqrt(1 - h));
  }

  function mapIcon(color) {
    return L.divIcon({
      className: '', iconSize: [24, 24], iconAnchor: [12, 12],
      html: `<span style="display:block;width:20px;height:20px;border-radius:50% 50% 50% 0;transform:rotate(-45deg);background:${color};border:3px solid white;box-shadow:0 2px 9px #18302766"></span>`,
    });
  }

  function initializeMap() {
    map = L.map('map', {zoomControl: true, attributionControl: true, minZoom: 4, maxZoom: 13})
      .setView([12.8, 122.5], 5);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
    }).addTo(map);
    mapClick = event => {
      if (revealed || !currentProject) return;
      placed = [event.latlng.lat, event.latlng.lng];
      if (guessMarker) guessMarker.setLatLng(event.latlng);
      else guessMarker = L.marker(event.latlng, {icon: mapIcon('#c2734c')}).addTo(map);
      elements.guess.disabled = false;
      elements['map-hint'].textContent = `${placed[0].toFixed(2)}° N, ${placed[1].toFixed(2)}° E`;
    };
    map.on('click', mapClick);
  }

  function clearMap() {
    for (const layer of [guessMarker, answerMarker, line]) {
      if (layer) map.removeLayer(layer);
    }
    guessMarker = answerMarker = line = null;
    placed = null;
    revealed = false;
    elements.guess.disabled = true;
    elements.result.hidden = true;
    elements['map-hint'].textContent = 'Pin a place anywhere in the Philippines';
    elements['map-heading'].textContent = 'Tap the map to drop a pin';
    map.on('click', mapClick);
    map.setView([12.8, 122.5], 5);
  }

  async function showRound() {
    currentProject = null;
    clearMap();
    elements.start.disabled = true;
    const image = elements['project-photo'];
    image.hidden = true;
    elements['photo-placeholder'].hidden = false;
    elements['round-label'].textContent = 'LOADING PHOTO…';
    elements['image-count'].textContent = '';

    while (candidates.length) {
      const project = takeRandom(candidates);
      const photos = [...project.photos];
      while (photos.length) {
        const photo = takeRandom(photos);
        // Older manifests used a leading slash for paths within this directory.
        image.src = new URL(photo.src.replace(/^\//, ''), dataUrl).href;
        try {
          await image.decode();
        } catch {
          continue;
        }
        currentProject = project;
        image.hidden = false;
        elements['photo-placeholder'].hidden = true;
        elements['photo-source-label'].textContent = photo.label.toUpperCase();
        elements['image-count'].textContent = 'PROJECT PHOTO';
        const position = String(roundIndex + 1).padStart(2, '0');
        elements['round-label'].textContent = `PROJECT ${position}`;
        elements['round-pill'].textContent = `${position} / ${String(gameSize).padStart(2, '0')}`;
        elements.start.disabled = false;
        return;
      }
    }

    image.removeAttribute('src');
    elements.start.disabled = false;
    elements['round-label'].textContent = 'NO PROJECT PHOTOS LOADED';
    elements['round-count'].textContent = 'Select Start exploring to retry.';
    if (roundIndex > 0) finish();
  }

  function scoreRound() {
    if (!currentProject || !placed || revealed) return;
    const project = currentProject;
    const answer = project.points[0];
    const km = distanceKm(placed, answer);
    const points = Math.round(5000 * Math.exp(-km / 900));
    score += points;
    revealed = true;
    map.off('click', mapClick);
    answerMarker = L.marker(answer, {icon: mapIcon('#27614c')}).addTo(map);
      answerMarker.bindTooltip('Project location', {permanent: false, direction: 'top'});
    line = L.polyline([placed, answer], {color: '#c2734c', weight: 2, dashArray: '7 7'}).addTo(map);
    map.fitBounds(L.latLngBounds([placed, answer]).pad(0.38), {maxZoom: 8});
    const nearest = project.points.reduce((best, point) =>
      distanceKm(placed, point) < distanceKm(placed, best) ? point : best, project.points[0]);
    const nearestKm = distanceKm(placed, nearest);
    if (nearestKm < km) {
      answerMarker.setLatLng(nearest);
      line.setLatLngs([placed, nearest]);
    }
    elements['map-heading'].textContent = 'Here’s the project location';
    elements['map-hint'].textContent = `${km < nearestKm ? km : nearestKm < km ? nearestKm : km} km from the project`;
    elements['result-place'].textContent = project.place;
    elements['result-distance'].textContent = `${Math.round(Math.min(km, nearestKm)).toLocaleString('en-PH')} km from your pin`;
    elements['result-points'].textContent = number(points);
    elements.result.hidden = false;
    elements.guess.disabled = true;
  }

  function finish() {
    elements['total-score'].textContent = `${number(score)} / ${number(roundIndex * 5000)}`;
    elements['score-copy'].textContent = score > 20000 ? 'You read the landscape beautifully.' : score > 10000 ? 'You found your way across the islands.' : 'The next field trip is already calling.';
    elements.finish.hidden = false;
  }

  async function begin() {
    if (!map) initializeMap();
    map.invalidateSize();
    elements.finish.hidden = true;
    candidates = [...rounds];
    gameSize = Math.min(roundsPerGame, candidates.length);
    roundIndex = 0;
    score = 0;
    await showRound();
  }

  elements.guess.addEventListener('click', scoreRound);
  elements.start.addEventListener('click', begin);
  elements.again.addEventListener('click', begin);
  elements.continue.addEventListener('click', async () => {
    roundIndex += 1;
    if (roundIndex >= gameSize) finish();
    else await showRound();
  });

  fetch(dataUrl)
    .then(response => {
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return response.json();
    })
    .then(data => {
      rounds.push(...data.rounds.filter(project =>
        project.photos.length && project.photos.every(photo => typeof photo.src === 'string')));
      if (!rounds.length) throw new Error('No local project photos in the manifest');
      elements['round-count'].textContent = `${number(rounds.length)} photo locations · five per game`;
      elements.start.disabled = false;
    })
    .catch(error => {
      elements['round-count'].textContent = 'The project photo collection could not be loaded.';
      elements.start.disabled = true;
      console.error('Could not load Fieldnotes photo data', error);
    });
  elements.start.disabled = true;

})();
