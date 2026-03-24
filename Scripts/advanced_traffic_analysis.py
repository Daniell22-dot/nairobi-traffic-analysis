import json
import math

def analyze_traffic_patterns():
    print("Analyzing advanced traffic patterns")
    
    # Load road data
    with open('data/processed/nairobi_roads_with_traffic.geojson', 'r') as file:
        roads = json.load(file)
    
    # Advanced analysis
    analysis = {
        "congestion_hotspots": [],
        "bottlenecks": [],
        "recommendations": [],
        "priority_areas": []
    }
    
    # Identify congestion hotspots
    for feature in roads['features']:
        props = feature['properties']
        congestion = props['avg_congestion']
        
        if congestion >= 4.0:
            analysis["congestion_hotspots"].append({
                "road": props['name'],
                "congestion": congestion,
                "type": props['type'],
                "length_km": props['length_km'],
                "severity": "Critical"
            })
        elif congestion >= 3.5:
            analysis["congestion_hotspots"].append({
                "road": props['name'],
                "congestion": congestion,
                "type": props['type'],
                "length_km": props['length_km'],
                "severity": "High"
            })
    
    # Identify bottlenecks (short high-congestion segments)
    bottlenecks = []
    for hotspot in analysis["congestion_hotspots"]:
        if hotspot['length_km'] <= 5 and hotspot['congestion'] >= 3.5:
            bottlenecks.append(hotspot)
    
    analysis["bottlenecks"] = sorted(bottlenecks, key=lambda x: x['congestion'], reverse=True)
    
    # Generate specific recommendations
    if analysis["congestion_hotspots"]:
        analysis["recommendations"].append("Implement intelligent traffic signals at critical junctions")
        analysis["recommendations"].append("Develop dedicated bus lanes on highly congested corridors")
    
    if len([h for h in analysis["congestion_hotspots"] if h['type'] == 'Highway']) >= 2:
        analysis["recommendations"].append("Consider variable message signs for highway traffic management")
    
    if analysis["bottlenecks"]:
        analysis["recommendations"].append("Address geometric improvements at identified bottlenecks")
        analysis["recommendations"].append("Implement turn restrictions at bottleneck locations")
    
    # Priority areas based on multiple factors
    priority_criteria = []
    for hotspot in analysis["congestion_hotspots"]:
        score = hotspot['congestion'] * 2 + (1 if hotspot['type'] == 'Highway' else 0)
        priority_criteria.append({
            "road": hotspot['road'],
            "priority_score": round(score, 2),
            "reasons": [
                f"High congestion level ({hotspot['congestion']})",
                f"Major {hotspot['type']} corridor"
            ]
        })
    
    analysis["priority_areas"] = sorted(priority_criteria, key=lambda x: x['priority_score'], reverse=True)[:5]
    
    # Save analysis
    with open('outputs/advanced_traffic_analysis.json', 'w') as file:
        json.dump(analysis, file, indent=2)
    
    print("Created: outputs/advanced_traffic_analysis.json")
    
    # Print summary
    print(f"Identified {len(analysis['congestion_hotspots'])} congestion hotspots")
    print(f"Found {len(analysis['bottlenecks'])} critical bottlenecks")
    print(f"Generated {len(analysis['recommendations'])} specific recommendations")
    print(f"Prioritized {len(analysis['priority_areas'])} areas for intervention")
    
    return analysis

