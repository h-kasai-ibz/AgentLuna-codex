import React, { useEffect, useRef } from "react";
import { Animated, Easing, StyleSheet, View } from "react-native";
import { Emotion, WakeState } from "../config";

type Props = {
  wakeState: WakeState;
  emotion: Emotion;
};

const emotionColors: Record<Emotion, string> = {
  neutral: "#5bc0eb",
  happy: "#f9d65c",
  sad: "#6c8fd8",
  excited: "#ff7a59",
  thinking: "#7bd88f",
  concerned: "#d17acb"
};

export function Orb({ wakeState, emotion }: Props) {
  const pulse = useRef(new Animated.Value(0)).current;

  useEffect(() => {
    const duration = wakeState === "speaking" ? 650 : wakeState === "thinking" ? 1000 : 1800;
    const animation = Animated.loop(
      Animated.sequence([
        Animated.timing(pulse, { toValue: 1, duration, easing: Easing.inOut(Easing.quad), useNativeDriver: true }),
        Animated.timing(pulse, { toValue: 0, duration, easing: Easing.inOut(Easing.quad), useNativeDriver: true })
      ])
    );
    animation.start();
    return () => animation.stop();
  }, [pulse, wakeState]);

  const scale = pulse.interpolate({ inputRange: [0, 1], outputRange: [0.94, wakeState === "idle" ? 1.02 : 1.12] });
  const opacity = pulse.interpolate({ inputRange: [0, 1], outputRange: [0.72, 1] });
  const color = emotionColors[emotion] ?? emotionColors.neutral;

  return (
    <Animated.View style={[styles.outer, { transform: [{ scale }], opacity, borderColor: color }]}>
      <View style={[styles.core, { backgroundColor: color }]} />
      <View style={[styles.glow, { backgroundColor: color }]} />
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  outer: {
    width: 210,
    height: 210,
    borderRadius: 105,
    borderWidth: 2,
    alignItems: "center",
    justifyContent: "center",
    backgroundColor: "rgba(255,255,255,0.03)"
  },
  core: {
    width: 116,
    height: 116,
    borderRadius: 58
  },
  glow: {
    position: "absolute",
    width: 170,
    height: 170,
    borderRadius: 85,
    opacity: 0.18
  }
});
