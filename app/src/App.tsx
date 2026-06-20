import { StatusBar } from "expo-status-bar";
import { useKeepAwake } from "expo-keep-awake";
import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { SafeAreaView, StyleSheet, Text, TouchableOpacity, View } from "react-native";
import { config, Emotion, WakeState } from "./config";
import { LunaRoom } from "./livekit/LunaRoom";
import { useAndroidNativeSTT } from "./speech/useAndroidNativeSTT";
import { Orb } from "./ui/Orb";
import { WeatherBadge } from "./ui/WeatherBadge";
import { Clock } from "./ui/Clock";
import { WakeWordEngine } from "./wakeword/WakeWordEngine";

export default function App() {
  useKeepAwake();
  const [wakeState, setWakeState] = useState<WakeState>("idle");
  const [emotion, setEmotion] = useState<Emotion>("neutral");
  const [lastTranscript, setLastTranscript] = useState("");
  const [lastEvent, setLastEvent] = useState("待機中");
  const turnId = useRef<string | undefined>(undefined);
  const turnStartedAt = useRef(0);
  const wakeEngine = useRef<WakeWordEngine | undefined>(undefined);
  const room = useMemo(
    () =>
      new LunaRoom({
        tokenServerUrl: config.tokenServerUrl,
        livekitUrl: config.livekitUrl,
        onState: (state, nextEmotion) => {
          setWakeState(state);
          if (nextEmotion) setEmotion(nextEmotion);
          if (state === "idle") {
            wakeEngine.current?.start().catch((error) => setLastEvent(`WakeWord再開失敗: ${String(error)}`));
          }
        },
        onEvent: setLastEvent,
        onAudioStarted: (remoteTurnId, provider) => {
          const elapsed = turnStartedAt.current ? Date.now() - turnStartedAt.current : 0;
          setLastEvent(`${provider} 音声開始 ${elapsed}ms${remoteTurnId ? ` / ${remoteTurnId}` : ""}`);
        }
      }),
    []
  );

  const stt = useAndroidNativeSTT({
    onStart: () => {
      setWakeState("listening");
      room.sendBargeIn(turnId.current).catch(() => undefined);
    },
    onFinal: async (text) => {
      setLastTranscript(text);
      setWakeState("thinking");
      await room.ensureConnected();
      await room.sendTranscript(text, turnId.current || createTurnId());
    },
    onError: (message) => {
      setLastEvent(message);
      setWakeState("idle");
      wakeEngine.current?.start().catch(() => undefined);
    }
  });

  const startConversation = useCallback(async () => {
    try {
      await wakeEngine.current?.stop();
      turnId.current = createTurnId();
      turnStartedAt.current = Date.now();
      setWakeState("listening");
      setEmotion("thinking");
      await room.ensureConnected();
      await stt.start();
    } catch (error) {
      setLastEvent(`会話開始エラー: ${String(error)}`);
      setWakeState("idle");
      await wakeEngine.current?.start().catch(() => undefined);
    }
  }, [room, stt]);

  useEffect(() => {
    const engine = new WakeWordEngine({
      threshold: config.wakeThreshold,
      cooldownMs: config.wakeCooldownMs,
      wakeWords: config.wakeWords,
      modelBaseUrl: config.wakeModelBaseUrl,
      onWake: () => {
        setLastEvent("ウェイクワード検知");
        startConversation().catch((error) => setLastEvent(String(error)));
      },
      onStatus: setLastEvent
    });
    wakeEngine.current = engine;
    engine.start().catch((error) => setLastEvent(`WakeWord未起動: ${String(error)}`));
    return () => {
      wakeEngine.current = undefined;
      engine.stop().catch(() => undefined);
      room.disconnect().catch(() => undefined);
    };
  }, [room, startConversation]);

  return (
    <SafeAreaView style={styles.root}>
      <StatusBar style="light" />
      <View style={styles.top}>
        <Clock />
        <WeatherBadge lat={config.weatherLat} lon={config.weatherLon} />
      </View>

      <View style={styles.center}>
        <Orb wakeState={wakeState} emotion={emotion} />
        <Text style={styles.name}>ルナ</Text>
        <Text style={styles.state}>{labelForState(wakeState, emotion)}</Text>
      </View>

      <View style={styles.bottom}>
        <Text style={styles.transcript} numberOfLines={2}>
          {lastTranscript || "「おいルナ」「おいルナちゃん」「ねえ、ルナ」で起動します"}
        </Text>
        <Text style={styles.event} numberOfLines={1}>
          {lastEvent}
        </Text>
        <TouchableOpacity style={styles.button} onPress={startConversation}>
          <Text style={styles.buttonText}>手動で話す</Text>
        </TouchableOpacity>
      </View>
    </SafeAreaView>
  );
}

function createTurnId() {
  return `${Date.now().toString(36)}-${Math.random().toString(16).slice(2, 8)}`;
}

function labelForState(state: WakeState, emotion: Emotion) {
  if (state === "idle") return "待機中";
  if (state === "listening") return "聞いています";
  if (state === "thinking") return "考えています";
  if (state === "speaking") return emotion === "happy" ? "うれしそうに返答中" : "返答中";
  return "待機中";
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
    backgroundColor: "#101316",
    paddingHorizontal: 22,
    paddingTop: 18,
    paddingBottom: 22
  },
  top: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center"
  },
  center: {
    flex: 1,
    alignItems: "center",
    justifyContent: "center",
    gap: 10
  },
  name: {
    color: "#f7fbff",
    fontSize: 34,
    fontWeight: "700",
    letterSpacing: 0
  },
  state: {
    color: "#b9c4cc",
    fontSize: 16
  },
  bottom: {
    gap: 10
  },
  transcript: {
    color: "#eef6ff",
    fontSize: 16,
    lineHeight: 23,
    minHeight: 46
  },
  event: {
    color: "#8ea0aa",
    fontSize: 13
  },
  button: {
    minHeight: 48,
    borderRadius: 8,
    backgroundColor: "#2c6fbb",
    alignItems: "center",
    justifyContent: "center"
  },
  buttonText: {
    color: "#ffffff",
    fontSize: 16,
    fontWeight: "700"
  }
});
