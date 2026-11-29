
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.request import urlopen

import pandas as pd
from sgp4.api import Satrec, jday

TLE_PATH = Path("data/raw/iss.tle")

def refresh_tles():
    """ This function will help us get raw space station TLEs from the celestrak website"""
    

    TLE_URL = ("https://celestrak.org/NORAD/elements/gp.php?GROUP=stations&FORMAT=tle")

    with urlopen(TLE_URL, timeout=30) as response:
        tle_data = response.read().decode("utf-8")

    TLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    TLE_PATH.write_text(tle_data)

    print(f"TLE downloaded successfully: {TLE_PATH}")
    print(tle_data)
    


def process_TLE(stations=1):
    """Processes the TLE for the number of stations given and stores it in csv files"""
    # Read the downloaded TLE
    lines = [line.strip() for line in TLE_PATH.read_text().strip().splitlines() if line.strip()]
    stations = min(stations, 13)  # have 13 space station data in celestrak

    # Generate 24 hours of observations
    start = datetime.now(timezone.utc).replace(microsecond=0)
    duration = timedelta(hours=24)
    interval = timedelta(seconds=60)

    for i in range(stations):
        j = 3*i  # offset
        name = lines[j].strip()
        line1 = lines[j+1].strip()
        line2 = lines[j+2].strip()
        print(name, line1, line2)

        OUTPUT_PATH = Path(f"data/processed/iss_telemetry_{name}.csv")

        satellite = Satrec.twoline2rv(line1, line2)

        rows = []
        current = start
        end = start + duration

        while current <= end:
            jd, fr = jday(
                current.year,
                current.month,
                current.day,
                current.hour,
                current.minute,
                current.second,
            )

            error, position, velocity = satellite.sgp4(jd, fr)

            if error == 0:
                x, y, z = position
                vx, vy, vz = velocity

                radius = (x**2 + y**2 + z**2) ** 0.5

                rows.append({
                    "timestamp": current.isoformat(),
                    "satellite_id": "25544",
                    "satellite_name": name,
                    "x_km": x,
                    "y_km": y,
                    "z_km": z,
                    "vx_km_s": vx,
                    "vy_km_s": vy,
                    "vz_km_s": vz,
                    "radius_km": radius,
                })
            else:
                print(f"SGP4 error {error} at {current}")

            current += interval

        OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

        df = pd.DataFrame(rows)
        df.to_csv(OUTPUT_PATH, index=False)

        print(f"Generated {len(df)} observations")
        print(df.head())
        print(f"Saved to {OUTPUT_PATH}")