def create_alternative_routes():
    print("Creating alternative route suggestions")
    
    # Define alternative routes for congested corridors
    alternative_routes = {
        "routes": [
            {
                "congested_road": "Thika Road",
                "congestion_level": 4.2,
                "alternative_1": {
                    "name": "Eastern Bypass via Ruiru",
                    "description": "Use Eastern Bypass to avoid Thika Road CBD approach",
                    "estimated_saving": "15-20 minutes during peak",
                    "coordinates": [
                        [36.897, -1.228],  # Start near Thika Road outer
                        [36.917, -1.238],
                        [36.927, -1.258],
                        [36.917, -1.278],  # Connect to Outer Ring
                        [36.897, -1.288]
                    ]
                },
                "alternative_2": {
                    "name": "Juja Road via Kahawa",
                    "description": "Alternative northern approach through residential areas",
                    "estimated_saving": "10-15 minutes",
                    "coordinates": [
                        [36.887, -1.218],
                        [36.877, -1.228],
                        [36.867, -1.238],
                        [36.857, -1.248],
                        [36.847, -1.258]
                    ]
                }
            },
            {
                "congested_road": "Mombasa Road",
                "congestion_level": 3.9,
                "alternative_1": {
                    "name": "Langata Road via Karen",
                    "description": "Western alternative for south-bound traffic",
                    "estimated_saving": "10-20 minutes",
                    "coordinates": [
                        [36.787, -1.318],
                        [36.797, -1.308],
                        [36.807, -1.298],
                        [36.817, -1.288]
                    ]
                },
                "alternative_2": {
                    "name": "Airport North Road",
                    "description": "Bypass for airport-bound traffic",
                    "estimated_saving": "5-10 minutes",
                    "coordinates": [
                        [36.847, -1.332],
                        [36.857, -1.327],
                        [36.867, -1.322],
                        [36.877, -1.317]
                    ]
                }
            },
            {
                "congested_road": "Waiyaki Way",
                "congestion_level": 3.8,
                "alternative_1": {
                    "name": "Lower Kabete Road",
                    "description": "Northern bypass through residential areas",
                    "estimated_saving": "8-12 minutes",
                    "coordinates": [
                        [36.767, -1.258],
                        [36.777, -1.263],
                        [36.787, -1.268],
                        [36.797, -1.273]
                    ]
                }
            }
        ]
    }
    
    # Convert to GeoJSON for visualization
    alternative_geojson = {
        "type": "FeatureCollection",
        "features": []
    }
    
    for route in alternative_routes["routes"]:
        # Add congested road
        congested_feature = {
            "type": "Feature",
            "properties": {
                "name": route["congested_road"],
                "congestion_level": route["congestion_level"],
                "type": "congested",
                "color": "#ff0000",
                "width": 3.0
            },
            "geometry": {
                "type": "LineString",
                "coordinates": route["alternative_1"]["coordinates"]  # Reuse coords for demo
            }
        }
        alternative_geojson["features"].append(congested_feature)
        
        # Add alternative routes
        for alt_key in ["alternative_1", "alternative_2"]:
            if alt_key in route:
                alt = route[alt_key]
                alt_feature = {
                    "type": "Feature",
                    "properties": {
                        "name": alt["name"],
                        "description": alt["description"],
                        "estimated_saving": alt["estimated_saving"],
                        "type": "alternative",
                        "color": "#00ff00",
                        "width": 2.5
                    },
                    "geometry": {
                        "type": "LineString",
                        "coordinates": alt["coordinates"]
                    }
                }
                alternative_geojson["features"].append(alt_feature)
    
    # Save alternative routes
    with open('data/processed/alternative_routes.geojson', 'w') as file:
        json.dump(alternative_geojson, file, indent=2)
    
    with open('outputs/alternative_routes_analysis.json', 'w') as file:
        json.dump(alternative_routes, file, indent=2)
    
    print("Created: data/processed/alternative_routes.geojson")
    print("Created: outputs/alternative_routes_analysis.json")
    
    return alternative_routes

def create_public_transit_recommendations():
    print("Creating public transit recommendations")
    
    transit_analysis = {
        "bus_rapid_transit": [
            {
                "corridor": "Thika Road",
                "justification": "High congestion with high passenger demand",
                "estimated_impact": "20-30% reduction in private vehicle usage",
                "stations": [
                    {"name": "Kenyatta University", "coordinates": [36.897, -1.228]},
                    {"name": "Ruiru", "coordinates": [36.877, -1.238]},
                    {"name": "Githurai", "coordinates": [36.857, -1.248]},
                    {"name": "Muthaiga", "coordinates": [36.837, -1.258]},
                    {"name": "CBD Terminal", "coordinates": [36.817, -1.268]}
                ]
            },
            {
                "corridor": "Mombasa Road",
                "justification": "Critical airport and industrial zone connection",
                "estimated_impact": "15-25% congestion reduction",
                "stations": [
                    {"name": "JKIA", "coordinates": [36.887, -1.342]},
                    {"name": "Embakasi", "coordinates": [36.867, -1.338]},
                    {"name": "Cabanas", "coordinates": [36.847, -1.332]},
                    {"name": "Nyayo Stadium", "coordinates": [36.827, -1.325]},
                    {"name": "CBD Terminal", "coordinates": [36.817, -1.318]}
                ]
            }
        ],
        "traffic_management": [
            {
                "measure": "Peak-hour bus lanes",
                "locations": ["Thika Road", "Mombasa Road", "Waiyaki Way"],
                "implementation": "7-10am, 4-7pm dedicated lanes",
                "expected_benefit": "Improved bus reliability and speed"
            },
            {
                "measure": "Transit signal priority",
                "locations": ["Major intersections along BRT corridors"],
                "implementation": "GPS-based signal extension for buses",
                "expected_benefit": "Reduced bus travel times by 15-20%"
            }
        ],
        "first_priority": "Thika Road BRT due to highest congestion and passenger volumes"
    }
    
    # Create GeoJSON for BRT stations
    brt_geojson = {
        "type": "FeatureCollection",
        "features": []
    }
    
    for corridor in transit_analysis["bus_rapid_transit"]:
        for station in corridor["stations"]:
            feature = {
                "type": "Feature",
                "properties": {
                    "name": station["name"],
                    "corridor": corridor["corridor"],
                    "type": "brt_station",
                    "color": "#0000ff",
                    "size": 6
                },
                "geometry": {
                    "type": "Point",
                    "coordinates": station["coordinates"]
                }
            }
            brt_geojson["features"].append(feature)
    
    # Save transit analysis
    with open('data/processed/brt_stations.geojson', 'w') as file:
        json.dump(brt_geojson, file, indent=2)
    
    with open('outputs/public_transit_recommendations.json', 'w') as file:
        json.dump(transit_analysis, file, indent=2)
    
    print("Created: data/processed/brt_stations.geojson")
    print("Created: outputs/public_transit_recommendations.json")
    
    return transit_analysis

