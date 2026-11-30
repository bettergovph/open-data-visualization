(() => {
  'use strict';

  const BASE = '/static/nep-preview/';
  const PROJECTS = 'https://research.bettergov.ph/static/nep-preview/project-documents.html?project=';
  const elements = Object.fromEntries([
    'start', 'round-count', 'project-photo', 'photo-placeholder', 'photo-frame', 'image-count',
    'round-label', 'round-pill', 'photo-source-label', 'map-heading', 'map-hint', 'guess',
    'result', 'result-place', 'result-distance', 'result-points', 'continue', 'finish',
    'total-score', 'score-copy', 'again',
  ].map(id => [id, document.getElementById(id)]));
  const rounds = [];
  let map, guessMarker, answerMarker, line, mapClick;
  let roundIndex = 0, score = 0, placed = null, revealed = false, roundPhotos = [];

  const pdfjsReady = new Promise(resolve => {
    if (window.pdfjsLib) {
      resolve(window.pdfjsLib);
      return;
    }
    const script = document.querySelector('script[src*="pdf.min.js"]');
    if (!script) {
      resolve(null);
      return;
    }
    script.addEventListener('load', () => resolve(window.pdfjsLib), {once: true});
    script.addEventListener('error', () => resolve(null), {once: true});
  });

  const number = value => new Intl.NumberFormat('en-PH').format(value);

  function distanceKm(a, b) {
    const radians = degree => degree * Math.PI / 180;
    const lat1 = radians(a[0]), lat2 = radians(b[0]);
    const dLat = radians(b[0] - a[0]), dLon = radians(b[1] - a[1]);
    const h = Math.sin(dLat / 2) ** 2 + Math.cos(lat1) * Math.cos(lat2) * Math.sin(dLon / 2) ** 2;
    return 6371 * 2 * Math.atan2(Math.sqrt(h), Math.sqrt(1 - h));
  }

  function pointsFor(project) {
    return [...new Map(project.stages.flatMap(row => row.points || [])
      .map(point => [`${point[0]},${point[1]}`, point])).values()];
  }

  function photoKey(item) {
    if (item.preview) return item.preview;
    return item.url;
  }

  async function imageSlides(item) {
    if (item.src) {
      return [{url: item.src, crop: false, label: item.label}];
    }
    if (item.preview) {
      return [{url: BASE + item.preview, crop: false, label: item.label}];
    }
    if (item.format === 'image') {
      return [{url: item.url, crop: true, label: item.label}];
    }
    const pdfjsLib = await pdfjsReady;
    if (!pdfjsLib) throw new Error('PDF photo viewer could not be loaded');
    pdfjsLib.GlobalWorkerOptions.workerSrc = 'https://cdnjs.cloudflare.com/ajax/libs/pdf.js/3.11.174/pdf.worker.min.js';
    const pdf = await pdfjsLib.getDocument({url: item.url}).promise;
    const slides = [];
    for (let pageNumber = 1; pageNumber <= Math.min(pdf.numPages, 12); pageNumber += 1) {
      const page = await pdf.getPage(pageNumber);
      const viewport = page.getViewport({scale: 1.4});
      const canvas = document.createElement('canvas');
      canvas.width = Math.round(viewport.width);
      canvas.height = Math.round(viewport.height);
      await page.render({canvasContext: canvas.getContext('2d'), viewport}).promise;
      slides.push({url: canvas.toDataURL('image/jpeg', 0.88), crop: true, label: item.label});
    }
    return slides;
  }

  function cropCoordinates() {
    const image = elements['project-photo'];
    const width = image.naturalWidth;
    const height = image.naturalHeight;
    if (!width || !height) return;
    const landscape = width / height > 1.18;
    const crop = landscape ? Math.round(height * 0.22) : Math.round(height * 0.13);
    const canvas = document.createElement('canvas');
    canvas.width = width;
    canvas.height = Math.max(1, height - crop);
    canvas.getContext('2d').drawImage(image, 0, 0, width, canvas.height, 0, 0, width, canvas.height);
    image.src = canvas.toDataURL('image/jpeg', 0.91);
    image.dataset.cropped = 'true';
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
      if (revealed) return;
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

  function placePhoto(slide) {
    elements['project-photo'].hidden = true;
    elements['photo-placeholder'].hidden = false;
    elements['project-photo'].dataset.cropped = 'false';
    elements['project-photo'].onload = () => {
      if (slide.crop && elements['project-photo'].dataset.cropped !== 'true') cropCoordinates();
      elements['project-photo'].hidden = false;
      elements['photo-placeholder'].hidden = true;
    };
    elements['project-photo'].onerror = () => {
      elements['project-photo'].hidden = true;
      elements['photo-placeholder'].hidden = false;
      elements['round-label'].textContent = 'PHOTO UNAVAILABLE · SKIP OR TRY ANOTHER PROJECT';
    };
    elements['photo-source-label'].textContent = slide.label.toUpperCase();
    elements['project-photo'].src = slide.url;
  }

  async function showRound() {
    const current = rounds[roundIndex];
    clearMap();
    elements['round-pill'].textContent = `${String(roundIndex + 1).padStart(2, '0')} / 05`;
    elements['round-label'].textContent = `PROJECT ${String(roundIndex + 1).padStart(2, '0')}`;
    roundPhotos = [];
    elements['image-count'].textContent = '';
    const photos = current.photos.slice().sort(() => Math.random() - 0.5);
    for (const item of photos) {
      try {
        roundPhotos.push(...await imageSlides(item));
      } catch (error) {
        console.warn('Geotagged photo could not be loaded', item.url, error);
      }
    }
    if (!roundPhotos.length) {
      elements['round-label'].textContent = 'PHOTO SOURCE UNAVAILABLE';
      elements['photo-source-label'].textContent = 'TRY ANOTHER PROJECT';
      elements['round-count'].textContent = `${number(rounds.length)} photo locations · some source files may be unavailable`;
      return;
    }
    const slide = roundPhotos[Math.floor(Math.random() * roundPhotos.length)];
    elements['image-count'].textContent = roundPhotos.length > 1 ? `1 / ${roundPhotos.length} · RANDOM PHOTO` : '1 PHOTO';
    placePhoto(slide);
  }

  function scoreRound() {
    const project = rounds[roundIndex];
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
    elements['total-score'].textContent = `${number(score)} / 25,000`;
    elements['score-copy'].textContent = score > 20000 ? 'You read the landscape beautifully.' : score > 10000 ? 'You found your way across the islands.' : 'The next field trip is already calling.';
    elements.finish.hidden = false;
  }

  async function begin() {
    if (!map) initializeMap();
    map.invalidateSize();
    elements.finish.hidden = true;
    elements.start.disabled = true;
    roundIndex = 0;
    score = 0;
    await showRound();
    elements.start.disabled = false;
  }

  elements.guess.addEventListener('click', scoreRound);
  elements.start.addEventListener('click', begin);
  elements.again.addEventListener('click', begin);
  elements.continue.addEventListener('click', async () => {
    roundIndex += 1;
    if (roundIndex >= rounds.length) finish();
    else await showRound();
  });

  fetch(BASE + 'geoguessr-data.json')
    .then(response => {
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return response.json();
    })
    .then(data => {
      rounds.push(...data.rounds);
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
