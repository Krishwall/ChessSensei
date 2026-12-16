import { useEffect, useRef, useState } from 'react';
import * as THREE from 'three';
import { Sparkles, Shuffle } from 'lucide-react';

interface PlayfulChess3DProps {
  isPasswordFocused?: boolean;
  isSubmitting?: boolean;
}

interface PieceMetadata {
  id: string;
  name: string;
  quip: string;
  basePos: THREE.Vector3;
  baseColor: number;
  bounceVelocity: number;
  bounceOffset: number;
  spinBoost: number;
  phase: number;
}

interface TileMetadata {
  row: number;
  col: number;
  baseY: number;
  ripple: number;
}

const PIECE_QUIPS: Record<string, { name: string; quip: string }> = {
  king: {
    name: 'King',
    quip: 'Castle early! I sleep better behind three pawns.',
  },
  queen: {
    name: 'Queen',
    quip: 'Spot every tactic—your Coach checks all my big swings.',
  },
  knight: {
    name: 'Knight',
    quip: 'Boing! Even forks you missed look obvious in replay.',
  },
  rook: {
    name: 'Rook',
    quip: 'Open files win endgames. Ready when you are!',
  },
  pawn: {
    name: 'Pawn',
    quip: 'Small steps, big promotions. Let us review a game!',
  },
};

function createLathePiece(
  points: Array<[number, number]>,
  material: THREE.Material
): THREE.Mesh {
  const vec2s = points.map(([x, y]) => new THREE.Vector2(x, y));
  const geo = new THREE.LatheGeometry(vec2s, 28);
  const mesh = new THREE.Mesh(geo, material);
  mesh.castShadow = true;
  mesh.receiveShadow = true;
  return mesh;
}

function buildKing(material: THREE.Material, accentMat: THREE.Material): THREE.Group {
  const g = new THREE.Group();
  const body = createLathePiece(
    [
      [0, 0],
      [0.34, 0],
      [0.34, 0.08],
      [0.26, 0.16],
      [0.16, 0.42],
      [0.21, 0.72],
      [0.25, 0.85],
      [0.18, 0.92],
      [0.22, 1.05],
      [0, 1.08],
    ],
    material
  );
  g.add(body);

  const collar = new THREE.Mesh(new THREE.TorusGeometry(0.2, 0.035, 12, 24), accentMat);
  collar.rotation.x = Math.PI / 2;
  collar.position.y = 0.76;
  g.add(collar);

  const vCross = new THREE.Mesh(new THREE.BoxGeometry(0.07, 0.26, 0.07), accentMat);
  vCross.position.y = 1.2;
  vCross.castShadow = true;
  g.add(vCross);

  const hCross = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.07, 0.07), accentMat);
  hCross.position.y = 1.23;
  hCross.castShadow = true;
  g.add(hCross);

  return g;
}

function buildQueen(material: THREE.Material, accentMat: THREE.Material): THREE.Group {
  const g = new THREE.Group();
  const body = createLathePiece(
    [
      [0, 0],
      [0.33, 0],
      [0.33, 0.08],
      [0.24, 0.16],
      [0.14, 0.45],
      [0.22, 0.78],
      [0.25, 0.92],
      [0.14, 0.96],
      [0, 0.96],
    ],
    material
  );
  g.add(body);

  for (let i = 0; i < 6; i++) {
    const angle = (i / 6) * Math.PI * 2;
    const pearl = new THREE.Mesh(new THREE.SphereGeometry(0.055, 12, 12), accentMat);
    pearl.position.set(Math.cos(angle) * 0.21, 1.0, Math.sin(angle) * 0.21);
    pearl.castShadow = true;
    g.add(pearl);
  }

  const orb = new THREE.Mesh(new THREE.SphereGeometry(0.09, 16, 16), accentMat);
  orb.position.y = 1.08;
  orb.castShadow = true;
  g.add(orb);

  return g;
}

