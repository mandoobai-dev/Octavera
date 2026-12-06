/// Deterministic scoring, a line-by-line Dart port of
/// backend/octavera/scoring.py. The plan rule (sec. 5): the final score is
/// computed by code, never invented by the AI. The AI only supplies the
/// per-criterion ratings and evidence strengths that feed these formulas.

/// (key, weight) in plan order; weights sum to 100.
const criteria = <String, int>{
  'problem_importance': 15,
  'audience_potential': 15,
  'differentiation': 15,
  'monetization': 15,
  'development_simplicity': 10,
  'free_feasibility': 10,
  'viral_potential': 10,
  'scalability': 10,
};

double median(List<double> values) {
  final s = [...values]..sort();
  final n = s.length;
  return n.isOdd ? s[n ~/ 2] : (s[n ~/ 2 - 1] + s[n ~/ 2]) / 2;
}

/// Points for one criterion: median manager rating, normalized, times weight.
double criterionPoints(String key, List<double> ratings) =>
    median(ratings) / 10 * criteria[key]!;

/// Python's round() is banker's rounding; match it so app and backend agree.
int roundHalfEven(double v) {
  final floor = v.floor();
  final diff = v - floor;
  if (diff < 0.5) return floor;
  if (diff > 0.5) return floor + 1;
  return floor.isEven ? floor : floor + 1;
}

int overallScore(Map<String, List<double>> ratings) {
  var total = 0.0;
  for (final e in ratings.entries) {
    total += criterionPoints(e.key, e.value);
  }
  return roundHalfEven(total);
}

/// Evidence confidence 0-100: per-criterion strengths weighted by the
/// criterion weights (backend Evidence Confidence formula).
double evidenceConfidence(Map<String, double> strengths) {
  var total = 0.0;
  for (final e in strengths.entries) {
    total += e.value * criteria[e.key]!;
  }
  return total;
}

/// Band thresholds 85/70/50, reused from Council (logged as an open point).
String bandFor(int score) =>
    score >= 85 ? 'exceptional' : score >= 70 ? 'strong' : score >= 50 ? 'good' : 'postpone';

String formatPoints(double p) =>
    p == p.roundToDouble() ? p.toInt().toString() : p.toStringAsFixed(1);
