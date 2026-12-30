import { useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";

/**
 * Deliberately restrained Three.js element: a thin wireframe torus that
 * rotates slowly and pulses, color-coded by the current pillar state. This
 * sits around the camera frame, not instead of the Stitch design's
 * pulsing-ring cue -- it extends the exact motion spec Stitch wrote
 * (3000ms ease-in-out breathing) into a 3D equivalent, rather than
 * replacing the "calm, instrument-grade" visual language with something
 * busier. intensity (0..1) maps to how fast/bright it pulses; color maps
 * to decision state.
 */
function Torus({ color, intensity }) {
  const meshRef = useRef();
  useFrame((state) => {
    const t = state.clock.getElapsedTime();
    if (!meshRef.current) return;
    meshRef.current.rotation.x = t * 0.15;
    meshRef.current.rotation.y = t * 0.1;
    const pulse = 1 + Math.sin(t * (0.6 + intensity * 1.4)) * 0.04;
    meshRef.current.scale.setScalar(pulse);
  });
  return (
    <mesh ref={meshRef}>
      <torusGeometry args={[1.35, 0.012, 16, 100]} />
      <meshBasicMaterial color={color} wireframe transparent opacity={0.55} />
    </mesh>
  );
}

export default function SignalRing({ color = "#38E8E0", intensity = 0.2 }) {
  return (
    <Canvas
      className="!absolute inset-0 pointer-events-none"
      camera={{ position: [0, 0, 3.1], fov: 40 }}
      gl={{ alpha: true, antialias: true }}
    >
      <Torus color={color} intensity={intensity} />
    </Canvas>
  );
}
