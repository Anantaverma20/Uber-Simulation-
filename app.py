"""
Hugging Face Spaces entry point. Serves the demo API and a simple HTML UI on port 7860.
"""

from fastapi.responses import HTMLResponse

from demo.api.main import app

# Override root with HTML UI for HF Spaces
@app.get("/", response_class=HTMLResponse)
def ui():
    return """
<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>OpenEnv Dispatch Demo</title>
  <style>
    * { box-sizing: border-box; }
    body { font-family: system-ui, sans-serif; margin: 0; padding: 1rem; background: #f4f4f5; }
    .container { max-width: 900px; margin: 0 auto; }
    h1 { font-size: 1.25rem; margin-bottom: 1rem; }
    .controls { display: flex; flex-wrap: wrap; gap: 1rem; align-items: center; margin-bottom: 1rem; padding: 1rem; background: white; border-radius: 8px; }
    select { padding: 0.5rem 0.75rem; border: 1px solid #ccc; border-radius: 6px; font-size: 0.9rem; }
    label { display: flex; align-items: center; gap: 0.5rem; font-size: 0.9rem; }
    button { padding: 0.5rem 1rem; border-radius: 6px; font-weight: 500; cursor: pointer; border: none; }
    .run { background: #18181b; color: white; }
    .run:hover:not(:disabled) { background: #27272a; }
    .run:disabled { opacity: 0.5; cursor: not-allowed; }
    .results { margin-top: 1rem; padding: 1rem; background: white; border-radius: 8px; white-space: pre-wrap; font-family: monospace; font-size: 0.85rem; max-height: 400px; overflow: auto; }
    .error { color: #dc2626; }
    .success { color: #16a34a; }
  </style>
</head>
<body>
  <div class="container">
    <h1>OpenEnv Dispatch Demo</h1>
    <div class="controls">
      <select id="drift">
        <option value="schema">Drift: Schema</option>
        <option value="api">Drift: API</option>
        <option value="policy">Drift: Policy</option>
        <option value="none">Drift: None</option>
      </select>
      <label><input type="checkbox" id="useAgent" checked> Use agent</label>
      <button class="run" id="run">Run episode</button>
    </div>
    <div id="output" class="results"></div>
  </div>
  <script>
    const drift = document.getElementById('drift');
    const useAgent = document.getElementById('useAgent');
    const runBtn = document.getElementById('run');
    const output = document.getElementById('output');

    runBtn.onclick = async () => {
      runBtn.disabled = true;
      output.textContent = 'Running...';
      try {
        const res = await fetch('/run_episode', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            drift_type: drift.value,
            use_agent: useAgent.checked
          })
        });
        const data = await res.json();
        const phaseLabels = ['Request', 'Match', 'Fare', 'Confirm', 'Payment', 'Done'];
        const last = data.trajectory[data.trajectory.length - 1];
        const phase = last?.state?.phase ?? 0;
        output.innerHTML = '<span class="' + (data.success ? 'success' : '') + '">' +
          'Success: ' + data.success + ' | Steps: ' + data.steps + ' | Reward: ' + data.total_reward.toFixed(2) +
          ' | Phase: ' + (phaseLabels[phase] || phase) + ' | Agent: ' + data.agent_used + '</span>\\n\\n' +
          JSON.stringify(data, null, 2);
      } catch (e) {
        output.innerHTML = '<span class="error">' + e.message + '</span>';
      }
      runBtn.disabled = false;
    };
  </script>
</body>
</html>
"""
