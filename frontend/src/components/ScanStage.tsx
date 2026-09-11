import { Canvas, useFrame } from '@react-three/fiber';
import { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';

/**
 * The page, and the machine reading it.
 *
 * The subject of this product is a document being parsed by something that
 * never explains itself. So the hero is that document: a sheet with the shape
 * of text on it, and a scan line moving down it. While an analysis is running
 * the scan accelerates and the lines it has passed light up in the signal
 * colour — the reading is made visible, which is the whole point of the app.
 */

const LINE_COUNT = 26;
const PAGE_W = 3.1;
const PAGE_H = 4.2;

type Phase = 'idle' | 'scanning' | 'done';

function Page({ phase }: { phase: Phase }) {
  const group = useRef<THREE.Group>(null);
  const lines = useRef<THREE.InstancedMesh>(null);
  const scanBar = useRef<THREE.Mesh>(null);
  const scanY = useRef(PAGE_H / 2);
  const dummy = useMemo(() => new THREE.Object3D(), []);
  const colorRead = useMemo(() => new THREE.Color('#00C2A8'), []);
  const colorUnread = useMemo(() => new THREE.Color('#39424F'), []);

  // Line geometry: ragged widths and paragraph gaps read as text, not a barcode.
  const layout = useMemo(() => {
    const rows: { y: number; w: number; x: number }[] = [];
    let y = PAGE_H / 2 - 0.42;
    for (let i = 0; i < LINE_COUNT; i++) {
      const isHeading = i === 0 || i === 6 || i === 14 || i === 21;
      const w = isHeading ? 1.15 : 1.5 + Math.random() * 1.05;
      rows.push({ y, w, x: -PAGE_W / 2 + 0.3 + w / 2 });
      y -= isHeading ? 0.24 : 0.135;
      if (isHeading) y -= 0.04;
    }
    return rows;
  }, []);

  useEffect(() => {
    if (phase === 'scanning') scanY.current = PAGE_H / 2;
  }, [phase]);

  useFrame((state, delta) => {
    const t = state.clock.elapsedTime;

    if (group.current) {
      // A slow drift so the page feels held rather than pinned.
      group.current.rotation.y = -0.34 + Math.sin(t * 0.3) * 0.045;
      group.current.rotation.x = 0.06 + Math.cos(t * 0.24) * 0.025;
      group.current.position.y = Math.sin(t * 0.5) * 0.05;
    }

    const speed = phase === 'scanning' ? 2.6 : 0.85;
    scanY.current -= delta * speed;
    if (scanY.current < -PAGE_H / 2) scanY.current = PAGE_H / 2;

    if (scanBar.current) {
      scanBar.current.position.y = scanY.current;
      const mat = scanBar.current.material as THREE.MeshBasicMaterial;
      mat.opacity = phase === 'done' ? 0.12 : phase === 'scanning' ? 0.85 : 0.4;
    }

    if (lines.current) {
      for (let i = 0; i < LINE_COUNT; i++) {
        const row = layout[i];
        dummy.position.set(row.x, row.y, 0.012);
        dummy.scale.set(row.w, 0.045, 1);
        dummy.updateMatrix();
        lines.current.setMatrixAt(i, dummy.matrix);
        // A line is "read" once the scan has passed it.
        const read = phase === 'done' || row.y > scanY.current;
        lines.current.setColorAt(i, read ? colorRead : colorUnread);
      }
      lines.current.instanceMatrix.needsUpdate = true;
      if (lines.current.instanceColor) lines.current.instanceColor.needsUpdate = true;
    }
  });

  return (
    <group ref={group} position={[0, 0, 0]}>
      {/* The sheet */}
      <mesh>
        <planeGeometry args={[PAGE_W, PAGE_H]} />
        <meshBasicMaterial color="#0D1117" />
      </mesh>
      {/* Edge, so the sheet reads as an object rather than a hole */}
      <lineSegments>
        <edgesGeometry args={[new THREE.PlaneGeometry(PAGE_W, PAGE_H)]} />
        <lineBasicMaterial color="#26303D" />
      </lineSegments>

      <instancedMesh ref={lines} args={[undefined, undefined, LINE_COUNT]}>
        <planeGeometry args={[1, 1]} />
        <meshBasicMaterial toneMapped={false} />
      </instancedMesh>

      <mesh ref={scanBar} position={[0, 0, 0.05]}>
        <planeGeometry args={[PAGE_W + 0.5, 0.035]} />
        <meshBasicMaterial color="#00C2A8" transparent opacity={0.4} toneMapped={false} />
      </mesh>
    </group>
  );
}

export function ScanStage({ phase = 'idle' }: { phase?: Phase }) {
  const [enabled, setEnabled] = useState(true);

  useEffect(() => {
    setEnabled(!window.matchMedia('(prefers-reduced-motion: reduce)').matches);
  }, []);

  if (!enabled) return null;

  return (
    <div className="pointer-events-none absolute inset-0" aria-hidden="true">
      <Canvas camera={{ position: [0, 0, 6.4], fov: 42 }} gl={{ alpha: true, antialias: true }} dpr={[1, 1.75]}>
        <Page phase={phase} />
      </Canvas>
    </div>
  );
}
