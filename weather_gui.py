import tkinter as tk
from tkinter import ttk, messagebox
import requests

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
    95:"Thunderstorm",96:"T-storm slight hail",99:"T-storm heavy hail"
}
EMOJI = {0:"☀️",1:"🌤️",2:"⛅",3:"☁️",45:"🌫️",61:"🌦️",63:"🌧️",65:"🌧️",71:"🌨️",75:"❄️",80:"🌦️",81:"🌧️",82:"⛈️",95:"⛈️",96:"⛈️",99:"⛈️"}

def geocode(name: str):
    r = requests.get("https://geocoding-api.open-meteo.com/v1/search",
                     params={"name": name, "count": 1, "language": "en", "format":"json"}, timeout=15)
    r.raise_for_status()
    js = r.json()
    if not js.get("results"):
        raise ValueError("City not found. Try 'City, CountryCode' like 'Pune, IN'.")
    it = js["results"][0]
    return it["latitude"], it["longitude"], f"{it['name']}, {it.get('country_code','')}"

def fetch(lat, lon):
    r = requests.get("https://api.open-meteo.com/v1/forecast", params={
        "latitude": lat, "longitude": lon, "timezone": "auto",
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
        "hourly": "temperature_2m,weather_code",
        "daily": "temperature_2m_max,temperature_2m_min,weather_code"
    }, timeout=20)
    r.raise_for_status()
    return r.json()

def c_to_f(c): return c*9/5+32

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Weather (Open-Meteo)")
        self.geometry("540x480")
        self.resizable(False, False)

        top = ttk.Frame(self, padding=10); top.pack(fill="x")
        ttk.Label(top, text="City:").pack(side="left")
        self.city = ttk.Entry(top, width=32); self.city.pack(side="left", padx=6)
        self.unit = tk.StringVar(value="C")
        ttk.Radiobutton(top, text="°C", variable=self.unit, value="C").pack(side="left")
        ttk.Radiobutton(top, text="°F", variable=self.unit, value="F").pack(side="left")
        ttk.Button(top, text="Get Weather", command=self.on_fetch).pack(side="right")

        self.now = ttk.Label(self, font=("Segoe UI", 12), padding=10, anchor="w", justify="left")
        self.now.pack(fill="x")

        self.today = ttk.Label(self, font=("Segoe UI", 11), padding=10, anchor="w", justify="left")
        self.today.pack(fill="x")

        self.hourly = tk.Listbox(self, height=12); self.hourly.pack(fill="both", expand=True, padx=10, pady=10)

        ttk.Label(self, text="Tip: try 'Navi Mumbai, IN' or 'Pune, IN'").pack(pady=(0,8))

    def fmt_temp(self, c):
        if self.unit.get() == "F":
            return f"{c_to_f(c):.1f}°F"
        return f"{c:.1f}°C"

    def on_fetch(self):
        try:
            name = self.city.get().strip()
            if not name:
                return
            lat, lon, label = geocode(name)
            data = fetch(lat, lon)

            cur = data["current"]
            code = cur["weather_code"]
            icon = EMOJI.get(code, "🌍")
            self.now.config(text=(
                f"{icon}  {label}\n"
                f"Now: {WMO.get(code,'?')}  |  Temp {self.fmt_temp(cur['temperature_2m'])}  |  "
                f"Humidity {cur['relative_humidity_2m']}%  |  Wind {cur['wind_speed_10m']} m/s"
            ))

            d = data["daily"]
            self.today.config(text=(
                f"Today: max {self.fmt_temp(d['temperature_2m_max'][0])}  "
                f"min {self.fmt_temp(d['temperature_2m_min'][0])}  "
                f"({WMO.get(d['weather_code'][0],'?')})"
            ))

            # Hourly list (next 12 hours)
            self.hourly.delete(0, "end")
            times = data["hourly"]["time"]
            temps = data["hourly"]["temperature_2m"]
            wcodes = data["hourly"]["weather_code"]
            # find current index by nearest match
            current_iso = cur["time"].split("+")[0]
            try:
                idx = times.index(current_iso)
            except ValueError:
                # nearest
                from datetime import datetime
                dt_list = [datetime.fromisoformat(t) for t in times]
                target = datetime.fromisoformat(current_iso)
                diffs = [abs((d - target).total_seconds()) for d in dt_list]
                idx = int(diffs.index(min(diffs)))
            end = min(idx+12, len(times))
            for i in range(idx, end):
                t = times[i].replace("T", " ")
                self.hourly.insert("end", f"{t} — {self.fmt_temp(temps[i])} — {WMO.get(wcodes[i],'?')}")

        except Exception as e:
            messagebox.showerror("Error", str(e))

if __name__ == "__main__":
    App().mainloop()
