import type { LanguageCode } from '@/types';

/**
 * Translation dictionary. Keys fall back to English when a language
 * does not provide a value (Tamil and Kannada are not live yet).
 */
type Dict = Partial<Record<LanguageCode, string>> & { en: string };

export const strings: Record<string, Dict> = {
  reverse: { en: 'Reverse', te: 'రద్దు చేయి', hi: 'रद्द करें' },
  reverseAsk: { en: 'Reverse this entry? It will be removed from your totals (an audit record is kept).', te: 'ఈ నమోదును రద్దు చేయాలా? ఇది మీ లెక్కల నుండి తొలగిపోతుంది.', hi: 'इस प्रविष्टि को रद्द करें? यह आपके हिसाब से हट जाएगा।' },
  browserVoice: { en: 'Browser voice (fallback)', te: 'బ్రౌజర్ వాయిస్ (ప్రత్యామ్నాయం)', hi: 'ब्राउज़र आवाज़ (विकल्प)' },
  rulesMode: { en: 'Understood with basic rules (AI model unavailable)', te: 'ప్రాథమిక నియమాలతో అర్థం చేసుకున్నాను (AI అందుబాటులో లేదు)', hi: 'सरल नियमों से समझा (AI उपलब्ध नहीं)' },
  providerStatus: { en: 'Service status', te: 'సేవల స్థితి', hi: 'सेवाओं की स्थिति' },
  speechToText: { en: 'Speech recognition (Sarvam)', te: 'స్పీచ్ గుర్తింపు (Sarvam)', hi: 'आवाज़ पहचान (Sarvam)' },
  textToSpeech: { en: 'Spoken replies (Sarvam)', te: 'మాట్లాడే సమాధానాలు (Sarvam)', hi: 'बोले गए जवाब (Sarvam)' },
  llmStatus: { en: 'Understanding (Groq)', te: 'అర్థం చేసుకోవడం (Groq)', hi: 'समझ (Groq)' },
  status_not_configured: { en: 'Not configured', te: 'సెట్ చేయలేదు', hi: 'कॉन्फ़िगर नहीं' },
  status_configured_unverified: { en: 'Configured, not yet verified', te: 'సెట్ చేశారు, ఇంకా ధృవీకరించలేదు', hi: 'कॉन्फ़िगर, अभी सत्यापित नहीं' },
  status_verified: { en: 'Working', te: 'పనిచేస్తోంది', hi: 'चल रहा है' },
  status_auth_failed: { en: 'Key rejected', te: 'కీ తిరస్కరించబడింది', hi: 'कुंजी अस्वीकृत' },
  status_unreachable: { en: 'Unreachable', te: 'చేరుకోలేము', hi: 'पहुँच से बाहर' },
  status_unavailable: { en: 'Temporarily unavailable', te: 'తాత్కాలికంగా అందుబాటులో లేదు', hi: 'अस्थायी रूप से अनुपलब्ध' },
  status_ok: { en: 'OK', te: 'సరే', hi: 'ठीक' },
  replay: { en: 'Replay', te: 'మళ్లీ వినండి', hi: 'फिर सुनें' },
  appName: { en: 'VyaparVoice', te: 'వ్యాపార్‌వాయిస్', hi: 'व्यापारवॉइस' },
  tagline: { en: 'Your Voice. Your Business.', te: 'మీ స్వరం. మీ వ్యాపారం.', hi: 'आपकी आवाज़। आपका व्यापार।' },
  previewMode: { en: 'Preview Mode', te: 'ప్రివ్యూ మోడ్', hi: 'प्रीव्यू मोड' },
  previewModeNote: {
    en: 'Sample data for demonstration. Speech and results are simulated.',
    te: 'డెమో కోసం నమూనా డేటా. ప్రసంగం మరియు ఫలితాలు అనుకృతమైనవి.',
    hi: 'प्रदर्शन के लिए नमूना डेटा। आवाज़ और परिणाम नकली हैं।',
  },

  // Onboarding
  welcome: { en: 'Welcome', te: 'స్వాగతం', hi: 'स्वागत है' },
  onboardingLead: {
    en: 'Run your business by simply speaking.',
    te: 'మాట్లాడటం ద్వారా మీ వ్యాపారాన్ని నడపండి.',
    hi: 'बस बोलकर अपना व्यापार चलाएँ।',
  },
  chooseLanguage: { en: 'Choose your language', te: 'మీ భాషను ఎంచుకోండి', hi: 'अपनी भाषा चुनें' },
  comingSoon: { en: 'Coming soon', te: 'త్వరలో', hi: 'जल्द आ रहा है' },
  businessName: { en: 'Business name', te: 'వ్యాపార పేరు', hi: 'व्यापार का नाम' },
  businessNamePlaceholder: { en: 'e.g. Sri Lakshmi Stores', te: 'ఉదా. శ్రీ లక్ష్మీ స్టోర్స్', hi: 'जैसे श्री लक्ष्मी स्टोर्स' },
  businessNameLead: { en: 'What is your business called?', te: 'మీ వ్యాపారం పేరు ఏమిటి?', hi: 'आपके व्यापार का नाम क्या है?' },
  speakInstead: { en: 'or speak it', te: 'లేదా మాట్లాడండి', hi: 'या बोलें' },
  startUsing: { en: 'Start', te: 'ప్రారంభించు', hi: 'शुरू करें' },
  micNeeded: {
    en: 'VyaparVoice works with your voice. Please allow microphone access.',
    te: 'వ్యాపార్‌వాయిస్ మీ స్వరంతో పనిచేస్తుంది. దయచేసి మైక్రోఫోన్ అనుమతిని అనుమతించండి.',
    hi: 'व्यापारवॉइस आपकी आवाज़ से काम करता है। कृपया माइक्रोफ़ोन की अनुमति दें।',
  },
  allowMic: { en: 'Allow microphone', te: 'మైక్రోఫోన్ అనుమతించు', hi: 'माइक्रोफ़ोन की अनुमति दें' },
  micAllowed: { en: 'Microphone ready', te: 'మైక్రోఫోన్ సిద్ధం', hi: 'माइक्रोफ़ोन तैयार है' },

  // Home
  goodMorning: { en: 'Good morning', te: 'శుభోదయం', hi: 'सुप्रभात' },
  goodAfternoon: { en: 'Good afternoon', te: 'శుభ మధ్యాహ్నం', hi: 'नमस्कार' },
  goodEvening: { en: 'Good evening', te: 'శుభ సాయంత్రం', hi: 'शुभ संध्या' },
  today: { en: 'Today', te: 'ఈరోజు', hi: 'आज' },
  speakToManage: {
    en: 'Speak to manage your business',
    te: 'మీ వ్యాపారాన్ని నిర్వహించడానికి మాట్లాడండి',
    hi: 'अपना व्यापार चलाने के लिए बोलें',
  },
  tapToSpeak: { en: 'Tap to speak', te: 'మాట్లాడటానికి నొక్కండి', hi: 'बोलने के लिए दबाएँ' },
  todaySales: { en: "Today's sales", te: 'ఈరోజు అమ్మకాలు', hi: 'आज की बिक्री' },
  moneyReceived: { en: 'Money received', te: 'వచ్చిన డబ్బు', hi: 'मिली रकम' },
  todayExpenses: { en: "Today's expenses", te: 'ఈరోజు ఖర్చులు', hi: 'आज के खर्च' },
  outstandingCredit: { en: 'Customer credit due', te: 'వసూలు చేయాల్సినవి', hi: 'बाकी उधार' },
  returningCustomers: { en: 'Returning customers', te: 'తిరిగి వచ్చిన కస్టమర్లు', hi: 'फिर आए ग्राहक' },
  systemReady: { en: 'Voice system ready', te: 'వాయిస్ సిస్టమ్ సిద్ధం', hi: 'वॉइस सिस्टम तैयार' },
  systemNotReady: { en: 'Microphone not ready', te: 'మైక్రోఫోన్ సిద్ధం కాలేదు', hi: 'माइक्रोफ़ोन तैयार नहीं' },
  examplesTitle: { en: 'Try saying', te: 'ఇలా చెప్పండి', hi: 'ऐसे बोलें' },
  exSale: { en: 'Record a sale of 800 rupees to Ramesh, 500 received', te: 'రామేశ్‌కి 800 రూపాయల అమ్మకం నమోదు చేయండి, 500 అందింది', hi: 'रामेश को 800 रुपये की बिक्री दर्ज करें, 500 मिले' },
  exExpense: { en: 'Add an expense of 250 rupees for tea and snacks', te: 'టీ, స్నాక్స్ కోసం 250 రూపాయల ఖర్చు చేర్చండి', hi: 'चाय और स्नैक्स के लिए 250 रुपये का खर्च जोड़ें' },
  exPayment: { en: 'Ramesh paid 300 rupees towards his due', te: 'రామేశ్ తన బకాయికి 300 రూపాయలు చెల్లించాడు', hi: 'रामेश ने अपने बकाये पर 300 रुपये दिए' },
  exSummary: { en: "Tell me today's business summary", te: 'ఈరోజు వ్యాపార సారాంశం చెప్పండి', hi: 'आज का व्यापार सारांश बताइए' },
  exReturning: { en: 'Check returning customers', te: 'తిరిగి వచ్చిన కస్టమర్లను చూడండి', hi: 'फिर आए ग्राहक देखें' },
  playExample: { en: 'Play example', te: 'ఉదాహరణ వినిపించండి', hi: 'उदाहरण चलाएँ' },

  // Voice overlay states
  requestingPermission: { en: 'Waiting for microphone permission…', te: 'మైక్రోఫోన్ అనుమతి కోసం వేచి ఉన్నా…', hi: 'माइक्रोफ़ोन अनुमति की प्रतीक्षा…' },
  listening: { en: 'Listening… speak now', te: 'వింటున్నా… మాట్లాడండి', hi: 'सुन रहा हूँ… बोलिए' },
  recording: { en: 'Recording…', te: 'రికార్డింగ్…', hi: 'रिकॉर्डिंग…' },
  processingAudio: { en: 'Checking your recording…', te: 'మీ రికార్డింగ్‌ను పరిశీలిస్తున్నా…', hi: 'आपकी रिकॉर्डिंग जाँच रहा हूँ…' },
  understanding: { en: 'Understanding your request…', te: 'మీ అభ్యర్థనను అర్థం చేసుకుంటున్నా…', hi: 'आपका अनुरोध समझ रहा हूँ…' },
  askingMissingInfo: { en: 'I need a little more information', te: 'కొంత సమాచారం మరింత కావాలి', hi: 'थोड़ी और जानकारी चाहिए' },
  awaitingConfirmation: { en: 'Please confirm', te: 'దయచేసి ఖరారు చేయండి', hi: 'कृपया पुष्टि करें' },
  speaking: { en: 'Speaking…', te: 'చెబుతున్నా…', hi: 'बोल रहा हूँ…' },
  success: { en: 'Saved successfully', te: 'విజయవంతంగా సేవ్ అయింది', hi: 'सफलतापूर्वक सेव हुआ' },
  somethingWrong: { en: 'Something went wrong', te: 'ఏదో తప్పు జరిగింది', hi: 'कुछ गड़बड़ हुई' },
  transcript: { en: 'You said', te: 'మీరు అన్నది', hi: 'आपने कहा' },
  detectedLanguage: { en: 'Language', te: 'భాష', hi: 'भाषा' },
  assistantSays: { en: 'Assistant', te: 'సహాయకుడు', hi: 'सहायक' },
  details: { en: 'Details', te: 'వివరాలు', hi: 'विवरण' },
  confirm: { en: 'Confirm', te: 'ఖరారు', hi: 'पक्का करें' },
  correct: { en: 'Correct', te: 'సరిచేయు', hi: 'सुधारें' },
  cancel: { en: 'Cancel', te: 'రద్దు', hi: 'रद्द करें' },
  retry: { en: 'Try again', te: 'మళ్లీ ప్రయత్నించు', hi: 'फिर कोशिश करें' },
  done: { en: 'Done', te: 'పూర్తయింది', hi: 'हो गया' },
  missing: { en: 'Missing', te: 'లేదు', hi: 'गायब' },

  // Confirmation card
  transactionType: { en: 'Transaction type', te: 'లా రకం', hi: 'लेन-देन प्रकार' },
  customerLabel: { en: 'Customer', te: 'కస్టమర్', hi: 'ग्राहक' },
  totalAmount: { en: 'Total amount', te: 'మొత్తం మొత్తం', hi: 'कुल राशि' },
  amountReceived: { en: 'Amount received', te: 'అందిన మొత్తం', hi: 'मिली राशि' },
  remainingCredit: { en: 'Remaining credit', te: 'మిగిలిన బకాయి', hi: 'शेष उधार' },
  note: { en: 'Note', te: 'గమనిక', hi: 'टिप्पणी' },
  saving: { en: 'Saving…', te: 'సేవ్ చేస్తున్నా…', hi: 'सेव कर रहा हूँ…' },
  savedNote: { en: 'Saved to your records', te: 'మీ రికార్డులలో సేవ్ అయింది', hi: 'आपके रिकॉर्ड में सेव हुआ' },
  saveFailedNote: { en: 'Could not save. Nothing was changed.', te: 'సేవ్ కాలేదు. ఏమీ మారలేదు.', hi: 'सेव नहीं हुआ। कुछ भी बदला नहीं।' },
  correcting: { en: 'Tell me the correction, e.g. "amount 900"', te: 'సరిదిద్దండి, ఉదా. "మొత్తం 900"', hi: 'सुधार बताइए, जैसे "राशि 900"' },

  // Transactions
  transactions: { en: 'Transactions', te: 'లావాదేవీలు', hi: 'लेन-देन' },
  all: { en: 'All', te: 'అన్నీ', hi: 'सभी' },
  sale: { en: 'Sale', te: 'అమ్మకం', hi: 'बिक्री' },
  expense: { en: 'Expense', te: 'ఖర్చు', hi: 'खर्च' },
  payment: { en: 'Payment', te: 'చెల్లింపు', hi: 'भुगतान' },
  filterToday: { en: 'Today', te: 'ఈరోజు', hi: 'आज' },
  filterWeek: { en: 'This week', te: 'ఈ వారం', hi: 'इस सप्ताह' },
  filterMonth: { en: 'This month', te: 'ఈ నెల', hi: 'इस महीने' },
  paid: { en: 'Paid', te: 'చెల్లించారు', hi: 'भुगतान हुआ' },
  partial: { en: 'Part paid', te: 'కొంత చెల్లించారు', hi: 'आंशिक भुगतान' },
  credit: { en: 'On credit', te: 'బకాయి', hi: 'उधार' },
  noTransactions: { en: 'No transactions found', te: 'లావాదేవీలు కనబడలేదు', hi: 'कोई लेन-देन नहीं मिला' },
  received: { en: 'received', te: 'అందింది', hi: 'मिले' },
  remaining: { en: 'remaining', te: 'మిగిలింది', hi: 'शेष' },
  deleteTransaction: { en: 'Delete', te: 'తొలగించు', hi: 'हटाएँ' },
  deleted: { en: 'Transaction removed', te: 'లా తొలగించబడింది', hi: 'लेन-देन हटाया गया' },
  undo: { en: 'Undo', te: 'వెనక్కి', hi: 'वापस लें' },
  notInPreview: { en: 'Editing needs the backend. Coming soon.', te: 'బ్యాకెండ్ కలిసిన తర్వాత మాత్రమే సవరణ. త్వరలో.', hi: 'बैकएंड से जुड़ने के बाद ही संपादन। जल्द आ रहा है।' },

  // Customers
  customers: { en: 'Customers', te: 'కస్టమర్లు', hi: 'ग्राहक' },
  totalPurchases: { en: 'Total purchases', te: 'మొత్తం కొనుగోల్లు', hi: 'कुल खरीद' },
  visits: { en: 'Visits', te: 'సందర్శనలు', hi: 'विज़िट' },
  outstanding: { en: 'Outstanding', te: 'బకాయి', hi: 'बकाया' },
  lastVisit: { en: 'Last visit', te: 'చివరి సందర్శన', hi: 'आख़िरी विज़िट' },
  returning: { en: 'Returning', te: 'తిరిగి వచ్చిన', hi: 'फिर आया' },
  noOutstanding: { en: 'No dues — all clear', te: 'బకాయి లేదు — అంతా సరిగ్గా ఉంది', hi: 'कोई बकाया नहीं — सब ठीक' },
  voiceShortcuts: { en: 'Ask by voice', te: 'స్వరంతో అడగండి', hi: 'आवाज़ से पूछें' },
  howMuchOwe: { en: 'How much does {name} owe?', te: '{name} ఎంత బకాయి ఉంది?', hi: '{name} का कितना बकाया है?' },
  visitHistory: { en: 'History', te: 'చరిత్ర', hi: 'इतिहास' },
  back: { en: 'Back', te: 'వెనుకకు', hi: 'वापस' },
  customerNotFound: { en: 'Customer not found', te: 'కస్టమర్ కనబడలేదు', hi: 'ग्राहक नहीं मिला' },
  noCustomers: { en: 'No customers yet', te: 'ఇంకా కస్టమర్లు లేరు', hi: 'अभी कोई ग्राहक नहीं' },

  // Insights
  insights: { en: 'Insights', te: 'వ్యాపార వివరాలు', hi: 'व्यापार विवरण' },
  totalSales: { en: 'Total sales', te: 'మొత్తం అమ్మకాలు', hi: 'कुल बिक्री' },
  totalReceived: { en: 'Money received', te: 'అందిన డబ్బు', hi: 'मिली रकम' },
  totalExpenses: { en: 'Expenses', te: 'ఖర్చులు', hi: 'खर्च' },
  cashSurplus: { en: 'Recorded cash surplus', te: 'నమోదైన నగదు మిగులు', hi: 'दर्ज नकद बचत' },
  cashSurplusNote: {
    en: 'Received minus expenses. Not profit — item costs are not recorded.',
    te: 'అందినవి మైనస్ ఖర్చులు. లాభం కాదు — వస్తు ఖర్చులు నమోదు కాలేదు.',
    hi: 'मिली रकम घटा खर्च। मुनाफ़ा नहीं — माल की लागत दर्ज नहीं है।',
  },
  uniqueCustomers: { en: 'Customers served', te: 'సేవించిన కస్టమర్లు', hi: 'ग्राहक सेवा' },
  readMySummary: { en: 'Read my summary', te: 'నా సారాంశం చెప్పండి', hi: 'मेरा सारांश सुनाइए' },
  weeklyChart: { en: 'This week: sales vs expenses', te: 'ఈ వారం: అమ్మకాలు vs ఖర్చులు', hi: 'इस सप्ताह: बिक्री बनाम खर्च' },
  salesLegend: { en: 'Sales', te: 'అమ్మకాలు', hi: 'बिक्री' },
  expensesLegend: { en: 'Expenses', te: 'ఖర్చులు', hi: 'खर्च' },

  // Settings
  settings: { en: 'Settings', te: 'సెట్టింగ్‌లు', hi: 'सेटिंग्स' },
  preferredLanguage: { en: 'Preferred language', te: 'ఇష్ట భాష', hi: 'पसंदीदा भाषा' },
  microphoneSection: { en: 'Microphone', te: 'మైక్రోఫోన్', hi: 'माइक्रोफ़ोन' },
  testMic: { en: 'Test microphone', te: 'మైక్రోఫోన్ పరీక్షించు', hi: 'माइक्रोफ़ोन आज़माएँ' },
  playback: { en: 'Voice playback', te: 'వాయిస్ ప్లేబ్యాక్', hi: 'आवाज़ प्लेबैक' },
  playbackOn: { en: 'Read assistant replies aloud', te: 'సహాయక సమాధానాలు చదవండి', hi: 'सहायक के जवाब पढ़कर सुनाएँ' },
  backendStatus: { en: 'Local backend connection', te: 'లోకల్ బ్యాకెండ్ కనెక్షన్', hi: 'लोकल बैकएंड कनेक्शन' },
  connected: { en: 'Connected', te: 'కనెక్ట్ అయింది', hi: 'जुड़ा हुआ' },
  notConnected: { en: 'Not connected', te: 'కనెక్ట్ కాలేదు', hi: 'जुड़ा नहीं है' },
  asrStatus: { en: 'Speech recognition readiness', te: 'ప్రసంగ గుర్తింపు సిద్ధత', hi: 'आवाज़ पहचान की तैयारी' },
  ttsStatus: { en: 'Text-to-speech readiness', te: 'టెక్స్ట్-టు-స్పీచ్ సిద్ధత', hi: 'टेक्स्ट-टू-स्पीच तैयारी' },
  ready: { en: 'Ready', te: 'సిద్ధం', hi: 'तैयार' },
  notReady: { en: 'Not ready', te: 'సిద్ధం కాలేదు', hi: 'तैयार नहीं' },
  privacy: { en: 'Your privacy', te: 'మీ గోప్యత', hi: 'आपकी गोपनीयता' },
  privacyText: {
    en: 'Your voice recordings go only to your own computer\'s VyaparVoice backend. Nothing is uploaded to any cloud service. All business data stays on your device.',
    te: 'మీ వాయిస్ రికార్డింగ్‌లు మీ స్వంత కంప్యూటర్‌లోని వ్యాపార్‌వాయిస్ బ్యాకెండ్‌కు మాత్రమే వెళతాయి. ఏ క్లౌడ్ సేవకు అప్‌లోడ్ చేయబడవు. మీ వ్యాపార డేటా మీ పరికరంలోనే ఉంటుంది.',
    hi: 'आपकी आवाज़ की रिकॉर्डिंग केवल आपके ही कंप्यूटर के व्यापारवॉइस बैकएंड तक जाती है। किसी क्लाउड सेवा पर कुछ नहीं जाता। आपका व्यापार डेटा आपके डिवाइस पर ही रहता है।',
  },
  previewBanner: {
    en: 'Frontend preview: voice understanding and data are simulated locally. Connect the Python backend for real speech AI.',
    te: 'ఫ్రంటెండ్ ప్రివ్యూ: వాయిస్ అవగాహన మరియు డేటా లోకల్‌గా అనుకృతం. నిజమైన ప్రసంగ AI కోసం పైథాన్ బ్యాకెండ్‌ను కనెక్ట్ చేయండి.',
    hi: 'फ्रंटएंड प्रीव्यू: आवाज़ समझ और डेटा स्थानीय रूप से नकली है। असली स्पीच AI के लिए पायथन बैकएंड जोड़ें।',
  },

  // Errors
  browserUnsupported: {
    en: 'This browser cannot record audio. Please use Chrome or a recent browser.',
    te: 'ఈ బ్రౌజర్ ఆడియో రికార్డింగ్‌కు మద్దతు లేదు. దయచేసి Chrome లేదా కొత్త బ్రౌజర్ వాడండి.',
    hi: 'यह ब्राउज़र ऑडियो रिकॉर्ड नहीं कर सकता। कृपया Chrome या नया ब्राउज़र इस्तेमाल करें।',
  },
  micDenied: {
    en: 'Microphone permission was denied. Allow it in your browser settings and try again.',
    te: 'మైక్రోఫోన్ అనుమతి తిరస్కరించబడింది. బ్రౌజర్ సెట్టింగ్‌లలో అనుమతించి మళ్లీ ప్రయత్నించండి.',
    hi: 'माइक्रोफ़ोन की अनुमति नहीं मिली। ब्राउज़र सेटिंग्स में अनुमति देकर फिर कोशिश करें।',
  },
  micUnavailable: {
    en: 'No microphone was found. Please connect a microphone.',
    te: 'మైక్రోఫోన్ కనబడలేదు. దయచేసి మైక్రోఫోన్ కనెక్ట్ చేయండి.',
    hi: 'कोई माइक्रोफ़ोन नहीं मिला। कृपया माइक्रोफ़ोन जोड़ें।',
  },
  silentRecording: {
    en: 'We could not hear you. Try speaking a little louder.',
    te: 'మిమ్మల్ని వినలేకపోయాం. కొంచెం ఘంటగా మాట్లాడండి.',
    hi: 'हमें आपकी आवाज़ नहीं सुनाई दी। थोड़ा ज़ोर से बोलें।',
  },
  recordingInterrupted: {
    en: 'The recording stopped early. Please try again.',
    te: 'రికార్డింగ్ మధ్యలో ఆగిపోయింది. దయచేసి మళ్లీ ప్రయత్నించండి.',
    hi: 'रिकॉर्डिंग बीच में रुक गई। कृपया फिर कोशिश करें।',
  },
  backendUnavailable: {
    en: 'Cannot reach the VyaparVoice backend. Is it running?',
    te: 'వ్యాపార్‌వాయిస్ బ్యాకెండ్ అందుబాటులో లేదు. అది నడుస్తోందా?',
    hi: 'व्यापारवॉइस बैकएंड नहीं मिल रहा। क्या वह चल रहा है?',
  },
  slowProcessing: {
    en: 'This is taking longer than usual. Please wait a moment…',
    te: 'ఇది సాధారణం కంటే ఎక్కువ సమయం తీస్తోంది. దయచేసి కొంచెం వేచి ఉండండి…',
    hi: 'इसमें आम से ज़्यादा समय लग रहा है। कृपया थोड़ा रुकें…',
  },
  audioPlaybackFailed: {
    en: 'Could not play the audio reply.',
    te: 'ఆడియో సమాధానం వినపడలేదు.',
    hi: 'ऑडियो जवाब नहीं चल सका।',
  },
  confirmFailed: {
    en: 'Saving failed. Please try again.',
    te: 'సేవ్ విఫలమైంది. దయచేసి మళ్లీ ప్రయత్నించండి.',
    hi: 'सेव विफल हुआ। कृपया फिर कोशिश करें।',
  },
  micTestResult: { en: 'Microphone is working', te: 'మైక్రోఫోన్ పనిచేస్తోంది', hi: 'माइक्रोफ़ोन काम कर रहा है' },
};

export function translate(key: string, lang: LanguageCode, vars?: Record<string, string>): string {
  const dict = strings[key];
  const fallback = dict?.en ?? key;
  const value = dict ? dict[lang] ?? fallback : fallback;
  if (vars) {
    return Object.entries(vars).reduce((acc, [name, replacement]) => acc.split(`{${name}}`).join(replacement), value);
  }
  return value;
}
