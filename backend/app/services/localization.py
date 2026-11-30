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

def _add(key, en, hi, te, ta, kn): T[key] = {"en": en, "hi": hi, "te": te, "ta": ta, "kn": kn}

_add("stock_purchase_preview", "Add {qty} of {product} to stock and record {cost} paid. Shall I save it?",
     "{product} का {qty} स्टॉक में जोड़ूँ और {cost} खर्च दर्ज करूँ? सेव कर दूँ?", "{product} {qty} స్టాక్‌లో చేర్చి {cost} ఖర్చు నమోదు చేయమంటారా?",
     "{product} {qty} இருப்பில் சேர்த்து {cost} செலவை பதிவு செய்யலாமா?", "{product} {qty} ಸ್ಟಾಕ್‌ಗೆ ಸೇರಿಸಿ {cost} ಖರ್ಚು ದಾಖಲಿಸಲೇ?")
_add("stock_purchase_preview_new", "{product} is new. Add it with {qty} in stock and record {cost} paid. Shall I save it?",
     "{product} नया सामान है। {qty} स्टॉक के साथ जोड़ूँ और {cost} खर्च दर्ज करूँ?", "{product} కొత్తది. {qty} స్టాక్‌తో చేర్చి {cost} ఖర్చు నమోదు చేయమంటారా?",
     "{product} புதியது. {qty} இருப்புடன் சேர்த்து {cost} செலவை பதிவு செய்யலாமா?", "{product} ಹೊಸದು. {qty} ಸ್ಟಾಕ್‌ನೊಂದಿಗೆ ಸೇರಿಸಿ {cost} ಖರ್ಚು ದಾಖಲಿಸಲೇ?")
