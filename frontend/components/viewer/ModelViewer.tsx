"use client";

import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import { GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";
import { OrbitControls } from "three/examples/jsm/controls/OrbitControls.js";

type Props = {
  url: string;
  wireframe?: boolean;
  showGrid?: boolean;
  showAxes?: boolean;
  autoRotate?: boolean;
  highlightName?: string | null;
};

export default function ModelViewer({
  url,
  wireframe = false,
  showGrid = true,
  showAxes = true,
  autoRotate = false,
  highlightName = null,
}: Props) {
  const mountRef = useRef<HTMLDivElement>(null);
  const sceneRef = useRef<THREE.Scene | null>(null);
  const rendererRef = useRef<THREE.WebGLRenderer | null>(null);
  const controlsRef = useRef<any>(null);
  const modelRef = useRef<THREE.Object3D | null>(null);
  const [status, setStatus] = useState<"loading" | "ready" | "error">("loading");
  const [errMsg, setErrMsg] = useState("");

  // init scene once
  useEffect(() => {
    const mount = mountRef.current;
    if (!mount) return;
    const scene = new THREE.Scene();
    scene.background = new THREE.Color(0x0e1116);
    sceneRef.current = scene;

    const camera = new THREE.PerspectiveCamera(50, mount.clientWidth / mount.clientHeight, 0.01, 10000);
    camera.position.set(3, 3, 5);

    const renderer = new THREE.WebGLRenderer({ antialias: true });
    renderer.setSize(mount.clientWidth, mount.clientHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    mount.appendChild(renderer.domElement);
    rendererRef.current = renderer;

    const hemi = new THREE.HemisphereLight(0xffffff, 0x333333, 1.1);
    scene.add(hemi);
    const dir = new THREE.DirectionalLight(0xffffff, 1.6);
    dir.position.set(5, 10, 7);
    scene.add(dir);

    if (showGrid) {
      const grid = new THREE.GridHelper(20, 20, 0x2a3340, 0x1b2230);
      grid.name = "__grid";
      scene.add(grid);
    }
    if (showAxes) {
      const axes = new THREE.AxesHelper(1.5);
      axes.name = "__axes";
      scene.add(axes);
    }

    const controls = new OrbitControls(camera, renderer.domElement);
    controls.enableDamping = true;
    controlsRef.current = controls;

    let raf = 0;
    const animate = () => {
      raf = requestAnimationFrame(animate);
      controls.update();
      renderer.render(scene, camera);
    };
    animate();

    const onResize = () => {
      if (!mount) return;
      camera.aspect = mount.clientWidth / mount.clientHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(mount.clientWidth, mount.clientHeight);
    };
    window.addEventListener("resize", onResize);

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener("resize", onResize);
      renderer.dispose();
      mount.removeChild(renderer.domElement);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // toggle grid / axes without rebuilding
  useEffect(() => {
    const scene = sceneRef.current;
    if (!scene) return;
    const g = scene.getObjectByName("__grid");
    if (g) g.visible = showGrid;
    const a = scene.getObjectByName("__axes");
    if (a) a.visible = showAxes;
  }, [showGrid, showAxes]);

  // auto-rotate
  useEffect(() => {
    const c = controlsRef.current;
    if (c) {
      c.autoRotate = autoRotate;
      c.autoRotateSpeed = 1.5;
    }
  }, [autoRotate]);

  // load model
  useEffect(() => {
    const scene = sceneRef.current;
    if (!scene || !url) return;
    setStatus("loading");
    setErrMsg("");
    if (modelRef.current) {
      scene.remove(modelRef.current);
      modelRef.current = null;
    }
    const loader = new GLTFLoader();
    loader.load(
      url,
      (gltf) => {
        const root = gltf.scene;
        scene.add(root);
        modelRef.current = root;
        // frame the model
        const box = new THREE.Box3().setFromObject(root);
        const size = box.getSize(new THREE.Vector3());
        const center = box.getCenter(new THREE.Vector3());
        const maxDim = Math.max(size.x, size.y, size.z) || 1;
        root.position.sub(center); // center at origin
        const cam = (sceneRef.current as any)?.__camera;
        // move camera via controls object
        const ctr = controlsRef.current;
        if (ctr) {
          const dist = maxDim * 1.8;
          ctr.object.position.set(dist, dist * 0.8, dist);
          ctr.target.set(0, 0, 0);
          ctr.update();
        }
        setStatus("ready");
      },
      undefined,
      (err) => {
        setStatus("error");
        setErrMsg(String((err as any)?.message ?? err));
      }
    );
  }, [url]);

  // highlight a component by name substring
  useEffect(() => {
    const root = modelRef.current;
    if (!root) return;
    root.traverse((o: any) => {
      if (!o.isMesh) return;
      const mat = o.material;
      if (!mat) return;
      const match = highlightName
        ? (o.name && o.name.toLowerCase().includes(highlightName.toLowerCase())) ||
          (o.parent && o.parent.name && o.parent.name.toLowerCase().includes(highlightName.toLowerCase()))
        : false;
      if (Array.isArray(mat)) return;
      if (mat.emissive) {
        mat.emissive.setHex(match ? 0x3355ff : 0x000000);
        mat.emissiveIntensity = match ? 0.8 : 0;
      }
    });
  }, [highlightName]);

  // wireframe toggle
  useEffect(() => {
    const root = modelRef.current;
    if (!root) return;
    root.traverse((o: any) => {
      if (o.isMesh && o.material && !Array.isArray(o.material)) {
        o.material.wireframe = wireframe;
      }
    });
  }, [wireframe]);

  return (
    <div className="relative w-full h-[520px] card overflow-hidden">
      <div ref={mountRef} className="w-full h-full" />
      {status === "loading" && (
        <div className="absolute inset-0 flex items-center justify-center text-sm text-gray-400">
          Loading model…
        </div>
      )}
      {status === "error" && (
        <div className="absolute inset-0 flex items-center justify-center text-sm text-red-300 p-6 text-center">
          Failed to load model: {errMsg}
        </div>
      )}
      <div className="absolute bottom-2 left-2 text-[11px] text-gray-500">
        drag = rotate · wheel = zoom · right-drag = pan
      </div>
    </div>
  );
}
