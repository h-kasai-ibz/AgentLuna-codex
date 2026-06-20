import { useCallback, useMemo, useRef } from "react";
import {
  ExpoSpeechRecognitionModule,
  useSpeechRecognitionEvent
} from "expo-speech-recognition";

type Options = {
  onStart: () => void;
  onFinal: (text: string) => void | Promise<void>;
  onError: (message: string) => void;
};

export function useAndroidNativeSTT(options: Options) {
  const active = useRef(false);
  const callbacks = useRef(options);
  callbacks.current = options;

  useSpeechRecognitionEvent("start", () => {
    active.current = true;
    callbacks.current.onStart();
  });
  useSpeechRecognitionEvent("result", (event) => {
    if (!active.current || !event.isFinal) return;
    const text = event.results[0]?.transcript.trim();
    active.current = false;
    if (text) {
      void Promise.resolve(callbacks.current.onFinal(text)).catch((error) => {
        callbacks.current.onError(`音声送信エラー: ${String(error)}`);
      });
    }
  });
  useSpeechRecognitionEvent("error", (event) => {
    if (event.error === "aborted") return;
    active.current = false;
    callbacks.current.onError(event.message || `音声認識エラー: ${event.error}`);
  });

  const start = useCallback(async () => {
    if (active.current) {
      ExpoSpeechRecognitionModule.abort();
      active.current = false;
    }
    const permission = await ExpoSpeechRecognitionModule.requestPermissionsAsync();
    if (!permission.granted) throw new Error("マイクと音声認識の権限が必要です");
    ExpoSpeechRecognitionModule.start({
      lang: "ja-JP",
      interimResults: false,
      continuous: false
    });
  }, []);

  const stop = useCallback(async () => {
    active.current = false;
    ExpoSpeechRecognitionModule.stop();
  }, []);

  return useMemo(() => ({ start, stop }), [start, stop]);
}
