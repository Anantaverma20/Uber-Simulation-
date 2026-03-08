"use client";

import dynamic from "next/dynamic";
import { useState, useCallback, useRef } from "react";
import { runEpisode } from "./api";
import type { RunEpisodeResponse } from "./types";
import { PHASE_LABELS } from "./types";
import DriftSidebar from "@/components/DriftSidebar";
import ActionsSidebar from "@/components/ActionsSidebar";
import RewardsSidebar from "@/components/RewardsSidebar";
import RewardGraph from "@/components/RewardGraph";

const RideMap = dynamic(() => import("@/components/RideMap"), { ssr: false });

const DRIFT_OPTIONS = [
  { value: "schema", label: "Schema" },
  { value: "api", label: "API" },
  { value: "policy", label: "Policy" },
  { value: "none", label: "None" },
] as const;

const PLAY_MS = 400;

export default function Home() {
  const [episode, setEpisode] = useState<RunEpisodeResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [driftType, setDriftType] = useState<"schema" | "api" | "policy" | "none">("schema");
  const [useAgent, setUseAgent] = useState(true);
  const [currentStepIndex, setCurrentStepIndex] = useState(0);
  const [isPlaying, setIsPlaying] = useState(false);
  const intervalRef = useRef<ReturnType<typeof setInterval> | null>(null);

  const trajectory = episode?.trajectory ?? [];
  const totalSteps = trajectory.length;
  const progress =
    totalSteps <= 1 ? 0 : currentStepIndex / (totalSteps - 1);

  const stopPlayback = useCallback(() => {
    if (intervalRef.current) {
      clearInterval(intervalRef.current);
      intervalRef.current = null;
    }
    setIsPlaying(false);
  }, []);

  const startPlayback = useCallback(() => {
    if (totalSteps <= 1) return;
    stopPlayback();
    setCurrentStepIndex(0);
    setIsPlaying(true);
    intervalRef.current = setInterval(() => {
      setCurrentStepIndex((i) => {
        if (i >= totalSteps - 1) {
          stopPlayback();
          return totalSteps - 1;
        }
        return i + 1;
      });
    }, PLAY_MS);
  }, [totalSteps, stopPlayback]);

  const handleRunEpisode = async () => {
    setLoading(true);
    setError(null);
    setEpisode(null);
    setCurrentStepIndex(0);
    stopPlayback();
    try {
      const res = await runEpisode({ drift_type: driftType, use_agent: useAgent });
      setEpisode(res);
      setCurrentStepIndex(0);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to run episode");
    } finally {
      setLoading(false);
    }
  };

  const currentState = trajectory[currentStepIndex]?.state;
  const phaseLabel = currentState?.phase != null ? PHASE_LABELS[currentState.phase] ?? `Phase ${currentState.phase}` : null;

  return (
    <div className="flex min-h-screen flex-col bg-zinc-100 dark:bg-zinc-950">
      <header className="border-b border-zinc-200 bg-white px-4 py-3 dark:border-zinc-800 dark:bg-zinc-900">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-4">
          <h1 className="text-xl font-bold text-zinc-900 dark:text-zinc-100">
            OpenEnv Dispatch Demo
          </h1>
          <div className="flex flex-wrap items-center gap-3">
            <select
              value={driftType}
              onChange={(e) =>
                setDriftType(e.target.value as "schema" | "api" | "policy" | "none")
              }
              className="rounded border border-zinc-300 bg-white px-3 py-1.5 text-sm dark:border-zinc-600 dark:bg-zinc-800 dark:text-zinc-100"
            >
              {DRIFT_OPTIONS.map((o) => (
                <option key={o.value} value={o.value}>
                  Drift: {o.label}
                </option>
              ))}
            </select>
            <label className="flex items-center gap-2 text-sm text-zinc-700 dark:text-zinc-300">
              <input
                type="checkbox"
                checked={useAgent}
                onChange={(e) => setUseAgent(e.target.checked)}
                className="rounded"
              />
              Use agent
            </label>
            <button
              onClick={handleRunEpisode}
              disabled={loading}
              className="rounded bg-zinc-900 px-4 py-2 text-sm font-medium text-white hover:bg-zinc-800 disabled:opacity-50 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-200"
            >
              {loading ? "Running…" : "Run episode"}
            </button>
            {episode && (
              <button
                onClick={isPlaying ? stopPlayback : startPlayback}
                className="rounded bg-sky-600 px-4 py-2 text-sm font-medium text-white hover:bg-sky-700 dark:bg-sky-500 dark:hover:bg-sky-600"
              >
                {isPlaying ? "Pause" : "Play"}
              </button>
            )}
          </div>
          {phaseLabel && (
            <span className="text-sm text-zinc-600 dark:text-zinc-400">
              Current: {phaseLabel}
            </span>
          )}
        </div>
        {error && (
          <p className="mt-2 text-sm text-red-600 dark:text-red-400">{error}</p>
        )}
      </header>

      <main className="flex flex-1 flex-col gap-4 p-4 lg:flex-row">
        <aside className="flex w-full flex-col gap-4 lg:w-72 lg:flex-shrink-0">
          {episode && (
            <>
              <DriftSidebar
                driftType={episode.drift_type}
                activeDrifts={episode.active_drifts}
              />
              <ActionsSidebar
                trajectory={trajectory}
                currentStepIndex={currentStepIndex}
              />
            </>
          )}
        </aside>

        <section className="min-h-[320px] flex-1 rounded-lg border border-zinc-200 bg-white overflow-hidden dark:border-zinc-700 dark:bg-zinc-900">
          {episode ? (
            <RideMap
              pickup={episode.pickup}
              dropoff={episode.dropoff}
              progress={progress}
              className="min-h-[320px]"
            />
          ) : (
            <div className="flex min-h-[320px] items-center justify-center text-zinc-500 dark:text-zinc-400">
              Run an episode to see the map.
            </div>
          )}
        </section>

        <aside className="flex w-full flex-col gap-4 lg:w-72 lg:flex-shrink-0">
          {episode && (
            <RewardsSidebar
              trajectory={trajectory}
              totalReward={episode.total_reward}
              success={episode.success}
              currentStepIndex={currentStepIndex}
            />
          )}
        </aside>
      </main>

      {episode && (
        <div className="border-t border-zinc-200 bg-white p-4 dark:border-zinc-800 dark:bg-zinc-900">
          <RewardGraph
            trajectory={trajectory}
            currentStepIndex={currentStepIndex}
          />
        </div>
      )}
    </div>
  );
}
