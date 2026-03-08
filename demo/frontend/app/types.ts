export interface PickupDropoff {
  lat: number;
  lon: number;
}

export interface TrajectoryStep {
  step: number;
  action?: number;
  observation?: number[];
  state: {
    phase: number;
    trip_id?: string | null;
    driver_id?: string | null;
    fare_total?: number | null;
    last_error_code: number;
    steps: number;
    drift_applied: boolean;
    repaired: boolean;
  };
  reward: number;
  terminated?: boolean;
  truncated?: boolean;
}

export interface RunEpisodeResponse {
  trajectory: TrajectoryStep[];
  success: boolean;
  total_reward: number;
  steps: number;
  agent_used: boolean;
  pickup: PickupDropoff;
  dropoff: PickupDropoff;
  drift_type: string;
  active_drifts: string[];
}

export const PHASE_LABELS: Record<number, string> = {
  0: "Request",
  1: "Matched",
  2: "Fare calculated",
  3: "Confirmed",
  4: "Paid",
  5: "Failed",
};

export const ACTION_LABELS: Record<number, string> = {
  0: "No-op",
  1: "Remap base_fare → initial_price",
  2: "Use /dispatch/v2",
  3: "Recalculate fare",
  4: "Retry with policy",
  5: "Add premium driver",
};

export function formatDriftSpec(spec: string): string {
  if (spec === "base_fare_to_initial_price")
    return "Schema: base_fare → initial_price";
  if (spec === "match_to_dispatch_v2")
    return "API: /match_driver → /dispatch/v2";
  if (spec === "min_rating_4_7") return "Policy: min rating 4.7";
  return spec;
}
