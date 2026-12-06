/// Sample data for the Milestone 1 interface. Every screen that shows it
/// carries a SAMPLE DATA banner (design spec rule); it is replaced by live
/// backend data in a later milestone.
library;

/// One of the eight AI managers (plan sec. 3), with sample runtime status.
class SampleManager {
  const SampleManager(this.key, this.status, this.provider, this.lastRunEn, this.lastRunAr);
  final String key;
  final String status; // ok | degraded | idle | failed
  final String provider;
  final String lastRunEn;
  final String lastRunAr;
}

const sampleManagers = <SampleManager>[
  SampleManager('innovation', 'ok', 'gemini-2.0-flash', '2 h ago', 'قبل ساعتين'),
  SampleManager('market_research', 'ok', 'gemini-2.0-flash', '2 h ago', 'قبل ساعتين'),
  SampleManager('business', 'ok', 'gemini-2.0-flash', '2 h ago', 'قبل ساعتين'),
  SampleManager('cto', 'degraded', 'ollama: llama3.1', '3 h ago', 'قبل ٣ ساعات'),
  SampleManager('creative', 'ok', 'gemini-2.0-flash', '2 h ago', 'قبل ساعتين'),
  SampleManager('development', 'idle', 'ollama: llama3.1', 'never', 'لم يعمل بعد'),
  SampleManager('qa_security', 'idle', 'ollama: llama3.1', 'never', 'لم يعمل بعد'),
  SampleManager('ceo', 'ok', 'gemini-2.0-flash', '2 h ago', 'قبل ساعتين'),
];

/// A sample scored idea: manager ratings (7 rating managers, 0-10 each) and
/// per-criterion evidence strengths (0-1). The displayed score is always
/// computed from these inputs by data/scoring.dart, never hardcoded.
class SampleIdea {
  const SampleIdea({
    required this.nameEn,
    required this.nameAr,
    required this.descEn,
    required this.descAr,
    required this.ratings,
    required this.evidenceStrength,
    required this.votes,
    required this.strengthsEn,
    required this.strengthsAr,
    required this.weaknessesEn,
    required this.weaknessesAr,
    required this.risksEn,
    required this.risksAr,
  });
  final String nameEn, nameAr, descEn, descAr;
  final Map<String, List<double>> ratings;
  final Map<String, double> evidenceStrength;

  /// manager key -> approved?
  final Map<String, bool> votes;
  final List<String> strengthsEn, strengthsAr, weaknessesEn, weaknessesAr, risksEn, risksAr;
}


/// Clean version (Dec 5): no baked-in sample ideas. Real ideas come from
/// live Generate runs and the on-device saved-ideas store; nothing here is
/// presented as if it were a real record.
const sampleIdeas = <SampleIdea>[];
