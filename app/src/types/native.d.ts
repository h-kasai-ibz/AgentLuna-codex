declare module "react-native-live-audio-stream" {
  type InitOptions = {
    sampleRate: number;
    channels: number;
    bitsPerSample: number;
    audioSource: number;
    bufferSize: number;
  };
  const LiveAudioStream: {
    init(options: InitOptions): void;
    on(event: "data", callback: (data: string) => void): void;
    start(): void;
    stop(): void;
  };
  export default LiveAudioStream;
}
