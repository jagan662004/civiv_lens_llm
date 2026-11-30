
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderTimedOut, GeocoderUnavailable


geolocator = Nominatim(
    user_agent="civiclens_grievance_system"
)


def identify_location(latitude, longitude):

    if latitude is None or longitude is None:
        return None

    try:
        location = geolocator.reverse(
            (latitude, longitude),
            exactly_one=True,
            timeout=10
        )

        if location is None:
            return None

        address = location.raw.get("address", {})

        return {
            "display_name": location.address,
            "city": (
                address.get("city")
                or address.get("town")
                or address.get("municipality")
                or address.get("village")
            ),
            "state": address.get("state"),
            "country": address.get("country"),
            "postcode": address.get("postcode")
        }

    except (GeocoderTimedOut, GeocoderUnavailable) as error:
        print("Location service unavailable:", error)
        return None

def identify_location_from_text(incident_location):

    if not incident_location:
        return None

    try:
        location = geolocator.geocode(
            incident_location,
            exactly_one=True,
            timeout=10
        )

        if location is None:
            return None

        address = location.raw.get("address", {})

        return {
            "display_name": location.address,
            "city": (
                address.get("city")
                or address.get("town")
                or address.get("municipality")
                or address.get("village")
            ),
            "state": address.get("state"),
            "country": address.get("country"),
            "postcode": address.get("postcode")
        }

    except (GeocoderTimedOut, GeocoderUnavailable) as error:
        print("Incident location service unavailable:", error)
        return None

if __name__ == "__main__":

    result = identify_location(
        31.2240,
        75.7708
    )

    print(result)