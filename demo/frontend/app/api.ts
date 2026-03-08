import type { RunEpisodeResponse } from "./types";

const DEMO_API = process.env.NEXT_PUBLIC_DEMO_API_URL ?? "http://localhost:8001";

export interface RunEpisodeParams {
  drift_type: "schema" | "api" | "policy" | "none";
  use_agent?: boolean;
}

export async function runEpisode(
  params: RunEpisodeParams
): Promise<RunEpisodeResponse> {
  const res = await fetch(`${DEMO_API}/run_episode`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      drift_type: params.drift_type,
      use_agent: params.use_agent ?? true,
    }),
  });
  if (!res.ok) throw new Error(`run_episode failed: ${res.status}`);
  return res.json();
}
