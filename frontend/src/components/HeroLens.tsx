import { WaveSine } from "@phosphor-icons/react";
import { useRef, useState } from "react";
import type { CSSProperties, PointerEvent as ReactPointerEvent } from "react";

const POINTS = [
  [18, 58],
  [23, 72],
  [28, 38],
  [36, 68],
  [42, 31],
  [47, 46],
  [57, 29],
  [61, 76],
  [66, 61],
  [76, 42],
  [80, 25],
  [84, 67],
] as const;

function createWavePath(index: number, tension: number, amplitude: number) {
  const offset = index - 7;
  const startY = 270 + offset * 8;
  const lift = amplitude * 1.35 + offset * 2;
  const pull = tension * 1.65;
  return `M -30 ${startY} C ${120 + pull} ${startY + lift}, ${210 + pull} ${80 - offset * 5}, 380 ${170 + offset * 3} S ${650 - pull} ${310 - lift}, 790 ${118 + offset * 8}`;
}

export function HeroLens() {
  const lensRef = useRef<HTMLDivElement>(null);
  const [tension, setTension] = useState(48);
  const [density, setDensity] = useState(72);
  const [amplitude, setAmplitude] = useState(64);
  const visibleWaves = Math.max(9, Math.round(density / 5));

  function handlePointerMove(event: ReactPointerEvent<HTMLDivElement>) {
    const element = lensRef.current;
    if (!element) return;
    const bounds = element.getBoundingClientRect();
    const x = ((event.clientX - bounds.left) / bounds.width) * 100;
    const y = ((event.clientY - bounds.top) / bounds.height) * 100;
    element.style.setProperty("--pointer-x", `${x.toFixed(2)}%`);
    element.style.setProperty("--pointer-y", `${y.toFixed(2)}%`);
    element.style.setProperty("--lens-rotate-x", `${((y - 50) * -0.045).toFixed(2)}deg`);
    element.style.setProperty("--lens-rotate-y", `${((x - 50) * 0.045).toFixed(2)}deg`);
  }

  function resetPointer() {
    const element = lensRef.current;
    if (!element) return;
    element.style.setProperty("--pointer-x", "50%");
    element.style.setProperty("--pointer-y", "42%");
    element.style.setProperty("--lens-rotate-x", "0deg");
    element.style.setProperty("--lens-rotate-y", "0deg");
  }

  return (
    <section
      ref={lensRef}
      className="hero-lens"
      data-interactive="pointer"
      aria-label="交互式数据透镜预览"
      onPointerMove={handlePointerMove}
      onPointerLeave={resetPointer}
      style={
        {
          "--pointer-x": "50%",
          "--pointer-y": "42%",
          "--lens-rotate-x": "0deg",
          "--lens-rotate-y": "0deg",
        } as CSSProperties
      }
    >
      <div className="hero-lens__reflection" aria-hidden="true" />

      <div className="hero-lens__orb">
        <div className="hero-lens__light" aria-hidden="true" />
        <div className="hero-lens__plot-wrap">
          <svg
            className="hero-lens__plot"
            viewBox="0 0 760 520"
            role="img"
            aria-label="随参数变化的流线数据图"
          >
            <defs>
              <clipPath id="lens-clip">
                <circle cx="380" cy="260" r="248" />
              </clipPath>
            </defs>
            <g clipPath="url(#lens-clip)">
              <circle className="hero-lens__axis hero-lens__axis--outer" cx="380" cy="260" r="218" />
              <circle className="hero-lens__axis" cx="380" cy="260" r="176" />
              <circle className="hero-lens__axis hero-lens__axis--inner" cx="380" cy="260" r="108" />
              <path className="hero-lens__axis" d="M 380 22 V 498 M 142 260 H 618" />
              <g className="hero-lens__ticks" aria-hidden="true">
                <path d="M 380 34 V 52 M 380 468 V 486" />
                <path d="M 154 260 H 172 M 588 260 H 606" />
                <path d="M 220 100 L 233 113 M 527 407 L 540 420" />
                <path d="M 220 420 L 233 407 M 527 113 L 540 100" />
              </g>
              {Array.from({ length: visibleWaves }, (_, index) => (
                <path
                  className="hero-lens__wave"
                  d={createWavePath(index, tension, amplitude)}
                  key={`${index}-${tension}-${amplitude}`}
                  style={{ "--wave-index": index } as CSSProperties}
                />
              ))}
              {POINTS.map(([x, y], index) => (
                <circle
                  className="hero-lens__point"
                  cx={`${x}%`}
                  cy={`${y}%`}
                  key={`${x}-${y}`}
                  r={index % 3 === 0 ? 4 : 2.4}
                />
              ))}
            </g>
          </svg>
        </div>
      </div>

      <div className="hero-lens__controls">
        <div className="hero-lens__control-heading">
          <WaveSine size={17} weight="bold" />
          <span>实时参数预览</span>
        </div>
        <label>
          <span>曲线张力</span>
          <output>{tension}</output>
          <input
            aria-label="曲线张力"
            type="range"
            min="20"
            max="90"
            value={tension}
            onChange={(event) => setTension(Number(event.target.value))}
          />
        </label>
        <label>
          <span>轨迹密度</span>
          <output>{density}</output>
          <input
            aria-label="轨迹密度"
            type="range"
            min="42"
            max="96"
            value={density}
            onChange={(event) => setDensity(Number(event.target.value))}
          />
        </label>
        <label>
          <span>波动幅度</span>
          <output>{amplitude}</output>
          <input
            aria-label="波动幅度"
            type="range"
            min="32"
            max="88"
            value={amplitude}
            onChange={(event) => setAmplitude(Number(event.target.value))}
          />
        </label>
      </div>
    </section>
  );
}
