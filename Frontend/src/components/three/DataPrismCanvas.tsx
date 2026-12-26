import React, { useMemo, useRef } from 'react';
import { Canvas, useFrame } from '@react-three/fiber';
import * as THREE from 'three';

const ArchitecturalSculpture: React.FC = () => {
  const groupRef = useRef<THREE.Group>(null);

  const bars = useMemo(
    () => [
      { pos: [-1.4, -0.35, 0] as [number, number, number], height: 1.2, color: '#4338CA' },
      { pos: [-0.7, 0.05, 0.25] as [number, number, number], height: 2.0, color: '#6366F1' },
      { pos: [0, 0.35, -0.15] as [number, number, number], height: 2.6, color: '#0D9488' },
      { pos: [0.7, -0.1, 0.3] as [number, number, number], height: 1.7, color: '#A78BFA' },
      { pos: [1.4, 0.2, 0] as [number, number, number], height: 2.3, color: '#4338CA' },
    ],
    []
  );

  useFrame((state) => {
    if (!groupRef.current) return;
    const t = state.clock.getElapsedTime();
    groupRef.current.rotation.y = Math.sin(t * 0.28) * 0.22 + state.pointer.x * 0.25;
    groupRef.current.rotation.x = Math.cos(t * 0.2) * 0.06 - state.pointer.y * 0.14;
  });

  return (
    <group ref={groupRef}>
      {bars.map((bar, idx) => (
        <mesh key={idx} position={bar.pos} castShadow receiveShadow>
          <boxGeometry args={[0.42, bar.height, 0.42]} />
          <meshPhysicalMaterial
            color={bar.color}
            roughness={0.22}
            metalness={0.12}
            transmission={0.35}
            thickness={0.6}
            transparent
            opacity={0.86}
          />
        </mesh>
      ))}
      <mesh position={[0, -1.15, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <ringGeometry args={[1.6, 2.25, 48]} />
        <meshBasicMaterial color="#6366F1" transparent opacity={0.14} side={THREE.DoubleSide} />
      </mesh>
    </group>
  );
};

export const DataPrismCanvas: React.FC<{ className?: string }> = ({ className = '' }) => {
  const prefersReduced =
    typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  if (prefersReduced) {
    return null;
  }

  return (
    <div className={className} aria-hidden="true">
      <Canvas
        dpr={[1, 1.5]}
        camera={{ position: [0, 0.4, 5.2], fov: 42 }}
        gl={{ antialias: true, alpha: true }}
      >
        <ambientLight intensity={1.15} />
        <directionalLight position={[4, 6, 4]} intensity={1.6} color="#FFFFFF" />
        <directionalLight position={[-4, -2, 3]} intensity={0.8} color="#A78BFA" />
        <ArchitecturalSculpture />
      </Canvas>
    </div>
  );
};
