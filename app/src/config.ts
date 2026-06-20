import Constants from "expo-constants";

const extra = Constants.expoConfig?.extra ?? {};

function value(name: string, fallback: string): string {
  return process.env[name] ?? String(extra[name] ?? fallback);
}

export const config = {
  tokenServerUrl: value("EXPO_PUBLIC_TOKEN_SERVER_URL", "http://127.0.0.1:8787"),
  livekitUrl: value("EXPO_PUBLIC_LIVEKIT_URL", "ws://127.0.0.1:7880"),
  weatherLat: Number(value("EXPO_PUBLIC_WEATHER_LAT", "35.6762")),
  weatherLon: Number(value("EXPO_PUBLIC_WEATHER_LON", "139.6503")),
  wakeThreshold: Number(value("EXPO_PUBLIC_WAKE_THRESHOLD", "0.72")),
  wakeCooldownMs: Number(value("EXPO_PUBLIC_WAKE_COOLDOWN_MS", "2500")),
  wakeModelBaseUrl: value(
    "EXPO_PUBLIC_WAKEWORD_MODEL_BASE_URL",
    `${value("EXPO_PUBLIC_TOKEN_SERVER_URL", "http://127.0.0.1:8787").replace(/\/$/, "")}/wakeword`
  ),
  wakeWords: ["おいルナ", "おいルナちゃん", "ねえ、ルナ"]
};

export type WakeState = "idle" | "listening" | "thinking" | "speaking";
export type Emotion = "neutral" | "happy" | "sad" | "excited" | "thinking" | "concerned";
