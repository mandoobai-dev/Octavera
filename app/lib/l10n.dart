import 'package:flutter/widgets.dart';

/// Manual AR/EN strings (plan sec. 12: Arabic and English localization, RTL).
/// The string set is small and owned by us, so no external l10n package.
class S {
  S(this.locale);
  final Locale locale;
  bool get isAr => locale.languageCode == 'ar';

  static S of(BuildContext context) => S(Localizations.localeOf(context));
  static const supportedLocales = [Locale('en'), Locale('ar')];

  static const _arabicDigits = ['٠', '١', '٢', '٣', '٤', '٥', '٦', '٧', '٨', '٩'];

  /// Arabic-Indic numerals when the UI language is Arabic (design spec).
  String digits(num value) {
    final s = value.toString();
    if (!isAr) return s;
    return s
        .replaceAllMapped(RegExp('[0-9]'), (m) => _arabicDigits[int.parse(m.group(0)!)])
        .replaceAll('.', '٫');
  }

  /// Same conversion for an already formatted number string.
  String digitsText(String s) {
    if (!isAr) return s;
    return s
        .replaceAllMapped(RegExp('[0-9]'), (m) => _arabicDigits[int.parse(m.group(0)!)])
        .replaceAll('.', '٫');
  }

  String get appTitle => isAr ? 'أوكتافيرا' : 'Octavera';
  String get navHome => isAr ? 'الرئيسية' : 'Home';
  String get navIdeas => isAr ? 'الأفكار' : 'Ideas';
  String get navManagers => isAr ? 'المدراء' : 'Managers';
  String get navBuilds => isAr ? 'البناء' : 'Builds';
  String get navApps => isAr ? 'تطبيقاتي' : 'Apps';
  String get drawerGallery => isAr ? 'معرض التصميم' : 'Design gallery';
  String get drawerSettings => isAr ? 'الإعدادات' : 'Settings';
  String get drawerProviders => isAr ? 'مزودو الذكاء' : 'Providers';
  String get drawerLogs => isAr ? 'السجلات' : 'Logs';
  String get drawerLanguage => isAr ? 'اللغة' : 'Language';
  String get sampleData => isAr ? 'بيانات تجريبية' : 'SAMPLE DATA';

  String get dashboard => isAr ? 'لوحة التحكم' : 'Dashboard';
  String get statTotalIdeas => isAr ? 'إجمالي الأفكار' : 'Total ideas';
  String get statApproved => isAr ? 'أفكار معتمدة' : 'Approved ideas';
  String get statRejected => isAr ? 'أفكار مرفوضة' : 'Rejected ideas';
  String get statAppsGenerated => isAr ? 'تطبيقات مولدة' : 'Apps generated';
  String get statBuildsOk => isAr ? 'بناء ناجح' : 'Successful builds';
  String get statBuildsFailed => isAr ? 'بناء فاشل' : 'Failed builds';
  String get statActiveTasks => isAr ? 'مهام نشطة' : 'Active manager tasks';
  String get actionSampleReport => isAr ? 'عرض تقرير التقييم التجريبي' : 'View sample scoring report';
  String get latestIdeas => isAr ? 'أحدث الأفكار' : 'Latest ideas';

  String get managersTitle => isAr ? 'المدراء الثمانية' : 'AI MANAGERS';
  String get providerLabel => isAr ? 'المزود' : 'PROVIDER';
  String get lastRunLabel => isAr ? 'آخر تشغيل' : 'LAST RUN';
  String get never => isAr ? 'لم يعمل بعد' : 'never';
  String get statusOk => isAr ? 'يعمل' : 'Operational';
  String get statusDegraded => isAr ? 'متدهور' : 'Degraded';
  String get statusIdle => isAr ? 'خامل' : 'Idle';
  String statusLabel(String key) => switch (key) {
        'ok' => statusOk,
        'degraded' => statusDegraded,
        'idle' => statusIdle,
        _ => isAr ? 'فشل' : 'Failed',
      };

