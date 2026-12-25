import * as THREE from "three";
import type { Avatar, Location } from "../api/types";
import { HAIR_HEX, SKIN_HEX, ACCESSORY_HEX } from "./palette";

// Third-person Central City. Pure rendering and movement; all game decisions are on the server.

export interface Input {
  forward: number; // -1..1 (positive = forward)
  turn: number; // -1..1 (positive = turn right)
  jump: boolean;
}

interface Callbacks {
  onNearby: (location: Location | null) => void;
}

const SPEED = 7;
const TURN_SPEED = 2.6;
const PICKUP_RANGE = 3.2;
const PLACE_RANGE = 5.5;
const BOUND = 95;

function labelSprite(text: string): THREE.Sprite {
  const canvas = document.createElement("canvas");
  canvas.width = 512;
  canvas.height = 128;
  const ctx = canvas.getContext("2d")!;
  ctx.fillStyle = "rgba(20, 24, 40, 0.72)";
  ctx.beginPath();
  ctx.roundRect(8, 16, 496, 96, 28);
  ctx.fill();
  ctx.fillStyle = "#ffffff";
  ctx.font = "bold 52px system-ui, sans-serif";
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(text, 256, 66);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, transparent: true }));
  sprite.scale.set(7, 1.75, 1);
  return sprite;
}

export class CityScene {
  private renderer: THREE.WebGLRenderer;
  private scene = new THREE.Scene();
  private camera: THREE.PerspectiveCamera;
  private player = new THREE.Group();
  private pickups: { mesh: THREE.Mesh; baseY: number }[] = [];
  private portals: THREE.Mesh[] = [];
  private locations: Location[] = [];
  private blockers: { x: number; z: number }[] = [];
  private yaw = 0;
  private velocityY = 0;
  private onGround = true;
  private jumpRequested = false;
  private input: Input = { forward: 0, turn: 0, jump: false };
  private keys = new Set<string>();
  private frame = 0;
  private last = performance.now();
  private nearest: Location | null = null;
  private disposed = false;
  private resizeObserver: ResizeObserver;
  private keyDown = (e: KeyboardEvent) => this.onKey(e, true);
  private keyUp = (e: KeyboardEvent) => this.onKey(e, false);

