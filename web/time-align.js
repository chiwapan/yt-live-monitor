(function (root) {
  const MAX_INTERPOLATION_GAP_MS = 10 * 60 * 1000;

  function normalizePoints(data) {
    const byTime = new Map();
    for (const point of data || []) {
      if (!point || !Number.isFinite(point.x) || !Number.isFinite(point.y)) continue;
      byTime.set(point.x, point.y);
    }
    return Array.from(byTime, ([x, y]) => ({ x, y })).sort((a, b) => a.x - b.x);
  }

  function valueAt(points, x) {
    let low = 0;
    let high = points.length - 1;
    while (low <= high) {
      const mid = (low + high) >> 1;
      if (points[mid].x === x) return points[mid].y;
      if (points[mid].x < x) low = mid + 1;
      else high = mid - 1;
    }

    const before = points[high];
    const after = points[low];
    if (!before || !after) return null;
    const gap = after.x - before.x;
    if (gap <= 0 || gap > MAX_INTERPOLATION_GAP_MS) return null;

    const ratio = (x - before.x) / gap;
    return Math.round(before.y + (after.y - before.y) * ratio);
  }

  function alignDatasets(datasets) {
    const normalized = (datasets || []).map(dataset => ({
      dataset: dataset,
      points: normalizePoints(dataset.data),
    }));
    const timeline = Array.from(new Set(normalized.flatMap(series => series.points.map(point => point.x))))
      .sort((a, b) => a - b);

    return normalized.map(series => Object.assign({}, series.dataset, {
      data: timeline.map(x => ({ x: x, y: valueAt(series.points, x) })),
    }));
  }

  const api = { alignDatasets: alignDatasets };
  root.LiveMonitorTimeAlign = api;
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
