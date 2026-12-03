// Leaflet map restricted strictly to Karnataka bounds
async function initKarnatakaMap(containerId = 'map') {
  const el = document.getElementById(containerId);
  if (!el || typeof L === 'undefined') return;

  const karnatakaBounds = L.latLngBounds([11.5, 74.0], [18.5, 78.6]);
  const map = L.map(containerId, {
    maxBounds: karnatakaBounds,
    maxBoundsViscosity: 1.0,
    minZoom: 6,
    maxZoom: 12,
  }).setView([14.8, 75.8], 7);

  L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '&copy; OpenStreetMap contributors',
  }).addTo(map);

  const riskColor = (level) => {
    if (level === 'High') return '#B3261E';
    if (level === 'Medium') return '#C77700';
    return '#2E7D32';
  };

  try {
    const [geoRes, riskRes] = await Promise.all([
      fetch('/api/v1/districts/geojson'),
      fetch('/api/v1/risk/karnataka'),
    ]);
    const geojson = await geoRes.json();
    const risks = await riskRes.json();
    const riskBySlug = {};
    risks.forEach((r) => {
      riskBySlug[r.district_slug] = r;
    });

    L.geoJSON(geojson, {
      style: (feature) => {
        const slug = feature.properties.slug;
        const r = riskBySlug[slug];
        const level = r ? r.level : 'Low';
        return {
          color: '#1F2328',
          weight: 1,
          fillColor: riskColor(level),
          fillOpacity: 0.55,
        };
      },
      onEachFeature: (feature, layer) => {
        const p = feature.properties;
        const r = riskBySlug[p.slug];
        const level = r ? r.level : 'Low';
        const prob = r ? `${Math.round(r.probability * 100)}%` : 'N/A';
        layer.bindPopup(
          `<strong>${p.name_en} (${p.name_kn})</strong><br>` +
            `Risk: <b>${level}</b> (${prob})<br>` +
            `<a href="/district/${p.slug}">View District Details</a>`
        );
      },
    }).addTo(map);
  } catch (err) {
    console.error('Map data load failed:', err);
  }
}