def create_implementation_plan():
    print("Creating implementation plan")
    
    plan = {
        "short_term_actions": [
            {
                "action": "Traffic signal optimization",
                "timeline": "3-6 months",
                "cost": "Low",
                "impact": "Medium",
                "locations": ["CBD intersections", "Major highway junctions"]
            },
            {
                "action": "Clearway enforcement",
                "timeline": "Immediate",
                "cost": "Very Low",
                "impact": "Low-Medium",
                "locations": ["All major corridors during peak hours"]
            },
            {
                "action": "Public awareness campaign",
                "timeline": "2-4 months",
                "cost": "Low",
                "impact": "Medium",
                "description": "Promote alternative routes and travel times"
            }
        ],
        "medium_term_actions": [
            {
                "action": "Bus priority lanes",
                "timeline": "6-12 months",
                "cost": "Medium",
                "impact": "High",
                "locations": ["Thika Road", "Mombasa Road"]
            },
            {
                "action": "Intelligent Transport System",
                "timeline": "12-18 months",
                "cost": "High",
                "impact": "High",
                "description": "Traffic monitoring and adaptive signal control"
            }
        ],
        "long_term_actions": [
            {
                "action": "BRT System Phase 1",
                "timeline": "24-36 months",
                "cost": "Very High",
                "impact": "Very High",
                "corridor": "Thika Road"
            },
            {
                "action": "Major road infrastructure",
                "timeline": "36-48 months",
                "cost": "Very High",
                "impact": "Very High",
                "description": "Grade-separated intersections on critical corridors"
            }
        ],
        "success_metrics": [
            "20% reduction in average travel times on targeted corridors",
            "15% increase in public transport mode share",
            "30% improvement in bus speeds during peak hours",
            "25% reduction in severe congestion incidents"
        ]
    }
    
    with open('outputs/implementation_plan.json', 'w') as file:
        json.dump(plan, file, indent=2)
    
    print("Created: outputs/implementation_plan.json")
    
    # Print summary
    print("\nImplementation Plan Summary:")
    print(f"Short-term actions: {len(plan['short_term_actions'])}")
    print(f"Medium-term actions: {len(plan['medium_term_actions'])}")
    print(f"Long-term actions: {len(plan['long_term_actions'])}")
    print(f"Success metrics: {len(plan['success_metrics'])}")
    
    return plan

def main():
    print("Advanced Nairobi Traffic Analysis")
    print("================================")
    
    # Advanced traffic pattern analysis
    analysis = analyze_traffic_patterns()
    
    print()
    
    # Alternative routes
    alternatives = create_alternative_routes()
    
    print()
    
    # Public transit recommendations
    transit = create_public_transit_recommendations()
    
    print()
    
    # Implementation plan
    plan = create_implementation_plan()
    
    print()
    print("Advanced analysis completed!")
    print("Generated:")
    print("- Congestion hotspot analysis")
    print("- Alternative route suggestions") 
    print("- Public transit recommendations")
    print("- Phased implementation plan")
    print("\nAll files saved in outputs/ folder")

if __name__ == "__main__":
    main()