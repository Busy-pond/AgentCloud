'use client';

import React, { useState, useEffect, useMemo } from 'react';
import {
  Bot,
  FileDiff,
  Pause,
  Play,
  RotateCcw,
  Sparkles,
  Wrench,
} from 'lucide-react';
import {
  DEMO_TOOL_CALLS,
  DEMO_GIT_DIFF,
  DEMO_USER_ACTIONS,
  DEMO_ANALYSIS_BEFORE,
  DEMO_ANALYSIS_AFTER,
  emitServicePacket,
  type RemediationToolCallStep,
} from '@/lib/services/serviceSimStore';
import { ReadinessGauge } from './RepositoryScannerDAG';

/* ============================================================================
   1. 9-Tool Orbit SVG (Ported from Gd in demo HTML)
   ============================================================================ */

interface OrbitToolMeta {
  name: RemediationToolCallStep['tool'];
  color: string;
  cat: string;
}

const ORBIT_TOOLS: OrbitToolMeta[] = [
  { name: 'list_files', color: '#a1a1aa', cat: 'inspect' },
  { name: 'read_file', color: '#a1a1aa', cat: 'inspect' },
  { name: 'search_files', color: '#a1a1aa', cat: 'inspect' },
  { name: 'write_file', color: '#10b981', cat: 'edit' },
  { name: 'modify_file', color: '#10b981', cat: 'edit' },
  { name: 'delete_file', color: '#ef4444', cat: 'edit' },
  { name: 'run_command', color: '#f59e0b', cat: 'exec' },
  { name: 'git_diff', color: '#a855f7', cat: 'verify' },
  { name: 'run_analyzer', color: '#34d399', cat: 'verify' },
];

export interface ToolOrbitSVGProps {
  calls: RemediationToolCallStep[];
  activeIdx: number;
  onSelectCall: (idx: number) => void;
}

