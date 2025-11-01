import requests
from datetime import datetime
from typing import Tuple, List

WMO = {
    0:"Clear",1:"Mainly clear",2:"Partly cloudy",3:"Overcast",
    45:"Fog",48:"Rime fog",
    51:"Light drizzle",53:"Moderate drizzle",55:"Dense drizzle",
    56:"Light freezing drizzle",57:"Dense freezing drizzle",
    61:"Slight rain",63:"Moderate rain",65:"Heavy rain",
    66:"Light freezing rain",67:"Heavy freezing rain",
    71:"Slight snow",73:"Moderate snow",75:"Heavy snow",77:"Snow grains",
    80:"Slight rain showers",81:"Moderate rain showers",82:"Violent rain showers",
    85:"Slight snow showers",86:"Heavy snow showers",
    95:"Thunderstorm",96:"Thunderstorm w/ slight hail",99:"Thunderstorm w/ heavy hail"
}

def geocode(city: str) -> Tuple[float, float, str]:
    """Lookup latitude/longitude using Open-Meteo's free geocoder."""
    url = "https://geocoding-api.open-meteo.com/v1/search"
    r = requests.get(url, params={"name": city, "count": 1, "language": "en", "format": "json"}, timeout=15)
    r.raise_for_status()
    data = r.json()
    if not data.get("results"):
        raise ValueError(f"Could not find '{city}'. Try a nearby city or add country (e.g., 'Pune, IN').")
    item = data["results"][0]
    return float(item["latitude"]), float(item["longitude"]), f"{item['name']}, {item.get('country_code','')}"

def fetch_weather(lat: float, lon: float):
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
        "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min",
        "timezone": "auto"
    }
    r = requests.get(url, params=params, timeout=20)
    r.raise_for_status()
    return r.json()

def as_celsius_f(temp_c: float) -> str:
    f = temp_c * 9/5 + 32
    return f"{temp_c:.1f}°C / {f:.1f}°F"

def _nearest_hour_index(times: List[str], target_iso: str) -> int:
    """Return index in times (ISO strings) closest to target_iso hour."""
    try:
        return times.index(target_iso)
    except ValueError:
        pass
    from datetime import datetime as _dt
    dt_list = [_dt.fromisoformat(t) for t in times]
    target = _dt.fromisoformat(target_iso)
    diffs = [abs((d - target).total_seconds()) for d in dt_list]
    return int(diffs.index(min(diffs)))

def main():
    city = input("Enter city (e.g., 'Navi Mumbai, IN'): ").strip()
    if not city:
        print("No city entered. Exiting.")
        return
    lat, lon, label = geocode(city)
    wx = fetch_weather(lat, lon)

    tz = wx["timezone"]
    cur = wx["current"]
    daily = wx["daily"]

    code = cur["weather_code"]
    print("\n================ WEATHER NOW ================\n")
    print(f"Location: {label}  ({lat:.3f}, {lon:.3f})  TZ: {tz}")
    print(f"Status   : {WMO.get(code, 'Unknown')} (code {code})")
    print(f"Temp     : {as_celsius_f(cur['temperature_2m'])}")
    print(f"Humidity : {cur['relative_humidity_2m']}%")
    print(f"Wind     : {cur['wind_speed_10m']} m/s")

    print("\n============== TODAY & TOMORROW =============\n")
    for i in range(min(2, len(daily['time']))):
        day = daily["time"][i]
        tmax = daily["temperature_2m_max"][i]
        tmin = daily["temperature_2m_min"][i]
        print(f"{day}:  max {tmax:.1f}°C / min {tmin:.1f}°C")

    print("\n=========== NEXT 12 HOURS (quick) ===========\n")
    times = wx["hourly"]["time"]
    temps = wx["hourly"]["temperature_2m"]
    wcodes = wx["hourly"]["weather_code"]
    current_hour_iso = cur["time"].split("+")[0]
    idx = _nearest_hour_index(times, current_hour_iso)
    end = min(idx + 12, len(times))
    from datetime import datetime as _dt
    for i in range(idx, end):
        t = _dt.fromisoformat(times[i]).strftime("%d %b %H:%M")
        print(f"{t}: {temps[i]:.1f}°C, {WMO.get(wcodes[i], 'Unknown')}")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("Error:", e)
