"""
Nairobi Traffic Data Download Script
Download and prepare spatial data for Nairobi traffic analysis
"""

import os
import requests
import zipfile
import geopandas as gpd
import pandas as pd
from shapely.geometry import Point, LineString, Polygon
import matplotlib.pyplot as plt

def setup_directories():
    """Create necessary directories for the project"""
    directories = [
        '../data/raw',
        '../data/processed', 
        '../outputs',
        '../databases'
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"Created: {directory}")
    
    return True

def download_nairobi_boundaries():
    """Download Nairobi administrative boundaries"""
    print("Downloading Nairobi boundaries...")
    
    try:
        # Method 1: Try using osmnx for Nairobi data
        try:
            import osmnx as ox
            print("Downloading Nairobi road network from OpenStreetMap...")
            
            # Get Nairobi boundary
            nairobi_boundary = ox.geocode_to_gdf('Nairobi, Kenya')
            nairobi_boundary.to_file('../data/raw/nairobi_boundary.shp')
            print("Nairobi boundary downloaded")
            
            # Get major roads
            nairobi_roads = ox.graph_from_place('Nairobi, Kenya', network_type='drive')
            roads_gdf = ox.graph_to_gdfs(nairobi_roads, nodes=False)
            roads_gdf.to_file('../data/raw/nairobi_roads.shp')
            print("Nairobi roads downloaded")
            
            return nairobi_boundary, roads_gdf
            
        except ImportError:
            print("OSMnx not installed. Using sample data...")
            return create_sample_data()
            
    except Exception as e:
        print(f"Error downloading OSM data: {e}")
        return create_sample_data()

def create_sample_data():
    """Create sample Nairobi data if download fails"""
    print("Creating sample Nairobi data...")
    
    # Sample coordinates for Nairobi area
    nairobi_bbox = {
        'min_lon': 36.75,
        'max_lon': 36.95, 
        'min_lat': -1.35,
        'max_lat': -1.20
    }
    
    # Create sample roads
    roads_data = []
    roads_data.append({
        'name': 'Thika Road',
        'highway': 'trunk',
        'geometry': LineString([(36.82, -1.27), (36.87, -1.25), (36.90, -1.23)])
    })
    
    roads_data.append({
        'name': 'Mombasa Road', 
        'highway': 'trunk',
        'geometry': LineString([(36.82, -1.30), (36.85, -1.32), (36.88, -1.33)])
    })
    
    roads_data.append({
        'name': 'Waiyaki Way',
        'highway': 'trunk', 
        'geometry': LineString([(36.78, -1.27), (36.81, -1.28), (36.83, -1.29)])
    })
    
    roads_gdf = gpd.GeoDataFrame(roads_data, crs='EPSG:4326')
    roads_gdf.to_file('../data/raw/nairobi_roads.shp')
    
    # Create Nairobi boundary
    boundary_data = [{
        'name': 'Nairobi',
        'geometry': Polygon([
            (36.75, -1.35), (36.95, -1.35),
            (36.95, -1.20), (36.75, -1.20),
            (36.75, -1.35)
        ])
    }]
    
    boundary_gdf = gpd.GeoDataFrame(boundary_data, crs='EPSG:4326')
    boundary_gdf.to_file('../data/raw/nairobi_boundary.shp')
    
    print("Sample Nairobi data created")
    return boundary_gdf, roads_gdf

def download_manual_data_sources():
    """Provide links to manually download Nairobi data"""
    print("\nManual Data Sources for Nairobi:")
    print("1. Kenya Open Data Portal: https://opendata.go.ke/")
    print("2. Nairobi County GIS Data: https://nairobi.go.ke/spatial-planning/")
    print("3. Humanitarian Data Exchange: https://data.humdata.org/group/ken")
    print("4. Digital Matatus: https://www.digitalmatatus.com/data")
    
    print("\nAfter manual download, place files in: ../data/raw/")
    print("   - Shapefiles (.shp, .shx, .dbf, .prj)")
    print("   - CSV files with coordinates")
    print("   - GeoJSON files")

