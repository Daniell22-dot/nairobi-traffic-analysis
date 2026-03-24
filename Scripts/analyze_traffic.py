import csv
import json

print("Analyzing Nairobi traffic patterns")

def load_traffic_data():
    with open('data/raw/nairobi_traffic.csv', 'r') as file:
        reader = csv.DictReader(file)
        return list(reader)

def load_roads_data():
    with open('data/raw/nairobi_roads.csv', 'r') as file:
        reader = csv.DictReader(file)
        return list(reader)

def peak_hour_analysis(traffic_data):
    print("Peak hour analysis:")
    
    hour_congestion = {}
    for data in traffic_data:
        hour = int(data['hour'])
        congestion = int(data['congestion_level'])
        
        if hour not in hour_congestion:
            hour_congestion[hour] = []
        hour_congestion[hour].append(congestion)
    
    # Calculate average congestion per hour
    hour_avg = {}
    for hour, congestions in hour_congestion.items():
        hour_avg[hour] = sum(congestions) / len(congestions)
    
    # Find peak hours
    sorted_hours = sorted(hour_avg.items(), key=lambda x: x[1], reverse=True)
    
    print("Top 5 most congested hours:")
    for hour, congestion in sorted_hours[:5]:
        print(f"  {hour:02d}:00 - Congestion level: {congestion:.2f}")
    
    return sorted_hours

def road_type_analysis(traffic_data, roads_data):
    print("Road type analysis:")
    
    # Create road type mapping
    road_types = {}
    for road in roads_data:
        road_types[road['name']] = road['type']
    
    type_stats = {}
    for data in traffic_data:
        road_type = road_types[data['road_name']]
        congestion = int(data['congestion_level'])
        speed = float(data['speed_kmh'])
        
        if road_type not in type_stats:
            type_stats[road_type] = {'congestion_sum': 0, 'speed_sum': 0, 'count': 0}
        
        type_stats[road_type]['congestion_sum'] += congestion
        type_stats[road_type]['speed_sum'] += speed
        type_stats[road_type]['count'] += 1
    
    print("Average congestion by road type:")
    for road_type, stats in type_stats.items():
        avg_congestion = stats['congestion_sum'] / stats['count']
        avg_speed = stats['speed_sum'] / stats['count']
        print(f"  {road_type}: Congestion {avg_congestion:.2f}, Speed {avg_speed:.2f} km/h")
    
    return type_stats

def generate_qgis_style():
    print("Generating QGIS style suggestions...")
    
    styles = {
        "point_style": {
            "Highway": {"color": "#ff0000", "size": 6},
            "Arterial": {"color": "#ff9900", "size": 4}
        },
        "congestion_style": {
            "1": {"color": "#00ff00", "label": "Low"},
            "2": {"color": "#ffff00", "label": "Moderate"}, 
            "3": {"color": "#ff9900", "label": "High"},
            "4": {"color": "#ff0000", "label": "Very High"}
        }
    }
    
    with open('outputs/qgis_style_suggestions.json', 'w') as file:
        json.dump(styles, file, indent=2)
    
    print("Created: outputs/qgis_style_suggestions.json")

def main():
    print("Nairobi Traffic Pattern Analysis")
    print("================================")
    
    traffic_data = load_traffic_data()
    roads_data = load_roads_data()
    
    print(f"Loaded {len(traffic_data)} traffic records")
    print(f"Loaded {len(roads_data)} roads")
    
    peak_hour_analysis(traffic_data)
    print()
    road_type_analysis(traffic_data, roads_data)
    print()
    generate_qgis_style()
    
    print("Analysis completed")

if __name__ == "__main__":
    main()