  constructor(private container: HTMLElement, private callbacks: Callbacks) {
    this.renderer = new THREE.WebGLRenderer({ antialias: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.outputColorSpace = THREE.SRGBColorSpace;
    this.renderer.shadowMap.enabled = false;
    container.appendChild(this.renderer.domElement);
    this.camera = new THREE.PerspectiveCamera(60, 1, 0.1, 500);
    this.scene.background = new THREE.Color("#bfe9ff");
    this.scene.fog = new THREE.Fog("#bfe9ff", 70, 240);
    this.buildWorld();
    this.scene.add(this.player);
    this.resize();
    this.resizeObserver = new ResizeObserver(() => this.resize());
    this.resizeObserver.observe(container);
    window.addEventListener("keydown", this.keyDown);
    window.addEventListener("keyup", this.keyUp);
    if (import.meta.env.DEV) {
      // Development only: lets tests place the character next to a location. Not present in production builds.
      (window as unknown as { __lqCity?: unknown }).__lqCity = {
        teleport: (x: number, z: number) => this.player.position.set(x, 0, z),
        position: () => ({ x: this.player.position.x, z: this.player.position.z }),
      };
    }
    this.loop();
  }

  setLocations(locations: Location[]): void {
    this.locations = locations;
    // Buildings are solid: the character cannot walk through them. Landmarks such as the park are open.
    this.blockers = locations.filter((l) => l.kind === "building").map((l) => ({ x: l.x, z: l.z }));
    this.scene.children.filter((c) => c.userData.placeLabel).forEach((c) => this.scene.remove(c));
    for (const loc of locations) {
      if (loc.kind === "pickup") continue;
      const isPortal = loc.kind === "portal";
      const geometry = new THREE.BoxGeometry(6, isPortal ? 0.4 : loc.kind === "landmark" ? 0.6 : 7, 6);
      const mesh = new THREE.Mesh(
        isPortal ? new THREE.TorusGeometry(3, 0.45, 14, 36) : geometry,
        new THREE.MeshStandardMaterial({ color: loc.color, emissive: isPortal ? loc.color : "#000000", emissiveIntensity: isPortal ? 0.6 : 0 }),
      );
      if (isPortal) {
        mesh.rotation.x = Math.PI / 2;
        mesh.position.set(loc.x, 3.2, loc.z);
        this.portals.push(mesh);
      } else {
        mesh.position.set(loc.x, loc.kind === "landmark" ? 0.3 : 3.5, loc.z);
      }
      mesh.userData.placeLabel = true;
      this.scene.add(mesh);
      const label = labelSprite(loc.name);
      label.position.set(loc.x, isPortal ? 7.5 : 9.2, loc.z);
      label.userData.placeLabel = true;
      this.scene.add(label);
    }
    this.buildPickups(locations.filter((l) => l.kind === "pickup"));
  }

  setAvatar(avatar: Avatar): void {
    this.player.clear();
    const top = new THREE.MeshStandardMaterial({ color: avatar.top });
    const bottom = new THREE.MeshStandardMaterial({ color: avatar.bottom === "shorts" ? "#3a4a7a" : "#2d3e6b" });
    const skin = new THREE.MeshStandardMaterial({ color: SKIN_HEX[avatar.skin] ?? "#c68b59" });
    const hair = new THREE.MeshStandardMaterial({ color: HAIR_HEX[avatar.hair_colour] ?? "#1b1b1b" });
    const body = new THREE.Mesh(new THREE.BoxGeometry(1.1, 1.2, 0.7), top);
    body.position.y = 1.7;
    const legs = [-0.27, 0.27].map((x) => {
      const leg = new THREE.Mesh(new THREE.BoxGeometry(0.4, 0.9, 0.4), bottom);
      leg.position.set(x, 0.45, 0);
      return leg;
    });
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.55, 24, 18), skin);
    head.position.y = 2.85;
    // Hair is a hemisphere sitting just above the head, so the face stays visible.
    const hairGeometry =
      avatar.hair === "none" ? null :
        avatar.hair === "bun" ? new THREE.SphereGeometry(0.26, 14, 10) :
          new THREE.SphereGeometry(avatar.hair === "afro" ? 0.8 : 0.62, 24, 14, 0, Math.PI * 2, 0, Math.PI / 2);
    const hairMesh = new THREE.Mesh(hairGeometry ?? new THREE.BoxGeometry(0.01, 0.01, 0.01), hair);
    if (avatar.hair === "bun") hairMesh.position.set(0, 3.5, 0);
    else if (avatar.hair === "afro") hairMesh.position.set(0, 2.9, -0.14);
    else hairMesh.position.set(0, 2.9, -0.06);
    const accessory = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.1, 0.1), new THREE.MeshStandardMaterial({ color: ACCESSORY_HEX }));
    if (avatar.accessory === "backpack") {
      accessory.geometry = new THREE.BoxGeometry(0.85, 0.95, 0.4);
      accessory.position.set(0, 1.7, -0.55);
    } else if (avatar.accessory === "cap") {
      accessory.geometry = new THREE.BoxGeometry(0.95, 0.2, 0.95);
      accessory.material = top;
      accessory.position.set(0, 3.12, 0);
    } else if (avatar.accessory === "scarf") {
      accessory.geometry = new THREE.BoxGeometry(0.75, 0.2, 0.75);
      accessory.material = top;
      accessory.position.set(0, 2.35, 0);
    } else if (avatar.accessory === "glasses") {
      accessory.geometry = new THREE.BoxGeometry(0.75, 0.12, 0.08);
      accessory.position.set(0, 2.9, 0.52);
    } else {
      accessory.visible = false;
    }
    this.player.add(body, ...legs, head, hairMesh, accessory);
    this.player.position.set(0, 0, 6);
  }

  setInput(next: Partial<Input>): void {
    this.input = { ...this.input, ...next };
  }

  requestJump(): void {
    this.jumpRequested = true;
  }

  nearbyLocation(): Location | null {
    return this.nearest;
  }

  /** Where the character is and which way it faces. Used for the quest direction guide. */
  pose(): { x: number; z: number; yaw: number } {
    return { x: this.player.position.x, z: this.player.position.z, yaw: this.yaw };
  }

  dispose(): void {
    this.disposed = true;
    cancelAnimationFrame(this.frame);
    window.removeEventListener("keydown", this.keyDown);
    window.removeEventListener("keyup", this.keyUp);
    this.resizeObserver.disconnect();
    this.renderer.dispose();
    this.renderer.domElement.remove();
  }

  private buildWorld(): void {
    const sun = new THREE.DirectionalLight("#ffffff", 1.2);
    sun.position.set(30, 60, 20);
    this.scene.add(new THREE.HemisphereLight("#ffffff", "#7ca36a", 1.1), sun);

    const ground = new THREE.Mesh(new THREE.PlaneGeometry(220, 220), new THREE.MeshStandardMaterial({ color: "#86cc78" }));
    ground.rotation.x = -Math.PI / 2;
    this.scene.add(ground);

    const roadMaterial = new THREE.MeshStandardMaterial({ color: "#6b6f7a" });
    const roadX = new THREE.Mesh(new THREE.PlaneGeometry(200, 7), roadMaterial);
    roadX.rotation.x = -Math.PI / 2;
    roadX.position.y = 0.02;
    const roadZ = new THREE.Mesh(new THREE.PlaneGeometry(7, 200), roadMaterial);
    roadZ.rotation.x = -Math.PI / 2;
    roadZ.position.y = 0.02;
    const plaza = new THREE.Mesh(new THREE.CylinderGeometry(9, 9, 0.12, 40), new THREE.MeshStandardMaterial({ color: "#eee6d2" }));
    plaza.position.y = 0.06;
    const fountain = new THREE.Mesh(new THREE.CylinderGeometry(1.8, 2.2, 0.8, 24), new THREE.MeshStandardMaterial({ color: "#7fd4ff" }));
    fountain.position.y = 0.45;
    this.scene.add(roadX, roadZ, plaza, fountain);

    for (let i = 0; i < 26; i++) {
      const angle = (i / 26) * Math.PI * 2;
      const radius = 62 + (i % 3) * 8;
      const tree = new THREE.Group();
      const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.45, 2.4, 8), new THREE.MeshStandardMaterial({ color: "#8a5a3c" }));
      trunk.position.y = 1.2;
      const crown = new THREE.Mesh(new THREE.ConeGeometry(2.4, 4.5, 12), new THREE.MeshStandardMaterial({ color: "#2f9e4f" }));
      crown.position.y = 4.1;
      tree.add(trunk, crown);
      tree.position.set(Math.cos(angle) * radius, 0, Math.sin(angle) * radius);
      this.scene.add(tree);
    }
  }

  private buildPickups(pickups: Location[]): void {
    for (const p of this.pickups) this.scene.remove(p.mesh);
    this.pickups = pickups.map((loc) => {
      const mesh = new THREE.Mesh(new THREE.SphereGeometry(0.45, 18, 14), new THREE.MeshStandardMaterial({ color: loc.color, emissive: loc.color, emissiveIntensity: 0.5 }));
      mesh.position.set(loc.x, 1.1, loc.z);
      mesh.userData.placeLabel = true;
      this.scene.add(mesh);
      return { mesh, baseY: 1.1 };
    });
  }

  private onKey(e: KeyboardEvent, down: boolean): void {
    if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", " "].includes(e.key)) e.preventDefault();
    const key = e.key.length === 1 ? e.key.toLowerCase() : e.key;
    if (down) this.keys.add(key);
    else this.keys.delete(key);
    if (down && key === " ") this.jumpRequested = true;
  }

  private keyboardInput(): { forward: number; turn: number } {
    const forward = (this.keys.has("ArrowUp") || this.keys.has("w") ? 1 : 0) - (this.keys.has("ArrowDown") || this.keys.has("s") ? 1 : 0);
    const turn = (this.keys.has("ArrowRight") || this.keys.has("d") ? 1 : 0) - (this.keys.has("ArrowLeft") || this.keys.has("a") ? 1 : 0);
    return { forward, turn };
  }

  private resize(): void {
    const { clientWidth: w, clientHeight: h } = this.container;
    if (!w || !h) return;
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  private loop = (): void => {
    if (this.disposed) return;
    this.frame = requestAnimationFrame(this.loop);
    const now = performance.now();
    const dt = Math.min(0.05, (now - this.last) / 1000);
    this.last = now;
    this.step(dt);
    this.renderer.render(this.scene, this.camera);
  };

  private step(dt: number): void {
    const keys = this.keyboardInput();
    const forward = Math.max(-1, Math.min(1, keys.forward + this.input.forward));
    const turn = Math.max(-1, Math.min(1, keys.turn + this.input.turn));
    this.yaw -= turn * TURN_SPEED * dt;

    const dirX = -Math.sin(this.yaw);
    const dirZ = -Math.cos(this.yaw);
    this.player.position.x = Math.max(-BOUND, Math.min(BOUND, this.player.position.x + dirX * forward * SPEED * dt));
    this.player.position.z = Math.max(-BOUND, Math.min(BOUND, this.player.position.z + dirZ * forward * SPEED * dt));
    this.resolveCollisions();
    this.player.rotation.y = this.yaw;

    if ((this.jumpRequested || this.input.jump) && this.onGround) {
      this.velocityY = 9;
      this.onGround = false;
    }
    this.jumpRequested = false;
    this.velocityY -= 25 * dt;
    this.player.position.y += this.velocityY * dt;
    if (this.player.position.y <= 0) {
      this.player.position.y = 0;
      this.velocityY = 0;
      this.onGround = true;
    }

    const cameraX = this.player.position.x + Math.sin(this.yaw) * 9;
    const cameraZ = this.player.position.z + Math.cos(this.yaw) * 9;
    this.camera.position.set(cameraX, this.player.position.y + 4.2, cameraZ);
    this.camera.lookAt(this.player.position.x, this.player.position.y + 2.2, this.player.position.z);

    const t = now() / 1000;
    this.pickups.forEach((p, i) => {
      p.mesh.position.y = p.baseY + Math.sin(t * 2 + i) * 0.2;
      p.mesh.rotation.y += dt * 1.5;
    });
    this.portals.forEach((ring) => (ring.rotation.z += dt * 0.6));

    this.updateNearest();
  }

  /** Pushes the character out of any building footprint, along the shallowest side. */
  private resolveCollisions(): void {
    const half = 3.2; // building half-width (6 m box) plus a little margin
    const radius = 0.45; // character radius
    for (const b of this.blockers) {
      const dx = this.player.position.x - b.x;
      const dz = this.player.position.z - b.z;
      const reach = half + radius;
      if (Math.abs(dx) >= reach || Math.abs(dz) >= reach) continue;
      const pushX = reach - Math.abs(dx);
      const pushZ = reach - Math.abs(dz);
      if (pushX < pushZ) this.player.position.x = b.x + Math.sign(dx || 1) * reach;
      else this.player.position.z = b.z + Math.sign(dz || 1) * reach;
    }
  }

  private updateNearest(): void {
    let best: Location | null = null;
    let bestDistance = Infinity;
    for (const loc of this.locations) {
      const dx = loc.x - this.player.position.x;
      const dz = loc.z - this.player.position.z;
      const distance = Math.hypot(dx, dz);
      const range = loc.kind === "pickup" ? PICKUP_RANGE : PLACE_RANGE;
      if (distance < range && distance < bestDistance) {
        best = loc;
        bestDistance = distance;
      }
    }
    if (best?.id !== this.nearest?.id) {
      this.nearest = best;
      this.callbacks.onNearby(best);
    }
  }
}

function now(): number {
  return performance.now();
}