def create_traffic_sample_data():
    """Create sample traffic data for analysis"""
    print("Creating sample traffic data...")
    
    # Sample traffic data for major Nairobi roads
    traffic_data = []
    nairobi_roads = [
        'Thika Road', 'Mombasa Road', 'Waiyaki Way', 
        'Jogoo Road', 'Langata Road', 'Ngong Road',
        'Uhuru Highway', 'Kenyatta Avenue'
    ]
    
    for road in nairobi_roads:
        for hour in range(24):  # 24 hours of data
            # Peak hours: 7-9am, 5-7pm
            peak_hour_bonus = 2 if hour in [7, 8, 17, 18] else 0
            moderate_hour_bonus = 1 if hour in [16, 19] else 0
            
            congestion_level = max(1, min(5, 
                3 + peak_hour_bonus + moderate_hour_bonus + (pd.np.random.random() - 0.5)
            ))
            
            # Lower speeds during peak hours
            speed_reduction = 15 if hour in [7, 8, 17, 18] else 0
            moderate_reduction = 10 if hour in [16, 19] else 0
            
            speed_kmh = max(5, 
                50 - speed_reduction - moderate_reduction + (pd.np.random.random() * 10 - 5)
            )
            
            traffic_data.append({
                'road_name': road,
                'hour': hour,
                'congestion_level': congestion_level,
                'speed_kmh': speed_kmh,
                'vehicles_per_hour': pd.np.random.randint(500, 2000),
                'timestamp': f"2025-01-15 {hour:02d}:00:00"
            })
    
    traffic_df = pd.DataFrame(traffic_data)
    traffic_df.to_csv('../data/raw/nairobi_traffic_sample.csv', index=False)
    print("Sample traffic data created")
    
    return traffic_df

def generate_simple_map():
    """Generate a simple map visualization"""
    print("Generating sample map...")
    
    try:
        # Create a simple map
        fig, ax = plt.subplots(figsize=(12, 10))
        
        # Plot Nairobi area
        ax.set_xlim(36.75, 36.95)
        ax.set_ylim(-1.35, -1.20)
        
        # Add grid and labels
        ax.grid(True, alpha=0.3)
        ax.set_xlabel('Longitude')
        ax.set_ylabel('Latitude')
        ax.set_title('Nairobi Traffic Analysis Area')
        
        # Mark central Nairobi
        ax.plot(36.8219, -1.2921, 'ro', markersize=10, label='Nairobi CBD')
        ax.legend()
        
        plt.tight_layout()
        plt.savefig('../outputs/nairobi_map_overview.png', dpi=300, bbox_inches='tight')
        print("Map saved to outputs/nairobi_map_overview.png")
        
    except Exception as e:
        print(f"Error creating map: {e}")

def main():
    """Main function to run all download and setup tasks"""
    print("Starting Nairobi Traffic Data Setup...")
    print("=" * 50)
    
    # Setup directories
    setup_directories()
    
    # Download or create spatial data
    boundary, roads = download_nairobi_boundaries()
    
    # Create sample traffic data
    traffic_data = create_traffic_sample_data()
    
    # Generate map
    generate_simple_map()
    
    # Show manual data sources
    download_manual_data_sources()
    
    print("\n" + "=" * 50)
    print("Setup Complete")
    print("\nProject structure:")
    print("   data/raw/       - Raw spatial and traffic data")
    print("   data/processed/ - Cleaned and processed data") 
    print("   outputs/        - Maps and analysis results")
    print("   scripts/        - Python scripts")
    print("   databases/      - Database files")
    
    print("\nNext steps:")
    print("   1. Install required packages: pip install geopandas osmnx matplotlib shapely")
    print("   2. Run the data processing script")
    print("   3. Open QGIS to visualize the data")

if __name__ == "__main__":
    main()