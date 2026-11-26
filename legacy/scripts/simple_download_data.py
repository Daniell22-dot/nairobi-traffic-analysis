"""
Simple Nairobi data download without geopandas
"""
import os
import pandas as pd
import requests

def setup_project():
    """Create project structure"""
    folders = ['../data/raw', '../data/processed', '../outputs', '../databases']
    for folder in folders:
        os.makedirs(folder, exist_ok=True)
        print(f"Created: {folder}")

def download_sample_data():
    """Download sample CSV data for Nairobi"""
    print("Downloading sample Nairobi traffic data...")
    
    # Create sample traffic data
    traffic_data = []
    roads = ['Thika Road', 'Mombasa Road', 'Waiyaki Way', 'Jogoo Road']
    
    for road in roads:
        for hour in range(24):
            traffic_data.append({
                'road_name': road,
                'hour': hour,
                'congestion_level': max(1, min(5, 3 + (2 if hour in [7,8,17,18] else 0))),
                'speed_kmh': max(5, 50 - (15 if hour in [7,8,17,18] else 0)),
                'longitude': 36.82 + (0.01 * roads.index(road)),
                'latitude': -1.29 + (0.01 * roads.index(road))
            })
    
    df = pd.DataFrame(traffic_data)
    df.to_csv('../data/raw/nairobi_traffic_simple.csv', index=False)
    print("Sample data created: nairobi_traffic_simple.csv")
    
    return df

def main():
    print("Starting Nairobi Traffic Project Setup...")
    setup_project()
    download_sample_data()
    print("Setup complete! You can now proceed to analysis.")

if __name__ == "__main__":
    main()