  String get scoreOverall => isAr ? 'النتيجة الإجمالية' : 'OVERALL SCORE';
  String get evidenceConfidence => isAr ? 'ثقة الأدلة' : 'EVIDENCE CONFIDENCE';
  String get criteriaTitle => isAr ? 'معايير التقييم' : 'SCORING CRITERIA';
  String get votesTitle => isAr ? 'أصوات المدراء' : 'MANAGER VOTES';
  String get strengthsTitle => isAr ? 'نقاط القوة' : 'STRENGTHS';
  String get weaknessesTitle => isAr ? 'نقاط الضعف' : 'WEAKNESSES';
  String get risksTitle => isAr ? 'المخاطر' : 'RISKS';
  String get recommendationTitle => isAr ? 'التوصية' : 'RECOMMENDATION';
  String get voteApprove => isAr ? 'موافق' : 'Approve';
  String get voteReject => isAr ? 'رافض' : 'Reject';

  String criterionName(String key) => (isAr ? const {
        'problem_importance': 'أهمية المشكلة',
        'audience_potential': 'حجم الجمهور',
        'differentiation': 'التميز والمنافسة',
        'monetization': 'إمكانية الربح',
        'development_simplicity': 'سهولة التطوير',
        'free_feasibility': 'إمكانية التنفيذ المجاني',
        'viral_potential': 'قابلية الانتشار',
        'scalability': 'قابلية التوسع',
      } : const {
        'problem_importance': 'Problem importance',
        'audience_potential': 'Audience potential',
        'differentiation': 'Differentiation and competition',
        'monetization': 'Monetization potential',
        'development_simplicity': 'Development simplicity',
        'free_feasibility': 'Free implementation feasibility',
        'viral_potential': 'Viral potential',
        'scalability': 'Long-term scalability',
      })[key]!;

  String managerName(String key) => (isAr ? const {
        'innovation': 'مدير الابتكار',
        'market_research': 'مدير أبحاث السوق',
        'business': 'المدير التجاري',
        'cto': 'المدير التقني',
        'creative': 'مدير التصميم',
        'development': 'مدير البرمجة',
        'qa_security': 'مدير الجودة والأمان',
        'ceo': 'المدير التنفيذي',
      } : const {
        'innovation': 'Chief Innovation Officer',
        'market_research': 'Market Research Director',
        'business': 'Business Director',
        'cto': 'CTO / Technical Architect',
        'creative': 'Creative Director',
        'development': 'Development Director',
        'qa_security': 'QA and Security Director',
        'ceo': 'CEO / Executive Director',
      })[key]!;

  String managerRole(String key) => (isAr ? const {
        'innovation': 'توليد الأفكار',
        'market_research': 'الأدلة والمصادر',
        'business': 'الربح والجمهور',
        'cto': 'البنية التقنية',
        'creative': 'التصميم',
        'development': 'كتابة الكود',
        'qa_security': 'الاختبارات والأمان',
        'ceo': 'التنسيق والاعتماد',
      } : const {
        'innovation': 'Idea generation',
        'market_research': 'Evidence and sources',
        'business': 'Monetization and audience',
        'cto': 'Technical architecture',
        'creative': 'Design',
        'development': 'Code generation',
        'qa_security': 'Testing and security',
        'ceo': 'Coordination and approval',
      })[key]!;

  String bandLabel(String band) => (isAr ? const {
        'exceptional': 'فكرة استثنائية: أولوية التنفيذ',
        'strong': 'فكرة قوية: مرشحة للتطوير',
        'good': 'فكرة جيدة: تحتاج تحسيناً',
        'postpone': 'تُؤجل أو تُرفض',
        'vetoed': 'مرفوضة بحق الرفض الإجباري',
      } : const {
        'exceptional': 'Exceptional idea: build first',
        'strong': 'Strong idea: candidate for development',
        'good': 'Good idea: needs improvement',
        'postpone': 'Postpone or reject',
        'vetoed': 'Rejected by mandatory veto',
      })[band]!;

  String get laterTitle => isAr ? 'قيد الإنشاء' : 'Not built yet';
  String get laterBody => isAr
      ? 'هذه الشاشة مخططة لمرحلة لاحقة. المرحلة الأولى تسلم الواجهة ولوحة التحكم والمدراء وتقرير التقييم.'
      : 'This screen is planned for a later milestone. Milestone 1 delivers the interface shell, dashboard, managers and scoring report.';
  String get galleryTitle => isAr ? 'معرض مكونات التصميم' : 'DESIGN GALLERY';
  String get liveDataNote => isAr
      ? 'البيانات الحية تبدأ عند ربط الواجهة بالخادم.'
      : 'Live data starts when the app is connected to the backend.';
}
