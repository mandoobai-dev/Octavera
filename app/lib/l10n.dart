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
  String get statusOk => isAr ? 'يعمل' : 'Working';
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
      ? 'هذه الشاشة مخططة لمرحلة لاحقة.'
      : 'This screen is planned for a later milestone.';
  String get galleryTitle => isAr ? 'معرض مكونات التصميم' : 'DESIGN GALLERY';
  String get liveDataNote => isAr
      ? 'أرقام تجريبية؛ البيانات الحية تظهر في شاشة التوليد.'
      : 'Sample numbers; live data shows on the Generate screen.';

  // Design gallery strings (M8 step a)
  String get gStepper => isAr ? 'مراحل البناء' : 'BUILD STEPPER';
  String get gArtifacts => isAr ? 'ملفات التنزيل' : 'ARTIFACT ROWS';
  String get gQuota => isAr ? 'حصص المزودين' : 'PROVIDER QUOTAS';
  String get gSources => isAr ? 'مصادر البحث' : 'RESEARCH SOURCES';
  String get gProjects => isAr ? 'تطبيقاتي' : 'PROJECT CARDS';
  String get gControls => isAr ? 'الشرائح والتبويبات' : 'CHIPS AND TABS';
  String get gHeader => isAr ? 'ترويسة الصفحة' : 'PAGE HEADER';
  String get gNav => isAr ? 'شريط التنقل' : 'BOTTOM NAV';
  String get headerSub => isAr ? 'حالة كل مدير وفكرة وبناء.' : 'Status of every manager, idea and build.';
  String get stepPlan => isAr ? 'التخطيط' : 'Planning';
  String get stepGenerate => isAr ? 'توليد الشيفرة' : 'Generating code';
  String get stepAnalyze => isAr ? 'التحليل والاختبار' : 'Analyze and test';
  String get stepBuild => isAr ? 'بناء APK' : 'Building APK';
  String get stepPackage => isAr ? 'التغليف' : 'Packaging';
  String get artApk => isAr ? 'ملف APK' : 'APK file';
  String get artZip => isAr ? 'الشيفرة المصدرية ZIP' : 'Source ZIP';
  String get signDebug => isAr ? 'موقّع بمفتاح التجربة' : 'debug-signed';
  String get versionLabel => isAr ? 'الإصدار' : 'VERSION';
  String get rateLimit => isAr ? 'حد الاستخدام' : 'rate-limited';
  String get sourceName1 => isAr ? 'مستودعات GitHub' : 'GitHub repositories';
  String get sourceName2 => isAr ? 'مناقشات Hacker News' : 'Hacker News threads';
  String get lastFetch => isAr ? 'آخر جلب' : 'last fetch';
  String get chipAll => isAr ? 'الكل' : 'All';
  String get chipApproved => isAr ? 'معتمدة' : 'Approved';
  String get chipRejected => isAr ? 'مرفوضة' : 'Rejected';
  String get tabLog => isAr ? 'السجل' : 'Log';
  String get tabHistory => isAr ? 'التاريخ' : 'History';
  String get projBuilt => isAr ? 'تم البناء' : 'Built';
  String get projBuilding => isAr ? 'قيد البناء' : 'Building';
  String get kb => isAr ? 'م.ب' : 'MB';

  // Step (b): page headers, hints, generate card
  String get eyebrow => isAr ? 'مصنع التطبيقات الذكي' : 'AI App Factory';
  String get managersSub => isAr ? 'ثمانية أدوار وحالة مشروع واحدة مشتركة.' : 'Eight roles, one shared project state.';
  String get managersHead => isAr ? 'مدراء الذكاء' : 'AI Managers';
  String get overview => isAr ? 'نظرة عامة' : 'Overview';
  String get generateTitle => isAr ? 'ولّد أفكاراً' : 'Generate ideas';
  String get generateSub => isAr ? 'شغّل الاكتشاف مع المدراء الثمانية' : 'Run discovery with the 8 managers';
  String get hintTotal => isAr ? 'المجموع' : 'total';
  String get hintApproved => isAr ? 'من المدير التنفيذي' : 'by CEO';
  String get hintRejected => isAr ? 'فيتو أو درجة منخفضة' : 'vetoed or low';
  String get hintApps => isAr ? 'APK و ZIP' : 'apk + zip';
  String get hintOk => isAr ? 'من ٧' : 'of 7';
  String get hintFailed => isAr ? 'أُعيدت المحاولة' : 'retried';
  String get hintTasks => isAr ? 'قيد التنفيذ الآن' : 'running now';

  // M8 step (c): Builds tab (planning, builder, live progress)
  String get buildsSub => isAr
      ? 'التخطيط والبناء والتقدم، من تشغيل حقيقي محفوظ.'
      : 'Planning, building and progress, from a saved real run.';
  String get savedRunTag => isAr ? 'تشغيل محفوظ' : 'SAVED RUN';
  String get tabPlanning => isAr ? 'التخطيط' : 'Planning';
  String get tabBuilder => isAr ? 'المنشئ' : 'Builder';
  String get tabProgress => isAr ? 'التقدم' : 'Progress';
  String get planGoals => isAr ? 'الأهداف' : 'GOALS';
  String get planNonGoals => isAr ? 'خارج النطاق' : 'NON-GOALS';
  String get planStories => isAr ? 'قصص المستخدم' : 'USER STORIES';
  String get planScreens => isAr ? 'الشاشات' : 'SCREENS';
  String get planArch => isAr ? 'البنية التقنية' : 'ARCHITECTURE';
  String get archState => isAr ? 'الحالة' : 'state';
  String get archStorage => isAr ? 'التخزين' : 'storage';
  String get archModels => isAr ? 'النماذج' : 'models';
  String get archDeps => isAr ? 'الحزم' : 'dependencies';
  String get archNotes => isAr ? 'ملاحظات' : 'notes';
  String get stepTest => isAr ? 'الاختبار' : 'Testing';
  String get doneLabel => isAr ? 'تم' : 'done';
  String get versionsLabel => isAr ? 'الإصدارات' : 'VERSIONS';
  String get builderHead => isAr ? 'منشئ التطبيقات' : 'App builder';
  String get builderSub => isAr
      ? 'من فكرة معتمدة إلى APK موقّع، يديره المدراء.'
      : 'From an approved idea to a signed APK, run by the managers.';
  String get builderStart => isAr ? 'ابدأ البناء' : 'Start build';
  String get builderNeedBackend => isAr
      ? 'بدء البناء من التطبيق يحتاج رمز GitHub على الخادم (غير مضبوط بعد). البناء يعمل حالياً من GitHub Actions.'
      : 'Starting a build from the app needs a GitHub token on the backend (not set yet). Builds currently run from GitHub Actions.';
  String get repairRoundsLabel => isAr ? 'جولات الإصلاح الآلي' : 'AUTO-REPAIR ROUNDS';
  String repairRoundLine(int round, int errors) => isAr
      ? 'الجولة ${digits(round)}: ${digits(errors)} أخطاء متبقية'
      : 'round $round: $errors errors left';
  String get runIdLabel => isAr ? 'التشغيل' : 'RUN';
  String get appsSub => isAr
      ? 'كل تطبيق مولّد وإصداراته وملفاته، من تشغيلات حقيقية محفوظة.'
      : 'Every generated app, its versions and files, from saved real runs.';
  String get tabApps => isAr ? 'التطبيقات' : 'Apps';
  String get tabVersions => isAr ? 'الإصدارات' : 'Versions';
  String get tabDownloads => isAr ? 'التنزيلات' : 'Downloads';
  String get downloadsNeedBackend => isAr
      ? 'لا توجد نسخ مخزنة على الخدمة بعد؛ التنزيل من داخل التطبيق يبدأ بعد أول بناء عبر الخادم. ملفات APK التجريبية سُلّمت كروابط ملفات خاصة.'
      : 'No builds are stored on the service yet; in-app downloads start after the first build through the backend. Test APKs were delivered as private file links.';
  String get parentLabel => isAr ? 'الإصدار الأم' : 'parent';
  String get ideaLabel => isAr ? 'الفكرة' : 'THE IDEA';
  String get deletedFromList => isAr
      ? 'حُذف من القائمة هنا. حذف الملفات المخزنة يحتاج الخادم.'
      : 'Removed from the list here. Deleting the stored files needs the backend.';
  String get closeLabel => isAr ? 'إغلاق' : 'Close';
  // M8 step (c) group 4: Settings, Providers, Logs
  String get providersSub => isAr
      ? 'سلسلة التبديل المجانية، ومن أجاب فعلاً في آخر تشغيل محفوظ.'
      : 'The free fallback chain, and who actually answered in the last saved run.';
  String get chainLabel => isAr ? 'سلسلة التبديل' : 'FALLBACK CHAIN';
  String get lastRunUsage => isAr ? 'استهلاك آخر تشغيل محفوظ' : 'LAST SAVED RUN USAGE';
  String get providerKeysNote => isAr
      ? 'مفاتيح API تعيش في بيئة الخادم فقط، وليست في التطبيق أبداً.'
      : 'API keys live in the backend environment only, never in the app.';
  String get providerFallbackNote => isAr
      ? 'حد الاستخدام أو الامتلاء ينقل الطلب إلى المزود التالي في السلسلة.'
      : 'A rate limit or quota answer moves the request to the next provider down the chain.';
  String get providerLiveNote => isAr
      ? 'حالة الخادم الحية تظهر في الإعدادات، قسم الخادم.'
      : 'Live backend status shows in Settings, backend section.';
  String callsLine(int calls, int tokens) => isAr
      ? '${digits(calls)} نداءً · ${digits(tokens)} رمزاً'
      : '$calls calls · $tokens tokens';
  String get settingsSub => isAr ? 'اللغة والمظهر ومعلومات التطبيق.' : 'Language, appearance and app info.';
  String get themeLabel => isAr ? 'المظهر' : 'Appearance';
  String get darkOnly => isAr ? 'داكن فقط، حسب مواصفة التصميم.' : 'Dark only, per the design spec.';
  String get keysLabel => isAr ? 'مفاتيحك للذكاء الاصطناعي' : 'YOUR AI KEYS';
  String get keysExplain => isAr
      ? 'التطبيق ما بيستعمل مفاتيح أحد غيرك. حط مفتاح مجاني واحد على الأقل. المفاتيح بتنحفظ على جهازك فقط، وبتنرسل مع كل طلب عبر HTTPS، والخادم بيستعملها للطلب نفسه وما بيخزنها ولا بيسجلها. ما بتنشفر على الجهاز.'
      : 'This app never uses anyone else\'s keys. Add at least one free key. Keys are saved on this device only and sent with each request over HTTPS. The server uses them for that request and does not store or log them. They are not encrypted on the device.';
  String get keysGetFree => isAr ? 'احصل على مفتاح مجاني' : 'Get a free key';
  String get keysSaved => isAr ? 'محفوظ' : 'Saved';
  String get keysNone => isAr ? 'ما في مفتاح بعد: التوليد ما رح يشتغل لحد ما تضيف واحد.' : 'No key yet: generation will not work until you add one.';
  String keysCount(int n) => isAr ? 'عدد المفاتيح المحفوظة: ${digitsText('$n')}' : 'Saved keys: $n';
  String get keysNeeded => isAr ? 'أضف مفتاحك المجاني من الإعدادات أولاً.' : 'Add your own free key in Settings first.';
  String get backendLabel => isAr ? 'الخادم' : 'BACKEND';
  String get backendChecking => isAr ? 'يفحص الاتصال بالخادم…' : 'Checking the backend…';
  String backendLiveOk(String version) => isAr
      ? 'متصل: الخادم يعمل (الإصدار ${digitsText(version)}).'
      : 'Connected: backend is live (version $version).';
  String get backendUnreachable => isAr
      ? 'لا يمكن الوصول للخادم الآن؛ الخدمة المجانية قد تكون نائمة. أعد المحاولة بعد دقيقة.'
      : 'Backend unreachable right now; the free service may be sleeping. Try again in a minute.';
  String get signingLabel => isAr ? 'التوقيع' : 'SIGNING';
  String get appVersionLabel => isAr ? 'إصدار التطبيق' : 'APP VERSION';
  String get logsSub => isAr ? 'سجل آخر بناء حقيقي على الخادم.' : 'Log of the latest real build on the backend.';
  // M8 step (d): real Start build flow + Generate searching state
  String get searchingLabel => isAr ? 'يبحث ويرشّح...' : 'searching and filtering...';
  String get buildStartQueued => isAr ? 'بدأ البناء عبر الخادم' : 'Build started through the backend';
  String get buildStartBusy => isAr ? 'يوجد بناء نشط بالفعل. انتظر انتهاءه أولاً.' : 'A build is already active. Wait for it to finish first.';
  String get buildStartNoToken => isAr ? 'بدء البناء من التطبيق غير مضبوط بعد: رمز GitHub غير موجود على الخادم.' : 'Starting builds from the app is not set up yet: the GitHub token is missing on the backend.';
  String get resultUnreadable => isAr ? 'تعذّر عرض هذه النتيجة (بيانات غير مكتملة من الخادم).' : 'This result could not be displayed (incomplete data from the backend).';
  String noScoreLine(String status) => isAr
      ? 'بلا درجة: فشل أحد المدراء أثناء التقييم (الحالة: $status). لا يمكن بدء البناء.'
      : 'No score: a manager failed during evaluation (status: $status). A build cannot start.';
  String get buildStartFailed => isAr ? 'تعذّر بدء البناء' : 'Could not start the build';
  String get liveBuildHead => isAr ? 'بناء مباشر' : 'LIVE BUILD';
  String buildStageLabel(String stage) => (isAr ? const {
        'queued': 'في الانتظار',
        'generating': 'يولّد الشيفرة',
        'building': 'جاري بناء التطبيق',
        'done': 'اكتمل',
        'failed': 'فشل',
      } : const {
        'queued': 'Queued',
        'generating': 'Generating code',
        'building': 'Building APK',
        'done': 'Done',
        'failed': 'Failed',
      })[stage] ?? stage;
  String get buildFailedAt => isAr ? 'فشل في الخطوة:' : 'Failed at step:';
  String get buildOpenFailed => isAr ? 'تعذر فتح المتصفح. جرّب من تبويب التطبيقات.' : 'Could not open the browser. Try from the Apps tab.';
  String get noSizeKnown => isAr ? 'الحجم غير معروف' : 'size unknown';
  String get buildDownloadApk => isAr ? 'تنزيل الـ APK' : 'Download APK';
  String get buildLinkCopied => isAr
      ? 'نُسخ رابط التنزيل. افتحه في المتصفح لتثبيت الـ APK.'
      : 'Download link copied. Open it in a browser to install the APK.';
  String get buildPollingHint => isAr
      ? 'يتحقق من حالة البناء كل ٢٠ ثانية حتى يكتمل.'
      : 'Checking the build status every 20 seconds until it finishes.';
  String get buildIdeaLabel => isAr ? 'الفكرة' : 'IDEA';
  String get savedIdeasTitle => isAr ? 'الأفكار المحفوظة' : 'SAVED IDEAS';
  String get savedIdeasEmpty => isAr
      ? 'لا أفكار محفوظة بعد. ولّد أفكار واحفظ اللي يعجبك عشان ترجع لها.'
      : 'No saved ideas yet. Generate ideas and save the ones you like.';
  String get saveIdeaTooltip => isAr ? 'حفظ الفكرة' : 'Save idea';
  String get ideaSaved => isAr ? 'انحفظت في الأفكار المحفوظة' : 'Saved in Saved ideas';
  String get ideaAlreadySaved => isAr ? 'هالفكرة محفوظة من قبل' : 'This idea is already saved';
  String get viewSaved => isAr ? 'عرض' : 'View';
  String get savedIdeaDelete => isAr ? 'حذف من المحفوظات' : 'Remove from saved';
  String get drawerSavedIdeas => isAr ? 'الأفكار المحفوظة' : 'Saved ideas';
  String get savedIdeasTileHint => isAr ? 'محفوظة على هذا الجهاز' : 'Saved on this device';
  String get planEmpty => isAr
      ? 'الخادم ما بيحفظ مخطط البناء بعد. خطوات البناء الحقيقية بتظهر بتبويب التقدم.'
      : 'The backend does not store the build blueprint yet. Real build steps show in the Progress tab.';
  String get builderEmpty => isAr
      ? 'لا نتائج بناء بعد. ابدأ بناء من شاشة التوليد وبتظهر هنا.'
      : 'No build results yet. Start a build from the Generate screen and it shows up here.';
  String get builderWaiting => isAr
      ? 'البناء شغال الآن. النتيجة بتظهر هنا لما يخلص.'
      : 'A build is running. The result shows here when it finishes.';
  String get progressWaiting => isAr
      ? 'البناء شغال الآن. السجل بيتحفظ لما يخلص.'
      : 'A build is running. The log is saved when it finishes.';
  String get noVerifiedEvidence => isAr ? 'لا أدلة موثّقة' : 'no verified evidence';
  String get progressEmpty => isAr
      ? 'لا سجل بناء بعد.'
      : 'No build log yet.';
  String get appsEmpty => isAr
      ? 'لا تطبيقات بعد. التطبيقات اللي بتبنيها بتظهر هنا.'
      : 'No apps yet. Apps you build show up here.';
  String get versionsEmpty => isAr
      ? 'لا إصدارات بعد.'
      : 'No versions yet.';
  String get downloadsEmpty => isAr
      ? 'لا تنزيلات بعد. ملفات البناء الناجحة بتظهر هنا.'
      : 'No downloads yet. Files from successful builds show up here.';
  String get generateIdleHint => isAr
      ? 'شغّل الاكتشاف مع المدراء لعرض الأفكار الحقيقية هنا.'
      : 'Run discovery with the managers to see real ideas here.';
  String get ideasEmpty => isAr
      ? 'لا أفكار بعد. ولّد أفكار جديدة وبتظهر هون.'
      : 'No ideas yet. Generate new ideas and they will show up here.';
  String tagLabel(String key) => (isAr ? const {
        'game': 'لعبة',
        'utility': 'أداة',
        'productivity': 'إنتاجية',
      } : const {
        'game': 'game',
        'utility': 'utility',
        'productivity': 'productivity',
      })[key] ?? key;
}
