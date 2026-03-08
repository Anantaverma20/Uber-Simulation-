"use client";

import type { TrajectoryStep } from "@/app/types";
import { ACTION_LABELS } from "@/app/types";

interface ActionsSidebarProps {
  trajectory: TrajectoryStep[];
  currentStepIndex: number;
}

export default function ActionsSidebar({
  trajectory,
  currentStepIndex,
}: ActionsSidebarProps) {
  const actionsTaken = trajectory
    .filter((t) => t.action !== undefined && t.action !== 0)
    .map((t) => ({ step: t.step, action: t.action! }));

  return (
    <div className="rounded-lg border border-zinc-200 bg-white p-4 shadow-sm dark:border-zinc-700 dark:bg-zinc-900">
      <h3 className="mb-2 font-semibold text-zinc-900 dark:text-zinc-100">
        Actions taken
      </h3>
      {actionsTaken.length === 0 ? (
        <p className="text-sm text-zinc-500 dark:text-zinc-400">
          No repair actions yet.
        </p>
      ) : (
        <ul className="space-y-2 text-sm">
          {actionsTaken.map(({ step, action }) => (
            <li
              key={step}
              className={
                step === currentStepIndex
                  ? "rounded bg-zinc-100 px-2 py-1 font-medium dark:bg-zinc-800"
                  : ""
              }
            >
              <span className="text-zinc-500 dark:text-zinc-400">Step {step}:</span>{" "}
              {ACTION_LABELS[action] ?? `Action ${action}`}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
