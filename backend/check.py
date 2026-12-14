
import os
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

API_KEY = os.getenv("AVIATION_STACK_API_KEY")

BASE_URL = "https://api.aviationstack.com/v1/flights"


def test_aviationstack():
    print("=" * 60)
    print("AVIATIONSTACK API TEST")
    print("=" * 60)

    # Check API key
    if not API_KEY:
        print("ERROR: AVIATION_STACK_API_KEY not found in .env")
        return

    print("API key loaded successfully.")

    # API request
    params = {
        "access_key": API_KEY,
        "limit": 5
    }

    try:
        print("\nConnecting to AviationStack API...")

        response = requests.get(
            BASE_URL,
            params=params,
            timeout=30
        )

        print(f"HTTP Status Code: {response.status_code}")

        # Check HTTP response
        response.raise_for_status()

        data = response.json()

        # Check API-level errors
        if "error" in data:
            print("\nAVIATIONSTACK API ERROR:")
            print(data["error"])
            return

        flights = data.get("data", [])

        print("\nSUCCESS: AviationStack API is working!")
        print(f"Total results returned: {len(flights)}")

        # Display flight results
        for index, flight in enumerate(flights, start=1):
            departure = flight.get("departure") or {}
            arrival = flight.get("arrival") or {}
            airline = flight.get("airline") or {}

            print(f"\nFlight {index}")
            print(f"Airline: {airline.get('name')}")
            print(f"Flight Number: {(flight.get('flight') or {}).get('iata')}")
            print(f"Departure: {departure.get('airport')}")
            print(f"Arrival: {arrival.get('airport')}")
            print(f"Status: {flight.get('flight_status')}")

        print("\nAPI TEST COMPLETED SUCCESSFULLY.")

    except requests.exceptions.Timeout:
        print("ERROR: Request timed out.")

    except requests.exceptions.HTTPError as e:
        print(f"HTTP ERROR: {e}")
        try:
            print(response.json())
        except ValueError:
            print(response.text)

    except requests.exceptions.RequestException as e:
        print(f"CONNECTION ERROR: {e}")

    except Exception as e:
        print(f"UNEXPECTED ERROR: {type(e).__name__}: {e}")


if __name__ == "__main__":
    test_aviationstack()
