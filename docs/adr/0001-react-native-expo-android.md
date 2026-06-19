# ADR 0001 - React Native Expo For Android Client

## Decision

Use React Native with Expo dev builds for the Android-first companion UI and
device integrations.

## Rationale

LiveKit's Expo guide documents the required packages and config plugins for
React Native WebRTC. Expo Go is not sufficient because native WebRTC modules are
required, so this project uses Expo dev-client/prebuild.

## Consequences

- The app must be built as an Android development or release build.
- Native modules are allowed for wake-word audio capture and Android STT.
