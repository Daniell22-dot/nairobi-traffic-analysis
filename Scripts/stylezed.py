import json
import math

def create_proper_road_analysis():
    print("Creating proper road-based visualization")
    
    # Load the road network
    with open('data/processed/nairobi_roads_with_traffic.geojson', 'r') as file:
        roads = json.load(file)
    
    # Create a proper styled road network for QGIS
    styled_roads = {
        "type": "FeatureCollection",
        "features": []
    }
    
    for feature in roads['features']:
        properties = feature['properties']
        congestion = properties['avg_congestion']
        
        # Set proper styling for QGIS
        if congestion >= 4.0:
            color = "#d73027"  # Red
            width = 4.0
            label = "Very High"
        elif congestion >= 3.0:
            color = "#fc8d59"  # Orange
            width = 3.5
            label = "High"
        elif congestion >= 2.0:
            color = "#fee08b"  # Yellow
            width = 3.0
            label = "Moderate"
        else:
            color = "#91cf60"  # Green
            width = 2.5
            label = "Low"
        
        # Enhance properties for QGIS styling
        enhanced_properties = properties.copy()
        enhanced_properties['color'] = color
        enhanced_properties['width'] = width
        enhanced_properties['congestion_label'] = label
        enhanced_properties['opacity'] = 0.9
        
        styled_feature = {
            "type": "Feature",
            "properties": enhanced_properties,
            "geometry": feature['geometry']
        }
        
        styled_roads['features'].append(styled_feature)
    
    # Save styled roads
    with open('data/processed/nairobi_roads_styled.geojson', 'w') as file:
        json.dump(styled_roads, file, indent=2)
    
    print("Created: data/processed/nairobi_roads_styled.geojson")
    return styled_roads

def create_congestion_zones():
    print("Creating congestion zones around roads")
    
    # Load road data
    with open('data/processed/nairobi_roads_with_traffic.geojson', 'r') as file:
        roads = json.load(file)
    
    # Create buffer zones around roads based on congestion
    congestion_zones = {
        "type": "FeatureCollection",
        "features": []
    }
    
    for feature in roads['features']:
        properties = feature['properties']
        geometry = feature['geometry']
        
        congestion = properties['avg_congestion']
        
        # Create buffer distance based on congestion
        if congestion >= 4.0:
            buffer_distance = 0.005  # ~500 meters
            color = "#d73027"
            intensity = 0.9
        elif congestion >= 3.0:
            buffer_distance = 0.004  # ~400 meters
            color = "#fc8d59"
            intensity = 0.7
        elif congestion >= 2.0:
            buffer_distance = 0.003  # ~300 meters
            color = "#fee08b"
            intensity = 0.5
        else:
            buffer_distance = 0.002  # ~200 meters
            color = "#91cf60"
            intensity = 0.3
        
        # For each coordinate in the LineString, create a buffer point
        for i, coord in enumerate(geometry['coordinates']):
            # Create a simple circular buffer around each point
            zone_feature = {
                "type": "Feature",
                "properties": {
                    "road_name": properties['name'],
                    "congestion": properties['avg_congestion'],
                    "congestion_label": properties['congestion_category'],
                    "color": color,
                    "intensity": intensity,
                    "buffer_distance": buffer_distance
                },
                "geometry": {
                    "type": "Point",
                    "coordinates": coord
                }
            }
            congestion_zones['features'].append(zone_feature)
    
    # Save congestion zones
    with open('data/processed/nairobi_congestion_zones.geojson', 'w') as file:
        json.dump(congestion_zones, file, indent=2)
    
    print("Created: data/processed/nairobi_congestion_zones.geojson")
    return congestion_zones

