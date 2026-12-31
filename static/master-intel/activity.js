// One trailing window on the lesson clock. Keep the match average independent.
const seconds = 15;

export function activityReader(plan, trace) {
  const loops = trace?.action_loops;
  const last = trace?.end_loop;
  const rate = plan.rate;
  if (!Array.isArray(loops) || !loops.length || loops.length > 100000
      || ![16, 22.4].includes(rate) || trace.loops_per_second !== rate
      || !Number.isInteger(last) || last <= 0 || last > 28801 * rate
      || trace.player_id !== plan.pid || trace.digest_sha256 !== plan.digest
      || !/^[0-9a-f]{64}$/.test(plan.digest)
      || loops.some((n,i) => !Number.isInteger(n) || n < 0 || n > last || n < loops[i-1])) return null;

  // Count events up to and including this loop, including simultaneous inputs.
  function through(at) {
    let low = 0, high = loops.length;
    while (low < high) {
      const mid = (low + high) >>> 1;
      if (loops[mid] <= at) low = mid + 1;
      else high = mid;
    }
    return low;
  }
  return loop => {
    if (!Number.isInteger(loop) || loop < 0 || loop > last) return null;
    const end = through(loop);
    let right = end;
    const bars = [];
    // Each bucket is (start, end]. Integer fifths preserve 22.4 loops/second.
    for (let i = 1; i <= seconds; i++) {
      const left = through(Math.floor((5*loop - i*(rate*5)) / 5));
      bars.push(right - left);
      right = left;
    }
    const count = end - right;
    return {count, apm:loop < seconds*rate ? null : count * (60/seconds), bars:bars.reverse()};
  };
}

export function bindActivity(node, plan, trace) {
  const read = activityReader(plan, trace);
  node.hidden = false;
  node.innerHTML = '<svg width="60" height="18" viewBox="0 0 60 18" aria-hidden="true"><path stroke="currentColor" stroke-width="2.5"/></svg><b></b><small></small>';
  const path = node.querySelector("path");
  const score = node.querySelector("b");
  const detail = node.querySelector("small");
  return loop => {
    const sample = read?.(loop);
    let title = "Activity unavailable for this player at this time.";
    if (!sample) {
      score.textContent = "Activity —";
      detail.textContent = "";
      path.setAttribute("d", "");
    } else {
      const {count, apm, bars} = sample;
      const actions = count + (count === 1 ? " action" : " actions");
      const full = apm !== null;
      score.textContent = full ? "~" + apm + " APM" : actions;
      detail.textContent = full ? actions + " · 15s" : "since start";
      title = (full ? actions + " in the last 15 seconds × 4 ≈ " + apm + " actions per minute."
                    : actions + " since the start. The rate appears after 15 seconds.")
        + " Counts commands, selections and control groups each second. SC2 calculates match APM separately. Speed alone cannot measure skill.";
      const peak = Math.max(1, ...bars);
      path.setAttribute("d", bars.map((n,i) => n ? "M" + (2+i*4) + " 18V" + (18-17*n/peak) : "").join(""));
    }
    node.title = title;
    node.setAttribute("aria-label", title);
  };
}
