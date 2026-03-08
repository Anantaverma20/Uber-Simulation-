"use client";

import type { TrajectoryStep } from "@/app/types";

interface RewardsSidebarProps {
  trajectory: TrajectoryStep[];
  totalReward: number;
  success: boolean;
  currentStepIndex: number;
}

export default function RewardsSidebar({
  trajectory,
  totalReward,
  success,
  currentStepIndex,
}: RewardsSidebarProps) {
  let running = 0;
  const rows = trajectory.map((t) => {
    running += t.reward;
    return { step: t.step, reward: t.reward, running };
  });

  return (
    <div className="rounded-lg border border-zinc-200 bg-white p-4 shadow-sm dark:border-zinc-700 dark:bg-zinc-900">
      <h3 className="mb-2 font-semibold text-zinc-900 dark:text-zinc-100">
        Rewards / penalties
      </h3>
      <div className="mb-2 flex items-center gap-2">
        <span
          className={
            success
              ? "rounded bg-emerald-100 px-2 py-0.5 text-sm font-medium text-emerald-800 dark:bg-emerald-900/50 dark:text-emerald-300"
              : "rounded bg-red-100 px-2 py-0.5 text-sm font-medium text-red-800 dark:bg-red-900/50 dark:text-red-300"
          }
        >
          {success ? "Success" : "Failed"}
        </span>
        <span className="text-sm font-medium text-zinc-700 dark:text-zinc-300">
          Total: {totalReward.toFixed(3)}
        </span>
      </div>
      <div className="max-h-48 overflow-y-auto">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-zinc-200 dark:border-zinc-700">
              <th className="py-1 pr-2">Step</th>
              <th className="py-1 pr-2">Reward</th>
              <th className="py-1">Cumul.</th>
            </tr>
          </thead>
          <tbody>
            {rows.map(({ step, reward, running: cumul }) => (
              <tr
                key={step}
                className={
                  step === currentStepIndex
                    ? "bg-zinc-100 dark:bg-zinc-800"
                    : "border-b border-zinc-100 dark:border-zinc-800"
                }
              >
                <td className="py-0.5 pr-2">{step}</td>
                <td
                  className={`py-0.5 pr-2 ${
                    reward > 0
                      ? "text-emerald-600 dark:text-emerald-400"
                      : reward < 0
                        ? "text-red-600 dark:text-red-400"
                        : "text-zinc-500"
                  }`}
                >
                  {reward.toFixed(3)}
                </td>
                <td className="py-0.5 text-zinc-600 dark:text-zinc-400">
                  {cumul.toFixed(3)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