def create_intersection_analysis():
    print("Creating intersection analysis points")
    
    # Define major intersections in Nairobi
    intersections = [
        {
            "name": "CBD Central",
            "coordinates": [36.817, -1.292],
            "congestion": 4.2,
            "roads": ["Moi Avenue", "Kenyatta Avenue", "Uhuru Highway"]
        },
        {
            "name": "Westlands Roundabout",
            "coordinates": [36.807, -1.268],
            "congestion": 3.8,
            "roads": ["Waiyaki Way", "Parklands Road"]
        },
        {
            "name": "Thika Road Junction",
            "coordinates": [36.857, -1.248],
            "congestion": 4.0,
            "roads": ["Thika Road", "Outer Ring Road"]
        },
        {
            "name": "Mombasa Road Interchange",
            "coordinates": [36.847, -1.332],
            "congestion": 3.9,
            "roads": ["Mombasa Road", "Enterprise Road"]
        },
        {
            "name": "Ngong Road Junction",
            "coordinates": [36.797, -1.285],
            "congestion": 3.5,
            "roads": ["Ngong Road", "Valley Road"]
        }
    ]
    
    # Create intersection features
    intersection_points = {
        "type": "FeatureCollection",
        "features": []
    }
    
    for intersection in intersections:
        congestion = intersection['congestion']
        
        if congestion >= 4.0:
            color = "#d73027"
            size = 8
        elif congestion >= 3.5:
            color = "#fc8d59"
            size = 7
        else:
            color = "#fee08b"
            size = 6
        
        feature = {
            "type": "Feature",
            "properties": {
                "name": intersection['name'],
                "congestion": congestion,
                "roads": ", ".join(intersection['roads']),
                "color": color,
                "size": size,
                "type": "intersection"
            },
            "geometry": {
                "type": "Point",
                "coordinates": intersection['coordinates']
            }
        }
        intersection_points['features'].append(feature)
    
    # Save intersections
    with open('data/processed/nairobi_intersections.geojson', 'w') as file:
        json.dump(intersection_points, file, indent=2)
    
    print("Created: data/processed/nairobi_intersections.geojson")
    return intersection_points

def create_qgis_project_guide():
    print("Creating QGIS project setup guide")
    
    guide = {
        "layers_to_load": [
            {
                "file": "nairobi_roads_styled.geojson",
                "name": "Roads with Congestion",
                "style": "Categorized by congestion_label",
                "description": "Main road network colored by congestion level"
            },
            {
                "file": "nairobi_intersections.geojson", 
                "name": "Major Intersections",
                "style": "Graduated by congestion",
                "description": "Key intersections with congestion data"
            }
        ],
        "styling_instructions": {
            "roads_styled": {
                "method": "Categorized",
                "field": "congestion_label",
                "categories": [
                    {"value": "Very High", "color": "#d73027", "width": "4.0"},
                    {"value": "High", "color": "#fc8d59", "width": "3.5"},
                    {"value": "Moderate", "color": "#fee08b", "width": "3.0"},
                    {"value": "Low", "color": "#91cf60", "width": "2.5"}
                ]
            },
            "intersections": {
                "method": "Graduated",
                "field": "congestion", 
                "colors": "Reds",
                "sizes": "6.0 to 8.0"
            }
        },
        "analysis_suggestions": [
            "Identify roads with 'Very High' congestion for priority intervention",
            "Analyze intersection congestion to optimize traffic signals",
            "Compare highway vs arterial road congestion patterns",
            "Identify potential alternative routes around congested areas"
        ]
    }
    
    with open('outputs/qgis_project_guide.json', 'w') as file:
        json.dump(guide, file, indent=2)
    
    print("Created: outputs/qgis_project_guide.json")
    return guide

def main():
    print("Creating Better Nairobi Traffic Visualization")
    print("============================================")
    
    # Create properly styled roads
    roads = create_proper_road_analysis()
    
    print()
    
    # Create intersection analysis
    intersections = create_intersection_analysis()
    
    print()
    
    # Create QGIS guide
    guide = create_qgis_project_guide()
    
    print()
    print("Better visualization files created:")
    print("1. nairobi_roads_styled.geojson - Roads with proper styling")
    print("2. nairobi_intersections.geojson - Major intersections")
    print("3. qgis_project_guide.json - Step-by-step QGIS instructions")
    print("\nNow import 'nairobi_roads_styled.geojson' into QGIS")
    print("Style by 'congestion_label' field for immediate results")

if __name__ == "__main__":
    main()