_add("ask_stock_qty", "How much did you buy? For example, 20 kilos.", "कितना खरीदा? जैसे 20 किलो।", "ఎంత కొన్నారు? ఉదాహరణకు 20 కిలోలు.", "எவ்வளவு வாங்கினீர்கள்? உதாரணமாக 20 கிலோ.", "ಎಷ್ಟು ಖರೀದಿಸಿದಿರಿ? ಉದಾಹರಣೆಗೆ 20 ಕಿಲೋ.")
_add("ask_stock_cost", "How much did you pay for it?", "इसके लिए कितना चुकाया?", "దీనికి ఎంత చెల్లించారు?", "இதற்கு எவ்வளவு செலுத்தினீர்கள்?", "ಇದಕ್ಕೆ ಎಷ್ಟು ಪಾವತಿಸಿದಿರಿ?")
_add("ask_product", "Which product?", "कौन सा सामान?", "ఏ వస్తువు?", "எந்த பொருள்?", "ಯಾವ ವಸ್ತು?")
_add("ask_unit", "Which unit: kilo, litre, piece or packet?", "कौन सी इकाई: किलो, लीटर, पीस या पैकेट?", "ఏ యూనిట్: కిలో, లీటరు, ముక్క లేదా ప్యాకెట్?", "எந்த அலகு: கிலோ, லிட்டர், துண்டு அல்லது பாக்கெட்?", "ಯಾವ ಘಟಕ: ಕಿಲೋ, ಲೀಟರ್, ತುಂಡು ಅಥವಾ ಪ್ಯಾಕೆಟ್?")
_add("stock_saved", "Stock updated. You now have {level} of {product}.", "स्टॉक अपडेट हुआ। अब {product} का {level} है।", "స్టాక్ నవీకరించబడింది. ఇప్పుడు {product} {level} ఉంది.", "இருப்பு புதுப்பிக்கப்பட்டது. இப்போது {product} {level} உள்ளது.", "ಸ್ಟಾಕ್ ನವೀಕರಿಸಲಾಗಿದೆ. ಈಗ {product} {level} ಇದೆ.")
_add("product_add_preview", "Start tracking {product} in {unit}. Shall I save it?", "{product} को {unit} में ट्रैक करना शुरू करूँ? सेव कर दूँ?", "{product} ను {unit} లో ట్రాక్ చేయడం మొదలుపెట్టమంటారా?", "{product} ஐ {unit} இல் கண்காணிக்கத் தொடங்கலாமா?", "{product} ಅನ್ನು {unit} ನಲ್ಲಿ ಟ್ರ್ಯಾಕ್ ಮಾಡಲು ಪ್ರಾರಂಭಿಸಲೇ?")
_add("product_add_opening_preview", "Start tracking {product} in {unit} with {qty} in stock. Shall I save it?", "{product} को {unit} में {qty} स्टॉक के साथ जोड़ूँ? सेव कर दूँ?", "{product} ను {unit} లో {qty} స్టాక్‌తో చేర్చమంటారా?", "{product} ஐ {unit} இல் {qty} இருப்புடன் சேர்க்கலாமா?", "{product} ಅನ್ನು {unit} ನಲ್ಲಿ {qty} ಸ್ಟಾಕ್‌ನೊಂದಿಗೆ ಸೇರಿಸಲೇ?")
_add("product_saved", "Product {product} added.", "{product} जोड़ दिया गया।", "{product} చేర్చబడింది.", "{product} சேர்க்கப்பட்டது.", "{product} ಸೇರಿಸಲಾಗಿದೆ.")
_add("stock_level", "You have {qty} of {product}.", "आपके पास {product} का {qty} है।", "మీ వద్ద {product} {qty} ఉంది.", "உங்களிடம் {product} {qty} உள்ளது.", "ನಿಮ್ಮ ಬಳಿ {product} {qty} ಇದೆ.")
_add("stock_untracked", "I do not track {product} yet.", "मैं {product} को अभी ट्रैक नहीं करता।", "నేను {product} ను ఇంకా ట్రాక్ చేయడం లేదు.", "{product} ஐ இன்னும் கண்காணிக்கவில்லை.", "{product} ಅನ್ನು ಇನ್ನೂ ಟ್ರ್ಯಾಕ್ ಮಾಡುತ್ತಿಲ್ಲ.")
_add("stock_list", "Your stock: {list}.", "आपका स्टॉक: {list}।", "మీ స్టాక్: {list}.", "உங்கள் இருப்பு: {list}.", "ನಿಮ್ಮ ಸ್ಟಾಕ್: {list}.")
_add("no_products", "You have not added any products yet.", "आपने अभी कोई सामान नहीं जोड़ा है।", "మీరు ఇంకా వస్తువులు చేర్చలేదు.", "நீங்கள் இன்னும் பொருட்களை சேர்க்கவில்லை.", "ನೀವು ಇನ್ನೂ ವಸ್ತುಗಳನ್ನು ಸೇರಿಸಿಲ್ಲ.")
_add("low_stock_none", "Nothing is running low.", "कुछ भी कम नहीं है।", "ఏదీ తక్కువగా లేదు.", "எதுவும் குறைவாக இல்லை.", "ಯಾವುದೂ ಕಡಿಮೆಯಾಗಿಲ್ಲ.")
_add("low_stock_list", "Running low: {list}.", "कम हो रहा है: {list}।", "తక్కువగా ఉన్నవి: {list}.", "குறைவாக உள்ளவை: {list}.", "ಕಡಿಮೆ ಇರುವವು: {list}.")
_add("insufficient_stock", "You only have {have} of {product}. Please update your stock first.", "{product} का सिर्फ़ {have} है। पहले स्टॉक अपडेट करें।", "{product} {have} మాత్రమే ఉంది. ముందు స్టాక్ నవీకరించండి.", "{product} {have} மட்டுமே உள்ளது. முதலில் இருப்பை புதுப்பிக்கவும்.", "{product} {have} ಮಾತ್ರ ಇದೆ. ಮೊದಲು ಸ್ಟಾಕ್ ನವೀಕರಿಸಿ.")
_add("unit_mismatch", "{product} is tracked in {unit}. Please use that unit.", "{product} {unit} में ट्रैक होता है। वही इकाई बोलें।", "{product} {unit} లో ట్రాక్ అవుతుంది. అదే యూనిట్ చెప్పండి.", "{product} {unit} இல் கண்காணிக்கப்படுகிறது. அதே அலகைச் சொல்லுங்கள்.", "{product} {unit} ನಲ್ಲಿ ಟ್ರ್ಯಾಕ್ ಆಗುತ್ತದೆ. ಅದೇ ಘಟಕ ಹೇಳಿ.")
_add("stock_negative", "That would make {product} stock negative. You have {have}.", "इससे {product} का स्टॉक शून्य से नीचे जाएगा। आपके पास {have} है।", "దీనివల్ల {product} స్టాక్ ప్రతికూలమవుతుంది. మీ వద్ద {have} ఉంది.", "இதனால் {product} இருப்பு எதிர்மறையாகும். உங்களிடம் {have} உள்ளது.", "ಇದರಿಂದ {product} ಸ್ಟಾಕ್ ಋಣಾತ್ಮಕವಾಗುತ್ತದೆ. ನಿಮ್ಮ ಬಳಿ {have} ಇದೆ.")
_add("didnt_catch_qty", "I did not catch the quantity. Say for example 20 kilos.", "मात्रा समझ नहीं आई। जैसे 20 किलो बोलें।", "పరిమాణం అర్థం కాలేదు. ఉదాహరణకు 20 కిలోలు అనండి.", "அளவு புரியவில்லை. உதாரணமாக 20 கிலோ என்று சொல்லுங்கள்.", "ಪ್ರಮಾಣ ಅರ್ಥವಾಗಲಿಲ್ಲ. ಉದಾಹರಣೆಗೆ 20 ಕಿಲೋ ಹೇಳಿ.")
_add("reminder_prepared", "A reminder for {who} about {amount} is ready. Open the customer to review and share it.", "{who} के {amount} का रिमाइंडर तैयार है। ग्राहक खोलकर देखें और भेजें।", "{who} కు {amount} రిమైండర్ సిద్ధంగా ఉంది. కస్టమర్‌ను తెరిచి చూసి పంపండి.", "{who} க்கு {amount} நினைவூட்டல் தயார். வாடிக்கையாளரைத் திறந்து பார்த்து பகிருங்கள்.", "{who} ಅವರ {amount} ನೆನಪೋಲೆ ಸಿದ್ಧ. ಗ್ರಾಹಕರನ್ನು ತೆರೆದು ನೋಡಿ ಹಂಚಿಕೊಳ್ಳಿ.")
_add("reminder_text", "Namaste {who}, a gentle reminder from {biz}: {amount} is pending. Please pay when convenient. Thank you.",
     "नमस्ते {who}, {biz} की ओर से विनम्र याद दिलाना: {amount} बाकी हैं। कृपया सुविधानुसार चुका दें। धन्यवाद।",
     "నమస్తే {who}, {biz} నుండి మర్యాదపూర్వక గుర్తింపు: {amount} బాకీ ఉంది. వీలైనప్పుడు చెల్లించండి. ధన్యవాదాలు.",
     "வணக்கம் {who}, {biz} இலிருந்து நினைவூட்டல்: {amount} பாக்கி உள்ளது. வசதிப்படும்போது செலுத்தவும். நன்றி.",
     "ನಮಸ್ಕಾರ {who}, {biz} ಕಡೆಯಿಂದ ನೆನಪೋಲೆ: {amount} ಬಾಕಿ ಇದೆ. ಅನುಕೂಲವಾದಾಗ ಪಾವತಿಸಿ. ಧನ್ಯವಾದಗಳು.")
