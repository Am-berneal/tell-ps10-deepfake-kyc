/**
 * Eye Aspect Ratio (EAR) from MediaPipe face-landmark output, implementing
 * the exact formula from Soukupová & Čech, "Real-Time Eye Blink Detection
 * using Facial Landmarks" (2016) -- the same formula face_liveness.py's
 * backend classifier is built around. This file's only job is turning raw
 * landmark points into the EAR numbers the backend already knows how to
 * read; the blink-counting logic itself stays in Python, not duplicated
 * here, so there is exactly one place that decision logic lives.
 *
 * Landmark indices below are MediaPipe's standard 468-point face mesh
 * topology (the index numbering is fixed across MediaPipe's models, not
 * something this project chose), each eye's six points in the same
 * p1..p6 order the paper uses: outer corner, upper-outer, upper-inner,
 * inner corner, lower-inner, lower-outer.
 */

const LEFT_EYE = [362, 385, 387, 263, 373, 380];
const RIGHT_EYE = [33, 160, 158, 133, 153, 144];

function dist(a, b) {
  const dx = a.x - b.x;
  const dy = a.y - b.y;
  return Math.sqrt(dx * dx + dy * dy);
}

function singleEyeEAR(landmarks, indices) {
  const [p1, p2, p3, p4, p5, p6] = indices.map((i) => landmarks[i]);
  const vertical = dist(p2, p6) + dist(p3, p5);
  const horizontal = 2 * dist(p1, p4);
  if (horizontal === 0) return 0;
  return vertical / horizontal;
}

/**
 * EAR is a ratio of distances, so it stays meaningful whether the input
 * landmarks are in MediaPipe's normalized [0,1] image coordinates or in
 * pixels -- scale cancels out. That's why EAR_BLINK_THRESHOLD (0.21,
 * carried over unchanged from the backend module, per the original
 * paper's reported working range) is expected to transfer reasonably
 * well without needing its own camera-specific recalibration, unlike
 * capture_integrity's jitter threshold. This has not been empirically
 * confirmed against a real face in this sandbox (no camera here) --
 * stated plainly, same as every other real-camera gap in this project.
 */
export function computeEAR(landmarks) {
  const left = singleEyeEAR(landmarks, LEFT_EYE);
  const right = singleEyeEAR(landmarks, RIGHT_EYE);
  return (left + right) / 2;
}
