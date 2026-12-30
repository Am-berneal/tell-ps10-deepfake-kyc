/**
 * Head pose (yaw/pitch, in degrees) from MediaPipe FaceLandmarker's
 * facial transformation matrix -- the 4x4 matrix MediaPipe computes
 * internally via its own face-geometry solver (a standard replacement for
 * hand-rolled solvePnP against landmark points; same underlying idea
 * challenge_response.py's docstring describes).
 *
 * The 3x3 rotation submatrix is converted to Tait-Bryan (X-Y-Z) Euler
 * angles using the standard decomposition used throughout computer vision
 * (e.g. the same math behind OpenCV's RQDecomp3x3/rotation-to-Euler
 * conversions) -- not something invented for this project.
 *
 * Calibration honesty note: the *formula* here is standard and correct.
 * What has NOT been verified in this sandbox (no camera here) is which
 * sign convention MediaPipe's matrix uses relative to a mirrored webcam
 * preview -- i.e. whether a real user turning their head physically to
 * their own right produces a positive or negative yaw reading here. The
 * mapping below (yaw increases = subject's head turns toward the camera's
 * right) is this project's chosen, documented convention, matched exactly
 * in LiveSession.jsx's "look right" instruction. If a real-camera test
 * shows left/right or up/down swapped, the fix is a one-line sign flip
 * below, not a redesign -- flagged specifically so it isn't mistaken for
 * deeper breakage.
 */
export function yawPitchFromMatrix(matrixData) {
  // matrixData is a flat 16-element column-major array (MediaPipe's
  // Matrix type), so element (row, col) is matrixData[col * 4 + row].
  const m = (row, col) => matrixData[col * 4 + row];

  const r00 = m(0, 0), r10 = m(1, 0), r20 = m(2, 0);
  const r21 = m(2, 1), r22 = m(2, 2);

  const sy = Math.sqrt(r00 * r00 + r10 * r10);
  const singular = sy < 1e-6;

  let pitchRad, yawRad;
  if (!singular) {
    pitchRad = Math.atan2(r21, r22);
    yawRad = Math.atan2(-r20, sy);
  } else {
    pitchRad = Math.atan2(-m(1, 2), m(1, 1));
    yawRad = Math.atan2(-r20, sy);
  }

  return {
    yaw_deg: (yawRad * 180) / Math.PI,
    pitch_deg: (pitchRad * 180) / Math.PI,
  };
}
