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

const _r = <String, List<double>>{
  'problem_importance': [8, 9, 8, 7, 9, 8, 8],
  'audience_potential': [7, 8, 7, 7, 8, 7, 6],
  'differentiation': [6, 7, 5, 6, 7, 6, 6],
  'monetization': [5, 6, 6, 5, 7, 6, 5],
  'development_simplicity': [9, 8, 9, 9, 8, 9, 8],
  'free_feasibility': [9, 9, 8, 9, 8, 8, 9],
  'viral_potential': [5, 6, 4, 6, 5, 5, 7],
  'scalability': [7, 7, 8, 6, 7, 8, 7],
};

const sampleIdeas = <SampleIdea>[
  SampleIdea(
    nameEn: 'Water Reminder',
    nameAr: 'تذكير شرب الماء',
    descEn: 'Offline water tracker with smart reminders and a home-screen widget.',
    descAr: 'متتبع لشرب الماء يعمل دون إنترنت مع تذكيرات ذكية وودجت للشاشة الرئيسية.',
    ratings: _r,
    evidenceStrength: {
      'problem_importance': 0.8,
      'audience_potential': 0.4,
      'differentiation': 1.0,
      'monetization': 0.0,
      'development_simplicity': 0.8,
      'free_feasibility': 0.8,
      'viral_potential': 0.0,
      'scalability': 0.4,
    },
    votes: {
      'innovation': true,
      'market_research': true,
      'business': false,
      'cto': true,
      'creative': true,
      'development': true,
      'qa_security': true,
    },
    strengthsEn: ['Clear daily use case', 'Works fully offline'],
    strengthsAr: ['حالة استخدام يومية واضحة', 'يعمل دون اتصال بالكامل'],
    weaknessesEn: ['Crowded category', 'Weak monetization'],
    weaknessesAr: ['فئة مزدحمة بالمنافسين', 'ربحية ضعيفة'],
    risksEn: ['Many free competitors', 'Low switching cost'],
    risksAr: ['منافسون مجانيون كثر', 'تكلفة انتقال منخفضة'],
  ),
  SampleIdea(
    nameEn: 'Focus Timer',
    nameAr: 'مؤقت التركيز',
    descEn: 'Pomodoro timer with offline stats and a distraction log.',
    descAr: 'مؤقت بومودورو مع إحصاءات دون إنترنت وسجل للمشتتات.',
    ratings: {
      'problem_importance': [6, 5, 7, 6, 6, 4, 6],
      'audience_potential': [6, 7, 5, 6, 6, 8, 6],
      'differentiation': [5, 6, 4, 5, 3, 5, 6],
      'monetization': [5, 4, 6, 5, 5, 3, 5],
      'development_simplicity': [7, 8, 6, 7, 7, 9, 7],
      'free_feasibility': [7, 6, 8, 7, 5, 7, 7],
      'viral_potential': [6, 5, 7, 6, 6, 4, 6],
      'scalability': [5, 6, 4, 5, 6, 3, 5],
    },
    evidenceStrength: {
      'problem_importance': 0.4,
      'audience_potential': 0.4,
      'differentiation': 0.0,
      'monetization': 0.0,
      'development_simplicity': 0.8,
      'free_feasibility': 0.8,
      'viral_potential': 0.4,
      'scalability': 0.0,
    },
    votes: {
      'innovation': true,
      'market_research': false,
      'business': false,
      'cto': true,
      'creative': true,
      'development': true,
      'qa_security': true,
    },
    strengthsEn: ['Simple to build', 'No account needed'],
    strengthsAr: ['سهل البناء', 'لا يحتاج حساباً'],
    weaknessesEn: ['Very crowded category', 'Little differentiation'],
    weaknessesAr: ['فئة مزدحمة جداً', 'تميز ضعيف'],
    risksEn: ['Hard to retain users'],
    risksAr: ['صعوبة في الحفاظ على المستخدمين'],
  ),
];
