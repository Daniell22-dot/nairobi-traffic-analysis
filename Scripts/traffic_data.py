import os
import csv
import json

print("Creating Nairobi traffic data files")

def create_roads_data():
    print("Creating roads data...")
    
    roads_data = [
        ["Thika Road", "Highway", 20, 4, 36.82, -1.27],
        ["Mombasa Road", "Highway", 15, 3, 36.82, -1.30],
        ["Waiyaki Way", "Highway", 12, 3, 36.78, -1.27],
        ["Jogoo Road", "Arterial", 8, 2, 36.85, -1.28],
        ["Langata Road", "Arterial", 10, 2, 36.78, -1.32],
        ["Ngong Road", "Arterial", 9, 2, 36.78, -1.29]
    ]
    
    with open('data/raw/nairobi_roads.csv', 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['name', 'type', 'length_km', 'lanes', 'longitude', 'latitude'])
        writer.writerows(roads_data)
    
    print("Created: data/raw/nairobi_roads.csv")

def create_traffic_data():
    print("Creating traffic data...")
    
    roads = ["Thika Road", "Mombasa Road", "Waiyaki Way", "Jogoo Road", "Langata Road", "Ngong Road"]
    traffic_data = []
    
    for road in roads:
        for day in range(1, 4):
            for hour in range(24):
                if hour in [7, 8, 17, 18]:
                    congestion = 4
                    speed = 20
                    vehicles = 1200
                elif hour in [9, 16, 19]:
                    congestion = 3
                    speed = 35
                    vehicles = 800
                else:
                    congestion = 2
                    speed = 50
                    vehicles = 400
                
                traffic_data.append([road, day, hour, congestion, speed, vehicles])
    
    with open('data/raw/nairobi_traffic.csv', 'w', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(['road_name', 'day', 'hour', 'congestion_level', 'speed_kmh', 'vehicles_per_hour'])
        writer.writerows(traffic_data)
    
    print("Created: data/raw/nairobi_traffic.csv")
    return len(traffic_data)

def analyze_data():
    print("Analyzing traffic data...")
    
    traffic_data = []
    with open('data/raw/nairobi_traffic.csv', 'r') as file:
        reader = csv.DictReader(file)
        for row in reader:
            traffic_data.append(row)
    
    total_congestion = 0
    total_speed = 0
    road_stats = {}
    
    for data in traffic_data:
        congestion = int(data['congestion_level'])
        speed = float(data['speed_kmh'])
        road = data['road_name']
        
        total_congestion += congestion
        total_speed += speed
        
        if road not in road_stats:
            road_stats[road] = {'congestion_sum': 0, 'count': 0}
        road_stats[road]['congestion_sum'] += congestion
        road_stats[road]['count'] += 1
    
    avg_congestion = total_congestion / len(traffic_data)
    avg_speed = total_speed / len(traffic_data)
    
    road_avg = []
    for road, stats in road_stats.items():
        avg = stats['congestion_sum'] / stats['count']
        road_avg.append((road, avg))
    
    road_avg.sort(key=lambda x: x[1], reverse=True)
    
    print(f"Average congestion level: {avg_congestion:.2f}")
    print(f"Average speed: {avg_speed:.2f} km/h")
    print("Most congested roads:")
    for road, congestion in road_avg[:3]:
        print(f"  {road}: {congestion:.2f}")
    
    results = {
        "average_congestion": round(avg_congestion, 2),
        "average_speed": round(avg_speed, 2),
        "total_records": len(traffic_data),
        "most_congested_roads": [{"road": road, "congestion": round(congestion, 2)} for road, congestion in road_avg[:3]]
    }
    
    with open('outputs/analysis_results.json', 'w') as file:
        json.dump(results, file, indent=2)
    
    print("Created: outputs/analysis_results.json")

def main():
    print("Nairobi Traffic Data Creation")
    print("=============================")
    
    create_roads_data()
    record_count = create_traffic_data()
    analyze_data()
    
    print("Data creation completed successfully")
    print(f"Created {record_count} traffic records")
    print("Files are ready for QGIS import")

if __name__ == "__main__":
    main()