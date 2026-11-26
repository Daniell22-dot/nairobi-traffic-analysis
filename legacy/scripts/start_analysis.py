"""
Nairobi Traffic Analysis - No external packages required
Uses only built-in Python libraries
"""
import os
import csv
import json

def setup_project():
    """Create project structure"""
    folders = ['../data/raw', '../data/processed', '../outputs', '../databases']
    for folder in folders:
        os.makedirs(folder, exist_ok=True)
        print(f"Created: {folder}")
    return True

def create_nairobi_data():
    """Create Nairobi traffic data using only built-in libraries"""
    print("Creating Nairobi traffic dataset...")
    
    # Nairobi roads data
    roads = [
        {"name": "Thika Road", "type": "Highway", "length_km": 20, "lanes": 4},
        {"name": "Mombasa Road", "type": "Highway", "length_km": 15, "lanes": 3},
        {"name": "Waiyaki Way", "type": "Highway", "length_km": 12, "lanes": 3},
        {"name": "Jogoo Road", "type": "Arterial", "length_km": 8, "lanes": 2},
        {"name": "Langata Road", "type": "Arterial", "length_km": 10, "lanes": 2},
        {"name": "Ngong Road", "type": "Arterial", "length_km": 9, "lanes": 2}
    ]
    
    # Save roads data as CSV
    with open('../data/raw/nairobi_roads.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['name', 'type', 'length_km', 'lanes'])
        for road in roads:
            writer.writerow([road['name'], road['type'], road['length_km'], road['lanes']])
    
    print("Created: nairobi_roads.csv")
    
    # Create traffic data
    traffic_data = []
    for road in roads:
        for day in range(1, 4):  # 3 days for simplicity
            for hour in range(24):  # 24 hours
                # Traffic patterns
                if hour in [7, 8, 17, 18]:  # Peak hours
                    congestion = 4
                    speed = 20
                    vehicles = 1200
                elif hour in [9, 16, 19]:  # Moderate
                    congestion = 3
                    speed = 35
                    vehicles = 800
                else:  # Light traffic
                    congestion = 2
                    speed = 50
                    vehicles = 400
                
                traffic_data.append({
                    'road_name': road['name'],
                    'day': day,
                    'hour': hour,
                    'congestion_level': congestion,
                    'speed_kmh': speed,
                    'vehicles_per_hour': vehicles
                })
    
    # Save traffic data as CSV
    with open('../data/raw/nairobi_traffic.csv', 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['road_name', 'day', 'hour', 'congestion_level', 'speed_kmh', 'vehicles_per_hour'])
        for data in traffic_data:
            writer.writerow([data['road_name'], data['day'], data['hour'], 
                           data['congestion_level'], data['speed_kmh'], data['vehicles_per_hour']])
    
    print("Created: nairobi_traffic.csv")
    return roads, traffic_data

def analyze_data():
    """Perform basic analysis"""
    print("Analyzing traffic patterns...")
    
    # Read and analyze traffic data
    traffic_data = []
    with open('../data/raw/nairobi_traffic.csv', 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            traffic_data.append(row)
    
    # Basic analysis
    total_congestion = 0
    total_speed = 0
    road_congestion = {}
    
    for data in traffic_data:
        total_congestion += int(data['congestion_level'])
        total_speed += float(data['speed_kmh'])
        
        road_name = data['road_name']
        if road_name not in road_congestion:
            road_congestion[road_name] = []
        road_congestion[road_name].append(int(data['congestion_level']))
    
    # Calculate averages
    avg_congestion = total_congestion / len(traffic_data)
    avg_speed = total_speed / len(traffic_data)
    
    # Find worst roads
    worst_roads = []
    for road, congestion_list in road_congestion.items():
        avg_road_congestion = sum(congestion_list) / len(congestion_list)
        worst_roads.append((road, avg_road_congestion))
    
    worst_roads.sort(key=lambda x: x[1], reverse=True)
    
    print(f"Average congestion level: {avg_congestion:.2f}")
    print(f"Average speed: {avg_speed:.2f} km/h")
    print("Most congested roads:")
    for road, congestion in worst_roads[:3]:
        print(f"  {road}: {congestion:.2f}")
    
    # Save results
    results = {
        "average_congestion": round(avg_congestion, 2),
        "average_speed": round(avg_speed, 2),
        "most_congested_roads": [
            {"road": road, "congestion": round(congestion, 2)} 
            for road, congestion in worst_roads[:3]
        ]
    }
    
    with open('../outputs/analysis_results.json', 'w') as f:
        json.dump(results, f, indent=2)
    
    print("Analysis saved to: outputs/analysis_results.json")

def main():
    print("Nairobi Traffic Analysis")
    print("========================")
    
    setup_project()
    roads, traffic_data = create_nairobi_data()
    analyze_data()
    
    print("Project setup completed")
    print("Next: Import the CSV files into QGIS for mapping")

if __name__ == "__main__":
    main()