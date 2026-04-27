import requests
from skyfield.api import load, wgs84, EarthSatellite
from datetime import datetime, timedelta
import math
import csv
import os
from typing import List, Dict, Optional

class SatelliteTracker:
    """Track satellites using TLE data from Celestrak and skyfield."""

    def __init__(self, observer_lat: float = 12.9716, observer_lon: float = 77.5946):
        # Default observer: Bangalore. Change to your location.
        self.ts = load.timescale()
        self.observer = wgs84.latlon(observer_lat, observer_lon)
        self.satellites: Dict[str, EarthSatellite] = {}
        self.tle_cache_file = "tle_cache.txt"

    def fetch_tle_celestrak(self, group: str = "stations") -> None:
        """
        Download TLEs from Celestrak. Groups: stations, starlink, gps-ops,
        weather, noaa, goes, galileo, beidou, iridium-NEXT
        """
        url = f"https://celestrak.org/NORAD/elements/gp.php?GROUP={group}&FORMAT=tle"
        try:
            r = requests.get(url, timeout=15)
            r.raise_for_status()
            self._parse_tles(r.text)
            print(f"Loaded {len(self.satellites)} satellites from {group}")
        except requests.RequestException as e:
            print(f"Error fetching TLEs: {e}")

    def fetch_tle_n2yo(self, sat_id: int, api_key: str) -> None:
        """Alternative: fetch single satellite from N2YO. Needs free API key."""
        url = f"https://api.n2yo.com/rest/v1/satellite/tle/{sat_id}&apiKey={api_key}"
        try:
            r = requests.get(url, timeout=10)
            r.raise_for_status()
            data = r.json()
            tle1, tle2 = data["tle"].split("\r\n")
            sat = EarthSatellite(tle1, tle2, data["info"]["satname"], self.ts)
            self.satellites[data["info"]["satname"]] = sat
        except Exception as e:
            print(f"N2YO error: {e}")

    def _parse_tles(self, tle_text: str) -> None:
        """Parse 3-line TLE format into EarthSatellite objects."""
        lines = tle_text.strip().splitlines()
        for i in range(0, len(lines), 3):
            if i + 2 >= len(lines):
                break
            name = lines[i].strip()
            tle1 = lines[i + 1].strip()
            tle2 = lines[i + 2].strip()
            try:
                sat = EarthSatellite(tle1, tle2, name, self.ts)
                self.satellites[name] = sat
            except:
                continue

    def get_position(self, sat_name: str, when: Optional[datetime] = None) -> Optional[Dict]:
        """Get current lat, lon, alt km, velocity for a satellite."""
        if sat_name not in self.satellites:
            print(f"Satellite {sat_name} not loaded")
            return None

        sat = self.satellites[sat_name]
        t = self.ts.from_datetime(when) if when else self.ts.now()
        geocentric = sat.at(t)
        subpoint = geocentric.subpoint()

        # Velocity
        velocity = geocentric.velocity.km_per_s
        speed = math.sqrt(sum(v**2 for v in velocity))

        return {
            "name": sat_name,
            "time_utc": t.utc_datetime(),
            "latitude": subpoint.latitude.degrees,
            "longitude": subpoint.longitude.degrees,
            "altitude_km": subpoint.elevation.km,
            "velocity_km_s": speed,
            "google_maps": f"https://maps.google.com/?q={subpoint.latitude.degrees},{subpoint.longitude.degrees}"
        }

    def find_passes(self, sat_name: str, hours_ahead: int = 24,
                    min_elevation: float = 10.0) -> List[Dict]:
        """Predict visible passes over observer location."""
        if sat_name not in self.satellites:
            return []

        sat = self.satellites[sat_name]
        t0 = self.ts.now()
        t1 = self.ts.from_datetime(datetime.utcnow() + timedelta(hours=hours_ahead))

        times, events = sat.find_events(self.observer, t0, t1, altitude_degrees=min_elevation)

        passes = []
        for i in range(0, len(events), 3): # rise, culminate, set
            if i + 2 >= len(events):
                break
            if events[i] == 0: # 0=rise, 1=culminate, 2=set
                rise_t = times[i]
                cul_t = times[i + 1]
                set_t = times[i + 2]

                # Max elevation at culmination
                topocentric = (sat - self.observer).at(cul_t)
                alt, az, _ = topocentric.altaz()

                passes.append({
                    "satellite": sat_name,
                    "rise_utc": rise_t.utc_datetime(),
                    "culminate_utc": cul_t.utc_datetime(),
                    "set_utc": set_t.utc_datetime(),
                    "max_elevation_deg": alt.degrees,
                    "duration_min": (set_t.utc_datetime() - rise_t.utc_datetime()).total_seconds() / 60
                })
        return passes

    def track_live(self, sat_names: List[str], interval: int = 10) -> None:
        """Print live positions every interval seconds. Ctrl+C to stop."""
        print(f"Tracking {', '.join(sat_names)}. Ctrl+C to stop.")
        try:
            while True:
                ts = datetime.utcnow().strftime("%H:%M:%S UTC")
                print(f"\n=== {ts} ===")
                for name in sat_names:
                    pos = self.get_position(name)
                    if pos:
                        print(f"{name:<20} Lat: {pos['latitude']:>7.2f} "
                              f"Lon: {pos['longitude']:>8.2f} "
                              f"Alt: {pos['altitude_km']:>6.1f} km "
                              f"Vel: {pos['velocity_km_s']:>5.2f} km/s")
                time.sleep(interval)
        except KeyboardInterrupt:
            print("\nStopped.")

    def save_positions_csv(self, sat_names: List[str], filename: str = "sat_positions.csv") -> None:
        """Save current positions of multiple sats to CSV."""
        file_exists = os.path.exists(filename)
        with open(filename, 'a', newline='') as f:
            writer = csv.writer(f)
            if not file_exists:
                writer.writerow(["timestamp_utc", "name", "lat", "lon", "alt_km", "velocity_km_s"])
            for name in sat_names:
                pos = self.get_position(name)
                if pos:
                    writer.writerow([pos["time_utc"], pos["name"], pos["latitude"],
                                    pos["longitude"], pos["altitude_km"], pos["velocity_km_s"]])
        print(f"Saved to {filename}")

    def list_loaded(self) -> List[str]:
        """Return names of all loaded satellites."""
        return sorted(self.satellites.keys())

