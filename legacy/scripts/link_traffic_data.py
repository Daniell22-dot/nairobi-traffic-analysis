import csv
import json

def link_traffic_with_coordinates():
    print("Linking traffic data with road coordinates")
    
    # Load roads data with coordinates
    roads_data = {}
    with open('data/raw/nairobi_roads.csv', 'r') as file:
        reader = csv.DictReader(file)
        for row in reader:
            roads_data[row['name']] = {
                'longitude': float(row['longitude']),
                'latitude': float(row['latitude']),
                'type': row['type'],
                'length_km': float(row['length_km']),
                'lanes': int(row['lanes'])
            }
    
    # Load traffic data
    traffic_data = []
    with open('data/raw/nairobi_traffic.csv', 'r') as file:
        reader = csv.DictReader(file)
        for row in reader:
            traffic_data.append(row)
    
    # Create enhanced traffic data with coordinates
    enhanced_traffic = []
    missing_roads = set()
    
    for data in traffic_data:
        road_name = data['road_name']
        if road_name in roads_data:
            enhanced_data = data.copy()
            enhanced_data['longitude'] = roads_data[road_name]['longitude']
            enhanced_data['latitude'] = roads_data[road_name]['latitude']
            enhanced_data['road_type'] = roads_data[road_name]['type']
            enhanced_data['length_km'] = roads_data[road_name]['length_km']
            enhanced_data['lanes'] = roads_data[road_name]['lanes']
            enhanced_traffic.append(enhanced_data)
        else:
            missing_roads.add(road_name)
    
    if missing_roads:
        print(f"Warning: No coordinates found for roads: {missing_roads}")
    
    # Save enhanced traffic data
    with open('data/processed/nairobi_traffic_with_coords.csv', 'w', newline='') as file:
        fieldnames = ['road_name', 'road_type', 'day', 'hour', 'congestion_level', 
                     'speed_kmh', 'vehicles_per_hour', 'longitude', 'latitude', 
                     'length_km', 'lanes']
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(enhanced_traffic)
    
    print(f"Created: data/processed/nairobi_traffic_with_coords.csv")
    print(f"Enhanced {len(enhanced_traffic)} traffic records with coordinates")
    
    return enhanced_traffic

def create_traffic_geojson(traffic_data):
    print("Creating traffic GeoJSON for QGIS")
    
    # Create a simplified version - one point per road with average congestion
    road_stats = {}
    
    for data in traffic_data:
        road_name = data['road_name']
        if road_name not in road_stats:
            road_stats[road_name] = {
                'longitude': float(data['longitude']),
                'latitude': float(data['latitude']),
                'road_type': data['road_type'],
                'length_km': float(data['length_km']),
                'lanes': int(data['lanes']),
                'congestion_sum': 0,
                'speed_sum': 0,
                'count': 0
            }
        
        road_stats[road_name]['congestion_sum'] += int(data['congestion_level'])
        road_stats[road_name]['speed_sum'] += float(data['speed_kmh'])
        road_stats[road_name]['count'] += 1
    
    # Create GeoJSON
    geojson = {
        "type": "FeatureCollection",
        "features": []
    }
    
    for road_name, stats in road_stats.items():
        avg_congestion = stats['congestion_sum'] / stats['count']
        avg_speed = stats['speed_sum'] / stats['count']
        
        feature = {
            "type": "Feature",
            "properties": {
                "name": road_name,
                "road_type": stats['road_type'],
                "length_km": stats['length_km'],
                "lanes": stats['lanes'],
                "avg_congestion": round(avg_congestion, 2),
                "avg_speed": round(avg_speed, 2),
                "congestion_category": get_congestion_category(avg_congestion)
            },
            "geometry": {
                "type": "Point",
                "coordinates": [stats['longitude'], stats['latitude']]
            }
        }
        geojson["features"].append(feature)
    
    # Save GeoJSON
    with open('data/processed/nairobi_traffic_analysis.geojson', 'w') as file:
        json.dump(geojson, file, indent=2)
    
    print("Created: data/processed/nairobi_traffic_analysis.geojson")
    print(f"Created {len(geojson['features'])} geographic features")
    
    return geojson

def get_congestion_category(avg_congestion):
    if avg_congestion >= 4:
        return "Very High"
    elif avg_congestion >= 3:
        return "High"
    elif avg_congestion >= 2:
        return "Moderate"
    else:
        return "Low"

def create_hourly_geojson(traffic_data):
    print("Creating hourly congestion GeoJSON")
    
    # Group by road and hour for time-series analysis
    road_hour_stats = {}
    
    for data in traffic_data:
        key = (data['road_name'], int(data['hour']))
        if key not in road_hour_stats:
            road_hour_stats[key] = {
                'longitude': float(data['longitude']),
                'latitude': float(data['latitude']),
                'road_type': data['road_type'],
                'congestion_sum': 0,
                'count': 0
            }
        
        road_hour_stats[key]['congestion_sum'] += int(data['congestion_level'])
        road_hour_stats[key]['count'] += 1
    
    # Create GeoJSON for each hour
    for hour in range(24):
        hour_geojson = {
            "type": "FeatureCollection",
            "features": []
        }
        
        for (road_name, road_hour), stats in road_hour_stats.items():
            if road_hour == hour:
                avg_congestion = stats['congestion_sum'] / stats['count']
                
                feature = {
                    "type": "Feature",
                    "properties": {
                        "name": road_name,
                        "road_type": stats['road_type'],
                        "hour": hour,
                        "avg_congestion": round(avg_congestion, 2),
                        "congestion_category": get_congestion_category(avg_congestion)
                    },
                    "geometry": {
                        "type": "Point",
                        "coordinates": [stats['longitude'], stats['latitude']]
                    }
                }
                hour_geojson["features"].append(feature)
        
        # Save hourly GeoJSON
        with open(f'data/processed/hourly/hourly_congestion_{hour:02d}.geojson', 'w') as file:
            json.dump(hour_geojson, file, indent=2)
    
    print("Created: data/processed/hourly/hourly_congestion_*.geojson")
    print("Created 24 hourly congestion files for time-series analysis")

def main():
    print("Linking Traffic Data with Coordinates")
    print("=====================================")
    
    # Create hourly directory
    import os
    os.makedirs('data/processed/hourly', exist_ok=True)
    
    # Link traffic data with coordinates
    enhanced_traffic = link_traffic_with_coordinates()
    
    print()
    
    # Create main analysis GeoJSON
    geojson = create_traffic_geojson(enhanced_traffic)
    
    print()
    
    # Create hourly analysis files
    create_hourly_geojson(enhanced_traffic)
    
    print()
    print("Data processing completed")
    print("Files ready for QGIS import:")
    print("  - nairobi_traffic_analysis.geojson (main analysis map)")
    print("  - hourly_congestion_*.geojson (time-series analysis)")

if __name__ == "__main__":
    main()