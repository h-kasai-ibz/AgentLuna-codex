# Architecture

## Topology

```mermaid
flowchart LR
  subgraph Android["Android kiosk device"]
    UI["Clock / Weather / Orb"]
    WW["Offline wake word ONNX\nおいルナ / おいルナちゃん / ねえ、ルナ"]
    STT["Android native SpeechRecognizer\n(default lightweight STT)"]
    LKClient["LiveKit RN client"]
  end

  subgraph HomeLab["Home lab over Tailscale"]
    Token["Token server"]
    LiveKit["LiveKit OSS"]
    Agent["Luna LiveKit Agent"]
    Memory["Qdrant memory"]
    TTS["TTS provider\nFishAudio -> CosyVoice -> VOICEVOX"]
    LLM["Gemini Flash or local OpenAI-compatible LLM"]
  end

  UI --> WW
  WW --> STT
  STT --> LKClient
  LKClient --> Token
  LKClient <--> LiveKit
  LiveKit <--> Agent
  Agent <--> Memory
  Agent <--> LLM
  Agent <--> TTS
  Agent -->|"wakeState/emotion data"| LKClient
```

## Conversation Sequence

```mermaid
sequenceDiagram
  participant User
  participant App as Android app
  participant WW as Wake ONNX
  participant ASR as Android STT
  participant TS as Token server
  participant LK as LiveKit
  participant Agent
  participant TTS as FishAudio/CosyVoice

  User->>WW: "おいルナ"
  WW-->>App: wake detected
  App->>App: wakeState=listening
  App->>TS: request JWT
  TS-->>App: token
  App->>LK: connect room
  User->>ASR: utterance
  ASR-->>App: final Japanese transcript
  App->>LK: data {type:user_transcript}
  LK->>Agent: data message
  Agent->>Agent: search memory + stream LLM
  Agent-->>LK: data {wakeState:thinking, emotion}
  Agent->>TTS: stream sentence/chunk
  TTS-->>Agent: audio frames or URL bytes
  Agent-->>LK: publish audio / state=speaking
  LK-->>App: audio + data
  App->>App: orb speaking/emotion
```

## Modes

### Default Pipeline

- `STT_MODE=android_native`
- `LLM_PROVIDER=gemini`
- `TTS_PROVIDER=fishaudio`
- `TTS_FALLBACK_PROVIDERS=cosyvoice,voicevox`
- Audio recognition is performed on Android. The server receives text and returns
  streamed speech through LiveKit-compatible agent code.

### Optional Home-Lab Pipeline

- `STT_MODE=whisper_openai`
- The agent consumes microphone audio and calls a local OpenAI-compatible Whisper
  endpoint.

### Optional Realtime

- `AGENT_MODE=realtime`
- Gemini Live replaces STT/LLM/TTS. This may lower latency but sends live audio to
  Google and changes billing/privacy assumptions.

## Latency Instrumentation

Each turn receives a `turn_id`. The client records:

- `wake_detected_at`
- `stt_started_at`
- `stt_final_at`
- `agent_state_thinking_at`
- `first_remote_audio_at`

The agent records:

- `stt_final_ms`
- `memory_search_ms`
- `ttft_ms`
- `first_audio_out_ms`
- selected providers and fallback events

## Wake Word Assets

Expected files:

- `app/assets/wakeword/melspectrogram.onnx`
- `app/assets/wakeword/embedding_model.onnx`
- `app/assets/wakeword/classifier.onnx`

The app can run in manual trigger mode until these files are trained and copied.