export function ToolOrbitSVG({
  calls,
  activeIdx,
  onSelectCall,
}: ToolOrbitSVGProps) {
  const cx = 260;
  const cy = 200;
  const r = 154;

  const counts = useMemo(() => {
    const c: Record<string, number> = {};
    calls.forEach((tc) => {
      c[tc.tool] = (c[tc.tool] || 0) + 1;
    });
    return c;
  }, [calls]);

  const activeCall = calls[activeIdx] || null;

  return (
    <svg
      viewBox="0 0 520 400"
      className="w-full h-auto select-none max-h-[370px]"
      role="img"
      aria-label="Gemini Remediation Agent 9-tool orbit"
    >
      <defs>
        <radialGradient id="orbitCoreGrad" cx="50%" cy="50%" r="50%">
          <stop offset="0%" stopColor="#a855f7" stopOpacity="0.65" />
          <stop offset="100%" stopColor="#10b981" stopOpacity="0.0" />
        </radialGradient>
      </defs>

      {/* Outer Orbit Ring */}
      <circle
        cx={cx}
        cy={cy}
        r={r}
        fill="none"
        stroke="#27272a"
        strokeDasharray="4 5"
      />
      <circle cx={cx} cy={cy} r={88} fill="url(#orbitCoreGrad)" />

      {/* Spokes + Animated Laser Beam on Active Tool */}
      <g>
        {ORBIT_TOOLS.map((t, i) => {
          const ang = (i / ORBIT_TOOLS.length) * Math.PI * 2 - Math.PI / 2;
          const x = cx + Math.cos(ang) * r;
          const y = cy + Math.sin(ang) * r;
          const isActive = activeCall && activeCall.tool === t.name;

          return (
            <g key={t.name}>
              <line
                x1={cx}
                y1={cy}
                x2={x}
                y2={y}
                stroke={isActive ? t.color : '#27272a'}
                strokeWidth={isActive ? 2.5 : 1}
                opacity={isActive ? 1 : 0.45}
              />
              {isActive && (
                <line
                  key={`beam-${activeIdx}`}
                  x1={cx}
                  y1={cy}
                  x2={x}
                  y2={y}
                  stroke={t.color}
                  strokeWidth="3.5"
                  strokeLinecap="round"
                  className="animate-service-beam"
                />
              )}
            </g>
          );
        })}
      </g>

      {/* Center Gemini Core */}
      <g transform={`translate(${cx},${cy})`}>
        <circle
          r="58"
          fill="none"
          stroke="rgba(168, 85, 247, 0.35)"
          strokeWidth="1.5"
          className="animate-service-breathe"
        />
        <circle
          r="46"
          fill="#09090b"
          stroke="#a855f7"
          strokeWidth="2"
        />
        <text
          textAnchor="middle"
          y="-4"
          fill="#fafafa"
          fontSize="12.5"
          fontWeight="700"
        >
          Gemini 2.5
        </text>
        <text
          textAnchor="middle"
          y="12"
          fill="#a1a1aa"
          fontSize="9.5"
          fontFamily="monospace"
        >
          {activeCall ? `step ${activeCall.step}/${calls.length}` : `${calls.length} steps`}
        </text>
      </g>

      {/* 9 Tool Nodes Around Ring */}
      <g>
        {ORBIT_TOOLS.map((t, i) => {
          const ang = (i / ORBIT_TOOLS.length) * Math.PI * 2 - Math.PI / 2;
          const x = cx + Math.cos(ang) * r;
          const y = cy + Math.sin(ang) * r;
          const count = counts[t.name] || 0;
          const isActive = activeCall && activeCall.tool === t.name;

          return (
            <g
              key={t.name}
              transform={`translate(${x},${y})`}
              onClick={() => {
                const idx = calls.findIndex((c) => c.tool === t.name);
                if (idx >= 0) onSelectCall(idx);
              }}
              className={`cursor-pointer transition-opacity ${
                count > 0 ? 'opacity-100' : 'opacity-45'
              }`}
            >
              {isActive && (
                <circle
                  r="33"
                  fill="none"
                  stroke={t.color}
                  strokeWidth="2"
                  className="animate-service-ping"
                />
              )}
              <circle
                r="25"
                fill="#09090b"
                stroke={isActive ? t.color : count > 0 ? '#52525b' : '#27272a'}
                strokeWidth={isActive ? 2.4 : 1.5}
              />
              <text
                textAnchor="middle"
                y="3"
                fill={isActive ? '#fafafa' : '#d4d4d8'}
                fontSize="8.5"
                fontFamily="monospace"
                fontWeight="600"
              >
                {t.name.replace('_', '\u200b_')}
              </text>

              {count > 0 && (
                <g transform="translate(18,-18)">
                  <circle r="9" fill={t.color} />
                  <text
                    textAnchor="middle"
                    y="3"
                    fill="#09090b"
                    fontSize="9.5"
                    fontFamily="monospace"
                    fontWeight="700"
                  >
                    {count}
                  </text>
                </g>
              )}
            </g>
          );
        })}
      </g>
    </svg>
  );
}

/* ============================================================================
   2. Sandbox Unified Diff Viewer (Ported from Yd in demo HTML)
   ============================================================================ */

interface ParsedDiffFile {
  name: string;
  lines: string[];
  add: number;
  del: number;
}

