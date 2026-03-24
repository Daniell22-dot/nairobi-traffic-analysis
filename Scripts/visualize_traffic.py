import csv
import json

def create_complete_visualization():
    print("Creating comprehensive traffic visualization")
    
    # Load the road network with traffic
    with open('data/processed/nairobi_roads_with_traffic.geojson', 'r') as file:
        road_network = json.load(file)
    
    # Create enhanced visualization with traffic flow
    enhanced_features = []
    
    for feature in road_network['features']:
        # Add traffic flow visualization properties
        properties = feature['properties']
        
        # Set line width based on road type and congestion
        if properties['type'] == 'Highway':
            base_width = 4.0
        else:
            base_width = 2.5
        
        # Adjust width based on congestion
        congestion = properties['avg_congestion']
        if congestion >= 4.0:
            width = base_width * 1.5
            color = "#ff0000"  # Red
        elif congestion >= 3.0:
            width = base_width * 1.3
            color = "#ff6600"  # Orange
        elif congestion >= 2.0:
            width = base_width * 1.1
            color = "#ffff00"  # Yellow
        else:
            width = base_width
            color = "#00ff00"  # Green
        
        # Add visualization properties
        properties['line_width'] = width
        properties['color'] = color
        properties['opacity'] = 0.8
        
        enhanced_features.append(feature)
    
    # Create the enhanced GeoJSON
    enhanced_geojson = {
        "type": "FeatureCollection",
        "features": enhanced_features
    }
    
    # Save for QGIS
    with open('data/processed/nairobi_traffic_visualization.geojson', 'w') as file:
        json.dump(enhanced_geojson, file, indent=2)
    
    print("Created: data/processed/nairobi_traffic_visualization.geojson")
    
    return enhanced_geojson

def create_congestion_heatmap():
    print("Creating congestion heatmap data")
    
    # Load traffic data
    traffic_data = []
    with open('data/raw/nairobi_traffic.csv', 'r') as file:
        reader = csv.DictReader(file)
        for row in reader:
            traffic_data.append(row)
    
    # Create heatmap points along roads
    heatmap_points = {
        "type": "FeatureCollection",
        "features": []
    }
    
    # Road coordinates for heatmap sampling
    road_segments = {
        "Thika Road": [
            [36.817, -1.268], [36.827, -1.263], [36.837, -1.258], 
            [36.847, -1.253], [36.857, -1.248], [36.867, -1.243],
            [36.877, -1.238], [36.887, -1.233], [36.897, -1.228]
        ],
        "Mombasa Road": [
            [36.817, -1.318], [36.822, -1.321], [36.827, -1.325],
            [36.837, -1.329], [36.847, -1.332], [36.857, -1.335],
            [36.867, -1.338], [36.877, -1.340], [36.887, -1.342]
        ],
        "Waiyaki Way": [
            [36.787, -1.268], [36.797, -1.271], [36.807, -1.275],
            [36.817, -1.278], [36.822, -1.280], [36.827, -1.282]
        ]
    }
    
    # Assign congestion values to points
    road_congestion = {}
    for data in traffic_data:
        road_name = data['road_name']
        congestion = int(data['congestion_level'])
        
        if road_name not in road_congestion:
            road_congestion[road_name] = []
        road_congestion[road_name].append(congestion)
    
    # Create heatmap features
    for road_name, points in road_segments.items():
        if road_name in road_congestion:
            avg_congestion = sum(road_congestion[road_name]) / len(road_congestion[road_name])
            
            for i, point in enumerate(points):
                # Vary congestion slightly along the road
                segment_congestion = avg_congestion * (0.9 + (i * 0.02))
                
                feature = {
                    "type": "Feature",
                    "properties": {
                        "road": road_name,
                        "congestion": round(segment_congestion, 2),
                        "intensity": min(1.0, segment_congestion / 5.0)
                    },
                    "geometry": {
                        "type": "Point",
                        "coordinates": point
                    }
                }
                heatmap_points["features"].append(feature)
    
    # Save heatmap
    with open('data/processed/nairobi_congestion_heatmap.geojson', 'w') as file:
        json.dump(heatmap_points, file, indent=2)
    
    print("Created: data/processed/nairobi_congestion_heatmap.geojson")
    return heatmap_points

