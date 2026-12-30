/**
 * Browser-side pitch (F0) tracking via the Web Audio API, feeding
 * voice_authenticity.py's jitter classifier a real f0_contour instead of
 * synthetic data. Uses normalized autocorrelation on the raw time-domain
 * waveform -- a standard, decades-old pitch-detection technique (the same
 * family of method behind Praat's own pitch tracker, and the widely
 * published "autocorrelation pitch detector" pattern used in browser audio
 * demos), not something invented for this project. A real deployment
 * would likely prefer YIN or a dedicated pitch-tracking library for
 * robustness; this is the lightweight version that needs no extra
 * dependency, consistent with how the backend module itself is built.
 *
 * Frames below an energy threshold are treated as unvoiced/silence and
 * simply not pushed -- compute_jitter_percent() already expects the
 * caller to have excluded those, per its own docstring.
 */

const MIN_HZ = 70; // below typical adult male fundamental
const MAX_HZ = 400; // above typical adult female fundamental, with headroom
const RMS_SILENCE_THRESHOLD = 0.01;

function autocorrelatePitch(buffer, sampleRate) {
  const n = buffer.length;

  let rms = 0;
  for (let i = 0; i < n; i++) rms += buffer[i] * buffer[i];
  rms = Math.sqrt(rms / n);
  if (rms < RMS_SILENCE_THRESHOLD) return null; // treated as unvoiced/silent

  const minLag = Math.floor(sampleRate / MAX_HZ);
  const maxLag = Math.floor(sampleRate / MIN_HZ);

  let bestLag = -1;
  let bestCorrelation = 0;
  for (let lag = minLag; lag <= maxLag && lag < n; lag++) {
    let sum = 0;
    for (let i = 0; i < n - lag; i++) {
      sum += buffer[i] * buffer[i + lag];
    }
    // Normalize so correlations at different lags are comparable.
    const normalized = sum / (n - lag);
    if (normalized > bestCorrelation) {
      bestCorrelation = normalized;
      bestLag = lag;
    }
  }

  // A flat/noisy buffer won't produce a clear periodicity peak -- treat
  // as unvoiced rather than reporting a low-confidence guess as fact.
  if (bestLag <= 0 || bestCorrelation < rms * rms * 0.3) return null;

  return sampleRate / bestLag;
}

/**
 * Records from `stream` (must contain an audio track) for `durationMs`,
 * sampling pitch roughly every `intervalMs`. Returns the collected
 * f0_contour (voiced frames only -- unvoiced ticks are simply skipped,
 * not recorded as 0, matching compute_jitter_percent()'s expectations).
 */
export function trackPitch(stream, { durationMs = 3000, intervalMs = 40 } = {}) {
  const audioTracks = stream.getAudioTracks();
  if (audioTracks.length === 0) {
    return Promise.resolve([]); // no mic track; backend records this as "no telemetry"
  }

  const AudioCtx = window.AudioContext || window.webkitAudioContext;
  const ctx = new AudioCtx();
  const source = ctx.createMediaStreamSource(stream);
  const analyser = ctx.createAnalyser();
  analyser.fftSize = 2048;
  source.connect(analyser);

  const buffer = new Float32Array(analyser.fftSize);
  const contour = [];

  return new Promise((resolve) => {
    const start = performance.now();
    const tick = () => {
      analyser.getFloatTimeDomainData(buffer);
      const f0 = autocorrelatePitch(buffer, ctx.sampleRate);
      if (f0 !== null) contour.push(f0);

      if (performance.now() - start < durationMs) {
        setTimeout(tick, intervalMs);
      } else {
        source.disconnect();
        ctx.close();
        resolve(contour);
      }
    };
    tick();
  });
}
