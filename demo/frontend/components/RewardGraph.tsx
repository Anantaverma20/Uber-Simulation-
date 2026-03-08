"use client";

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from "recharts";
import type { TrajectoryStep } from "@/app/types";

interface RewardGraphProps {
  trajectory: TrajectoryStep[];
  currentStepIndex: number;
}

export default function RewardGraph({
  trajectory,
  currentStepIndex,
}: RewardGraphProps) {
  let running = 0;
  const data = trajectory.map((t) => {
    running += t.reward;
    return {
      step: t.step,
      cumulative: Number(running.toFixed(4)),
      stepReward: t.reward,
    };
  });

  const currentStepValue =
    data[currentStepIndex] != null ? data[currentStepIndex].step : undefined;

  return (
    <div className="h-64 w-full rounded-lg border border-zinc-200 bg-white p-2 dark:border-zinc-700 dark:bg-zinc-900">
      <h3 className="mb-1 text-sm font-semibold text-zinc-900 dark:text-zinc-100">
        Reward over time (cumulative)
      </h3>
      <ResponsiveContainer width="100%" height="90%">
        <LineChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" className="stroke-zinc-200 dark:stroke-zinc-700" />
          <XAxis
            dataKey="step"
            tick={{ fontSize: 10 }}
            className="text-zinc-600 dark:text-zinc-400"
          />
          <YAxis
            tick={{ fontSize: 10 }}
            className="text-zinc-600 dark:text-zinc-400"
          />
          <Tooltip
            contentStyle={{
              backgroundColor: "var(--background)",
              border: "1px solid var(--foreground)/0.1",
              borderRadius: "6px",
            }}
            formatter={(value: number) => [value.toFixed(4), "Cumulative"]}
            labelFormatter={(step) => `Step ${step}`}
          />
          {currentStepValue != null && (
            <ReferenceLine
              x={currentStepValue}
              stroke="#0ea5e9"
              strokeDasharray="3 3"
            />
          )}
          <Line
            type="monotone"
            dataKey="cumulative"
            stroke="#0ea5e9"
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4 }}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