def generate_analysis_report():
    print("Generating traffic analysis report")
    
    # Load the enhanced road network
    with open('data/processed/nairobi_roads_with_traffic.geojson', 'r') as file:
        roads = json.load(file)
    
    # Analyze congestion patterns
    total_roads = len(roads['features'])
    congestion_stats = {
        "Very High": 0,
        "High": 0,
        "Moderate": 0,
        "Low": 0
    }
    
    highway_congestion = []
    arterial_congestion = []
    
    for feature in roads['features']:
        props = feature['properties']
        category = props['congestion_category']
        congestion_stats[category] += 1
        
        if props['type'] == 'Highway':
            highway_congestion.append(props['avg_congestion'])
        else:
            arterial_congestion.append(props['avg_congestion'])
    
    # Calculate averages
    avg_highway_congestion = sum(highway_congestion) / len(highway_congestion) if highway_congestion else 0
    avg_arterial_congestion = sum(arterial_congestion) / len(arterial_congestion) if arterial_congestion else 0
    
    # Generate report
    report = {
        "summary": {
            "total_roads_analyzed": total_roads,
            "highways_count": len(highway_congestion),
            "arterial_roads_count": len(arterial_congestion)
        },
        "congestion_distribution": congestion_stats,
        "average_congestion": {
            "highways": round(avg_highway_congestion, 2),
            "arterial_roads": round(avg_arterial_congestion, 2),
            "overall": round((avg_highway_congestion + avg_arterial_congestion) / 2, 2)
        },
        "problem_areas": [],
        "recommendations": []
    }
    
    # Identify problem areas
    for feature in roads['features']:
        props = feature['properties']
        if props['avg_congestion'] >= 3.5:
            report["problem_areas"].append({
                "road": props['name'],
                "congestion": props['avg_congestion'],
                "type": props['type']
            })
    
    # Generate recommendations
    if congestion_stats["Very High"] > 0:
        report["recommendations"].append("Implement traffic management on highly congested roads")
    
    if avg_highway_congestion > 3.0:
        report["recommendations"].append("Consider peak-hour pricing on highways")
    
    if len(report["problem_areas"]) > 2:
        report["recommendations"].append("Develop alternative routes for critical corridors")
    
    report["recommendations"].append("Optimize traffic signal timing at peak hours")
    report["recommendations"].append("Enhance public transport on congested corridors")
    
    # Save report
    with open('outputs/traffic_analysis_report.json', 'w') as file:
        json.dump(report, file, indent=2)
    
    print("Created: outputs/traffic_analysis_report.json")
    
    # Print summary
    print("\nTraffic Analysis Summary:")
    print(f"Total roads analyzed: {report['summary']['total_roads_analyzed']}")
    print(f"Average highway congestion: {report['average_congestion']['highways']}")
    print(f"Average arterial road congestion: {report['average_congestion']['arterial_roads']}")
    print(f"Problem areas identified: {len(report['problem_areas'])}")
    print(f"Recommendations: {len(report['recommendations'])}")
    
    return report

def main():
    print("Nairobi Traffic Visualization and Analysis")
    print("==========================================")
    
    # Create enhanced visualization
    visualization = create_complete_visualization()
    
    print()
    
    # Create heatmap
    heatmap = create_congestion_heatmap()
    
    print()
    
    # Generate analysis report
    report = generate_analysis_report()
    
    print()
    print("Visualization files created:")
    print("1. nairobi_traffic_visualization.geojson - Styled road network")
    print("2. nairobi_congestion_heatmap.geojson - Congestion heatmap")
    print("3. traffic_analysis_report.json - Detailed analysis")
    print("\nNext: Import these files into QGIS for spatial analysis")

if __name__ == "__main__":
    main()