"use client";

import { formatDriftSpec } from "@/app/types";

interface DriftSidebarProps {
  driftType: string;
  activeDrifts: string[];
}

export default function DriftSidebar({ driftType, activeDrifts }: DriftSidebarProps) {
  return (
    <div className="rounded-lg border border-zinc-200 bg-white p-4 shadow-sm dark:border-zinc-700 dark:bg-zinc-900">
      <h3 className="mb-2 font-semibold text-zinc-900 dark:text-zinc-100">
        Schema / API / Policy drift
      </h3>
      {driftType === "none" || activeDrifts.length === 0 ? (
        <p className="text-sm text-zinc-500 dark:text-zinc-400">No drift applied.</p>
      ) : (
        <ul className="list-inside list-disc space-y-1 text-sm text-zinc-700 dark:text-zinc-300">
          <li className="font-medium text-amber-700 dark:text-amber-400">
            Type: {driftType}
          </li>
          {activeDrifts.map((d) => (
            <li key={d}>{formatDriftSpec(d)}</li>
          ))}
        </ul>
      )}
    </div>
  );
}
