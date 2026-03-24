import csv
import json

def create_geojson_files():
    print("Creating GeoJSON files for QGIS")
    
    # Load roads data
    roads_data = []
    with open('data/raw/nairobi_roads.csv', 'r') as file:
        reader = csv.DictReader(file)
        for row in reader:
            roads_data.append(row)
    
    # Create GeoJSON for roads
    roads_geojson = {
        "type": "FeatureCollection",
        "features": []
    }
    
    for road in roads_data:
        feature = {
            "type": "Feature",
            "properties": {
                "name": road['name'],
                "type": road['type'],
                "length_km": float(road['length_km']),
                "lanes": int(road['lanes'])
            },
            "geometry": {
                "type": "Point",
                "coordinates": [float(road['longitude']), float(road['latitude'])]
            }
        }
        roads_geojson["features"].append(feature)
    
    # Save roads GeoJSON
    with open('data/processed/nairobi_roads.geojson', 'w') as file:
        json.dump(roads_geojson, file, indent=2)
    
    print("Created: data/processed/nairobi_roads.geojson")
    
    # Create congestion summary by road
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
    
    # Add congestion data to roads GeoJSON
    for feature in roads_geojson["features"]:
        road_name = feature["properties"]["name"]
        if road_name in road_congestion:
            avg_congestion = sum(road_congestion[road_name]) / len(road_congestion[road_name])
            feature["properties"]["avg_congestion"] = round(avg_congestion, 2)
        else:
            feature["properties"]["avg_congestion"] = 0
    
    # Save enhanced GeoJSON
    with open('data/processed/nairobi_roads_with_congestion.geojson', 'w') as file:
        json.dump(roads_geojson, file, indent=2)
    
    print("Created: data/processed/nairobi_roads_with_congestion.geojson")
    
    return len(roads_geojson["features"])

def create_analysis_report():
    print("Creating analysis report")
    
    # Load data
    traffic_data = []
    with open('data/raw/nairobi_traffic.csv', 'r') as file:
        reader = csv.DictReader(file)
        for row in reader:
            traffic_data.append(row)
    
    roads_data = []
    with open('data/raw/nairobi_roads.csv', 'r') as file:
        reader = csv.DictReader(file)
        for row in reader:
            roads_data.append(row)
    
    # Perform analysis
    analysis_results = {
        "summary": {
            "total_roads": len(roads_data),
            "total_traffic_records": len(traffic_data),
            "analysis_period": "3 days, 24 hours per day"
        },
        "congestion_analysis": {},
        "recommendations": []
    }
    
    # Congestion by road type
    road_types = {}
    for road in roads_data:
        road_types[road['name']] = road['type']
    
    type_congestion = {}
    for data in traffic_data:
        road_type = road_types[data['road_name']]
        congestion = int(data['congestion_level'])
        
        if road_type not in type_congestion:
            type_congestion[road_type] = []
        type_congestion[road_type].append(congestion)
    
    analysis_results["congestion_analysis"]["by_road_type"] = {}
    for road_type, congestions in type_congestion.items():
        avg_congestion = sum(congestions) / len(congestions)
        analysis_results["congestion_analysis"]["by_road_type"][road_type] = round(avg_congestion, 2)
    
    # Peak hours
    hour_congestion = {}
    for data in traffic_data:
        hour = int(data['hour'])
        congestion = int(data['congestion_level'])
        
        if hour not in hour_congestion:
            hour_congestion[hour] = []
        hour_congestion[hour].append(congestion)
    
    analysis_results["congestion_analysis"]["peak_hours"] = {}
    for hour, congestions in hour_congestion.items():
        avg_congestion = sum(congestions) / len(congestions)
        analysis_results["congestion_analysis"]["peak_hours"][str(hour)] = round(avg_congestion, 2)
    
    # Generate recommendations
    highway_avg = analysis_results["congestion_analysis"]["by_road_type"].get("Highway", 0)
    arterial_avg = analysis_results["congestion_analysis"]["by_road_type"].get("Arterial", 0)
    
    if highway_avg >= 3.5:
        analysis_results["recommendations"].append("Implement peak hour pricing on major highways")
    
    if arterial_avg >= 3.0:
        analysis_results["recommendations"].append("Improve public transport on arterial roads")
    
    analysis_results["recommendations"].append("Consider traffic signal optimization at peak hours")
    analysis_results["recommendations"].append("Develop alternative routes for through traffic")
    
    # Save report
    with open('outputs/nairobi_traffic_analysis_report.json', 'w') as file:
        json.dump(analysis_results, file, indent=2)
    
    print("Created: outputs/nairobi_traffic_analysis_report.json")
    
    # Print summary
    print("Analysis Summary:")
    print(f"  Highways average congestion: {highway_avg}")
    print(f"  Arterial roads average congestion: {arterial_avg}")
    print(f"  Recommendations generated: {len(analysis_results['recommendations'])}")
    
    return analysis_results

def main():
    print("Nairobi Traffic GIS Analysis")
    print("============================")
    
    # Create GeoJSON files for QGIS
    feature_count = create_geojson_files()
    
    print()
    
    # Create analysis report
    report = create_analysis_report()
    
    print()
    print("GIS Preparation Completed")
    print(f"Created {feature_count} geographic features")
    print("Next: Import GeoJSON files into QGIS for mapping")

if __name__ == "__main__":
    main()