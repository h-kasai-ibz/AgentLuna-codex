import { useMemo, useRef } from "react";
import Voice, { SpeechErrorEvent, SpeechResultsEvent } from "@react-native-voice/voice";

type Options = {
  onStart: () => void;
  onFinal: (text: string) => void | Promise<void>;
  onError: (message: string) => void;
};

export function useAndroidNativeSTT(options: Options) {
  const active = useRef(false);

  return useMemo(() => {
    Voice.onSpeechStart = () => {
      active.current = true;
      options.onStart();
    };
    Voice.onSpeechResults = (event: SpeechResultsEvent) => {
      const text = event.value?.[0]?.trim();
      active.current = false;
      if (text) void options.onFinal(text);
    };
    Voice.onSpeechError = (event: SpeechErrorEvent) => {
      active.current = false;
      options.onError(event.error?.message || "音声認識でエラーが発生しました");
    };

    return {
      start: async () => {
        if (active.current) {
          await Voice.stop();
        }
        active.current = true;
        await Voice.start("ja-JP");
      },
      stop: async () => {
        active.current = false;
        await Voice.stop();
      }
    };
  }, [options]);
}