_add("onb_ask_language", "Which language do you prefer? Say English, Hindi, Telugu, Tamil or Kannada.", "आप कौन सी भाषा चाहते हैं? अंग्रेज़ी, हिंदी, तेलुगु, तमिल या कन्नड़ बोलें।", "మీకు ఏ భాష కావాలి? ఇంగ్లీష్, హిందీ, తెలుగు, తమిళం లేదా కన్నడ చెప్పండి.", "எந்த மொழி வேண்டும்? ஆங்கிலம், இந்தி, தெலுங்கு, தமிழ் அல்லது கன்னடம் என்று சொல்லுங்கள்.", "ಯಾವ ಭಾಷೆ ಬೇಕು? ಇಂಗ್ಲಿಷ್, ಹಿಂದಿ, ತೆಲುಗು, ತಮಿಳು ಅಥವಾ ಕನ್ನಡ ಹೇಳಿ.")
_add("onb_lang_retry", "I did not catch the language. Please tap one.", "भाषा समझ नहीं आई। कृपया एक चुनें।", "భాష అర్థం కాలేదు. దయచేసి ఒకటి ఎంచుకోండి.", "மொழி புரியவில்லை. ஒன்றைத் தேர்ந்தெடுக்கவும்.", "ಭಾಷೆ ಅರ್ಥವಾಗಲಿಲ್ಲ. ಒಂದನ್ನು ಆರಿಸಿ.")
_add("onb_ask_name", "What is the name of your shop?", "आपकी दुकान का नाम क्या है?", "మీ దుకాణం పేరు ఏమిటి?", "உங்கள் கடையின் பெயர் என்ன?", "ನಿಮ್ಮ ಅಂಗಡಿಯ ಹೆಸರು ಏನು?")
_add("onb_name_heard", "Your shop name is {name}. Is that right?", "आपकी दुकान का नाम {name} है। क्या यह सही है?", "మీ దుకాణం పేరు {name}. అది సరైనదేనా?", "உங்கள் கடையின் பெயர் {name}. சரியா?", "ನಿಮ್ಮ ಅಂಗಡಿಯ ಹೆಸರು {name}. ಸರಿಯೇ?")
_add("onb_name_retry", "I could not hear a name. Please say it again.", "नाम सुनाई नहीं दिया। कृपया फिर बोलें।", "పేరు వినిపించలేదు. మళ్లీ చెప్పండి.", "பெயர் கேட்கவில்லை. மீண்டும் சொல்லுங்கள்.", "ಹೆಸರು ಕೇಳಿಸಲಿಲ್ಲ. ಮತ್ತೆ ಹೇಳಿ.")
_add("onb_welcome", "Welcome to VyaparVoice, {name}!", "व्यापारवॉइस में स्वागत है, {name}!", "వ్యాపారవాయిస్‌కు స్వాగతం, {name}!", "வியாபாரவாய்ஸ் க்கு வரவேற்பு, {name}!", "ವ್ಯಾಪಾರವಾಯ್ಸ್‌ಗೆ ಸ್ವಾಗತ, {name}!")
_add('price_quote','{qty} {product} costs {price} ({rate} per {unit}).','{qty} {product} की कीमत {price} है ({rate} प्रति {unit})।','{qty} {product} ధర {price} ({unit} కు {rate}).','{qty} {product} விலை {price} ({unit} க்கு {rate}).','{qty} {product} ಬೆಲೆ {price} ({unit} ಗೆ {rate}).')
_add('price_missing','Set a selling price for {product} or tell me its bill amount.','{product} की बिक्री कीमत बताएं।','{product} అమ్మకం ధర చెప్పండి.','{product} விற்பனை விலையைச் சொல்லுங்கள்.','{product} ಮಾರಾಟ ಬೆಲೆ ತಿಳಿಸಿ.')
_add('price_preview','Set {product} selling price to {price} per {unit}?','{product} की बिक्री कीमत {price} प्रति {unit} रखूँ?','{product} అమ్మకం ధర {unit} కు {price} గా పెట్టనా?','{product} விற்பனை விலை {unit} க்கு {price} ஆக அமைக்கலாமா?','{product} ಮಾರಾಟ ಬೆಲೆ {unit} ಗೆ {price} ಎಂದು ಹೊಂದಿಸಲೇ?')
_add('price_saved','Saved {product}: {price} per {unit}.','सेव किया: {product}, {price} प्रति {unit}।','సేవ్ అయింది: {product}, {unit} కు {price}.','சேமிக்கப்பட்டது: {product}, {unit} க்கு {price}.','ಉಳಿಸಲಾಗಿದೆ: {product}, {unit} ಗೆ {price}.')
_add('batch_preview','Stock purchase: {lines}. Total {total}. Shall I save?','स्टॉक खरीद: {lines}। कुल {total}। सेव करूँ?','స్టాక్ కొనుగోలు: {lines}. మొత్తం {total}. సేవ్ చేయనా?','சரக்கு கொள்முதல்: {lines}. மொத்தம் {total}. சேமிக்கலாமா?','ದಾಸ್ತಾನು ಖರೀದಿ: {lines}. ಒಟ್ಟು {total}. ಉಳಿಸಲೇ?')
_add('batch_saved','Saved {n} stock entries. Total expense {total}.','{n} स्टॉक एंट्री सेव हुईं। कुल खर्च {total}।','{n} స్టాక్ ఎంట్రీలు సేవ్ అయ్యాయి. మొత్తం ఖర్చు {total}.','{n} சரக்கு பதிவுகள் சேமிக்கப்பட்டன. மொத்த செலவு {total}.','{n} ದಾಸ್ತಾನು ದಾಖಲೆಗಳು ಉಳಿದಿವೆ. ಒಟ್ಟು ವೆಚ್ಚ {total}.')
_add('batch_unclear','Please repeat every stock item with quantity and price per unit or line total. Nothing was saved.','हर सामान की मात्रा और कीमत फिर बताएं। कुछ सेव नहीं हुआ।','ప్రతి వస్తువు పరిమాణం, ధర మళ్లీ చెప్పండి. ఏదీ సేవ్ కాలేదు.','ஒவ்வொரு பொருளின் அளவு, விலை மீண்டும் சொல்லுங்கள். எதுவும் சேமிக்கப்படவில்லை.','ಪ್ರತಿ ವಸ್ತುವಿನ ಪ್ರಮಾಣ ಮತ್ತು ಬೆಲೆ ಮತ್ತೆ ಹೇಳಿ. ಏನೂ ಉಳಿಸಿಲ್ಲ.')
_add('bill_quote','{lines}. Total {total}. No sale recorded.','{lines}। कुल {total}। बिक्री दर्ज नहीं हुई।','{lines}. మొత్తం {total}. అమ్మకం నమోదు కాలేదు.','{lines}. மொத்தம் {total}. விற்பனை பதிவு செய்யவில்லை.','{lines}. ಒಟ್ಟು {total}. ಮಾರಾಟ ದಾಖಲಿಸಿಲ್ಲ.')
_add('bill_mismatch','The item total is {total}. The stated total differs. Please repeat the bill or corrected prices.','सामान का कुल {total} है। सही बिल फिर बताएं।','వస్తువుల మొత్తం {total}. సరైన బిల్లు మళ్లీ చెప్పండి.','பொருட்களின் மொத்தம் {total}. சரியான பில்லை மீண்டும் சொல்லுங்கள்.','ವಸ್ತುಗಳ ಒಟ್ಟು {total}. ಸರಿಯಾದ ಬಿಲ್ ಮತ್ತೆ ಹೇಳಿ.')
_add('no_records_query','No records found.','कोई रिकॉर्ड नहीं मिला।','రికార్డులు లేవు.','பதிவுகள் இல்லை.','ದಾಖಲೆಗಳು ಇಲ್ಲ.')

