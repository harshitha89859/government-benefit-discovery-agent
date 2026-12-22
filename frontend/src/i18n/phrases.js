import { AUTH_AND_PROFILE_PHRASES } from "./phrasesAuthProfile.js";
import { DOCS_APPS_TRACKING_PHRASES } from "./phrasesDocsAppsTracking.js";
import { EXTRA_UI_PHRASES } from "./phrasesExtra.js";
import { SCHEMES_AND_ELIGIBILITY_PHRASES } from "./phrasesSchemesEligibility.js";

const BASE_ADMIN_PHRASES = {
  // Common errors & alerts
  "Unable to load pending documents.": {
    hi: "लंबित दस्तावेज़ लोड करने में असमर्थ।",
    te: "పెండింగ్‌లో ఉన్న పత్రాలను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to load document preview.": {
    hi: "दस्तावेज़ पूर्वावलोकन लोड करने में असमर्थ।",
    te: "పత్రం ప్రివ్యూను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to approve document.": {
    hi: "दस्तावेज़ स्वीकृत करने में असमर्थ।",
    te: "పత్రాన్ని ఆమోదించడం సాధ్యం కాలేదు.",
  },
  "Please enter a rejection reason (at least 5 characters).": {
    hi: "कृपया अस्वीकृति का कारण दर्ज करें (कम से कम 5 अक्षर)।",
    te: "దయచేసి తిరస్కరణ కారణాన్ని నమోదు చేయండి (కనీసం 5 అక్షరాలు).",
  },
  "Unable to reject document.": {
    hi: "दस्तावेज़ अस्वीकृत करने में असमर्थ।",
    te: "పత్రాన్ని తిరస్కరించడం సాధ్యం కాలేదు.",
  },
  "Unable to load admin management console.": {
    hi: "प्रशासन प्रबंधन कंसोल लोड करने में असमर्थ।",
    te: "అడ్మిన్ మేనేజ్‌మెంట్ కన్సోల్ లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to update user role.": {
    hi: "उपयोगकर्ता भूमिका अपडेट करने में असमर्थ।",
    te: "వినియోగదారు పాత్రను అప్‌డేట్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to update user status.": {
    hi: "उपयोगकर्ता स्थिति अपडेट करने में असमर्थ।",
    te: "వినియోగదారు స్థితిని అప్‌డేట్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to update scheme status.": {
    hi: "योजना स्थिति अपडेट करने में असमर्थ।",
    te: "పథకం స్థితిని అప్‌డేట్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to update scheme activation.": {
    hi: "योजना सक्रियण अपडेट करने में असमर्थ।",
    te: "పథకం యాక్టివేషన్‌ను అప్‌డేట్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to trigger scheme catalog ingestion.": {
    hi: "योजना कैटलॉग अंतर्ग्रहण प्रारंभ करने में असमर्थ।",
    te: "పథకాల కేటలాగ్ ఇంజెషన్ ప్రారంభించడం సాధ్యం కాలేదు.",
  },
  "Unable to load tracked applications queue.": {
    hi: "ट्रैक किए गए आवेदनों की कतार लोड करने में असमर्थ।",
    te: "ట్రాక్ చేసిన దరఖాస్తుల క్యూను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Enter a verified administrator description.": {
    hi: "सत्यापित प्रशासक विवरण दर्ज करें।",
    te: "ధృవీకరించిన నిర్వాహక వివరణను నమోదు చేయండి.",
  },
  "Unable to save administrator status update.": {
    hi: "प्रशासक स्थिति अपडेट सहेजने में असमर्थ।",
    te: "నిర్వాహక స్థితి అప్‌డేట్‌ను సేవ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to load application form.": {
    hi: "आवेदन फ़ॉर्म लोड करने में असमर्थ।",
    te: "దరఖాస్తు ఫారమ్‌ను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Application draft saved. Your original Citizen Profile and document records remain unchanged.": {
    hi: "आवेदन ड्राफ़्ट सहेजा गया। आपकी मूल नागरिक प्रोफ़ाइल और दस्तावेज़ रिकॉर्ड अपरिवर्तित हैं।",
    te: "దరఖాస్తు డ్రాఫ్ట్ సేవ్ చేయబడింది. మీ అసలు పౌర ప్రొఫైల్ మరియు పత్రాల రికార్డులు మార్చబడలేదు.",
  },
  "Unable to save application draft.": {
    hi: "आवेदन ड्राफ़्ट सहेजने में असमर्थ।",
    te: "దరఖాస్తు డ్రాఫ్ట్‌ను సేవ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Refreshed blank fields using latest Citizen Profile and uploaded document details without overwriting your manual edits.": {
    hi: "आपके मैन्युअल संपादनों को बदले बिना नवीनतम नागरिक प्रोफ़ाइल और अपलोड दस्तावेज़ विवरण से रिक्त फ़ील्ड रीफ़्रेश किए गए।",
    te: "మీ మాన్యువల్ మార్పులను చెరపకుండా తాజా పౌర ప్రొఫైల్ మరియు అప్‌లోడ్ చేసిన పత్ర వివరాలతో ఖాళీ ఫీల్డ్‌లు రిఫ్రెష్ చేయబడ్డాయి.",
  },
  "Unable to refresh auto-fill data.": {
    hi: "ऑटो-फ़िल डेटा रीफ़्रेश करने में असमर्थ।",
    te: "ఆటో-ఫిల్ డేటాను రిఫ్రెష్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to load application forms and drafts.": {
    hi: "आवेदन फ़ॉर्म और ड्राफ़्ट लोड करने में असमर्थ।",
    te: "దరఖాస్తు ఫారమ్‌లు మరియు డ్రాఫ్ట్‌లను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to start auto-filled application.": {
    hi: "ऑटो-फ़िल्ड आवेदन शुरू करने में असमर्थ।",
    te: "ఆటో-ఫిల్ దరఖాస్తును ప్రారంభించడం సాధ్యం కాలేదు.",
  },
  "Unable to delete application draft.": {
    hi: "आवेदन ड्राफ़्ट हटाने में असमर्थ।",
    te: "దరఖాస్తు డ్రాఫ్ట్‌ను తొలగించడం సాధ్యం కాలేదు.",
  },
  "Unable to load application preview.": {
    hi: "आवेदन पूर्वावलोकन लोड करने में असमर्थ।",
    te: "దరఖాస్తు ప్రివ్యూను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Please acknowledge that you have checked all entered details before confirming.": {
    hi: "कृपया पुष्टि करने से पहले यह स्वीकार करें कि आपने सभी दर्ज विवरण जाँच लिए हैं।",
    te: "నిర్ధారించే ముందు మీరు నమోదు చేసిన అన్ని వివరాలను తనిఖీ చేశారని దయచేసి అంగీకరించండి.",
  },
  "Application details confirmed! Prepared application is saved as CONFIRMED (not submitted externally).": {
    hi: "आवेदन विवरण की पुष्टि हो गई! तैयार आवेदन CONFIRMED के रूप में सहेजा गया है (बाहरी पोर्टल पर सबमिट नहीं हुआ)।",
    te: "దరఖాస్తు వివరాలు నిర్ధారించబడ్డాయి! సిద్ధం చేసిన దరఖాస్తు CONFIRMEDగా సేవ్ చేయబడింది (బాహ్యంగా సమర్పించబడలేదు).",
  },
  "Unable to confirm application.": {
    hi: "आवेदन की पुष्टि करने में असमर्थ।",
    te: "దరఖాస్తును నిర్ధారించడం సాధ్యం కాలేదు.",
  },
  "Unable to load submission readiness details.": {
    hi: "सबमिशन तत्परता विवरण लोड करने में असमर्थ।",
    te: "సమర్పణ సిద్ధత వివరాలను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to load prepared applications.": {
    hi: "तैयार आवेदन लोड करने में असमर्थ।",
    te: "సిద్ధం చేసిన దరఖాస్తులను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Please tick the confirmation checkbox below to verify your application details before submitting.": {
    hi: "सबमिट करने से पहले अपने आवेदन विवरण की पुष्टि के लिए नीचे दिए गए चेकबॉक्स पर टिक करें।",
    te: "సమర్పించే ముందు మీ దరఖాస్తు వివరాలను నిర్ధారించడానికి దిగువ ఉన్న నిర్ధారణ చెక్‌బాక్స్‌ను టిక్ చేయండి.",
  },
  "Unable to submit application. Please try again.": {
    hi: "आवेदन सबमिट करने में असमर्थ। कृपया पुनः प्रयास करें।",
    te: "దరఖాస్తును సమర్పించడం సాధ్యం కాలేదు. దయచేసి మళ్లీ ప్రయత్నించండి.",
  },
  "Unable to load tracked applications.": {
    hi: "ट्रैक किए गए आवेदन लोड करने में असमर्थ।",
    te: "ట్రాక్ చేసిన దరఖాస్తులను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Enter a valid official portal reference number (at least 3 characters).": {
    hi: "मान्य आधिकारिक पोर्टल संदर्भ संख्या दर्ज करें (कम से कम 3 अक्षर)।",
    te: "చెల్లుబాటు అయ్యే అధికారిక పోర్టల్ రిఫరెన్స్ నంబర్‌ను నమోదు చేయండి (కనీసం 3 అక్షరాలు).",
  },
  "Unable to register application for tracking.": {
    hi: "ट्रैकिंग के लिए आवेदन पंजीकृत करने में असमर्थ।",
    te: "ట్రాకింగ్ కోసం దరఖాస్తును నమోదు చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to load assessment history.": {
    hi: "मूल्यांकन इतिहास लोड करने में असमर्थ।",
    te: "అర్హత పరిశీలన చరిత్రను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to recheck eligibility.": {
    hi: "पात्रता पुनः जाँचने में असमर्थ।",
    te: "అర్హతను మళ్లీ తనిఖీ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to load profile dashboard.": {
    hi: "प्रोफ़ाइल डैशबोर्ड लोड करने में असमर्थ।",
    te: "ప్రొఫైల్ డ్యాష్‌బోర్డ్‌ను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to load document.": {
    hi: "दस्तावेज़ लोड करने में असमर्थ।",
    te: "పత్రాన్ని లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to download file.": {
    hi: "फ़ाइल डाउनलोड करने में असमर्थ।",
    te: "ఫైల్‌ను డౌన్‌లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to load eligibility assessment.": {
    hi: "पात्रता मूल्यांकन लोड करने में असमर्थ।",
    te: "అర్హత అంచనాను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to refresh eligibility assessment.": {
    hi: "पात्रता मूल्यांकन रीफ़्रेश करने में असमर्थ।",
    te: "అర్హత అంచనాను రిఫ్రెష్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to complete eligibility analysis.": {
    hi: "पात्रता विश्लेषण पूरा करने में असमर्थ।",
    te: "అర్హత విశ్లేషణను పూర్తి చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to load scheme eligibility criteria.": {
    hi: "योजना पात्रता मानदंड लोड करने में असमर्थ।",
    te: "పథక అర్హత నిబంధనలను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to process password reset request.": {
    hi: "पासवर्ड रीसेट अनुरोध संसाधित करने में असमर्थ।",
    te: "పాస్‌వర్డ్ రీసెట్ అభ్యర్థనను ప్రాసెస్ చేయడం సాధ్యం కాలేదు.",
  },
  "Invalid email address or password.": {
    hi: "अमान्य ईमेल पता या पासवर्ड।",
    te: "చెల్లని ఇమెయిల్ చిరునామా లేదా పాస్‌వర్డ్.",
  },
  "Unable to load your documents.": {
    hi: "आपके दस्तावेज़ लोड करने में असमर्थ।",
    te: "మీ పత్రాలను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to download document.": {
    hi: "दस्तावेज़ डाउनलोड करने में असमर्थ।",
    te: "పత్రాన్ని డౌన్‌లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to delete document.": {
    hi: "दस्तावेज़ हटाने में असमर्थ।",
    te: "పత్రాన్ని తొలగించడం సాధ్యం కాలేదు.",
  },
  "Unable to load notifications.": {
    hi: "सूचनाएँ लोड करने में असमर्थ।",
    te: "నోటిఫికేషన్‌లను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to mark notification as read.": {
    hi: "सूचना को पठित के रूप में चिह्नित करने में असमर्थ।",
    te: "నోటిఫికేషన్‌ను చదివినట్లుగా గుర్తించడం సాధ్యం కాలేదు.",
  },
  "Unable to mark notifications as read.": {
    hi: "सूचनाओं को पठित के रूप में चिह्नित करने में असमर्थ।",
    te: "నోటిఫికేషన్‌లను చదివినట్లుగా గుర్తించడం సాధ్యం కాలేదు.",
  },
  "Unable to load OCR document workspace.": {
    hi: "OCR दस्तावेज़ कार्यक्षेत्र लोड करने में असमर्थ।",
    te: "OCR పత్ర కార్యక్షేత్రాన్ని లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to load latest OCR result.": {
    hi: "नवीनतम OCR परिणाम लोड करने में असमर्थ।",
    te: "తాజా OCR ఫలితాన్ని లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to load OCR history record.": {
    hi: "OCR इतिहास रिकॉर्ड लोड करने में असमर्थ।",
    te: "OCR చరిత్ర రికార్డును లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "OCR extraction completed. Review extracted values, correct any errors, and confirm below.": {
    hi: "OCR निष्कर्षण पूरा हुआ। निकाले गए मानों की समीक्षा करें, त्रुटियाँ सुधारें और नीचे पुष्टि करें।",
    te: "OCR సేకరణ పూర్తయింది. సేకరించిన విలువలను సమీక్షించి, తప్పులను సరిదిద్ది దిగువన నిర్ధారించండి.",
  },
  "Unable to process document with OCR.": {
    hi: "OCR के साथ दस्तावेज़ संसाधित करने में असमर्थ।",
    te: "OCRతో పత్రాన్ని ప్రాసెస్ చేయడం సాధ్యం కాలేదు.",
  },
  "Please fix the highlighted validation errors before saving.": {
    hi: "सहेजने से पहले कृपया हाइलाइट की गई सत्यापन त्रुटियों को सुधारें।",
    te: "సేవ్ చేసే ముందు దయచేసి హైలైట్ చేసిన లోపాలను సరిదిద్దండి.",
  },
  "Citizen corrections saved as draft. Raw OCR data remains preserved separately.": {
    hi: "नागरिक सुधार ड्राफ़्ट के रूप में सहेजे गए। मूल OCR डेटा अलग से सुरक्षित है।",
    te: "పౌర సవరణలు డ్రాఫ్ట్‌గా సేవ్ చేయబడ్డాయి. అసలు OCR డేటా విడిగా భద్రపరచబడింది.",
  },
  "Unable to save review corrections.": {
    hi: "समीक्षा सुधार सहेजने में असमर्थ।",
    te: "సమీక్ష సవరణలను సేవ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Please tick the confirmation checkbox before confirming extracted data.": {
    hi: "कृपया निकाले गए डेटा की पुष्टि करने से पहले पुष्टि चेकबॉक्स पर टिक करें।",
    te: "సేకరించిన డేటాను నిర్ధారించే ముందు దయచేసి నిర్ధారణ చెక్‌బాక్స్‌ను టిక్ చేయండి.",
  },
  "Please fix the highlighted validation errors before confirming.": {
    hi: "पुष्टि करने से पहले कृपया हाइलाइट की गई सत्यापन त्रुटियों को सुधारें।",
    te: "నిర్ధారించే ముందు దయచేసి హైలైట్ చేసిన లోపాలను సరిదిద్దండి.",
  },
  "Structured document information confirmed and saved for Application Auto-Fill. Your Citizen Profile was not automatically overwritten.": {
    hi: "संरचित दस्तावेज़ जानकारी आवेदन ऑटो-फ़िल के लिए पुष्ट और सहेजी गई। आपकी नागरिक प्रोफ़ाइल स्वतः बदली नहीं गई।",
    te: "దరఖాస్తు ఆటో-ఫిల్ కోసం పత్ర సమాచారం నిర్ధారించబడి సేవ్ చేయబడింది. మీ పౌర ప్రొఫైల్ స్వయంచాలకంగా మార్చబడలేదు.",
  },
  "Unable to confirm extracted data.": {
    hi: "निकाले गए डेटा की पुष्टि करने में असमर्थ।",
    te: "సేకరించిన డేటాను నిర్ధారించడం సాధ్యం కాలేదు.",
  },
  "Unable to load profile details.": {
    hi: "प्रोफ़ाइल विवरण लोड करने में असमर्थ।",
    te: "ప్రొఫైల్ వివరాలను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to save citizen profile.": {
    hi: "नागरिक प्रोफ़ाइल सहेजने में असमर्थ।",
    te: "పౌర ప్రొఫైల్‌ను సేవ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to complete registration.": {
    hi: "पंजीकरण पूरा करने में असमर्थ।",
    te: "నమోదు పూర్తి చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to reset password.": {
    hi: "पासवर्ड रीसेट करने में असमर्थ।",
    te: "పాస్‌వర్డ్ రీసెట్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to load scheme details.": {
    hi: "योजना विवरण लोड करने में असमर्थ।",
    te: "పథకం వివరాలను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to complete AI scheme discovery. Please retry.": {
    hi: "एआई योजना खोज पूरी करने में असमर्थ। कृपया पुनः प्रयास करें।",
    te: "AI పథకాల అన్వేషణ పూర్తి చేయడం సాధ్యం కాలేదు. దయచేసి మళ్లీ ప్రయత్నించండి.",
  },
  "Unable to load scheme document checklist.": {
    hi: "योजना दस्तावेज़ चेकलिस्ट लोड करने में असमर्थ।",
    te: "పథక పత్రాల చెక్‌లిస్ట్‌ను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to load application tracking details.": {
    hi: "आवेदन ट्रैकिंग विवरण लोड करने में असमर्थ।",
    te: "దరఖాస్తు ట్రాకింగ్ వివరాలను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to synchronize official status.": {
    hi: "आधिकारिक स्थिति सिंक्रनाइज़ करने में असमर्थ।",
    te: "అధికారిక స్థితిని సింక్రొనైజ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Citizen-reported portal update saved to application history.": {
    hi: "नागरिक द्वारा रिपोर्ट किया गया पोर्टल अपडेट आवेदन इतिहास में सहेजा गया।",
    te: "పౌరుడు నివేదించిన పోర్టల్ అప్‌డేట్ దరఖాస్తు చరిత్రలో సేవ్ చేయబడింది.",
  },
  "Unable to save manual status update.": {
    hi: "मैन्युअल स्थिति अपडेट सहेजने में असमर्थ।",
    te: "మాన్యువల్ స్థితి అప్‌డేట్‌ను సేవ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Action recorded for this Additional Information Request.": {
    hi: "इस अतिरिक्त जानकारी अनुरोध के लिए कार्रवाई दर्ज की गई।",
    te: "ఈ అదనపు సమాచార అభ్యర్థన కోసం చర్య నమోదు చేయబడింది.",
  },
  "Unable to record action.": {
    hi: "कार्रवाई दर्ज करने में असमर्थ।",
    te: "చర్యను నమోదు చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to load document details.": {
    hi: "दस्तावेज़ विवरण लोड करने में असमर्थ।",
    te: "పత్రం వివరాలను లోడ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Document metadata updated.": {
    hi: "दस्तावेज़ मेटाडेटा अपडेट किया गया।",
    te: "పత్రం మెటాడేటా అప్‌డేట్ చేయబడింది.",
  },
  "Replacement document uploaded for verification.": {
    hi: "सत्यापन के लिए प्रतिस्थापन दस्तावेज़ अपलोड किया गया।",
    te: "ధృవీకరణ కోసం ప్రత్యామ్నాయ పత్రం అప్‌లోడ్ చేయబడింది.",
  },
  "Document uploaded privately and queued for verification.": {
    hi: "दस्तावेज़ निजी रूप से अपलोड किया गया और सत्यापन के लिए कतारबद्ध किया गया।",
    te: "పత్రం ప్రైవేట్‌గా అప్‌లోడ్ చేయబడి ధృవీకరణ కోసం క్యూలో ఉంచబడింది.",
  },
  "Unable to save document.": {
    hi: "दस्तावेज़ सहेजने में असमर्थ।",
    te: "పత్రాన్ని సేవ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to save family member.": {
    hi: "परिवार के सदस्य को सहेजने में असमर्थ।",
    te: "కుటుంబ సభ్యుడిని సేవ్ చేయడం సాధ్యం కాలేదు.",
  },
  "Unable to remove family member.": {
    hi: "परिवार के सदस्य को हटाने में असमर्थ।",
    te: "కుటుంబ సభ్యుడిని తొలగించడం సాధ్యం కాలేదు.",
  },

  // Admin & Verification
  "Administrator Access Required": {
    hi: "प्रशासक पहुंच आवश्यक है",
    te: "అడ్మినిస్ట్రేటర్ యాక్సెస్ అవసరం",
  },
  "Only authorized administrator reviewers can access the document verification queue.": {
    hi: "केवल अधिकृत प्रशासक समीक्षक ही दस्तावेज़ सत्यापन कतार तक पहुंच सकते हैं।",
    te: "అధికారిక అడ్మినిస్ట్రేటర్ సమీక్షకులు మాత్రమే పత్ర ధృవీకరణ క్యూను యాక్సెస్ చేయగలరు.",
  },
  "Administrator Verification Queue": {
    hi: "प्रशासक सत्यापन कतार",
    te: "అడ్మినిస్ట్రేటర్ ధృవీకరణ క్యూ",
  },
  "Document Verification Dashboard": {
    hi: "दस्तावेज़ सत्यापन डैशबोर्ड",
    te: "పత్ర ధృవీకరణ డ్యాష్‌బోర్డ్",
  },
  "Review citizen-submitted documents privately, inspect metadata, and record verified or rejected decisions.": {
    hi: "नागरिक द्वारा जमा दस्तावेज़ों की निजी रूप से समीक्षा करें, मेटाडेटा जाँचें और स्वीकृत या अस्वीकृत निर्णय दर्ज करें।",
    te: "పౌరులు సమర్పించిన పత్రాలను ప్రైవేట్‌గా సమీక్షించి, మెటాడేటాను పరిశీలించి, ఆమోదం లేదా తిరస్కరణ నిర్ణయాలను నమోదు చేయండి.",
  },
  "Pending Documents (": {
    hi: "लंबित दस्तावेज़ (",
    te: "పెండింగ్ పత్రాలు (",
  },
  "No documents currently pending review.": {
    hi: "वर्तमान में समीक्षा के लिए कोई दस्तावेज़ लंबित नहीं है।",
    te: "ప్రస్తుతం సమీక్షకు పెండింగ్‌లో పత్రాలు లేవు.",
  },
  "Citizen:": {
    hi: "नागरिक:",
    te: "పౌరుడు:",
  },
  "Review Document": {
    hi: "दस्तावेज़ समीक्षा",
    te: "పత్రం సమీక్ష",
  },
  "Select a pending document to preview and review.": {
    hi: "पूर्वावलोकन और समीक्षा के लिए कोई लंबित दस्तावेज़ चुनें।",
    te: "ప్రివ్యూ మరియు సమీక్ష కోసం పెండింగ్ పత్రాన్ని ఎంచుకోండి.",
  },
  "Authority:": {
    hi: "प्राधिकरण:",
    te: "జారీ చేసిన సంస్థ:",
  },
  "Expiry:": {
    hi: "समाप्ति:",
    te: "గడువు తేదీ:",
  },
  "Reviewer Notes (Optional)": {
    hi: "समीक्षक टिप्पणियाँ (वैकल्पिक)",
    te: "సమీక్షకుల గమనికలు (ఐచ్ఛికం)",
  },
  "Internal or audit review comment": {
    hi: "आंतरिक या ऑडिट समीक्षा टिप्पणी",
    te: "అంతర్గత లేదా ఆడిట్ సమీక్ష వ్యాఖ్య",
  },
  "Rejection Reason (Required when rejecting)": {
    hi: "अस्वीकृति कारण (अस्वीकार करते समय आवश्यक)",
    te: "తిరస్కరణ కారణం (తిరస్కరించినప్పుడు తప్పనిసరి)",
  },
  "e.g., Document scan is blurry or certificate is expired": {
    hi: "उदा., दस्तावेज़ स्कैन धुंधला है या प्रमाणपत्र समाप्त हो चुका है",
    te: "ఉదా., పత్రం స్కాన్ అస్పష్టంగా ఉంది లేదా గడువు ముగిసింది",
  },
  'Mark status as "Needs Replacement" instead of Rejected': {
    hi: 'अस्वीकृत के बजाय स्थिति को "प्रतिस्थापन आवश्यक" चिह्नित करें',
    te: 'తిరస్కరించబడింది బదులుగా "భర్తీ అవసరం" అని గుర్తించండి',
  },
  "Approve Document": {
    hi: "दस्तावेज़ स्वीकृत करें",
    te: "పత్రాన్ని ఆమోదించండి",
  },
  "Reject Document": {
    hi: "दस्तावेज़ अस्वीकृत करें",
    te: "పత్రాన్ని తిరస్కరించండి",
  },
  "Overview & Queues": {
    hi: "अवलोकन और कतारें",
    te: "అవలోకనం & క్యూలు",
  },
  "User & Role Management": {
    hi: "उपयोगकर्ता और भूमिका प्रबंधन",
    te: "వినియోగదారు & పాత్ర నిర్వహణ",
  },
  "Schemes & Catalog Governance": {
    hi: "योजना और कैटलॉग प्रबंधन",
    te: "పథకాలు & కేటలాగ్ నిర్వహణ",
  },
  "Administration Console": {
    hi: "प्रशासन कंसोल",
    te: "అడ్మినిస్ట్రేషన్ కన్సోల్",
  },
  "Admin Management": {
    hi: "प्रशासन प्रबंधन",
    te: "అడ్మిన్ నిర్వహణ",
  },
  "Central governance for user access, scheme catalog verification, document queues, and application tracking updates.": {
    hi: "उपयोगकर्ता पहुंच, योजना कैटलॉग सत्यापन, दस्तावेज़ कतारों और आवेदन ट्रैकिंग अपडेट के लिए केंद्रीय प्रबंधन।",
    te: "వినియోగదారు యాక్సెస్, పథకాల కేటలాగ్ ధృవీకరణ, పత్రాల క్యూలు మరియు దరఖాస్తు ట్రాకింగ్ అప్‌డేట్‌ల కేంద్ర నిర్వహణ.",
  },
  "Refresh Stats": {
    hi: "आँकड़े रीफ़्रेश करें",
    te: "గణాంకాలు రిఫ్రెష్ చేయండి",
  },
  "You are signed in as a citizen account. Only users with role": {
    hi: "आप नागरिक खाते से लॉग इन हैं। केवल",
    te: "మీరు పౌర ఖాతాతో సైన్ ఇన్ చేసారు. కేవలం",
  },
  "can access Admin Management.": {
    hi: "भूमिका वाले उपयोगकर्ता ही प्रशासन प्रबंधन तक पहुंच सकते हैं।",
    te: "పాత్ర ఉన్నవారు మాత్రమే అడ్మిన్ నిర్వహణను యాక్సెస్ చేయగలరు.",
  },
  "Registered Users": {
    hi: "पंजीकृत उपयोगकर्ता",
    te: "నమోదిత వినియోగదారులు",
  },
  "active •": {
    hi: "सक्रिय •",
    te: "సక్రియం •",
  },
  "admin(s)": {
    hi: "प्रशासक",
    te: "అడ్మిన్(లు)",
  },
  "Scheme Catalog": {
    hi: "योजना कैटलॉग",
    te: "పథకాల కేటలాగ్",
  },
  "needing review": {
    hi: "समीक्षा आवश्यक",
    te: "సమీక్ష అవసరం",
  },
  "Document Queue": {
    hi: "दस्तावेज़ कतार",
    te: "పత్రాల క్యూ",
  },
  "verified of": {
    hi: "सत्यापित /",
    te: "ధృవీకరించబడింది /",
  },
  "Tracked Applications": {
    hi: "ट्रैक किए गए आवेदन",
    te: "ట్రాక్ చేసిన దరఖాస్తులు",
  },
  "prepared •": {
    hi: "तैयार •",
    te: "సిద్ధం •",
  },
  "awaiting info": {
    hi: "जानकारी प्रतीक्षित",
    te: "సమాచారం కోసం వేచి ఉంది",
  },
  "Citizen Document Verification Queue": {
    hi: "नागरिक दस्तावेज़ सत्यापन कतार",
    te: "పౌర పత్ర ధృవీకరణ క్యూ",
  },
  "Preview uploaded Aadhaar, Income, Caste, and Educational certificates and approve or reject them with audit remarks.": {
    hi: "अपलोड किए गए आधार, आय, जाति और शैक्षणिक प्रमाणपत्र देखें और टिप्पणियों के साथ स्वीकृत या अस्वीकृत करें।",
    te: "అప్‌లోడ్ చేసిన ఆధార్, ఆదాయం, కులం మరియు విద్యా ధృవపత్రాలను చూసి ఆమోదించండి లేదా తిరస్కరించండి.",
  },
  "Open Document Verification (": {
    hi: "दस्तावेज़ सत्यापन खोलें (",
    te: "పత్ర ధృవీకరణ తెరవండి (",
  },
  "Pending)": {
    hi: "लंबित)",
    te: "పెండింగ్)",
  },
  "Application Tracking Verification": {
    hi: "आवेदन ट्रैकिंग सत्यापन",
    te: "దరఖాస్తు ట్రాకింగ్ ధృవీకరణ",
  },
  "Issue administrator-verified application status updates and trigger Additional Information Required notifications.": {
    hi: "प्रशासक-सत्यापित आवेदन स्थिति अपडेट जारी करें और अतिरिक्त जानकारी अनुरोध सूचनाएँ भेजें।",
    te: "అడ్మినిస్ట్రేటర్ ధృవీకరించిన దరఖాస్తు స్థితి అప్‌డేట్‌లను జారీ చేయండి మరియు అదనపు సమాచార నోటిఫికేషన్‌లను పంపండి.",
  },
  "Open Tracking Management (": {
    hi: "ट्रैकिंग प्रबंधन खोलें (",
    te: "ట్రాకింగ్ నిర్వహణ తెరవండి (",
  },
  "Tracked)": {
    hi: "ट्रैक)",
    te: "ట్రాక్)",
  },
  "Search users by name, email, or mobile...": {
    hi: "नाम, ईमेल या मोबाइल से उपयोगकर्ता खोजें...",
    te: "పేరు, ఇమెయిల్ లేదా మొబైల్ ద్వారా వినియోగదారులను శోధించండి...",
  },
  "Search users": {
    hi: "उपयोगकर्ता खोजें",
    te: "వినియోగదారులను శోధించండి",
  },
  "Filter users by role": {
    hi: "भूमिका के अनुसार उपयोगकर्ता फ़िल्टर करें",
    te: "పాత్ర ప్రకారం వినియోగదారులను ఫిల్టర్ చేయండి",
  },
  "All Roles": {
    hi: "सभी भूमिकाएँ",
    te: "అన్ని పాత్రలు",
  },
  "Citizen (user)": {
    hi: "नागरिक (user)",
    te: "పౌరుడు (user)",
  },
  "Administrator (admin)": {
    hi: "प्रशासक (admin)",
    te: "అడ్మినిస్ట్రేటర్ (admin)",
  },
  Name: { hi: "नाम", te: "పేరు" },
  "Email & Mobile": { hi: "ईमेल और मोबाइल", te: "ఇమెయిల్ & మొబైల్" },
  Role: { hi: "भूमिका", te: "పాత్ర" },
  Account: { hi: "खाता", te: "ఖాతా" },
  Actions: { hi: "कार्रवाई", te: "చర్యలు" },
  Active: { hi: "सक्रिय", te: "సక్రియం" },
  Inactive: { hi: "निष्क्रिय", te: "నిష్క్రియం" },
  "Make Admin": { hi: "प्रशासक बनाएँ", te: "అడ్మిన్ చేయండి" },
  "Set Citizen": { hi: "नागरिक बनाएँ", te: "పౌరుడిగా మార్చండి" },
  Activate: { hi: "सक्रिय करें", te: "సక్రియం చేయండి" },
  Deactivate: { hi: "निष्क्रिय करें", te: "నిష్క్రియం చేయండి" },
  "Search scheme name, code, or department...": {
    hi: "योजना का नाम, कोड या विभाग खोजें...",
    te: "పథకం పేరు, కోడ్ లేదా విభాగం శోధించండి...",
  },
  "Search schemes": { hi: "योजनाएँ खोजें", te: "పథకాలను శోధించండి" },
  "Filter scheme verification": {
    hi: "योजना सत्यापन फ़िल्टर करें",
    te: "పథక ధృవీకరణను ఫిల్టర్ చేయండి",
  },
  "All Statuses": { hi: "सभी स्थितियाँ", te: "అన్ని స్థితులు" },
  Verified: { hi: "सत्यापित", te: "ధృవీకరించబడింది" },
  "Needs Review": { hi: "समीक्षा आवश्यक", te: "సమీక్ష అవసరం" },
  "Verify Scheme": { hi: "योजना सत्यापित करें", te: "పథకాన్ని ధృవీకరించండి" },
  "Mark Needs Review": { hi: "समीक्षा आवश्यक चिह्नित करें", te: "సమీక్ష అవసరం అని గుర్తించండి" },
  Enable: { hi: "सक्षम करें", te: "ప్రారంభించండి" },
  Disable: { hi: "अक्षम करें", te: "నిలిపివేయండి" },
  "Run Catalog & RAG Ingestion": {
    hi: "कैटलॉग और RAG अंतर्ग्रहण चलाएँ",
    te: "కేటలాగ్ & RAG ఇంజెషన్ నడపండి",
  },
  Disabled: { hi: "निष्क्रिय", te: "నిలిపివేయబడింది" },
  "Administrator Verification • Status Tracking": {
    hi: "प्रशासक सत्यापन • स्थिति ट्रैकिंग",
    te: "అడ్మిన్ ధృవీకరణ • స్థితి ట్రాకింగ్",
  },
  "Admin Application Tracking Updates": {
    hi: "प्रशासक आवेदन ट्रैकिंग अपडेट",
    te: "అడ్మిన్ దరఖాస్తు ట్రాకింగ్ అప్‌డేట్‌లు",
  },
  "Publish administrator-verified status changes, verification results, and additional information requests.": {
    hi: "प्रशासक-सत्यापित स्थिति परिवर्तन, सत्यापन परिणाम और अतिरिक्त जानकारी अनुरोध प्रकाशित करें।",
    te: "అడ్మినిస్ట్రేటర్ ధృవీకరించిన స్థితి మార్పులు, ధృవీకరణ ఫలితాలు మరియు అదనపు సమాచార అభ్యర్థనలను ప్రచురించండి.",
  },
  "Only authorized administrators can issue verified status updates.": {
    hi: "केवल अधिकृत प्रशासक ही सत्यापित स्थिति अपडेट जारी कर सकते हैं।",
    te: "అధికారిక అడ్మినిస్ట్రేటర్లు మాత్రమే ధృవీకరించిన స్థితి అప్‌డేట్‌లను జారీ చేయగలరు.",
  },
  "No citizen applications are currently registered for tracking.": {
    hi: "वर्तमान में ट्रैकिंग के लिए कोई नागरिक आवेदन पंजीकृत नहीं है।",
    te: "ప్రస్తుతం ట్రాకింగ్ కోసం పౌర దరఖాస్తులు ఏవీ నమోదు కాలేదు.",
  },
  "Tracked Applications (": {
    hi: "ट्रैक किए गए आवेदन (",
    te: "ట్రాక్ చేసిన దరఖాస్తులు (",
  },
  "Ref:": { hi: "संदर्भ:", te: "రిఫరెన్స్:" },
  "Issue Verified Update —": {
    hi: "सत्यापित अपडेट जारी करें —",
    te: "ధృవీకరించిన అప్‌డేట్ జారీ చేయండి —",
  },
  "New Verified Status": { hi: "नई सत्यापित स्थिति", te: "కొత్త ధృవీకరించిన స్థితి" },
  "Requested Document / Info": {
    hi: "अनुरोधित दस्तावेज़ / जानकारी",
    te: "కోరిన పత్రం / సమాచారం",
  },
  "Citizen Instructions": { hi: "नागरिक निर्देश", te: "పౌరుల సూచనలు" },
  "Administrator Remarks *": {
    hi: "प्रशासक टिप्पणियाँ *",
    te: "అడ్మినిస్ట్రేటర్ వ్యాఖ్యలు *",
  },
  "Enter verified department or officer status update...": {
    hi: "सत्यापित विभाग या अधिकारी स्थिति अपडेट दर्ज करें...",
    te: "ధృవీకరించిన విభాగం లేదా అధికారి స్థితి అప్‌డేట్‌ను నమోదు చేయండి...",
  },
  "Publish Verified Status Update": {
    hi: "सत्यापित स्थिति अपडेट प्रकाशित करें",
    te: "ధృవీకరించిన స్థితి అప్‌డేట్ ప్రచురించండి",
  },
  Preview: { hi: "पूर्वावलोकन", te: "ప్రివ్యూ" },
  "Hide Preview": { hi: "पूर्वावलोकन छिपाएँ", te: "ప్రివ్యూ దాచు" },
  "Document Preview": { hi: "दस्तावेज़ पूर्वावलोकन", te: "పత్రం ప్రివ్యూ" },
  "Loading document preview...": {
    hi: "दस्तावेज़ पूर्वावलोकन लोड हो रहा है...",
    te: "పత్రం ప్రివ్యూ లోడ్ అవుతోంది...",
  },
  "Preview is not available for this file.": {
    hi: "इस फ़ाइल के लिए पूर्वावलोकन उपलब्ध नहीं है।",
    te: "ఈ ఫైల్ కోసం ప్రివ్యూ అందుబాటులో లేదు.",
  },
  Close: { hi: "बंद करें", te: "మూసివేయండి" },
  "Close preview": { hi: "पूर्वावलोकन बंद करें", te: "ప్రివ్యూ మూసివేయండి" },
};

export const PHRASE_MAP = {
  ...BASE_ADMIN_PHRASES,
  ...AUTH_AND_PROFILE_PHRASES,
  ...SCHEMES_AND_ELIGIBILITY_PHRASES,
  ...DOCS_APPS_TRACKING_PHRASES,
  ...EXTRA_UI_PHRASES,
};
