// Simple map placeholder - you can integrate Leaflet or Mapbox later
document.addEventListener('DOMContentLoaded', () => {
    const mapContainer = document.getElementById('preview-map');
    
    if (mapContainer) {
        // Add interactive message
        const mapMessage = document.createElement('div');
        mapMessage.innerHTML = `
            <div style="text-align: center; padding: 2rem;">
                <i class="fas fa-map-marked-alt" style="font-size: 3rem; color: #4a7c59; margin-bottom: 1rem;"></i>
                <h3 style="color: #2c5530; margin-bottom: 1rem;">Interactive Traffic Map</h3>
                <p style="color: #718096;">This area would display an interactive map showing:<br>
                - Real-time congestion levels<br>
                - Traffic flow patterns<br>
                - Proposed solutions<br>
                - Alternative routes</p>
                <p style="margin-top: 1rem; font-size: 0.9rem;">
                    <em>Integration ready for Leaflet/MapBox with GeoJSON data</em>
                </p>
            </div>
        `;
        mapContainer.appendChild(mapMessage);
    }
});

// Sample function to load actual map (for future implementation)
function initializeMap() {
    // This would initialize Leaflet or Mapbox with your GeoJSON data
    console.log('Map initialization ready for implementation');
    
    // Example structure:
    /*
    const map = L.map('preview-map').setView([-1.2921, 36.8219], 11);
    
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors'
    }).addTo(map);
    
    // Load your GeoJSON data
    fetch('assets/data/geojson/nairobi_traffic.geojson')
        .then(response => response.json())
        .then(data => {
            L.geoJSON(data, {
                style: function(feature) {
                    return {
                        color: getColor(feature.properties.congestion),
                        weight: feature.properties.congestion * 2
                    };
                }
            }).addTo(map);
        });
    */
}

function getColor(congestion) {
    return congestion > 4 ? '#ff4444' :
           congestion > 3 ? '#ffaa00' :
           congestion > 2 ? '#ffff00' :
                           '#44ff44';
}