_add("stt_key_missing", "Sarvam API key not set. Type a command instead.", "Sarvam API कुंजी नहीं है। कमांड टाइप करें।", "Sarvam API కీ లేదు. కమాండ్ టైప్ చేయండి.", "Sarvam API விசை அமைக்கப்படவில்லை. கட்டளையை தட்டச்சு செய்யுங்கள்.", "Sarvam API ಕೀ ಹೊಂದಿಸಿಲ್ಲ. ಆದೇಶವನ್ನು ಟೈಪ್ ಮಾಡಿ.")

_add("stock_missing_sale", "{product} is not in inventory. Add or restock it before selling. Nothing saved.", "{product} स्टॉक में नहीं है। बिक्री से पहले स्टॉक जोड़ें।", "{product} స్టాక్ లో లేదు. అమ్మే ముందు స్టాక్ జోడించండి.", "{product} இருப்பில் இல்லை. விற்பனைக்கு முன் சரக்கு சேர்க்கவும்.", "{product} ದಾಸ್ತಾನಿನಲ್ಲಿ ಇಲ್ಲ. ಮಾರಾಟದ ಮೊದಲು ಸೇರಿಸಿ.")

_add("cash_sale_preview", "{who} purchased {desc}, total {total}, paid in full. Shall I save?", "{who} ने {desc} खरीदा, कुल {total}, पूरा भुगतान हुआ। सेव करूँ?", "{who} {desc} తీసుకున్నారు, మొత్తం {total}, పూర్తిగా చెల్లించారు. సేవ్ చేయనా?", "{who} {desc} வாங்கினார், மொத்தம் {total}, முழுமையாக செலுத்தினார். சேமிக்கலாமா?", "{who} {desc} ಖರೀದಿಸಿದರು, ಒಟ್ಟು {total}, ಪೂರ್ಣ ಪಾವತಿ. ಉಳಿಸಲೇ?")
