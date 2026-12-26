import { useEffect, useRef, useState } from "react";
import {
  Shuffle,
  SkipBack,
  SkipForward,
  Pause,
  Play,
  Repeat,
  Volume2,
  VolumeX,
  Music2,
} from "lucide-react";
import { time, type Track } from "./studio";
import { useI18n } from "./i18n";

export function Art({ track }: { track?: Track }) {
  return track?.art ? (
    <img className="thumb" src={track.art} alt="" />
  ) : (
    <span className="thumb">
      <Music2 size={20} />
    </span>
  );
}
export function Player({
  tracks,
  track,
  playing,
  setPlaying,
  select,
  resolvePreview,
}: {
  tracks: Track[];
  track?: Track;
  playing: boolean;
  setPlaying: (v: boolean) => void;
  select: (id: string) => void;
  /** Optional: resolve audio for imported ready-AWC tracks (no audio bytes stored in the browser). */
  resolvePreview?: (track: Track) => Promise<Blob | null>;
}) {
  const { t } = useI18n();
  const audio = useRef<HTMLAudioElement>(null),
    [pos, seek] = useState(0),
    [volume, volumeTo] = useState(Number(localStorage.sixVolume ?? 0.7)),
    [mute, muted] = useState(false),
    [shuffle, mix] = useState(false),
    [loop, repeat] = useState(false),
    [error, fail] = useState(false);
  const [peaks, setPeaks] = useState<number[]>([]);
  const [loadedId, setLoadedId] = useState("");
  const length = track?.seconds || 0;
  function step(dir: number) {
    if (!track) return;
    const i = tracks.indexOf(track);
    const n =
      shuffle && tracks.length > 1
        ? 1 + Math.floor(Math.random() * (tracks.length - 1))
        : dir;
    select(tracks[(i + n + tracks.length) % tracks.length].id);
    audio.current!.currentTime = 0;
    setPlaying(true);
  }
  useEffect(() => {
    const a = audio.current!;
    seek(0);
    fail(false);
    setPeaks([]);
    setLoadedId("");
    let cancel = false;
    let objectUrl: string | null = null;
    if (!track) {
      a.removeAttribute("src");
      a.load();
      return;
    }
    const current = track;
    const decodePeaks = (src: string, sizeBytes: number, seconds: number) => {
      if (!(sizeBytes < 16000000 && seconds < 420)) return;
      fetch(src)
        .then((r) => r.arrayBuffer())
        .then((b) => new OfflineAudioContext(1, 1, 10000).decodeAudioData(b))
        .then((buffer) => {
          if (cancel) return;
          const data = buffer.getChannelData(0);
          const values = Array.from({ length: 156 }, (_, i) => {
            let sum = 0;
            for (let j = 0; j < 150; j++)
              sum += Math.abs(
                data[Math.floor((data.length * (i + j / 150)) / 156)],
              );
            return sum;
          });
          const max = Math.max(...values, 1);
          setPeaks(values.map((x) => x / max));
        })
        .catch(() => {});
    };
    const applyBlob = (blob: Blob) => {
      objectUrl = URL.createObjectURL(blob);
      a.src = objectUrl;
      setLoadedId(current.id);
      decodePeaks(objectUrl, blob.size, current.seconds);
    };
    const file = current.file;
    if (file instanceof Blob) {
      applyBlob(file);
    } else if (typeof file === "string" && file) {
      a.src = file;
      setLoadedId(current.id);
      decodePeaks(file, current.size, current.seconds);
    } else if (current.awcRef && resolvePreview) {
      resolvePreview(current)
        .then((blob) => {
          if (cancel) return;
          if (!blob) {
            fail(true);
            setPlaying(false);
            return;
          }
          applyBlob(blob);
        })
        .catch(() => {
          if (cancel) return;
          fail(true);
          setPlaying(false);
        });
    } else if (current.awcRef) {
      fail(true);
    } else {
      a.removeAttribute("src");
      a.load();
    }
    return () => {
      cancel = true;
      a.pause();
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [track?.id]);
  useEffect(() => {
    const a = audio.current!;
    if (playing && track && loadedId === track.id) {
      fail(false);
      a.play().catch((e) => {
        if (e.name !== "AbortError") {
          fail(true);
          setPlaying(false);
        }
      });
    } else a.pause();
  }, [playing, track?.id, loadedId]);
  useEffect(() => {
    audio.current!.volume = mute ? 0 : volume;
    localStorage.sixVolume = String(volume);
  }, [volume, mute]);
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (
        e.code === "Space" &&
        track &&
        document.activeElement === document.body &&
        !document.querySelector("dialog")
      ) {
        e.preventDefault();
        setPlaying(!playing);
      }
    }
    window.addEventListener("keydown", key);
    return () => window.removeEventListener("keydown", key);
  }, [track, playing]);
  return (
    <footer>
      <audio
        ref={audio}
        preload="metadata"
        loop={loop}
        onTimeUpdate={(e) => seek(e.currentTarget.currentTime)}
        onEnded={() => step(1)}
      />
      <div className="now">
        <Art track={track} />
        <div>
          <strong>{track?.title || t("player.noTrack")}</strong>
          <small>
            {error
              ? t("player.error")
              : track?.artist || t("player.addMusic")}
          </small>
        </div>
      </div>
      <div className="transport">
        <button
          title={t("player.shuffle")}
          className={shuffle ? "on" : ""}
          onClick={() => mix(!shuffle)}
        >
          <Shuffle size={17} />
        </button>
        <button title={t("player.prev")} disabled={!track} onClick={() => step(-1)}>
          <SkipBack size={21} fill="currentColor" />
        </button>
        <button
          className="play"
          title={playing ? t("player.pause") : t("player.play")}
          disabled={!track}
          onClick={() => setPlaying(!playing)}
        >
          {playing ? (
            <Pause fill="currentColor" />
          ) : (
            <Play size={22} fill="currentColor" />
          )}
        </button>
        <button title={t("player.next")} disabled={!track} onClick={() => step(1)}>
          <SkipForward size={21} fill="currentColor" />
        </button>
        <button
          title={t("player.repeat")}
          className={loop ? "on" : ""}
          onClick={() => repeat(!loop)}
        >
          <Repeat size={17} />
        </button>
      </div>
      <div className="progress">
        <span>{time(pos)}</span>
        <div className="wave">
          {Array.from({ length: 156 }, (_, i) => (
            <i
              key={i}
              style={{
                height: `${track ? 10 + (peaks[i] ?? 0.4) * (0.38 + Math.abs(Math.sin(i * 77)) * 0.63) * 90 : 6}%`,
                backgroundColor:
                  i / 156 < pos / length ? "var(--pink)" : undefined,
              }}
            />
          ))}
          <input
            aria-label={t("player.position")}
            type="range"
            min="0"
            max={length}
            step="0.1"
            value={pos}
            onChange={(e) => {
              audio.current!.currentTime = +e.target.value;
              seek(+e.target.value);
            }}
          />
        </div>
        <span>{time(length)}</span>
      </div>
      <div className="volume">
        <button
          title={mute ? t("player.unmute") : t("player.mute")}
          onClick={() => muted(!mute)}
        >
          {mute || volume === 0 ? <VolumeX /> : <Volume2 />}
        </button>
        <input
          aria-label={t("player.volume")}
          type="range"
          min="0"
          max="1"
          step="0.01"
          value={mute ? 0 : volume}
          style={{
            background: `linear-gradient(to right,var(--cyan) ${mute ? 0 : volume * 100}%,#393c49 0)`,
          }}
          onChange={(e) => {
            volumeTo(+e.target.value);
            muted(false);
          }}
        />
      </div>
    </footer>
  );
}
