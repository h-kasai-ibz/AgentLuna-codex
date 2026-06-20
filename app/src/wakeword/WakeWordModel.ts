import * as FileSystem from "expo-file-system";
import { InferenceSession, Tensor } from "onnxruntime-react-native";

const SAMPLE_COUNT = 32_000;
const MEL_WINDOW = 76;
const MEL_STRIDE = 8;
const MEL_BANDS = 32;
const EMBEDDING_SIZE = 96;
const TIMESTEPS = 16;

type Sessions = {
  mel: InferenceSession;
  embedding: InferenceSession;
  classifier: InferenceSession;
};

export class WakeWordModel {
  private sessions?: Sessions;

  constructor(private readonly modelBaseUrl: string) {}

  async load() {
    if (this.sessions) return;
    const [melPath, embeddingPath, classifierPath] = await Promise.all([
      cacheModel(this.modelBaseUrl, "melspectrogram.onnx"),
      cacheModel(this.modelBaseUrl, "embedding_model.onnx"),
      cacheModel(this.modelBaseUrl, "luna_ja.onnx")
    ]);
    const [mel, embedding, classifier] = await Promise.all([
      InferenceSession.create(melPath),
      InferenceSession.create(embeddingPath),
      InferenceSession.create(classifierPath)
    ]);
    this.sessions = { mel, embedding, classifier };
  }

  async score(pcm: Int16Array): Promise<number> {
    if (!this.sessions) throw new Error("wake-word model is not loaded");
    if (pcm.length !== SAMPLE_COUNT) throw new Error(`expected ${SAMPLE_COUNT} PCM samples`);

    const audio = new Float32Array(SAMPLE_COUNT);
    for (let index = 0; index < pcm.length; index += 1) {
      audio[index] = pcm[index] / 32768;
    }

    const melResult = await this.sessions.mel.run({
      [this.sessions.mel.inputNames[0]]: new Tensor("float32", audio, [1, SAMPLE_COUNT])
    });
    const melTensor = melResult[this.sessions.mel.outputNames[0]];
    const melData = melTensor.data as Float32Array;
    const timeFrames = melTensor.dims[melTensor.dims.length - 2];
    const normalized = new Float32Array(melData.length);
    for (let index = 0; index < melData.length; index += 1) {
      normalized[index] = melData[index] / 10 + 2;
    }

    const windowCount = Math.max(0, Math.floor((timeFrames - MEL_WINDOW) / MEL_STRIDE) + 1);
    const usedWindows = Math.min(windowCount, TIMESTEPS);
    if (usedWindows === 0) return 0;
    const firstWindow = windowCount - usedWindows;
    const windows = new Float32Array(usedWindows * MEL_WINDOW * MEL_BANDS);
    for (let window = 0; window < usedWindows; window += 1) {
      const sourceFrame = (firstWindow + window) * MEL_STRIDE;
      for (let frame = 0; frame < MEL_WINDOW; frame += 1) {
        const sourceOffset = (sourceFrame + frame) * MEL_BANDS;
        const targetOffset = (window * MEL_WINDOW + frame) * MEL_BANDS;
        windows.set(normalized.subarray(sourceOffset, sourceOffset + MEL_BANDS), targetOffset);
      }
    }

    const embeddingResult = await this.sessions.embedding.run({
      [this.sessions.embedding.inputNames[0]]: new Tensor("float32", windows, [usedWindows, MEL_WINDOW, MEL_BANDS, 1])
    });
    const embeddingData = embeddingResult[this.sessions.embedding.outputNames[0]].data as Float32Array;
    const classifierInput = new Float32Array(TIMESTEPS * EMBEDDING_SIZE);
    classifierInput.set(embeddingData, (TIMESTEPS - usedWindows) * EMBEDDING_SIZE);

    const classifierResult = await this.sessions.classifier.run({
      [this.sessions.classifier.inputNames[0]]: new Tensor("float32", classifierInput, [1, TIMESTEPS, EMBEDDING_SIZE])
    });
    const score = Number(classifierResult[this.sessions.classifier.outputNames[0]].data[0]);
    return Number.isFinite(score) ? score : 0;
  }
}

async function cacheModel(baseUrl: string, name: string): Promise<string> {
  if (!FileSystem.cacheDirectory) throw new Error("wake-word cache directory is unavailable");
  const root = `${FileSystem.cacheDirectory}luna-wakeword/`;
  const localPath = `${root}${name}`;
  await FileSystem.makeDirectoryAsync(root, { intermediates: true });
  const existing = await FileSystem.getInfoAsync(localPath);
  if (!existing.exists) {
    const remote = `${baseUrl.replace(/\/$/, "")}/${name}`;
    const result = await FileSystem.downloadAsync(remote, localPath);
    if (result.status < 200 || result.status >= 300) {
      await FileSystem.deleteAsync(localPath, { idempotent: true });
      throw new Error(`wake-word model download failed: ${result.status}`);
    }
  }
  return localPath;
}