function buildKnight(material: THREE.Material, eyeMat: THREE.Material): THREE.Group {
  const g = new THREE.Group();
  const base = createLathePiece(
    [
      [0, 0],
      [0.32, 0],
      [0.32, 0.08],
      [0.25, 0.18],
      [0.2, 0.28],
      [0, 0.28],
    ],
    material
  );
  g.add(base);

  const shape = new THREE.Shape();
  shape.moveTo(-0.18, 0);
  shape.lineTo(0.18, 0);
  shape.quadraticCurveTo(0.22, 0.25, 0.12, 0.46);
  shape.lineTo(0.24, 0.56);
  shape.quadraticCurveTo(0.28, 0.65, 0.12, 0.72);
  shape.lineTo(0.06, 0.85);
  shape.lineTo(-0.04, 0.76);
  shape.quadraticCurveTo(-0.22, 0.68, -0.22, 0.4);
  shape.quadraticCurveTo(-0.22, 0.18, -0.18, 0);

  const headGeo = new THREE.ExtrudeGeometry(shape, {
    depth: 0.18,
    bevelEnabled: true,
    bevelThickness: 0.04,
    bevelSize: 0.035,
    bevelSegments: 4,
  });
  headGeo.translate(0, 0, -0.09);

  const head = new THREE.Mesh(headGeo, material);
  head.position.y = 0.25;
  head.castShadow = true;
  head.receiveShadow = true;
  g.add(head);

  const eyeL = new THREE.Mesh(new THREE.SphereGeometry(0.032, 10, 10), eyeMat);
  eyeL.position.set(0.08, 0.85, 0.11);
  g.add(eyeL);

  const eyeR = eyeL.clone();
  eyeR.position.z = -0.11;
  g.add(eyeR);

  return g;
}

function buildRook(material: THREE.Material, accentMat: THREE.Material): THREE.Group {
  const g = new THREE.Group();
  const body = createLathePiece(
    [
      [0, 0],
      [0.31, 0],
      [0.31, 0.08],
      [0.24, 0.16],
      [0.19, 0.55],
      [0.24, 0.68],
      [0.24, 0.82],
      [0, 0.82],
    ],
    material
  );
  g.add(body);

  for (let i = 0; i < 4; i++) {
    const angle = (i / 4) * Math.PI * 2 + Math.PI / 4;
    const merlon = new THREE.Mesh(new THREE.BoxGeometry(0.11, 0.12, 0.11), accentMat);
    merlon.position.set(Math.cos(angle) * 0.16, 0.88, Math.sin(angle) * 0.16);
    merlon.castShadow = true;
    g.add(merlon);
  }

  return g;
}

function buildPawn(material: THREE.Material): THREE.Group {
  const g = new THREE.Group();
  const body = createLathePiece(
    [
      [0, 0],
      [0.26, 0],
      [0.26, 0.07],
      [0.19, 0.15],
      [0.11, 0.42],
      [0.16, 0.5],
      [0.09, 0.54],
      [0, 0.54],
    ],
    material
  );
  g.add(body);

  const head = new THREE.Mesh(new THREE.SphereGeometry(0.145, 20, 20), material);
  head.position.y = 0.68;
  head.castShadow = true;
  head.receiveShadow = true;
  g.add(head);

  return g;
}

