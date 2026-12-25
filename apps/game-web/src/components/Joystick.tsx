import { useRef, useState, type PointerEvent } from "react";

// Virtual joystick for touch screens. Reports turn (x, right is positive) and forward (y, up is positive).
export default function Joystick({ onMove }: { onMove: (turn: number, forward: number) => void }) {
  const ref = useRef<HTMLDivElement>(null);
  const [knob, setKnob] = useState({ x: 0, y: 0 });
  const [active, setActive] = useState(false);
  const RADIUS = 48;

  function update(event: PointerEvent<HTMLDivElement>) {
    const box = ref.current?.getBoundingClientRect();
    if (!box) return;
    const cx = box.left + box.width / 2;
    const cy = box.top + box.height / 2;
    let dx = event.clientX - cx;
    let dy = event.clientY - cy;
    const distance = Math.hypot(dx, dy);
    if (distance > RADIUS) {
      dx = (dx / distance) * RADIUS;
      dy = (dy / distance) * RADIUS;
    }
    setKnob({ x: dx, y: dy });
    onMove(dx / RADIUS, -dy / RADIUS);
  }

  function release() {
    setActive(false);
    setKnob({ x: 0, y: 0 });
    onMove(0, 0);
  }

  return (
    <div
      ref={ref}
      className={`joystick ${active ? "active" : ""}`}
      role="application"
      aria-label="Movement joystick. Drag to walk and turn."
      onPointerDown={(e) => { setActive(true); e.currentTarget.setPointerCapture(e.pointerId); update(e); }}
      onPointerMove={(e) => { if (active) update(e); }}
      onPointerUp={release}
      onPointerCancel={release}
      onPointerLeave={(e) => { if (active && e.buttons === 0) release(); }}
    >
      <div className="joystick-knob" style={{ transform: `translate(${knob.x}px, ${knob.y}px)` }} />
    </div>
  );
}
