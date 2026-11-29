"""Validated response templates for money-critical sentences (en, hi, te, ta, kn).
Numbers, names and descriptions are substituted by code, never translated by a model.
NOTE: hi/te/ta/kn wording should be reviewed by native speakers before real-world use."""
RUPEE = {"en": "rupees", "hi": "रुपये", "te": "రూపాయలు", "ta": "ரூபாய்", "kn": "ರೂಪಾಯಿ"}
PERIOD = {"day": {"en": "today", "hi": "आज", "te": "ఈ రోజు", "ta": "இன்று", "kn": "ಇಂದು"},
          "week": {"en": "this week", "hi": "इस हफ्ते", "te": "ఈ వారం", "ta": "இந்த வாரம்", "kn": "ಈ ವಾರ"},
          "month": {"en": "this month", "hi": "इस महीने", "te": "ఈ నెల", "ta": "இந்த மாதம்", "kn": "ಈ ತಿಂಗಳು"}}
THE_CUSTOMER = {"en": "The customer", "hi": "ग्राहक", "te": "కస్టమర్", "ta": "வாடிக்கையாளர்", "kn": "ಗ್ರಾಹಕ"}
ITEMS = {"en": "items", "hi": "सामान", "te": "సరుకులు", "ta": "பொருட்கள்", "kn": "ಸರಕುಗಳು"}

def money(paise: int, lang: str) -> str:
    n = f"{paise // 100}" if paise % 100 == 0 else f"{paise / 100:.2f}"
    return f"{n} {RUPEE.get(lang, RUPEE['en'])}"

