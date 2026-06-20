import { AudioSession } from "@livekit/react-native";
import { Room, RoomEvent } from "livekit-client";
import { Emotion, WakeState } from "../config";

type LunaRoomOptions = {
  tokenServerUrl: string;
  livekitUrl: string;
  onState: (state: WakeState, emotion?: Emotion) => void;
  onEvent: (message: string) => void;
  onAudioStarted: (turnId: string | undefined, provider: string) => void;
};

type TokenResponse = {
  token: string;
  url?: string;
  room: string;
  identity: string;
};

export class LunaRoom {
  private room?: Room;
  private connecting?: Promise<void>;

  constructor(private readonly options: LunaRoomOptions) {}

  async ensureConnected() {
    if (this.room?.state === "connected") return;
    if (this.connecting) return this.connecting;
    this.connecting = this.connect();
    try {
      await this.connecting;
    } finally {
      this.connecting = undefined;
    }
  }

  private async connect() {
    await AudioSession.startAudioSession();
    const token = await this.fetchToken();
    const room = new Room({
      adaptiveStream: false,
      dynacast: false
    });
    room.on(RoomEvent.DataReceived, (payload) => this.handleData(payload));
    room.on(RoomEvent.Disconnected, () => {
      if (this.room === room) this.room = undefined;
      this.options.onEvent("LiveKit disconnected");
    });
    await room.connect(token.url || this.options.livekitUrl, token.token);
    this.room = room;
    this.options.onEvent(`LiveKit connected: ${token.room}`);
  }

  async sendTranscript(text: string, turnId: string) {
    await this.ensureConnected();
    await this.publish({
      type: "user_transcript",
      text,
      turnId,
      source: "android_native_stt",
      createdAt: Date.now()
    });
  }

  async sendBargeIn(turnId?: string) {
    if (!this.room || this.room.state !== "connected") return;
    await this.publish({ type: "barge_in", turnId, createdAt: Date.now() }, false);
  }

  async disconnect() {
    if (this.room) {
      await this.room.disconnect();
      this.room = undefined;
    }
    await AudioSession.stopAudioSession();
  }

  private async fetchToken(): Promise<TokenResponse> {
    const identity = `android-${Math.random().toString(16).slice(2, 10)}`;
    const url = `${this.options.tokenServerUrl.replace(/\/$/, "")}/token?identity=${identity}`;
    const response = await fetch(url);
    if (!response.ok) throw new Error(`token server error: ${response.status}`);
    return (await response.json()) as TokenResponse;
  }

  private async publish(message: Record<string, unknown>, reliable = true) {
    const encoded = new TextEncoder().encode(JSON.stringify(message));
    await this.room?.localParticipant.publishData(encoded, {
      reliable,
      topic: "luna-control"
    });
  }

  private handleData(payload: Uint8Array) {
    try {
      const text = new TextDecoder().decode(payload);
      const data = JSON.parse(text);
      if (data.type === "luna_state") {
        this.options.onState(data.wakeState as WakeState, data.emotion as Emotion);
        this.options.onEvent(`state: ${data.wakeState}/${data.emotion}`);
      }
      if (data.type === "luna_audio_started") {
        this.options.onState("speaking");
        this.options.onAudioStarted(data.turnId, String(data.provider || "unknown"));
      }
      if (data.type === "luna_error") {
        this.options.onState("idle", "concerned");
        this.options.onEvent(`agent error: ${String(data.message || "unknown")}`);
      }
    } catch (error) {
      this.options.onEvent(`data parse error: ${String(error)}`);
    }
  }
}
