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

### Reserved Home-Lab Pipeline

- `STT_MODE=whisper_openai` is reserved for a future A/B test. It is not loaded
  in the lightweight Android-native deployment.

### Reserved Realtime Mode

- `AGENT_MODE=realtime` is reserved for future Gemini Live integration. It is not
  enabled because the selected default keeps STT on Android and uses the existing
  provider fallback chain.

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

## Wake Word Models

The training task installs these files on the token server:

- `server/data/wakeword/melspectrogram.onnx`
- `server/data/wakeword/embedding_model.onnx`
- `server/data/wakeword/luna_ja.onnx`

The app downloads them from `/wakeword/` into its private cache once, then runs
the three-stage 32,000-sample ONNX pipeline without network access. Manual
trigger remains available when models have not yet been trained.
