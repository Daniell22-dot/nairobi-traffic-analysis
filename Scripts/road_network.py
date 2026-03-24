import csv
import json

def create_road_network():
    print("Creating Nairobi road network data")
    
    # Nairobi road network as line segments with actual coordinates
    road_network = [
        {
            "name": "Thika Road",
            "type": "Highway",
            "length_km": 20,
            "coordinates": [
                [36.817, -1.268],  # City Center end
                [36.837, -1.258],
                [36.857, -1.248],
                [36.877, -1.238],  # Outer end
                [36.897, -1.228]
            ]
        },
        {
            "name": "Mombasa Road", 
            "type": "Highway",
            "length_km": 15,
            "coordinates": [
                [36.817, -1.318],  # City Center end
                [36.827, -1.325],
                [36.847, -1.332],
                [36.867, -1.338],  # JKIA direction
                [36.887, -1.342]
            ]
        },
        {
            "name": "Waiyaki Way",
            "type": "Highway", 
            "length_km": 12,
            "coordinates": [
                [36.787, -1.268],  # Westlands
                [36.807, -1.275],
                [36.817, -1.278],  # City Center connection
                [36.827, -1.282]
            ]
        },
        {
            "name": "Jogoo Road",
            "type": "Arterial",
            "length_km": 8,
            "coordinates": [
                [36.847, -1.275],  # Buruburu
                [36.837, -1.282],
                [36.827, -1.288],  # City Center
                [36.817, -1.292]
            ]
        },
        {
            "name": "Langata Road",
            "type": "Arterial", 
            "length_km": 10,
            "coordinates": [
                [36.787, -1.318],  # Karen
                [36.797, -1.312],
                [36.807, -1.308],
                [36.817, -1.305]   # City Center
            ]
        },
        {
            "name": "Ngong Road",
            "type": "Arterial",
            "length_km": 9,
            "coordinates": [
                [36.787, -1.288],  # Ngong
                [36.797, -1.285],
                [36.807, -1.282],
                [36.817, -1.278]   # City Center
            ]
        },
        {
            "name": "Uhuru Highway",
            "type": "Highway",
            "length_km": 6,
            "coordinates": [
                [36.807, -1.292],  # West
                [36.817, -1.292],  # Central
                [36.827, -1.292],  # East
                [36.837, -1.292]
            ]
        },
        {
            "name": "Kenyatta Avenue",
            "type": "Arterial", 
            "length_km": 3,
            "coordinates": [
                [36.812, -1.288],
                [36.817, -1.288],  # Central
                [36.822, -1.288]
            ]
        }
    ]
    
    return road_network

def create_road_network_geojson(road_network):
    print("Creating road network GeoJSON")
    
    geojson = {
        "type": "FeatureCollection",
        "features": []
    }
    
    for road in road_network:
        feature = {
            "type": "Feature",
            "properties": {
                "name": road["name"],
                "type": road["type"],
                "length_km": road["length_km"]
            },
            "geometry": {
                "type": "LineString",
                "coordinates": road["coordinates"]
            }
        }
        geojson["features"].append(feature)
    
    # Save road network GeoJSON
    with open('data/processed/nairobi_road_network.geojson', 'w') as file:
        json.dump(geojson, file, indent=2)
    
    print("Created: data/processed/nairobi_road_network.geojson")
    return geojson

def assign_traffic_to_roads(road_network):
    print("Assigning traffic data to road network")
    
    # Load traffic data
    traffic_data = []
    with open('data/raw/nairobi_traffic.csv', 'r') as file:
        reader = csv.DictReader(file)
        for row in reader:
            traffic_data.append(row)
    
    # Calculate average congestion per road
    road_congestion = {}
    for data in traffic_data:
        road_name = data['road_name']
        congestion = int(data['congestion_level'])
        
        if road_name not in road_congestion:
            road_congestion[road_name] = []
        road_congestion[road_name].append(congestion)
    
    # Add congestion data to road network
    enhanced_roads = {
        "type": "FeatureCollection",
        "features": []
    }
    
    for road in road_network:
        road_name = road["name"]
        
        # Calculate average congestion
        if road_name in road_congestion:
            avg_congestion = sum(road_congestion[road_name]) / len(road_congestion[road_name])
            congestion_category = get_congestion_category(avg_congestion)
        else:
            avg_congestion = 2.0  # Default moderate
            congestion_category = "Moderate"
        
        feature = {
            "type": "Feature",
            "properties": {
                "name": road_name,
                "type": road["type"],
                "length_km": road["length_km"],
                "avg_congestion": round(avg_congestion, 2),
                "congestion_category": congestion_category
            },
            "geometry": {
                "type": "LineString",
                "coordinates": road["coordinates"]
            }
        }
        enhanced_roads["features"].append(feature)
    
    # Save enhanced road network
    with open('data/processed/nairobi_roads_with_traffic.geojson', 'w') as file:
        json.dump(enhanced_roads, file, indent=2)
    
    print("Created: data/processed/nairobi_roads_with_traffic.geojson")
    return enhanced_roads

def get_congestion_category(avg_congestion):
    if avg_congestion >= 4.0:
        return "Very High"
    elif avg_congestion >= 3.0:
        return "High" 
    elif avg_congestion >= 2.0:
        return "Moderate"
    else:
        return "Low"

def create_analysis_guide():
    print("Creating QGIS analysis guide")
    
    guide = {
        "qgis_analysis_steps": [
            "1. Load nairobi_roads_with_traffic.geojson into QGIS",
            "2. Style by 'congestion_category' using graduated colors",
            "3. Use red for 'Very High', orange for 'High', yellow for 'Moderate', green for 'Low'",
            "4. Adjust line thickness based on road type (thicker for highways)",
            "5. Create a print layout with legend and scale",
            "6. Analyze which road segments have the worst congestion",
            "7. Identify potential alternative routes"
        ],
        "style_suggestions": {
            "Very High": {"color": "#ff0000", "width": 3.0},
            "High": {"color": "#ff9900", "width": 2.5},
            "Moderate": {"color": "#ffff00", "width": 2.0},
            "Low": {"color": "#00ff00", "width": 1.5}
        },
        "road_type_suggestions": {
            "Highway": {"width_multiplier": 1.5},
            "Arterial": {"width_multiplier": 1.0}
        }
    }
    
    with open('outputs/qgis_analysis_guide.json', 'w') as file:
        json.dump(guide, file, indent=2)
    
    print("Created: outputs/qgis_analysis_guide.json")

def main():
    print("Creating Nairobi Road Network")
    print("=============================")
    
    # Create road network data
    road_network = create_road_network()
    
    # Create basic road network GeoJSON
    road_geojson = create_road_network_geojson(road_network)
    
    print()
    
    # Assign traffic data to roads
    traffic_roads = assign_traffic_to_roads(road_network)
    
    print()
    
    # Create analysis guide
    create_analysis_guide()
    
    print()
    print("Road network creation completed")
    print(f"Created {len(traffic_roads['features'])} road segments")
    print("Import 'nairobi_roads_with_traffic.geojson' into QGIS for proper network analysis")

if __name__ == "__main__":
    main()