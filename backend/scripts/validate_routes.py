"""Compares calculated sea distances with published ones.

Run from the backend directory: python -m scripts.validate_routes
"""
from app.services.route_service import find_route, get_ports

RODRIGUE = "Rodrigue, Geographical Impacts of the Suez and Panama Canals"
ROTTERDAM = "Port of Rotterdam, 5 January 2024"
NOAA = "NOAA, Distances Between United States Ports, 2026 (2,018 + 3,270)"

# Origin, destination, closed passage, published nautical miles, source
REFERENCES = [
    ("SGSIN", "NLRTM", None, 8440, RODRIGUE),
    ("SGSIN", "NLRTM", "suez", 11940, RODRIGUE),
    ("SGSIN", "NLRTM", None, 8288, ROTTERDAM),
    ("SGSIN", "NLRTM", "suez", 11755, ROTTERDAM),
    ("INBOM", "NLRTM", None, 6374, RODRIGUE),
    ("INBOM", "NLRTM", "suez", 10667, RODRIGUE),
    ("USNYC", "USLAX", None, 4970, RODRIGUE),
    ("USNYC", "USLAX", "panama", 12350, RODRIGUE),
    ("NLRTM", "USLAX", None, 7836, RODRIGUE),
    ("NLRTM", "USLAX", "panama", 13522, RODRIGUE),
    ("USNYC", "AUSYD", None, 9332, RODRIGUE),
    ("USNYC", "AUSYD", "panama", 12000, RODRIGUE),
    ("USNYC", "USSFO", None, 5288, NOAA),
]


def main():
    ports = get_ports()
    errors = []

    for origin, destination, closed, published, source in REFERENCES:
        start, end = (
            (ports[code]["x"], ports[code]["y"]) for code in (origin, destination)
        )
        route = find_route(start, end, frozenset([closed] if closed else []))
        error = (route["distance_nm"] - published) / published * 100
        errors.append(abs(error))
        print(
            f"{ports[origin]['name']} - {ports[destination]['name']}"
            f" | closed: {closed or 'none'} | published {published}"
            f" | calculated {route['distance_nm']:.0f} | {error:+.1f}%"
            f" | via {', '.join(sorted(route['passages'])) or 'open sea'} | {source}"
        )

    print(f"Mean absolute difference: {sum(errors) / len(errors):.1f}%")
    print(f"Largest absolute difference: {max(errors):.1f}%")


if __name__ == "__main__":
    main()