export function SandboxDiffViewer({ diffText }: { diffText: string }) {
  const files: ParsedDiffFile[] = useMemo(() => {
    if (!diffText) return [];
    const out: ParsedDiffFile[] = [];
    let cur: ParsedDiffFile | null = null;

    diffText.split('\n').forEach((line) => {
      if (line.startsWith('diff --git')) {
        const m = line.match(/b\/(.+)$/);
        cur = { name: m ? m[1] : line, lines: [], add: 0, del: 0 };
        out.push(cur);
      } else if (cur) {
        cur.lines.push(line);
        if (line.startsWith('+') && !line.startsWith('+++')) cur.add++;
        if (line.startsWith('-') && !line.startsWith('---')) cur.del++;
      }
    });
    return out;
  }, [diffText]);

  const [selectedIdx, setSelectedIdx] = useState(0);
  const currentFile = files[selectedIdx] || files[0];

  if (files.length === 0) return null;

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 rounded-md border border-zinc-800 bg-[#09090b] overflow-hidden">
      {/* Left File List */}
      <div className="lg:col-span-4 border-b lg:border-b-0 lg:border-r border-zinc-800 p-3 space-y-1.5 bg-[#121215]">
        <div className="px-2 py-1 text-[10px] font-mono uppercase tracking-wider text-zinc-400">
          Modified / Synthesized Files ({files.length})
        </div>
        {files.map((f, i) => {
          const total = Math.max(1, f.add + f.del);
          const isSel = i === selectedIdx;
          return (
            <button
              key={f.name}
              type="button"
              onClick={() => setSelectedIdx(i)}
              className={`w-full text-left rounded border p-2.5 transition-colors cursor-pointer ${
                isSel
                  ? 'border-emerald-500/50 bg-emerald-500/10'
                  : 'border-zinc-800/80 bg-[#09090b] hover:border-zinc-700'
              }`}
            >
              <div className="font-mono text-xs text-zinc-100 truncate font-medium">
                {f.name}
              </div>
              <div className="mt-1.5 flex items-center justify-between gap-2 text-[11px] font-mono">
                <div className="flex items-center gap-2">
                  <span className="text-emerald-400">+{f.add}</span>
                  <span className="text-rose-400">-{f.del}</span>
                </div>
                <div className="flex h-1.5 w-20 overflow-hidden rounded-full bg-zinc-800">
                  <div
                    className="bg-emerald-500"
                    style={{ width: `${(f.add / total) * 100}%` }}
                  />
                  <div
                    className="bg-rose-500"
                    style={{ width: `${(f.del / total) * 100}%` }}
                  />
                </div>
              </div>
            </button>
          );
        })}
      </div>

      {/* Right Code Diff */}
      <div className="lg:col-span-8 p-4 font-mono text-xs overflow-x-auto max-h-[380px] overflow-y-auto space-y-0.5">
        {currentFile.lines.map((ln, idx) => {
          let rowClass = 'text-zinc-300';
          if (ln.startsWith('+++') || ln.startsWith('---') || ln.startsWith('index')) {
            rowClass = 'text-zinc-500';
          } else if (ln.startsWith('@@')) {
            rowClass = 'text-purple-400 bg-purple-500/10 py-0.5';
          } else if (ln.startsWith('+')) {
            rowClass = 'text-emerald-300 bg-emerald-500/10';
          } else if (ln.startsWith('-')) {
            rowClass = 'text-rose-300 bg-rose-500/10 line-through decoration-rose-500/50';
          }
          return (
            <div key={idx} className={`px-2 rounded-xs whitespace-pre ${rowClass}`}>
              {ln}
            </div>
          );
        })}
      </div>
    </div>
  );
}

/* ============================================================================
   3. Complete RemediationOrbitStudio Composite View
   ============================================================================ */

export interface RemediationOrbitStudioProps {
  compact?: boolean;
}

