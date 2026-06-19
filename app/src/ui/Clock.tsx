import React, { useEffect, useState } from "react";
import { StyleSheet, Text, View } from "react-native";

export function Clock() {
  const [now, setNow] = useState(new Date());
  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);
  return (
    <View>
      <Text style={styles.time}>
        {now.toLocaleTimeString("ja-JP", { hour: "2-digit", minute: "2-digit" })}
      </Text>
      <Text style={styles.date}>
        {now.toLocaleDateString("ja-JP", { month: "long", day: "numeric", weekday: "short" })}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  time: {
    color: "#ffffff",
    fontSize: 30,
    fontWeight: "700",
    letterSpacing: 0
  },
  date: {
    color: "#9eb0ba",
    fontSize: 13,
    marginTop: 2
  }
});