export default function PlayfulChess3D({
  isPasswordFocused = false,
  isSubmitting = false,
}: PlayfulChess3DProps) {
  const mountRef = useRef<HTMLDivElement | null>(null);
  const passwordFocusedRef = useRef(isPasswordFocused);
  const submittingRef = useRef(isSubmitting);
  const shuffleTriggerRef = useRef<(() => void) | null>(null);

  const [webglSupported] = useState(() => {
    try {
      const canvas = document.createElement('canvas');
      return Boolean(
        window.WebGLRenderingContext &&
          (canvas.getContext('webgl2') || canvas.getContext('webgl'))
      );
    } catch {
      return false;
    }
  });
  const [activeQuip, setActiveQuip] = useState<{
    name: string;
    quip: string;
  }>({
    name: 'Sensei Tip',
    quip: 'Click or hover any 3D piece to play!',
  });

  useEffect(() => {
    passwordFocusedRef.current = isPasswordFocused;
  }, [isPasswordFocused]);

  useEffect(() => {
    submittingRef.current = isSubmitting;
  }, [isSubmitting]);

  useEffect(() => {
    if (!webglSupported) return;
    const container = mountRef.current;
    if (!container) return;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({
        antialias: true,
        alpha: true,
        powerPreference: 'high-performance',
      });
    } catch {
      return;
    }

    const width = container.clientWidth || 520;
    const height = container.clientHeight || 520;

    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(width, height);
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.15;

    container.appendChild(renderer.domElement);

    const scene = new THREE.Scene();

    const camera = new THREE.PerspectiveCamera(38, width / height, 0.1, 100);
    camera.position.set(0, 4.3, 6.2);
    camera.lookAt(0, 0.35, 0);

    // Lighting
    const ambient = new THREE.AmbientLight(0xdbeafe, 0.8);
    scene.add(ambient);

    const keyLight = new THREE.DirectionalLight(0xfff5e4, 2.1);
    keyLight.position.set(4.5, 7.5, 4.5);
    keyLight.castShadow = true;
    keyLight.shadow.mapSize.width = 1024;
    keyLight.shadow.mapSize.height = 1024;
    keyLight.shadow.camera.near = 1;
    keyLight.shadow.camera.far = 20;
    const d = 3.5;
    keyLight.shadow.camera.left = -d;
    keyLight.shadow.camera.right = d;
    keyLight.shadow.camera.top = d;
    keyLight.shadow.camera.bottom = -d;
    scene.add(keyLight);

    const emeraldRim = new THREE.PointLight(0x10b981, 3.2, 12);
    emeraldRim.position.set(-3.5, 2.2, -2.5);
    scene.add(emeraldRim);

    const amberRim = new THREE.PointLight(0xf59e0b, 2.4, 12);
    amberRim.position.set(3.5, 1.8, 2.6);
    scene.add(amberRim);

    // Root stage group for parallax tilt
    const stageGroup = new THREE.Group();
    scene.add(stageGroup);

    // Board base plinth
    const plinthGeo = new THREE.BoxGeometry(4.45, 0.36, 4.45);
    const plinthMat = new THREE.MeshStandardMaterial({
      color: 0x181f2e,
      roughness: 0.35,
      metalness: 0.4,
    });
    const plinth = new THREE.Mesh(plinthGeo, plinthMat);
    plinth.position.y = -0.22;
    plinth.receiveShadow = true;
    plinth.castShadow = true;
    stageGroup.add(plinth);

    // Glowing emerald trim under board
    const trimGeo = new THREE.BoxGeometry(4.54, 0.06, 4.54);
    const trimMat = new THREE.MeshStandardMaterial({
      color: 0x10b981,
      emissive: 0x10b981,
      emissiveIntensity: 0.75,
      roughness: 0.25,
    });
    const trim = new THREE.Mesh(trimGeo, trimMat);
    trim.position.y = -0.37;
    stageGroup.add(trim);

    // 4x4 Interactive Checkered Tiles
    const tiles: THREE.Mesh[] = [];
    const tileSize = 1.0;
    const lightTileMat = new THREE.MeshStandardMaterial({
      color: 0xf1dec1,
      roughness: 0.42,
      metalness: 0.08,
    });
    const darkTileMat = new THREE.MeshStandardMaterial({
      color: 0x2c364c,
      roughness: 0.38,
      metalness: 0.18,
    });

    for (let row = 0; row < 4; row++) {
      for (let col = 0; col < 4; col++) {
        const isLight = (row + col) % 2 === 0;
        const tileGeo = new THREE.BoxGeometry(0.96, 0.12, 0.96);
        const tile = new THREE.Mesh(
          tileGeo,
          (isLight ? lightTileMat : darkTileMat).clone()
        );
        const x = (col - 1.5) * tileSize;
        const z = (row - 1.5) * tileSize;
        tile.position.set(x, 0, z);
        tile.receiveShadow = true;
        tile.userData = {
          type: 'tile',
          row,
          col,
          baseY: 0,
          ripple: 0,
        } satisfies TileMetadata & { type: string };
        stageGroup.add(tile);
        tiles.push(tile);
      }
    }

    // Playful Materials
    const goldMat = new THREE.MeshStandardMaterial({
      color: 0xfbbf24,
      roughness: 0.22,
      metalness: 0.55,
    });
    const emeraldMat = new THREE.MeshStandardMaterial({
      color: 0x10b981,
      roughness: 0.2,
      metalness: 0.3,
    });
    const skyMat = new THREE.MeshStandardMaterial({
      color: 0x38bdf8,
      roughness: 0.22,
      metalness: 0.3,
    });
    const coralMat = new THREE.MeshStandardMaterial({
      color: 0xfb7185,
      roughness: 0.26,
      metalness: 0.22,
    });
    const ivoryMat = new THREE.MeshStandardMaterial({
      color: 0xf8fafc,
      roughness: 0.2,
      metalness: 0.1,
    });
    const accentGoldMat = new THREE.MeshStandardMaterial({
      color: 0xfef08a,
      roughness: 0.2,
      metalness: 0.7,
    });
    const eyeMat = new THREE.MeshStandardMaterial({
      color: 0x0f172a,
      roughness: 0.1,
    });

    const pieceSpecs: Array<{
      id: string;
      pos: [number, number, number];
      group: THREE.Group;
      color: number;
    }> = [
      {
        id: 'king',
        pos: [-0.5, 0.06, -0.5],
        group: buildKing(goldMat, accentGoldMat),
        color: 0xfbbf24,
      },
      {
        id: 'queen',
        pos: [0.5, 0.06, -0.5],
        group: buildQueen(emeraldMat, accentGoldMat),
        color: 0x10b981,
      },
      {
        id: 'knight',
        pos: [-1.5, 0.06, 0.5],
        group: buildKnight(skyMat, eyeMat),
        color: 0x38bdf8,
      },
      {
        id: 'rook',
        pos: [1.5, 0.06, 0.5],
        group: buildRook(coralMat, accentGoldMat),
        color: 0xfb7185,
      },
      {
        id: 'pawn',
        pos: [0.5, 0.06, 1.5],
        group: buildPawn(ivoryMat),
        color: 0xf8fafc,
      },
    ];

    const pieces: THREE.Group[] = [];
    const hitTargets: THREE.Object3D[] = [];

    pieceSpecs.forEach((spec, idx) => {
      const group = spec.group;
      group.position.set(spec.pos[0], spec.pos[1], spec.pos[2]);
      const meta: PieceMetadata = {
        id: spec.id,
        name: PIECE_QUIPS[spec.id].name,
        quip: PIECE_QUIPS[spec.id].quip,
        basePos: new THREE.Vector3(...spec.pos),
        baseColor: spec.color,
        bounceVelocity: 0,
        bounceOffset: 0,
        spinBoost: 0,
        phase: idx * 1.25,
      };
      group.userData = { type: 'piece', meta };
      group.traverse((child) => {
        child.userData.pieceRoot = group;
        hitTargets.push(child);
      });
      stageGroup.add(group);
      pieces.push(group);
    });

    // Floating ambient sparkles
    const orbGroup = new THREE.Group();
    const orbGeo = new THREE.OctahedronGeometry(0.08, 0);
    const orbColors = [0x10b981, 0xf59e0b, 0x38bdf8, 0xfb7185];
    const orbs: Array<{ mesh: THREE.Mesh; radius: number; speed: number; y: number; offset: number }> = [];
    for (let i = 0; i < 10; i++) {
      const orbMat = new THREE.MeshStandardMaterial({
        color: orbColors[i % orbColors.length],
        emissive: orbColors[i % orbColors.length],
        emissiveIntensity: 0.65,
        roughness: 0.2,
      });
      const mesh = new THREE.Mesh(orbGeo, orbMat);
      const radius = 2.6 + (i % 3) * 0.45;
      const y = 0.6 + (i % 4) * 0.45;
      const speed = 0.28 + (i % 3) * 0.14;
      const offset = (i / 10) * Math.PI * 2;
      orbGroup.add(mesh);
      orbs.push({ mesh, radius, speed, y, offset });
    }
    stageGroup.add(orbGroup);

    // Interaction state
    const raycaster = new THREE.Raycaster();
    const pointer = new THREE.Vector2(99, 99);
    const targetTilt = { x: 0, y: 0 };
    let hoveredPiece: THREE.Group | null = null;

    const triggerBounce = (piece: THREE.Group, showQuip = true) => {
      const meta = piece.userData.meta as PieceMetadata;
      meta.bounceVelocity = 0.18;
      meta.spinBoost = 0.28;
      if (showQuip) {
        setActiveQuip({ name: meta.name, quip: meta.quip });
      }
    };

    shuffleTriggerRef.current = () => {
      pieces.forEach((p, idx) => {
        setTimeout(() => triggerBounce(p, idx === 0), idx * 70);
      });
      tiles.forEach((t, idx) => {
        (t.userData as TileMetadata).ripple = 0.35 + (idx % 4) * 0.06;
      });
      setActiveQuip({
        name: 'Board Bounce',
        quip: 'All pieces warmed up and ready for tactics!',
      });
    };

    const updatePointer = (clientX: number, clientY: number) => {
      const rect = renderer.domElement.getBoundingClientRect();
      const nx = ((clientX - rect.left) / rect.width) * 2 - 1;
      const ny = -((clientY - rect.top) / rect.height) * 2 + 1;
      pointer.set(nx, ny);
      targetTilt.y = nx * 0.28;
      targetTilt.x = -ny * 0.14;
    };

    const onPointerMove = (e: PointerEvent) => {
      updatePointer(e.clientX, e.clientY);
    };

    const onPointerLeave = () => {
      pointer.set(99, 99);
      targetTilt.x = 0;
      targetTilt.y = 0;
      hoveredPiece = null;
      renderer.domElement.style.cursor = 'grab';
    };

    const onClick = (e: MouseEvent) => {
      updatePointer(e.clientX, e.clientY);
      raycaster.setFromCamera(pointer, camera);

      const pieceHits = raycaster.intersectObjects(hitTargets, false);
      if (pieceHits.length > 0) {
        const root = pieceHits[0].object.userData.pieceRoot as THREE.Group | undefined;
        if (root) {
          triggerBounce(root, true);
          return;
        }
      }

      const tileHits = raycaster.intersectObjects(tiles, false);
      if (tileHits.length > 0) {
        const hitTile = tileHits[0].object.userData as TileMetadata;
        tiles.forEach((tile) => {
          const td = tile.userData as TileMetadata;
          const dist = Math.hypot(td.row - hitTile.row, td.col - hitTile.col);
          td.ripple = Math.max(td.ripple, Math.max(0.05, 0.32 - dist * 0.07));
        });
      }
    };

    renderer.domElement.style.cursor = 'grab';
    renderer.domElement.addEventListener('pointermove', onPointerMove);
    renderer.domElement.addEventListener('pointerleave', onPointerLeave);
    renderer.domElement.addEventListener('click', onClick);

    const resizeObserver = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const w = entry.contentRect.width;
        const h = entry.contentRect.height;
        if (w > 0 && h > 0) {
          camera.aspect = w / h;
          camera.updateProjectionMatrix();
          renderer.setSize(w, h);
        }
      }
    });
    resizeObserver.observe(container);

    let animId = 0;
    const clock = new THREE.Clock();

    const animate = () => {
      animId = requestAnimationFrame(animate);
      const t = clock.getElapsedTime();

      // Hover detection
      if (pointer.x <= 1 && pointer.x >= -1) {
        raycaster.setFromCamera(pointer, camera);
        const hits = raycaster.intersectObjects(hitTargets, false);
        hoveredPiece = hits.length > 0
          ? ((hits[0].object.userData.pieceRoot as THREE.Group) ?? null)
          : null;
        renderer.domElement.style.cursor = hoveredPiece ? 'pointer' : 'grab';
      }

      // Smooth board parallax
      stageGroup.rotation.y += (targetTilt.y + Math.sin(t * 0.35) * 0.08 - stageGroup.rotation.y) * 0.07;
      stageGroup.rotation.x += (targetTilt.x + 0.06 - stageGroup.rotation.x) * 0.07;

      // Animate tiles ripple
      for (const tile of tiles) {
        const td = tile.userData as TileMetadata;
        if (td.ripple > 0.001) {
          td.ripple *= 0.91;
          tile.position.y = td.baseY + Math.sin(t * 14 + td.row + td.col) * td.ripple * 0.25;
        } else {
          tile.position.y += (td.baseY - tile.position.y) * 0.15;
        }
      }

      // Animate pieces
      const shyMode = passwordFocusedRef.current;
      const celebrating = submittingRef.current;

      for (const piece of pieces) {
        const meta = piece.userData.meta as PieceMetadata;
        const isHovered = hoveredPiece === piece;

        if (meta.bounceOffset > 0 || meta.bounceVelocity !== 0) {
          meta.bounceOffset += meta.bounceVelocity;
          meta.bounceVelocity -= 0.012;
          if (meta.bounceOffset <= 0) {
            meta.bounceOffset = 0;
            meta.bounceVelocity = 0;
          }
        }

        const idleBob = Math.sin(t * 2.1 + meta.phase) * 0.045;
        const hoverLift = isHovered ? 0.26 : 0;
        const celebrationHop = celebrating ? Math.abs(Math.sin(t * 8 + meta.phase)) * 0.28 : 0;

        const targetY = meta.basePos.y + idleBob + hoverLift + meta.bounceOffset + celebrationHop;
        piece.position.y += (targetY - piece.position.y) * 0.2;

        // Spin & shy mode rotation
        if (meta.spinBoost > 0.002) {
          piece.rotation.y += meta.spinBoost;
          meta.spinBoost *= 0.92;
        } else if (shyMode) {
          piece.rotation.y += (Math.PI - piece.rotation.y) * 0.1;
        } else if (isHovered) {
          piece.rotation.y += 0.035;
        } else {
          const gentleYaw = Math.sin(t * 0.9 + meta.phase) * 0.18;
          piece.rotation.y += (gentleYaw - piece.rotation.y) * 0.05;
        }

        const targetTiltX = shyMode ? -0.18 : isHovered ? 0.08 : 0;
        piece.rotation.x += (targetTiltX - piece.rotation.x) * 0.12;

        const targetScale = isHovered ? 1.1 : 1.0;
        piece.scale.lerp(new THREE.Vector3(targetScale, targetScale, targetScale), 0.14);
      }

      // Orbiting sparkles
      for (const orb of orbs) {
        const angle = t * orb.speed + orb.offset;
        orb.mesh.position.set(
          Math.cos(angle) * orb.radius,
          orb.y + Math.sin(t * 1.8 + orb.offset) * 0.18,
          Math.sin(angle) * orb.radius
        );
        orb.mesh.rotation.x = t * 0.9;
        orb.mesh.rotation.y = t * 1.1;
      }

      renderer.render(scene, camera);
    };

    animate();

    return () => {
      cancelAnimationFrame(animId);
      resizeObserver.disconnect();
      renderer.domElement.removeEventListener('pointermove', onPointerMove);
      renderer.domElement.removeEventListener('pointerleave', onPointerLeave);
      renderer.domElement.removeEventListener('click', onClick);
      renderer.dispose();
      if (renderer.domElement.parentNode === container) {
        container.removeChild(renderer.domElement);
      }
    };
  }, [webglSupported]);

  const displayedQuip = isPasswordFocused
    ? {
        name: 'Pieces Turned Away',
        quip: 'No peeking at your secret opening prep!',
      }
    : activeQuip;

  if (!webglSupported) {
    return (
      <div
        style={{
          height: '100%',
          display: 'grid',
          placeItems: 'center',
          padding: '32px',
          textAlign: 'center',
        }}
      >
        <div className="glass-panel" style={{ padding: '28px', maxWidth: '380px' }}>
          <Sparkles size={28} color="#10b981" style={{ marginBottom: '12px' }} />
          <h3>ChessSensei Studio</h3>
          <p style={{ color: 'var(--text-secondary)', marginTop: '8px', fontSize: '14px' }}>
            Move-by-move Stockfish precision paired with instant Coach review.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div
      style={{
        position: 'relative',
        width: '100%',
        height: '100%',
        minHeight: '420px',
        display: 'flex',
        flexDirection: 'column',
      }}
    >
      <div
        ref={mountRef}
        style={{
          width: '100%',
          height: '100%',
          flex: 1,
          minHeight: '380px',
        }}
      />

      {/* Playful Floating Quip Pill + Shuffle Button */}
      <div
        style={{
          position: 'absolute',
          bottom: '22px',
          left: '22px',
          right: '22px',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: '12px',
          pointerEvents: 'none',
        }}
      >
        <div
          style={{
            pointerEvents: 'auto',
            display: 'flex',
            alignItems: 'center',
            gap: '10px',
            padding: '10px 14px',
            borderRadius: '14px',
            background: 'rgba(13, 18, 28, 0.82)',
            border: '1px solid rgba(16, 185, 129, 0.3)',
            backdropFilter: 'blur(12px)',
            boxShadow: '0 10px 30px -10px rgba(0,0,0,0.6)',
            maxWidth: '420px',
          }}
        >
          <span
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: '5px',
              padding: '3px 8px',
              borderRadius: '999px',
              background: 'rgba(16, 185, 129, 0.16)',
              color: '#34d399',
              fontSize: '11px',
              fontWeight: 700,
              whiteSpace: 'nowrap',
            }}
          >
            <Sparkles size={12} />
            {displayedQuip.name}
          </span>
          <span style={{ fontSize: '12.5px', color: 'var(--text-secondary)' }}>
            {displayedQuip.quip}
          </span>
        </div>

        <button
          type="button"
          onClick={() => shuffleTriggerRef.current?.()}
          className="btn-secondary"
          style={{
            pointerEvents: 'auto',
            padding: '9px 12px',
            borderRadius: '12px',
            background: 'rgba(13, 18, 28, 0.82)',
            backdropFilter: 'blur(12px)',
            fontSize: '12px',
          }}
          title="Bounce all 3D pieces"
        >
          <Shuffle size={14} color="#fbbf24" />
          Bounce
        </button>
      </div>
    </div>
  );
}
