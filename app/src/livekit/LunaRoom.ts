import { AudioSession } from "@livekit/react-native";
import { DataPacket_Kind, Room, RoomEvent } from "livekit-client";
import { Emotion, WakeState } from "../config";

type LunaRoomOptions = {
  tokenServerUrl: string;
  livekitUrl: string;
  onState: (state: WakeState, emotion?: Emotion) => void;
  onEvent: (message: string) => void;
};

type TokenResponse = {
  token: string;
  url?: string;
  room: string;
  identity: string;
};

export class LunaRoom {
  private room?: Room;
  private token?: TokenResponse;

  constructor(private readonly options: LunaRoomOptions) {}

  async ensureConnected() {
    if (this.room?.state === "connected") return;
    await AudioSession.startAudioSession();
    const token = await this.fetchToken();
    this.token = token;
    const room = new Room({
      adaptiveStream: false,
      dynacast: false
    });
    room.on(RoomEvent.DataReceived, (payload) => this.handleData(payload));
    room.on(RoomEvent.Disconnected, () => this.options.onEvent("LiveKit disconnected"));
    await room.connect(token.url || this.options.livekitUrl, token.token);
    this.room = room;
    this.options.onEvent(`LiveKit connected: ${token.room}`);
  }

  async sendTranscript(text: string) {
    await this.ensureConnected();
    await this.publish({
      type: "user_transcript",
      text,
      source: "android_native_stt",
      createdAt: Date.now()
    });
  }

  async sendBargeIn() {
    if (!this.room || this.room.state !== "connected") return;
    await this.publish({ type: "barge_in", createdAt: Date.now() }, false);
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
      if (data.type === "luna_audio_chunk") {
        this.options.onState("speaking");
        this.options.onEvent(`audio: ${data.provider} ${data.bytes} bytes`);
      }
    } catch (error) {
      this.options.onEvent(`data parse error: ${String(error)}`);
    }
  }
}