T: dict[str, dict[str, str]] = {
 "sale_preview": {"en": "{who} purchased {desc} worth {total}, paid {paid}, and has {left} remaining. Shall I save this?",
   "hi": "{who} ने {desc} खरीदा, कुल {total}, {paid} चुकाए और {left} बाकी हैं। क्या मैं इसे सेव कर दूँ?",
   "te": "{who} {desc} తీసుకున్నారు, మొత్తం {total}, {paid} చెల్లించారు, {left} బాకీ ఉంది. సేవ్ చేయమంటారా?",
   "ta": "{who} {desc} வாங்கினார், மொத்தம் {total}, {paid} செலுத்தினார், {left} பாக்கி உள்ளது. சேமிக்கலாமா?",
   "kn": "{who} {desc} ಖರೀದಿಸಿದರು, ಒಟ್ಟು {total}, {paid} ಪಾವತಿಸಿದರು, {left} ಬಾಕಿ ಇದೆ. ಉಳಿಸಲೇ?"},
 "expense_preview": {"en": "You spent {amount} on {desc} today. Shall I save it?",
   "hi": "आपने आज {desc} पर {amount} खर्च किए। क्या मैं सेव कर दूँ?",
   "te": "మీరు ఈ రోజు {desc} కోసం {amount} ఖర్చు చేశారు. సేవ్ చేయమంటారా?",
   "ta": "நீங்கள் இன்று {desc} க்காக {amount} செலவு செய்தீர்கள். சேமிக்கலாமா?",
   "kn": "ನೀವು ಇಂದು {desc} ಗಾಗಿ {amount} ಖರ್ಚು ಮಾಡಿದ್ದೀರಿ. ಉಳಿಸಲೇ?"},
 "payment_preview": {"en": "{who} currently owes {owed}. Shall I record a payment of {amount}?",
   "hi": "{who} पर अभी {owed} बाकी हैं। क्या मैं {amount} का भुगतान दर्ज कर दूँ?",
   "te": "{who} ఇప్పుడు {owed} బాకీ ఉన్నారు. {amount} చెల్లింపును నమోదు చేయమంటారా?",
   "ta": "{who} இப்போது {owed} தர வேண்டும். {amount} செலுத்தியதை பதிவு செய்யலாமா?",
   "kn": "{who} ಈಗ {owed} ಬಾಕಿ ಇದ್ದಾರೆ. {amount} ಪಾವತಿಯನ್ನು ದಾಖಲಿಸಲೇ?"},
 "edit_preview": {"en": "Change the expense {desc} from {old} to {new}. Shall I save the change?",
   "hi": "खर्च {desc} को {old} से बदलकर {new} करूँ? क्या सेव कर दूँ?",
   "te": "ఖర్చు {desc} ను {old} నుండి {new} కు మార్చమంటారా?",
   "ta": "செலவு {desc} ஐ {old} இலிருந்து {new} ஆக மாற்றலாமா?",
   "kn": "ಖರ್ಚು {desc} ಅನ್ನು {old} ರಿಂದ {new} ಗೆ ಬದಲಿಸಲೇ?"},
 "reverse_preview": {"en": "Reverse the {kind} {label} of {amount}? It will be removed from your totals. Shall I do it?",
   "hi": "{kind} {label} ({amount}) को रद्द करूँ? यह आपके हिसाब से हट जाएगा। क्या करूँ?",
   "te": "{kind} {label} ({amount}) ను రద్దు చేయమంటారా? ఇది మీ లెక్కల నుండి తొలగిపోతుంది.",
   "ta": "{kind} {label} ({amount}) ஐ ரத்து செய்யலாமா? இது கணக்கிலிருந்து நீக்கப்படும்.",
   "kn": "{kind} {label} ({amount}) ಅನ್ನು ರದ್ದುಗೊಳಿಸಲೇ? ಇದು ಲೆಕ್ಕದಿಂದ ತೆಗೆಯಲ್ಪಡುತ್ತದೆ."},
 "sale_saved": {"en": "Sale saved successfully.", "hi": "बिक्री सेव हो गई।", "te": "అమ్మకం సేవ్ అయింది.", "ta": "விற்பனை சேமிக்கப்பட்டது.", "kn": "ಮಾರಾಟ ಉಳಿಸಲಾಗಿದೆ."},
 "remaining": {"en": "{who} has {left} remaining.", "hi": "{who} पर {left} बाकी हैं।", "te": "{who} కు {left} బాకీ ఉంది.", "ta": "{who} க்கு {left} பாக்கி உள்ளது.", "kn": "{who} ಅವರಿಗೆ {left} ಬಾಕಿ ಇದೆ."},
 "expense_saved": {"en": "Expense saved.", "hi": "खर्च सेव हो गया।", "te": "ఖర్చు సేవ్ అయింది.", "ta": "செலவு சேமிக்கப்பட்டது.", "kn": "ಖರ್ಚು ಉಳಿಸಲಾಗಿದೆ."},
 "payment_saved": {"en": "Payment saved.", "hi": "भुगतान सेव हो गया।", "te": "చెల్లింపు సేవ్ అయింది.", "ta": "பணம் செலுத்தியது சேமிக்கப்பட்டது.", "kn": "ಪಾವತಿ ಉಳಿಸಲಾಗಿದೆ."},
 "edit_saved": {"en": "Changed. The expense is now {new}.", "hi": "बदल दिया। खर्च अब {new} है।", "te": "మార్చాను. ఖర్చు ఇప్పుడు {new}.", "ta": "மாற்றப்பட்டது. செலவு இப்போது {new}.", "kn": "ಬದಲಿಸಲಾಗಿದೆ. ಖರ್ಚು ಈಗ {new}."},
 "reverse_done": {"en": "Done. It has been reversed.", "hi": "हो गया। इसे रद्द कर दिया गया।", "te": "అయింది. రద్దు చేయబడింది.", "ta": "முடிந்தது. ரத்து செய்யப்பட்டது.", "kn": "ಆಯಿತು. ರದ್ದುಗೊಳಿಸಲಾಗಿದೆ."},
 "cancelled": {"en": "Cancelled. Nothing was saved.", "hi": "रद्द किया। कुछ भी सेव नहीं हुआ।", "te": "రద్దు చేశాను. ఏదీ సేవ్ కాలేదు.", "ta": "ரத்து செய்யப்பட்டது. எதுவும் சேமிக்கப்படவில்லை.", "kn": "ರದ್ದುಗೊಳಿಸಲಾಗಿದೆ. ಏನೂ ಉಳಿಸಿಲ್ಲ."},
 "nothing_pending": {"en": "There is nothing waiting for confirmation.", "hi": "पुष्टि के लिए कुछ भी बाकी नहीं है।", "te": "నిర్ధారణ కోసం ఏదీ లేదు.", "ta": "உறுதிப்படுத்த எதுவும் இல்லை.", "kn": "ದೃಢೀಕರಿಸಲು ಏನೂ ಇಲ್ಲ."},
 "expired": {"en": "This conversation expired. Please start again.", "hi": "बातचीत समाप्त हो गई। कृपया फिर शुरू करें।", "te": "సంభాషణ ముగిసింది. దయచేసి మళ్లీ మొదలుపెట్టండి.", "ta": "உரையாடல் காலாவதியானது. மீண்டும் தொடங்கவும்.", "kn": "ಸಂಭಾಷಣೆ ಮುಗಿದಿದೆ. ಮತ್ತೆ ಪ್ರಾರಂಭಿಸಿ."},
 "ask_total": {"en": "How much were the items?", "hi": "सामान कितने का था?", "te": "సరుకులు ఎంత విలువైనవి?", "ta": "பொருட்களின் மதிப்பு எவ்வளவு?", "kn": "ಸರಕುಗಳ ಮೌಲ್ಯ ಎಷ್ಟು?"},
 "ask_received": {"en": "How much did {who} pay?", "hi": "{who} ने कितना चुकाया?", "te": "{who} ఎంత చెల్లించారు?", "ta": "{who} எவ்வளவு செலுத்தினார்?", "kn": "{who} ಎಷ್ಟು ಪಾವತಿಸಿದರು?"},
 "ask_customer": {"en": "Who is the customer?", "hi": "ग्राहक कौन है?", "te": "కస్టమర్ ఎవరు?", "ta": "வாடிக்கையாளர் யார்?", "kn": "ಗ್ರಾಹಕರು ಯಾರು?"},
 "ask_expense_amount": {"en": "How much did you spend?", "hi": "आपने कितना खर्च किया?", "te": "ఎంత ఖర్చు చేశారు?", "ta": "எவ்வளவு செலவு செய்தீர்கள்?", "kn": "ಎಷ್ಟು ಖರ್ಚು ಮಾಡಿದ್ದೀರಿ?"},
 "ask_pay_amount": {"en": "How much did {who} pay? They owe {owed}.", "hi": "{who} ने कितना चुकाया? उन पर {owed} बाकी हैं।", "te": "{who} ఎంత చెల్లించారు? వారికి {owed} బాకీ ఉంది.", "ta": "{who} எவ்வளவு செலுத்தினார்? அவர் {owed} தர வேண்டும்.", "kn": "{who} ಎಷ್ಟು ಪಾವತಿಸಿದರು? ಅವರಿಗೆ {owed} ಬಾಕಿ ಇದೆ."},
 "amount_too_high": {"en": "That is more than the allowed amount of {max}. Please say the amount again.", "hi": "यह {max} की सीमा से ज़्यादा है। कृपया राशि फिर बताएँ।", "te": "ఇది {max} కంటే ఎక్కువ. దయచేసి మొత్తాన్ని మళ్లీ చెప్పండి.", "ta": "இது {max} ஐ விட அதிகம். தொகையை மீண்டும் சொல்லுங்கள்.", "kn": "ಇದು {max} ಗಿಂತ ಹೆಚ್ಚು. ದಯವಿಟ್ಟು ಮೊತ್ತವನ್ನು ಮತ್ತೆ ಹೇಳಿ."},
 "didnt_catch_amount": {"en": "I did not catch the amount. Please say it again.", "hi": "मुझे राशि समझ नहीं आई। कृपया फिर बताएँ।", "te": "మొత్తం నాకు అర్థం కాలేదు. మళ్లీ చెప్పండి.", "ta": "தொகை புரியவில்லை. மீண்டும் சொல்லுங்கள்.", "kn": "ಮೊತ್ತ ಅರ್ಥವಾಗಲಿಲ್ಲ. ಮತ್ತೆ ಹೇಳಿ."},
 "didnt_catch_name": {"en": "I did not catch the name. Please say it again.", "hi": "मुझे नाम समझ नहीं आया। कृपया फिर बताएँ।", "te": "పేరు అర్థం కాలేదు. మళ్లీ చెప్పండి.", "ta": "பெயர் புரியவில்லை. மீண்டும் சொல்லுங்கள்.", "kn": "ಹೆಸರು ಅರ್ಥವಾಗಲಿಲ್ಲ. ಮತ್ತೆ ಹೇಳಿ."},
 "customer_not_found": {"en": "I could not find that customer. Who paid?", "hi": "वह ग्राहक नहीं मिला। किसने चुकाया?", "te": "ఆ కస్టమర్ దొరకలేదు. ఎవరు చెల్లించారు?", "ta": "அந்த வாடிக்கையாளர் இல்லை. யார் செலுத்தினார்?", "kn": "ಆ ಗ್ರಾಹಕರು ಸಿಗಲಿಲ್ಲ. ಯಾರು ಪಾವತಿಸಿದರು?"},
 "nothing_owed": {"en": "{who} has nothing outstanding.", "hi": "{who} पर कुछ बाकी नहीं है।", "te": "{who} కు ఏమీ బాకీ లేదు.", "ta": "{who} க்கு பாக்கி எதுவும் இல்லை.", "kn": "{who} ಅವರಿಗೆ ಬಾಕಿ ಇಲ್ಲ."},
 "which_amount": {"en": "Which amount should I change: the total or the amount paid?", "hi": "कौन सी राशि बदलूँ: कुल या चुकाई गई?", "te": "ఏ మొత్తాన్ని మార్చాలి: మొత్తం లేదా చెల్లించినది?", "ta": "எந்த தொகையை மாற்ற வேண்டும்: மொத்தமா அல்லது செலுத்தியதா?", "kn": "ಯಾವ ಮೊತ್ತ ಬದಲಿಸಲಿ: ಒಟ್ಟು ಅಥವಾ ಪಾವತಿಸಿದ್ದು?"},
 "nothing_to_change": {"en": "There is nothing to change right now.", "hi": "अभी बदलने के लिए कुछ नहीं है।", "te": "ఇప్పుడు మార్చడానికి ఏదీ లేదు.", "ta": "இப்போது மாற்ற எதுவும் இல்லை.", "kn": "ಈಗ ಬದಲಿಸಲು ಏನೂ ಇಲ್ಲ."},
 "summary": {"en": "Your total sales {period} are {sales}. You received {recv} and spent {spent}. Your recorded cash surplus is {surplus}.",
   "hi": "{period} की कुल बिक्री {sales} है। आपको {recv} मिले और {spent} खर्च हुए। दर्ज नकद बचत {surplus} है।",
   "te": "{period} మొత్తం అమ్మకాలు {sales}. మీకు {recv} వచ్చాయి, {spent} ఖర్చయ్యాయి. నమోదైన నగదు మిగులు {surplus}.",
   "ta": "{period} மொத்த விற்பனை {sales}. நீங்கள் {recv} பெற்றீர்கள், {spent} செலவு செய்தீர்கள். பதிவான ரொக்க மிச்சம் {surplus}.",
   "kn": "{period} ಒಟ್ಟು ಮಾರಾಟ {sales}. ನೀವು {recv} ಪಡೆದಿದ್ದೀರಿ, {spent} ಖರ್ಚು ಮಾಡಿದ್ದೀರಿ. ದಾಖಲಾದ ನಗದು ಉಳಿತಾಯ {surplus}."},
 "repeat": {"en": "{n} customers came back {period}.", "hi": "{period} {n} ग्राहक वापस आए।", "te": "{period} {n} మంది కస్టమర్లు తిరిగి వచ్చారు.", "ta": "{period} {n} வாடிக்கையாளர்கள் மீண்டும் வந்தனர்.", "kn": "{period} {n} ಗ್ರಾಹಕರು ಮತ್ತೆ ಬಂದರು."},
 "balance": {"en": "{who} owes {owed}.", "hi": "{who} पर {owed} बाकी हैं।", "te": "{who} {owed} బాకీ ఉన్నారు.", "ta": "{who} {owed} தர வேண்டும்.", "kn": "{who} ಅವರು {owed} ಬಾಕಿ ಇದ್ದಾರೆ."},
 "unknown": {"en": "Sorry, I did not understand. Try: Ramesh bought groceries worth 800 and paid 500.", "hi": "माफ़ कीजिए, समझ नहीं आया। कहें: रमेश ने 800 का सामान लिया और 500 चुकाए।", "te": "క్షమించండి, అర్థం కాలేదు. ఇలా చెప్పండి: రమేష్ 800 సరుకులు తీసుకున్నాడు, 500 చెల్లించాడు.", "ta": "மன்னிக்கவும், புரியவில்லை. இப்படி சொல்லுங்கள்: ரமேஷ் 800 க்கு பொருட்கள் வாங்கினார், 500 செலுத்தினார்.", "kn": "ಕ್ಷಮಿಸಿ, ಅರ್ಥವಾಗಲಿಲ್ಲ. ಹೀಗೆ ಹೇಳಿ: ರಮೇಶ್ 800 ಸರಕು ಖರೀದಿಸಿ 500 ಪಾವತಿಸಿದರು."},
 "unsupported": {"en": "That feature is not available yet.", "hi": "यह सुविधा अभी उपलब्ध नहीं है।", "te": "ఈ సదుపాయం ఇంకా అందుబాటులో లేదు.", "ta": "இந்த வசதி இன்னும் இல்லை.", "kn": "ಈ ಸೌಲಭ್ಯ ಇನ್ನೂ ಲಭ್ಯವಿಲ್ಲ."},
 "help": {"en": "You can say a sale, an expense, a customer payment, or ask for today's summary.", "hi": "आप बिक्री, खर्च, ग्राहक का भुगतान बोल सकते हैं, या आज का हिसाब पूछ सकते हैं।", "te": "మీరు అమ్మకం, ఖర్చు, కస్టమర్ చెల్లింపు చెప్పవచ్చు, లేదా ఈ రోజు లెక్క అడగవచ్చు.", "ta": "விற்பனை, செலவு, வாடிக்கையாளர் பணம் சொல்லலாம்; இன்றைய கணக்கையும் கேட்கலாம்.", "kn": "ಮಾರಾಟ, ಖರ್ಚು, ಗ್ರಾಹಕರ ಪಾವತಿ ಹೇಳಬಹುದು, ಅಥವಾ ಇಂದಿನ ಲೆಕ್ಕ ಕೇಳಬಹುದು."},
 "please_confirm": {"en": "Please say yes to save, or no to cancel.", "hi": "सेव करने के लिए हाँ, रद्द करने के लिए नहीं कहें।", "te": "సేవ్ చేయడానికి అవును, రద్దుకు వద్దు అనండి.", "ta": "சேமிக்க ஆம், ரத்து செய்ய வேண்டாம் என்று சொல்லுங்கள்.", "kn": "ಉಳಿಸಲು ಹೌದು, ರದ್ದಿಗೆ ಬೇಡ ಎನ್ನಿ."},
 "save_failed": {"en": "I could not save that: {why}", "hi": "सेव नहीं हो सका: {why}", "te": "సేవ్ చేయలేకపోయాను: {why}", "ta": "சேமிக்க முடியவில்லை: {why}", "kn": "ಉಳಿಸಲಾಗಲಿಲ್ಲ: {why}"},
 "txn_not_found": {"en": "I could not find a matching transaction.", "hi": "मिलता-जुलता लेन-देन नहीं मिला।", "te": "సరిపోలే లావాదేవీ దొరకలేదు.", "ta": "பொருந்தும் பரிவர்த்தனை இல்லை.", "kn": "ಹೊಂದುವ ವಹಿವಾಟು ಸಿಗಲಿಲ್ಲ."},
 "txn_multiple": {"en": "I found {n} matching transactions. Please say the amount or the day to pick one.", "hi": "{n} लेन-देन मिले। एक चुनने के लिए राशि या दिन बताएँ।", "te": "{n} లావాదేవీలు దొరికాయి. ఒకటి ఎంచుకోవడానికి మొత్తం లేదా రోజు చెప్పండి.", "ta": "{n} பரிவர்த்தனைகள் உள்ளன. ஒன்றைத் தேர்ந்தெடுக்க தொகை அல்லது நாளைச் சொல்லுங்கள்.", "kn": "{n} ವಹಿವಾಟುಗಳು ಸಿಕ್ಕಿವೆ. ಒಂದನ್ನು ಆರಿಸಲು ಮೊತ್ತ ಅಥವಾ ದಿನ ಹೇಳಿ."},
 "need_new_amount": {"en": "What should the new amount be?", "hi": "नई राशि क्या होनी चाहिए?", "te": "కొత్త మొత్తం ఎంత?", "ta": "புதிய தொகை என்ன?", "kn": "ಹೊಸ ಮೊತ್ತ ಎಷ್ಟು?"},
 "only_expense_edit": {"en": "I can only change expenses by voice. For sales, reverse and record again.", "hi": "मैं बोलकर सिर्फ़ खर्च बदल सकता हूँ। बिक्री के लिए रद्द करके दोबारा दर्ज करें।", "te": "నేను గొంతుతో ఖర్చులను మాత్రమే మార్చగలను. అమ్మకాలకు రద్దు చేసి మళ్లీ నమోదు చేయండి.", "ta": "குரலால் செலவுகளை மட்டும் மாற்ற முடியும். விற்பனைக்கு ரத்து செய்து மீண்டும் பதிவு செய்யுங்கள்.", "kn": "ಧ್ವನಿಯಿಂದ ಖರ್ಚುಗಳನ್ನು ಮಾತ್ರ ಬದಲಿಸಬಹುದು. ಮಾರಾಟಕ್ಕೆ ರದ್ದುಮಾಡಿ ಮತ್ತೆ ದಾಖಲಿಸಿ."},
 "lang_changed": {"en": "Language changed to English.", "hi": "भाषा हिंदी कर दी गई।", "te": "భాష తెలుగుకు మార్చబడింది.", "ta": "மொழி தமிழாக மாற்றப்பட்டது.", "kn": "ಭಾಷೆಯನ್ನು ಕನ್ನಡಕ್ಕೆ ಬದಲಿಸಲಾಗಿದೆ."},
 "navigating": {"en": "Opening it now.", "hi": "खोल रहा हूँ।", "te": "తెరుస్తున్నాను.", "ta": "திறக்கிறேன்.", "kn": "ತೆರೆಯುತ್ತಿದ್ದೇನೆ."},
 "stt_empty": {"en": "I could not hear any speech. Please try again closer to the phone.", "hi": "आवाज़ सुनाई नहीं दी। कृपया फोन के पास बोलकर फिर कोशिश करें।", "te": "మాట వినిపించలేదు. ఫోన్ దగ్గరగా మాట్లాడి మళ్లీ ప్రయత్నించండి.", "ta": "பேச்சு கேட்கவில்லை. தொலைபேசிக்கு அருகில் மீண்டும் முயற்சிக்கவும்.", "kn": "ಮಾತು ಕೇಳಿಸಲಿಲ್ಲ. ಫೋನ್ ಹತ್ತಿರ ಮಾತನಾಡಿ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."},
 "stt_unavailable": {"en": "Speech recognition is not available right now. Please try again.", "hi": "आवाज़ पहचान अभी उपलब्ध नहीं है। कृपया फिर कोशिश करें।", "te": "స్పీచ్ గుర్తింపు ఇప్పుడు అందుబాటులో లేదు. మళ్లీ ప్రయత్నించండి.", "ta": "பேச்சு அறிதல் இப்போது கிடைக்கவில்லை. மீண்டும் முயற்சிக்கவும்.", "kn": "ಧ್ವನಿ ಗುರುತಿಸುವಿಕೆ ಈಗ ಲಭ್ಯವಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."},
 "kind_sale": {"en": "sale", "hi": "बिक्री", "te": "అమ్మకం", "ta": "விற்பனை", "kn": "ಮಾರಾಟ"},
 "kind_expense": {"en": "expense", "hi": "खर्च", "te": "ఖర్చు", "ta": "செலவு", "kn": "ಖರ್ಚು"},
 "kind_payment": {"en": "payment", "hi": "भुगतान", "te": "చెల్లింపు", "ta": "பணம்", "kn": "ಪಾವತಿ"},
}

def msg(key: str, lang: str, **kw) -> str:
    t = T[key].get(lang) or T[key]["en"]
    return t.format(**kw)

T["customer_unknown"] = {"en": "I do not have a customer with that name.", "hi": "इस नाम का कोई ग्राहक नहीं है।", "te": "ఆ పేరుతో కస్టమర్ లేరు.",
                         "ta": "அந்த பெயரில் வாடிக்கையாளர் இல்லை.", "kn": "ಆ ಹೆಸರಿನ ಗ್ರಾಹಕರು ಇಲ್ಲ."}