export function RemediationOrbitStudio({ compact = false }: RemediationOrbitStudioProps) {
  const calls = DEMO_TOOL_CALLS;
  const [activeIdx, setActiveIdx] = useState<number>(calls.length - 1);
  const [playing, setPlaying] = useState<boolean>(false);

  useEffect(() => {
    if (!playing) return;
    const id = setInterval(() => {
      setActiveIdx((i) => {
        if (i >= calls.length - 1) {
          setPlaying(false);
          return i;
        }
        const next = calls[i + 1];
        if (next) {
          const route =
            next.tool === 'run_analyzer'
              ? ['agent', 'sandbox', 'analyzer', 'agent']
              : ['agent', 'llm', 'agent', 'sandbox'];
          emitServicePacket(route, 'agent', `${next.tool}()`);
        }
        return i + 1;
      });
    }, 850);
    return () => clearInterval(id);
  }, [playing, calls]);

  const currentCall = calls[activeIdx] || calls[0];
  const currentToolMeta = ORBIT_TOOLS.find((t) => t.name === currentCall.tool);

  const handleReplayTape = () => {
    setActiveIdx(0);
    setPlaying(true);
    emitServicePacket(
      ['web', 'api', 'agent', 'llm', 'agent', 'sandbox'],
      'agent',
      'Start 15-Step Gemini Tool Loop'
    );
  };

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-md border border-zinc-800 bg-[#121215] p-5">
        <div>
          <div className="inline-flex items-center gap-2 rounded border border-zinc-800 bg-[#09090b] px-2.5 py-1 text-[11px] font-mono uppercase tracking-wider text-zinc-300 mb-2">
            <Bot className="h-3.5 w-3.5 text-purple-400" />
            Service 04 · Autonomous Remediation Agent
          </div>
          <h3 className="text-lg font-semibold text-zinc-100 tracking-tight">
            Gemini 2.5 Function-Calling Loop ·{' '}
            <span className="text-emerald-400 font-mono">Readiness 58 &rarr; 94</span>
          </h3>
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setPlaying((p) => !p)}
            className="inline-flex items-center gap-1.5 rounded-md border border-zinc-700 bg-zinc-900 hover:bg-zinc-800 px-3 py-2 text-xs font-mono text-zinc-100 transition-colors cursor-pointer"
          >
            {playing ? (
              <>
                <Pause className="h-3.5 w-3.5 text-amber-400" />
                Pause Tape
              </>
            ) : (
              <>
                <Play className="h-3.5 w-3.5 text-emerald-400" />
                Play Tool Loop
              </>
            )}
          </button>
          <button
            type="button"
            onClick={handleReplayTape}
            className="inline-flex items-center gap-1.5 rounded-md border border-zinc-800 bg-[#09090b] hover:bg-zinc-900 px-3 py-2 text-xs font-mono text-zinc-300 transition-colors cursor-pointer"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Restart (Step 1)
          </button>
        </div>
      </div>

      {/* Tool Orbit + Step Tape Player */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left: 9-Tool Orbit SVG */}
        <div className="lg:col-span-6 rounded-md border border-zinc-800 bg-[#121215] p-5 flex flex-col justify-between">
          <div>
            <span className="text-[11px] font-mono uppercase tracking-wider text-zinc-400">
              Sandbox Function-Calling Ring
            </span>
            <h4 className="text-sm font-semibold text-zinc-100 mt-0.5">
              9 Sandbox Tools Around Gemini Core
            </h4>
          </div>

          <ToolOrbitSVG
            calls={calls}
            activeIdx={activeIdx}
            onSelectCall={(idx) => {
              setPlaying(false);
              setActiveIdx(idx);
            }}
          />

          <div className="flex flex-wrap items-center justify-center gap-4 text-[11px] font-mono text-zinc-400">
            <span className="flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full bg-zinc-400" /> Inspect
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full bg-emerald-400" /> Edit / Write
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full bg-amber-400" /> Execute
            </span>
            <span className="flex items-center gap-1.5">
              <span className="h-2 w-2 rounded-full bg-purple-400" /> Verify
            </span>
          </div>
        </div>

        {/* Right: 15-Step Tool Call Tape & Active Call Inspector */}
        <div className="lg:col-span-6 rounded-md border border-zinc-800 bg-[#121215] p-5 flex flex-col justify-between space-y-4">
          <div>
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-mono uppercase tracking-wider text-zinc-400">
                Execution Trace Tape ({calls.length} Tool Invocations)
              </span>
              <span className="text-xs font-mono text-purple-400">
                Step {currentCall.step} of {calls.length}
              </span>
            </div>
            <h4 className="text-sm font-semibold text-zinc-100 mt-0.5">
              Click Any Step to Inspect Arguments &amp; Sandbox Result
            </h4>
          </div>

          {/* 15 Step Cells */}
          <div className="grid grid-cols-5 sm:grid-cols-5 gap-2">
            {calls.map((c, i) => {
              const tMeta = ORBIT_TOOLS.find((t) => t.name === c.tool);
              const isCurrent = i === activeIdx;
              const isPast = i < activeIdx;

              return (
                <button
                  key={c.step}
                  type="button"
                  onClick={() => {
                    setPlaying(false);
                    setActiveIdx(i);
                  }}
                  className={`rounded border px-2 py-2 text-left font-mono transition-all cursor-pointer ${
                    isCurrent
                      ? 'border-emerald-500 bg-emerald-500/15 text-zinc-100'
                      : isPast
                      ? 'border-zinc-700 bg-[#09090b] text-zinc-300'
                      : 'border-zinc-800/80 bg-[#09090b]/50 text-zinc-500'
                  }`}
                >
                  <div className="flex items-center justify-between text-[10px]">
                    <span>#{c.step}</span>
                    <span
                      className="h-1.5 w-1.5 rounded-full"
                      style={{ backgroundColor: tMeta?.color || '#a1a1aa' }}
                    />
                  </div>
                  <div className="text-[10px] font-semibold truncate mt-0.5">
                    {c.tool}()
                  </div>
                </button>
              );
            })}
          </div>

          {/* Active Call Card */}
          <div className="rounded-md border border-zinc-800 bg-[#09090b] p-4 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-mono text-zinc-400">
                STEP #{currentCall.step} INVOCATION
              </span>
              <span
                className="rounded border px-2 py-0.5 text-xs font-mono font-semibold"
                style={{
                  color: currentToolMeta?.color || '#10b981',
                  borderColor: 'rgba(255,255,255,0.12)',
                  backgroundColor: 'rgba(255,255,255,0.03)',
                }}
              >
                {currentCall.tool}()
              </span>
            </div>

            <div>
              <div className="text-[10px] font-mono uppercase text-zinc-500 mb-1">
                Arguments
              </div>
              <pre className="rounded border border-zinc-800/90 bg-[#121215] p-2.5 text-xs font-mono text-zinc-200 overflow-x-auto">
                {JSON.stringify(currentCall.args, null, 2)}
              </pre>
            </div>

            <div>
              <div className="text-[10px] font-mono uppercase text-zinc-500 mb-1">
                Sandbox Return Summary
              </div>
              <div className="rounded border border-emerald-500/20 bg-emerald-500/[0.05] px-3 py-2 text-xs font-mono text-emerald-300">
                &rarr; {currentCall.result_summary}
              </div>
            </div>
          </div>

          {/* Remaining Human Actions */}
          <div className="rounded border border-zinc-800 bg-[#09090b] p-3.5 space-y-1.5">
            <div className="flex items-center gap-1.5 text-[11px] font-mono uppercase text-amber-400 font-semibold">
              <Wrench className="h-3.5 w-3.5" />
              Post-Remediation Operator Notes
            </div>
            {DEMO_USER_ACTIONS.map((note, idx) => (
              <div key={idx} className="text-xs text-zinc-300 flex items-start gap-2">
                <span className="text-emerald-400 font-mono">{idx + 1}.</span>
                <span>{note}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Unified Git Diff Studio & Before/After Score */}
      {!compact && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-4 rounded-md border border-zinc-800 bg-[#121215] p-5 flex flex-col justify-between">
            <div>
              <span className="text-[11px] font-mono uppercase tracking-wider text-zinc-400">
                Verification Delta
              </span>
              <h4 className="text-sm font-semibold text-zinc-100 mt-0.5">
                Before &amp; After Readiness Audit
              </h4>
            </div>
            <ReadinessGauge
              value={DEMO_ANALYSIS_AFTER.readiness_score}
              ghost={DEMO_ANALYSIS_BEFORE.readiness_score}
            />
            <div className="text-xs font-mono text-zinc-400 text-center">
              5 files synthesized/patched · 134 insertions(+)
            </div>
          </div>

          <div className="lg:col-span-8 rounded-md border border-zinc-800 bg-[#121215] p-5 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <FileDiff className="h-4 w-4 text-emerald-400" />
                <h4 className="text-sm font-semibold text-zinc-100">
                  Synthesized Sandbox Patch (`git diff`)
                </h4>
              </div>
              <span className="text-xs font-mono text-emerald-400">
                Verified inside isolated container
              </span>
            </div>
            <SandboxDiffViewer diffText={DEMO_GIT_DIFF} />
          </div>
        </div>
      )}
    </div>
  );
}
