import LiveAudioStream from "react-native-live-audio-stream";

type Options = {
  threshold: number;
  cooldownMs: number;
  wakeWords: string[];
  onWake: () => void;
  onStatus: (message: string) => void;
};

export class WakeWordEngine {
  private lastWakeAt = 0;
  private running = false;

  constructor(private readonly options: Options) {}

  async start() {
    if (this.running) return;
    this.running = true;
    this.options.onStatus(`WakeWord準備中: ${this.options.wakeWords.join(" / ")}`);
    LiveAudioStream.init({
      sampleRate: 16000,
      channels: 1,
      bitsPerSample: 16,
      audioSource: 6,
      bufferSize: 1280,
      wavFile: ""
    });
    LiveAudioStream.on("data", (base64Pcm: string) => {
      void this.handlePcmFrame(base64Pcm);
    });
    LiveAudioStream.start();
    this.options.onStatus("WakeWord待機中");
  }

  async stop() {
    if (!this.running) return;
    this.running = false;
    LiveAudioStream.stop();
  }

  private async handlePcmFrame(_base64Pcm: string) {
    const score = await this.scoreWakeFrame();
    const now = Date.now();
    if (score >= this.options.threshold && now - this.lastWakeAt > this.options.cooldownMs) {
      this.lastWakeAt = now;
      this.options.onWake();
    }
  }

  private async scoreWakeFrame(): Promise<number> {
    // The final implementation loads:
    // melspectrogram.onnx -> embedding_model.onnx -> classifier.onnx.
    // Until trained assets are present, keep the offline stream alive but do not
    // fire. Manual trigger remains available for Phase 4 testing.
    return 0;
  }
}