def main():
    # Bangalore coordinates
    tracker = SatelliteTracker(observer_lat=12.9716, observer_lon=77.5946)

    # Load ISS and Starlink group
    tracker.fetch_tle_celestrak("stations") # ISS, Tiangong, etc
    # tracker.fetch_tle_celestrak("starlink") # Thousands of sats, slower

    print(f"Loaded satellites: {tracker.list_loaded()[:5]}...")

    # Get ISS position now
    iss = tracker.get_position("ISS (ZARYA)")
    if iss:
        print(f"\nISS now over: {iss['latitude']:.2f}, {iss['longitude']:.2f}")
        print(f"Altitude: {iss['altitude_km']:.1f} km")
        print(f"Map: {iss['google_maps']}")

    # Predict next 3 passes over Bangalore
    passes = tracker.find_passes("ISS (ZARYA)", hours_ahead=48, min_elevation=30)
    print(f"\nNext ISS passes above 30 deg:")
    for p in passes[:3]:
        print(f"Rise: {p['rise_utc'].strftime('%Y-%m-%d %H:%M')} UTC, "
              f"Max elev: {p['max_elevation_deg']:.1f}°, "
              f"Duration: {p['duration_min']:.1f} min")

    # Live track ISS
    # tracker.track_live(["ISS (ZARYA)"], interval=5)

    # Save to CSV
    # tracker.save_positions_csv(["ISS (ZARYA)", "TIANGONG"])

if __name__ == "__main__":
    import time
    main()