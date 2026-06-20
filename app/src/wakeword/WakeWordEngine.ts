import LiveAudioStream from "react-native-live-audio-stream";
import { toByteArray } from "base64-js";
import { WakeWordModel } from "./WakeWordModel";

type Options = {
  threshold: number;
  cooldownMs: number;
  wakeWords: string[];
  modelBaseUrl: string;
  onWake: () => void;
  onStatus: (message: string) => void;
};

export class WakeWordEngine {
  private lastWakeAt = 0;
  private running = false;
  private initialized = false;
  private readonly pcmWindow = new Int16Array(32_000);
  private pcmLength = 0;
  private framesSinceInference = 0;
  private inferenceBusy = false;
  private readonly model: WakeWordModel;

  constructor(private readonly options: Options) {
    this.model = new WakeWordModel(options.modelBaseUrl);
  }

  async start() {
    if (this.running) return;
    this.running = true;
    this.options.onStatus(`WakeWord準備中: ${this.options.wakeWords.join(" / ")}`);
    try {
      await this.model.load();
    } catch (error) {
      this.running = false;
      throw error;
    }
    this.pcmLength = 0;
    this.framesSinceInference = 0;
    this.pcmWindow.fill(0);
    if (!this.initialized) {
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
      this.initialized = true;
    }
    LiveAudioStream.start();
    this.options.onStatus("WakeWord待機中");
  }

  async stop() {
    if (!this.running) return;
    this.running = false;
    LiveAudioStream.stop();
  }

  private async handlePcmFrame(base64Pcm: string) {
    if (!this.running) return;
    try {
      this.appendPcm(base64Pcm);
    } catch (error) {
      this.options.onStatus(`WakeWord音声エラー: ${String(error)}`);
      await this.stop();
      return;
    }
    this.framesSinceInference += 1;
    if (this.pcmLength < this.pcmWindow.length || this.framesSinceInference < 4 || this.inferenceBusy) return;
    this.framesSinceInference = 0;
    this.inferenceBusy = true;
    let score = 0;
    try {
      score = await this.model.score(this.pcmWindow);
    } catch (error) {
      this.options.onStatus(`WakeWord推論エラー: ${String(error)}`);
      await this.stop();
      return;
    } finally {
      this.inferenceBusy = false;
    }
    const now = Date.now();
    if (score >= this.options.threshold && now - this.lastWakeAt > this.options.cooldownMs) {
      this.lastWakeAt = now;
      await this.stop();
      this.options.onWake();
    }
  }

  private appendPcm(base64Pcm: string) {
    const bytes = toByteArray(base64Pcm);
    const sampleCount = Math.floor(bytes.length / 2);
    const incoming = new Int16Array(sampleCount);
    const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
    for (let index = 0; index < sampleCount; index += 1) {
      incoming[index] = view.getInt16(index * 2, true);
    }

    const overflow = Math.max(0, this.pcmLength + incoming.length - this.pcmWindow.length);
    if (overflow > 0) {
      this.pcmWindow.copyWithin(0, overflow, this.pcmLength);
      this.pcmLength -= overflow;
    }
    const available = Math.min(incoming.length, this.pcmWindow.length - this.pcmLength);
    this.pcmWindow.set(incoming.subarray(incoming.length - available), this.pcmLength);
    this.pcmLength += available;
  }
}
