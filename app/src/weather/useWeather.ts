import { useEffect, useState } from "react";

type WeatherState = {
  temperature?: number;
  label: string;
};

export function useWeather(lat: number, lon: number): WeatherState {
  const [state, setState] = useState<WeatherState>({ label: "天気取得中" });

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const url = `https://api.open-meteo.com/v1/forecast?latitude=${lat}&longitude=${lon}&current=temperature_2m,weather_code&timezone=auto`;
        const response = await fetch(url);
        const data = await response.json();
        if (!cancelled) {
          setState({
            temperature: Math.round(data.current.temperature_2m),
            label: labelForCode(data.current.weather_code)
          });
        }
      } catch {
        if (!cancelled) setState({ label: "天気未取得" });
      }
    }
    void load();
    const timer = setInterval(load, 15 * 60 * 1000);
    return () => {
      cancelled = true;
      clearInterval(timer);
    };
  }, [lat, lon]);

  return state;
}

function labelForCode(code: number): string {
  if (code === 0) return "快晴";
  if ([1, 2, 3].includes(code)) return "晴れ時々曇り";
  if ([45, 48].includes(code)) return "霧";
  if ([51, 53, 55, 61, 63, 65, 80, 81, 82].includes(code)) return "雨";
  if ([71, 73, 75, 85, 86].includes(code)) return "雪";
  if ([95, 96, 99].includes(code)) return "雷雨";
  return "くもり";
}
