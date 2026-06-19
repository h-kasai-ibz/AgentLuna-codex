import React from "react";
import { StyleSheet, Text, View } from "react-native";
import { useWeather } from "../weather/useWeather";

type Props = {
  lat: number;
  lon: number;
};

export function WeatherBadge({ lat, lon }: Props) {
  const weather = useWeather(lat, lon);
  return (
    <View style={styles.wrap}>
      <Text style={styles.temp}>{weather.temperature ?? "--"}°</Text>
      <Text style={styles.label}>{weather.label}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: {
    alignItems: "flex-end"
  },
  temp: {
    color: "#ffffff",
    fontSize: 28,
    fontWeight: "700"
  },
  label: {
    color: "#9eb0ba",
    fontSize: 13,
    marginTop: 2
  }
});
