"""Data for atlas.html (tap-the-map atlas and quiz). build.py calls make(); the outlines come from data/atlas/geo.json
(made by tools/atlas_geo.py), the places from data/atlas/india.txt and world.txt. States and countries get their facts from
the outlines themselves: who touches whom, which sea, which line of latitude."""
import json, math, pathlib, re

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / 'data' / 'atlas'

STATE = {   # English, Hindi, on the sea?
    'Andhra Pradesh': ('आंध्र प्रदेश', 'Bay of Bengal'), 'Arunachal Pradesh': ('अरुणाचल प्रदेश', ''), 'Assam': ('असम', ''), 'Bihar': ('बिहार', ''),
    'Chandigarh': ('चंडीगढ़', ''), 'Chhattisgarh': ('छत्तीसगढ़', ''), 'Delhi': ('दिल्ली', ''), 'Goa': ('गोवा', 'Arabian Sea'), 'Gujarat': ('गुजरात', 'Arabian Sea'),
    'Haryana': ('हरियाणा', ''), 'Himachal Pradesh': ('हिमाचल प्रदेश', ''), 'Jammu & Kashmir': ('जम्मू-कश्मीर', ''), 'Jharkhand': ('झारखंड', ''),
    'Karnataka': ('कर्नाटक', 'Arabian Sea'), 'Kerala': ('केरल', 'Arabian Sea'), 'Ladakh': ('लद्दाख', ''), 'Lakshadweep': ('लक्षद्वीप', 'Arabian Sea'),
    'Madhya Pradesh': ('मध्य प्रदेश', ''), 'Maharashtra': ('महाराष्ट्र', 'Arabian Sea'), 'Manipur': ('मणिपुर', ''), 'Meghalaya': ('मेघालय', ''), 'Mizoram': ('मिज़ोरम', ''),
    'Nagaland': ('नागालैंड', ''), 'Odisha': ('ओडिशा', 'Bay of Bengal'), 'Puducherry': ('पुदुचेरी', ''), 'Punjab': ('पंजाब', ''), 'Rajasthan': ('राजस्थान', ''),
    'Sikkim': ('सिक्किम', ''), 'Tamil Nadu': ('तमिलनाडु', ''), 'Telangana': ('तेलंगाना', ''), 'Tripura': ('त्रिपुरा', ''), 'Uttar Pradesh': ('उत्तर प्रदेश', ''),
    'Uttarakhand': ('उत्तराखंड', ''), 'West Bengal': ('पश्चिम बंगाल', 'Bay of Bengal'), 'Andaman & Nicobar': ('अंडमान और निकोबार', 'Bay of Bengal'),
    'Dadra and Nagar Haveli and Daman and Diu': ('दादरा और नगर हवेली तथा दमन और दीव', 'Arabian Sea')}
UT = {'Chandigarh', 'Delhi', 'Jammu & Kashmir', 'Ladakh', 'Lakshadweep', 'Puducherry', 'Andaman & Nicobar', 'Dadra and Nagar Haveli and Daman and Diu'}
EXTRA = {   # one more sentence for some
    'Tamil Nadu': ('The Bay of Bengal, the Indian Ocean and the Arabian Sea meet at its southern tip, Kanniyakumari.', 'इसके दक्षिणी सिरे कन्याकुमारी पर बंगाल की खाड़ी, हिंद महासागर और अरब सागर मिलते हैं।'),
    'Puducherry': ('Its parts lie on both coasts: Puducherry and Karaikal inside Tamil Nadu, Yanam inside Andhra Pradesh, Mahe inside Kerala.', 'इसके भाग दोनों तटों पर हैं: पुदुचेरी और कराईकल तमिलनाडु के भीतर, यनम आंध्र प्रदेश के भीतर, माहे केरल के भीतर।'),
    'Uttar Pradesh': ('It touches more States than any other: eight, besides Delhi.', 'यह सबसे अधिक राज्यों को छूता है: आठ, और साथ में दिल्ली।'),
    'Sikkim': ('It touches only one State.', 'यह केवल एक राज्य को छूता है।'), 'Meghalaya': ('It touches only one State.', 'यह केवल एक राज्य को छूता है।'),
    'Ladakh': ('The short border with Afghanistan is in the part held by Pakistan.', 'अफ़ग़ानिस्तान वाली छोटी सीमा पाकिस्तान के क़ब्ज़े वाले भाग में है।'),
    'Andaman & Nicobar': ('The Andaman Sea is on its east. Two union territories with no land border: this one and Lakshadweep.', 'इसके पूर्व में अंडमान सागर है। बिना स्थल सीमा वाले दो केंद्र शासित प्रदेश: यह और लक्षद्वीप।')}

COUNTRY = {   # name in the outlines: (name shown, Hindi)
    'Afghanistan': ('', 'अफ़ग़ानिस्तान'), 'Albania': ('', 'अल्बानिया'), 'Algeria': ('', 'अल्जीरिया'), 'Angola': ('', 'अंगोला'), 'Argentina': ('', 'अर्जेंटीना'), 'Armenia': ('', 'आर्मेनिया'),
    'Australia': ('', 'ऑस्ट्रेलिया'), 'Austria': ('', 'ऑस्ट्रिया'), 'Azerbaijan': ('', 'अज़रबैजान'), 'Bangladesh': ('', 'बांग्लादेश'), 'Belarus': ('', 'बेलारूस'), 'Belgium': ('', 'बेल्जियम'),
    'Belize': ('', 'बेलीज़'), 'Benin': ('', 'बेनिन'), 'Bhutan': ('', 'भूटान'), 'Bolivia': ('', 'बोलीविया'), 'Bosnia and Herzegovina': ('', 'बोस्निया और हर्ज़ेगोविना'), 'Botswana': ('', 'बोत्सवाना'),
    'Brazil': ('', 'ब्राज़ील'), 'Brunei': ('', 'ब्रुनेई'), 'Bulgaria': ('', 'बुल्गारिया'), 'Burkina Faso': ('', 'बुर्किना फ़ासो'), 'Burundi': ('', 'बुरुंडी'), 'Cambodia': ('', 'कंबोडिया'),
    'Cameroon': ('', 'कैमरून'), 'Canada': ('', 'कनाडा'), 'Central African Republic': ('', 'मध्य अफ़्रीकी गणराज्य'), 'Chad': ('', 'चाड'), 'Chile': ('', 'चिली'), "People's Republic of China": ('China', 'चीन'),
    'Colombia': ('', 'कोलंबिया'), 'Republic of the Congo': ('Congo (Brazzaville)', 'कांगो (ब्राज़ाविल)'), 'Democratic Republic of the Congo': ('DR Congo', 'डीआर कांगो'), 'Costa Rica': ('', 'कोस्टा रिका'),
    'Ivory Coast': ("Côte d'Ivoire", 'कोत दिव्वार'), 'Croatia': ('', 'क्रोएशिया'), 'Cuba': ('', 'क्यूबा'), 'Cyprus': ('', 'साइप्रस'), 'Czech Republic': ('Czechia', 'चेकिया'), 'Denmark': ('', 'डेनमार्क'),
    'Djibouti': ('', 'जिबूती'), 'Dominican Republic': ('', 'डोमिनिकन गणराज्य'), 'East Timor': ('Timor-Leste', 'तिमोर-लेस्ते'), 'Ecuador': ('', 'इक्वाडोर'), 'Egypt': ('', 'मिस्र'), 'El Salvador': ('', 'अल साल्वाडोर'),
    'Equatorial Guinea': ('', 'भूमध्यरेखीय गिनी'), 'Eritrea': ('', 'इरिट्रिया'), 'Estonia': ('', 'एस्टोनिया'), 'Eswatini': ('', 'एस्वातीनी'), 'Ethiopia': ('', 'इथियोपिया'), 'Fiji': ('', 'फ़िजी'), 'Finland': ('', 'फ़िनलैंड'),
    'France': ('', 'फ़्रांस'), 'Gabon': ('', 'गैबॉन'), 'The Gambia': ('Gambia', 'गाम्बिया'), 'Georgia': ('', 'जॉर्जिया'), 'Germany': ('', 'जर्मनी'), 'Ghana': ('', 'घाना'), 'Greece': ('', 'यूनान'), 'Guatemala': ('', 'ग्वाटेमाला'),
    'Guinea': ('', 'गिनी'), 'Guinea-Bissau': ('', 'गिनी-बिसाऊ'), 'Guyana': ('', 'गयाना'), 'Haiti': ('', 'हैती'), 'Honduras': ('', 'होंडुरास'), 'Hungary': ('', 'हंगरी'), 'Iceland': ('', 'आइसलैंड'), 'India': ('', 'भारत'),
    'Indonesia': ('', 'इंडोनेशिया'), 'Iran': ('', 'ईरान'), 'Iraq': ('', 'इराक'), 'Ireland': ('', 'आयरलैंड'), 'Israel': ('', 'इज़राइल'), 'Italy': ('', 'इटली'), 'Jamaica': ('', 'जमैका'), 'Japan': ('', 'जापान'), 'Jordan': ('', 'जॉर्डन'),
    'Kazakhstan': ('', 'कज़ाख़स्तान'), 'Kenya': ('', 'केन्या'), 'Kuwait': ('', 'कुवैत'), 'Kyrgyzstan': ('', 'किर्गिज़स्तान'), 'Laos': ('', 'लाओस'), 'Latvia': ('', 'लातविया'), 'Lebanon': ('', 'लेबनान'), 'Lesotho': ('', 'लेसोथो'),
    'Liberia': ('', 'लाइबेरिया'), 'Libya': ('', 'लीबिया'), 'Lithuania': ('', 'लिथुआनिया'), 'Luxembourg': ('', 'लक्ज़मबर्ग'), 'Madagascar': ('', 'मेडागास्कर'), 'Malawi': ('', 'मलावी'), 'Malaysia': ('', 'मलेशिया'), 'Mali': ('', 'माली'),
    'Mauritania': ('', 'मॉरितानिया'), 'Mexico': ('', 'मेक्सिको'), 'Moldova': ('', 'मॉल्डोवा'), 'Mongolia': ('', 'मंगोलिया'), 'Montenegro': ('', 'मॉन्टेनीग्रो'), 'Morocco': ('', 'मोरक्को'), 'Mozambique': ('', 'मोज़ाम्बिक'),
    'Myanmar': ('', 'म्यांमार'), 'Namibia': ('', 'नामीबिया'), 'Nepal': ('', 'नेपाल'), 'Netherlands': ('', 'नीदरलैंड'), 'New Zealand': ('', 'न्यूज़ीलैंड'), 'Nicaragua': ('', 'निकारागुआ'), 'Niger': ('', 'नाइजर'), 'Nigeria': ('', 'नाइजीरिया'),
    'North Korea': ('', 'उत्तर कोरिया'), 'North Macedonia': ('', 'उत्तर मैसेडोनिया'), 'Norway': ('', 'नॉर्वे'), 'Oman': ('', 'ओमान'), 'Pakistan': ('', 'पाकिस्तान'), 'Palestine': ('', 'फ़िलिस्तीन'), 'Panama': ('', 'पनामा'),
    'Papua New Guinea': ('', 'पापुआ न्यू गिनी'), 'Paraguay': ('', 'पराग्वे'), 'Peru': ('', 'पेरू'), 'Philippines': ('', 'फ़िलीपींस'), 'Poland': ('', 'पोलैंड'), 'Portugal': ('', 'पुर्तगाल'), 'Qatar': ('', 'क़तर'), 'Romania': ('', 'रोमानिया'),
    'Russia': ('', 'रूस'), 'Rwanda': ('', 'रवांडा'), 'Saudi Arabia': ('', 'सऊदी अरब'), 'Senegal': ('', 'सेनेगल'), 'Serbia': ('', 'सर्बिया'), 'Sierra Leone': ('', 'सिएरा लियोन'), 'Slovakia': ('', 'स्लोवाकिया'), 'Slovenia': ('', 'स्लोवेनिया'),
    'Solomon Islands': ('', 'सोलोमन द्वीप'), 'Somalia': ('', 'सोमालिया'), 'South Africa': ('', 'दक्षिण अफ़्रीका'), 'South Korea': ('', 'दक्षिण कोरिया'), 'South Sudan': ('', 'दक्षिण सूडान'), 'Spain': ('', 'स्पेन'), 'Sri Lanka': ('', 'श्रीलंका'),
    'Sudan': ('', 'सूडान'), 'Suriname': ('', 'सूरीनाम'), 'Sweden': ('', 'स्वीडन'), 'Switzerland': ('', 'स्विट्ज़रलैंड'), 'Syria': ('', 'सीरिया'), 'Taiwan': ('', 'ताइवान'), 'Tajikistan': ('', 'ताजिकिस्तान'), 'Tanzania': ('', 'तंज़ानिया'),
    'Thailand': ('', 'थाईलैंड'), 'Togo': ('', 'टोगो'), 'Tunisia': ('', 'ट्यूनीशिया'), 'Turkey': ('Türkiye', 'तुर्किये'), 'Turkmenistan': ('', 'तुर्कमेनिस्तान'), 'Uganda': ('', 'युगांडा'), 'Ukraine': ('', 'यूक्रेन'),
    'United Arab Emirates': ('', 'संयुक्त अरब अमीरात'), 'United Kingdom': ('', 'ब्रिटेन'), 'United States of America': ('United States', 'अमेरिका'), 'Uruguay': ('', 'उरुग्वे'), 'Uzbekistan': ('', 'उज़्बेकिस्तान'), 'Vanuatu': ('', 'वानुआतु'),
    'Venezuela': ('', 'वेनेज़ुएला'), 'Vietnam': ('', 'वियतनाम'), 'Yemen': ('', 'यमन'), 'Zambia': ('', 'ज़ाम्बिया'), 'Zimbabwe': ('', 'ज़िम्बाब्वे')}
SMALL = {'Bahrain': ('', 'बहरीन'), 'Singapore': ('', 'सिंगापुर'), 'Mauritius': ('', 'मॉरीशस'), 'Seychelles': ('', 'सेशेल्स'), 'Comoros': ('', 'कोमोरोस'), 'Malta': ('', 'माल्टा'), 'Maldives': ('', 'मालदीव')}
COUNTRY.update(SMALL)

SEA_HI = {'Mediterranean Sea': 'भूमध्य सागर', 'Adriatic Sea': 'एड्रियाटिक सागर', 'Aegean Sea': 'एजियन सागर', 'Black Sea': 'काला सागर', 'Sea of Azov': 'आज़ोव सागर', 'Caspian Sea': 'कैस्पियन सागर',
          'Baltic Sea': 'बाल्टिक सागर', 'North Sea': 'उत्तरी सागर', 'Red Sea': 'लाल सागर', 'Persian Gulf': 'फ़ारस की खाड़ी', 'Gulf of Oman': 'ओमान की खाड़ी', 'Gulf of Aden': 'अदन की खाड़ी', 'Arabian Sea': 'अरब सागर',
          'Bay of Bengal': 'बंगाल की खाड़ी', 'Andaman Sea': 'अंडमान सागर', 'South China Sea': 'दक्षिण चीन सागर', 'Gulf of Thailand': 'थाईलैंड की खाड़ी', 'East China Sea': 'पूर्वी चीन सागर', 'Yellow Sea': 'पीला सागर',
          'Sea of Japan': 'जापान सागर', 'Caribbean Sea': 'कैरेबियन सागर', 'Gulf of Mexico': 'मेक्सिको की खाड़ी', 'Gulf of Guinea': 'गिनी की खाड़ी', 'Atlantic Ocean': 'अटलांटिक महासागर', 'Pacific Ocean': 'प्रशांत महासागर',
          'Indian Ocean': 'हिंद महासागर', 'Arctic Ocean': 'आर्कटिक महासागर', 'Barents Sea': 'बैरेंट्स सागर', 'Tasman Sea': 'तस्मान सागर', 'Coral Sea': 'कोरल सागर', 'English Channel': 'इंग्लिश चैनल', 'Irish Sea': 'आयरिश सागर',
          'Sea of Okhotsk': 'ओख़ोत्स्क सागर', 'Bering Sea': 'बेरिंग सागर', 'Strait of Malacca': 'मलक्का जलडमरूमध्य', 'Norwegian Sea': 'नॉर्वेजियन सागर', 'Hudson Bay': 'हडसन की खाड़ी', 'Timor Sea': 'तिमोर सागर',
          'Mozambique Channel': 'मोज़ाम्बिक चैनल'}
# parts of a sea that are named after the whole here
PART = {'Alboran Sea': 'Mediterranean Sea', 'Tyrrhenian Sea': 'Mediterranean Sea', 'Ionian Sea': 'Mediterranean Sea', 'Ligurian Sea': 'Mediterranean Sea', 'Balearic Sea': 'Mediterranean Sea', 'Gulf of Sidra': 'Mediterranean Sea',
        'Gulf of Suez': 'Red Sea', 'Bight of Benin': 'Gulf of Guinea', 'Bight of Biafra': 'Gulf of Guinea', 'Gulf of Bothnia': 'Baltic Sea', 'Gulf of Finland': 'Baltic Sea', 'Gulf of Riga': 'Baltic Sea',
        'Philippine Sea': 'Pacific Ocean', 'Bay of Biscay': 'Atlantic Ocean', 'Gulf of Honduras': 'Caribbean Sea', 'Gulf of Martaban': 'Andaman Sea', 'Kattegat': 'North Sea', 'Skagerrak': 'North Sea', 'Arafura Sea': 'Timor Sea'}
SEAS = {   # where the computed list is wrong or too long
    'Jordan': ['Red Sea'], 'Israel': ['Mediterranean Sea', 'Red Sea'], 'Iran': ['Caspian Sea', 'Persian Gulf', 'Gulf of Oman'], 'Indonesia': ['Indian Ocean', 'Pacific Ocean', 'South China Sea', 'Andaman Sea'],
    'Chile': ['Pacific Ocean'], 'New Zealand': ['Pacific Ocean', 'Tasman Sea'], 'Australia': ['Indian Ocean', 'Pacific Ocean', 'Timor Sea', 'Coral Sea', 'Tasman Sea'], 'Somalia': ['Gulf of Aden', 'Indian Ocean'],
    'France': ['Mediterranean Sea', 'Atlantic Ocean', 'English Channel', 'North Sea'], 'Netherlands': ['North Sea'], 'Russia': ['Arctic Ocean', 'Pacific Ocean', 'Baltic Sea', 'Black Sea', 'Sea of Azov', 'Caspian Sea', 'Sea of Japan'],
    'Canada': ['Atlantic Ocean', 'Pacific Ocean', 'Arctic Ocean', 'Hudson Bay'], 'United States of America': ['Atlantic Ocean', 'Pacific Ocean', 'Arctic Ocean', 'Gulf of Mexico'], 'Norway': ['North Sea', 'Atlantic Ocean', 'Barents Sea'],
    'Sweden': ['Baltic Sea', 'North Sea'], 'Denmark': ['North Sea', 'Baltic Sea'], 'Turkey': ['Black Sea', 'Aegean Sea', 'Mediterranean Sea'], 'Greece': ['Aegean Sea', 'Mediterranean Sea'], 'Italy': ['Mediterranean Sea', 'Adriatic Sea'],
    'Malaysia': ['South China Sea', 'Strait of Malacca'], 'Philippines': ['Pacific Ocean', 'South China Sea'], 'Vietnam': ['South China Sea', 'Gulf of Thailand'], 'Taiwan': ['Pacific Ocean', 'South China Sea', 'East China Sea'],
    'Japan': ['Pacific Ocean', 'Sea of Japan', 'East China Sea'], 'United Kingdom': ['Atlantic Ocean', 'North Sea', 'English Channel', 'Irish Sea'], 'Ireland': ['Atlantic Ocean', 'Irish Sea'], 'East Timor': ['Timor Sea'],
    'Papua New Guinea': ['Pacific Ocean', 'Coral Sea'], 'Morocco': ['Atlantic Ocean', 'Mediterranean Sea'], 'Iceland': ['Atlantic Ocean'], 'Mexico': ['Pacific Ocean', 'Gulf of Mexico', 'Caribbean Sea'],
    'Haiti': ['Caribbean Sea', 'Atlantic Ocean'], 'Singapore': ['Strait of Malacca', 'South China Sea'], 'Colombia': ['Caribbean Sea', 'Pacific Ocean'], 'Comoros': ['Mozambique Channel'], 'Malta': ['Mediterranean Sea'],
    'India': ['Arabian Sea', 'Bay of Bengal', 'Indian Ocean'], 'Sri Lanka': ['Indian Ocean', 'Bay of Bengal'], 'Maldives': ['Indian Ocean'], 'Seychelles': ['Indian Ocean'], 'Mauritius': ['Indian Ocean'], 'Oman': ['Arabian Sea', 'Gulf of Oman', 'Persian Gulf'],
    'Yemen': ['Red Sea', 'Gulf of Aden', 'Arabian Sea'], 'Fiji': ['Pacific Ocean'], 'Vanuatu': ['Pacific Ocean'], 'Solomon Islands': ['Pacific Ocean'], 'Argentina': ['Atlantic Ocean'], 'Mozambique': ['Mozambique Channel', 'Indian Ocean'],
    'Madagascar': ['Indian Ocean', 'Mozambique Channel'], 'Kazakhstan': ['Caspian Sea'], 'Azerbaijan': ['Caspian Sea'], 'Turkmenistan': ['Caspian Sea']}
NEAR = {'Qatar': ['Saudi Arabia'], 'Morocco': ['Algeria', 'Spain'], 'Bahrain': [], 'Singapore': [], 'Malaysia': ['Indonesia', 'Thailand', 'Brunei'], 'Cyprus': [], 'Cuba': [],
        'France': ['Belgium', 'Luxembourg', 'Germany', 'Switzerland', 'Italy', 'Spain']}
NOTE = {
    'Morocco': ('Western Sahara, south of it, is a disputed territory shown here inside Morocco. The Tropic of Cancer crosses that part, and Mauritania lies beyond it.', 'इसके दक्षिण का पश्चिमी सहारा विवादित क्षेत्र है, जो यहाँ मोरक्को के भीतर दिखाया गया है। कर्क रेखा उसी भाग से गुज़रती है और उसके आगे मॉरितानिया है।'),
    'Pakistan': ('It meets China only through the part of Ladakh that it holds.', 'यह चीन से केवल लद्दाख के उस भाग के कारण मिलता है जो इसके क़ब्ज़े में है।'),
    'Equatorial Guinea': ('In spite of its name, the Equator does not cross its land.', 'नाम के बावजूद भूमध्य रेखा इसकी भूमि से नहीं गुज़रती।'),
    'Italy': ('San Marino and Vatican City lie inside it.', 'सान मारिनो और वेटिकन सिटी इसके भीतर हैं।'),
    'Serbia': ('Kosovo is shown inside Serbia, as India does not recognise it as a country.', 'कोसोवो सर्बिया के भीतर दिखाया गया है, क्योंकि भारत इसे देश नहीं मानता।'),
    'France': ('Through French Guiana it also touches Brazil and Suriname. Andorra and Monaco are its smallest neighbours.', 'फ़्रेंच गयाना के कारण यह ब्राज़ील और सूरीनाम को भी छूता है। अंडोरा और मोनाको इसके सबसे छोटे पड़ोसी हैं।'),
    'Uzbekistan': ('It is doubly landlocked: every neighbour is landlocked too.', 'यह दोहरा भू-आबद्ध देश है: इसके सभी पड़ोसी भी भू-आबद्ध हैं।'),
    'Kazakhstan': ('The largest landlocked country; the Caspian is an inland sea.', 'सबसे बड़ा भू-आबद्ध देश; कैस्पियन अंतर्देशीय सागर है।'),
    'Azerbaijan': ('Its part called Nakhchivan is cut off by Armenia. No open sea: the Caspian is inland.', 'इसका नख़चिवान भाग आर्मेनिया के कारण अलग पड़ा है। खुला समुद्र नहीं: कैस्पियन अंतर्देशीय है।'),
    'Turkmenistan': ('No open sea: the Caspian is inland.', 'खुला समुद्र नहीं: कैस्पियन अंतर्देशीय है।'),
    'Jordan': ('Its only coast is a short one at Aqaba.', 'इसका एकमात्र छोटा तट अक़ाबा में है।'), 'Lesotho': ('It lies wholly inside South Africa.', 'यह पूरी तरह दक्षिण अफ़्रीका के भीतर है।'),
    'Spain': ('It touches Morocco at Ceuta and Melilla.', 'यह सेउटा और मेलिला में मोरक्को को छूता है।'), 'Russia': ('It touches Poland and Lithuania through Kaliningrad.', 'यह कैलिनिनग्राद के कारण पोलैंड और लिथुआनिया को छूता है।'),
    'Canada': ('The border with the United States is the longest between any two countries.', 'अमेरिका के साथ इसकी सीमा दो देशों के बीच विश्व की सबसे लंबी सीमा है।'),
    'Indonesia': ('The Equator crosses it.', 'भूमध्य रेखा इससे गुज़रती है।'), 'Singapore': ('Joined to Malaysia by a causeway.', 'सड़क-बाँध से मलेशिया से जुड़ा।'), 'Bahrain': ('An island country, joined to Saudi Arabia by a causeway.', 'द्वीपीय देश, सड़क-पुल से सऊदी अरब से जुड़ा।'),
    'Afghanistan': ('India counts itself a neighbour, through the part of Ladakh held by Pakistan.', 'भारत स्वयं को इसका पड़ोसी मानता है, लद्दाख के पाकिस्तान के क़ब्ज़े वाले भाग के कारण।')}
# lines of latitude that a country meets: worked out below from its outline
LAT = [('equator', 0, 'the Equator', 'भूमध्य रेखा'), ('cancer', 23.4366, 'the Tropic of Cancer', 'कर्क रेखा'), ('capricorn', -23.4366, 'the Tropic of Capricorn', 'मकर रेखा')]


def slug(s):
    s = re.sub(r"[^a-z0-9]+", '-', s.lower().translate(str.maketrans('éôüáíóç', 'eouaioc'))).strip('-')
    return s


def places(name):
    out, lay = [], None
    for ln in (SRC / name).read_text(encoding='utf-8').splitlines():
        if ln.startswith('#') or not ln.strip():
            continue
        m = re.match(r'\[(\w+)\]\s*(.+?)\s*/\s*(.+)$', ln)
        if m:
            lay = dict(k=m[1], en=m[2], hi=m[3], items=[])
            out.append(lay)
            continue
        c = [x.strip() for x in ln.split('|')]
        if len(c) != 5 or not all(c):
            raise SystemExit(f'{name}: expected 5 filled fields: {ln[:90]}')
        lay['items'].append(c)
    return out


def path(rings, P, close):
    """SVG path with whole-number relative steps"""
    out = []
    for r in rings:
        pts = [P(r[i], r[i + 1]) for i in range(0, len(r), 2)]
        x, y = pts[0]
        s, n = f'M{x} {y}l', 0
        for a, b in pts[1:]:
            if (a, b) == (x, y):
                continue
            dx, dy = a - x, b - y
            s += ('' if n == 0 or dx < 0 else ' ') + f'{dx}' + ('' if dy < 0 else ' ') + f'{dy}'
            x, y, n = a, b, n + 1
        if n:
            out.append(s + ('z' if close else ''))
    return ''.join(out)


def crosses(rings, lat):
    """does the horizontal line at this latitude pass through the outline for more than about half a degree"""
    tot = 0
    for r in rings:
        xs = []
        n = len(r) // 2
        for i in range(n):
            x1, y1, x2, y2 = r[2 * i], r[2 * i + 1], r[2 * ((i + 1) % n)], r[2 * ((i + 1) % n) + 1]
            if (y1 > lat) != (y2 > lat):
                xs.append(x1 + (lat - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        tot += sum(b - a for a, b in zip(xs[::2], xs[1::2]))
    return tot > .4


def join(names, hi):
    names = list(names)
    if len(names) < 2:
        return ''.join(names)
    return ', '.join(names[:-1]) + (' और ' if hi else ' and ') + names[-1]


def rough(rings, P, step):
    """a few points of a line, enough to find the nearest river to a tap"""
    out = []
    for r in rings:
        last = None
        for i in range(0, len(r), 2):
            p = P(r[i], r[i + 1])
            if last is None or abs(p[0] - last[0]) + abs(p[1] - last[1]) > step or i == len(r) - 2:
                out += p
                last = p
    return out


def make():
    d = json.loads((SRC / 'geo.json').read_text(encoding='utf-8'))
    seen = set()

    def uid(m, k, n):
        i = f'{m}-{k}-{slug(n)}'
        if i in seen:
            raise SystemExit(f'atlas: two places called {i}')
        seen.add(i)
        return i

    # India: plain degrees, narrowed for latitude 23
    kx = math.cos(math.radians(23))
    X0, Y0, S = 66.2, 38.2, 340
    PI = lambda lo, la: (round((lo - X0) * kx * S), round((Y0 - la) * S))
    W, H = PI(98.6, 5.6)
    st = []
    for n, g, f in d['states']:
        hi, sea = STATE[n]
        nb = sorted(k for k, v in f['nb'].items() if v > .06)
        ct = [k for k, v in f['ct'].items() if v > .3]
        en, h = [], []
        if n in UT:
            en.append('Union territory.'); h.append('केंद्र शासित प्रदेश।')
        if nb:
            en.append(f'Touches {join(nb, 0)}.'); h.append(f'{join([STATE[k][0] for k in nb], 1)} से सटा हुआ।')
        if ct:
            en.append(f'International border with {join([COUNTRY[k][0] or k for k in ct], 0)}.'); h.append(f'{join([COUNTRY[k][1] for k in ct], 1)} के साथ अंतर्राष्ट्रीय सीमा।')
        if sea:
            en.append(f'On the {sea}.'); h.append(f'{SEA_HI[sea]} पर।')
        if 'cancer' in f['on']:
            en.append('The Tropic of Cancer crosses it.'); h.append('कर्क रेखा इससे गुज़रती है।')
        if 'ist' in f['on']:
            en.append('The Standard Meridian (82°30\' E) crosses it.'); h.append('मानक मध्याह्न रेखा (82°30\' पू.) इससे गुज़रती है।')
        if n in EXTRA:
            en.append(EXTRA[n][0]); h.append(EXTRA[n][1])
        big = max(g, key=lambda r: abs(sum(r[i] * r[(i + 3) % len(r)] - r[(i + 2) % len(r)] * r[i + 1] for i in range(0, len(r), 2))))
        at = LABEL.get(n) or (sum(big[::2]) / (len(big) // 2), sum(big[1::2]) / (len(big) // 2))
        st.append([uid('i', 'state', n), n, hi, *PI(*at), ' '.join(en), ' '.join(h), path(g, PI, 1), int(n in SMALLST)])
    layers = [dict(k='state', en='States and union territories', hi='राज्य और केंद्र शासित प्रदेश', type='area', items=st)]
    for L in places('india.txt'):
        it = []
        for en, hi, at, f, fh in L['items']:
            if L['k'] == 'river':
                g = d['rivers'][en]
                long = max(g, key=len)
                m = len(long) // 4 * 2
                it.append([uid('i', 'river', en), en, hi, *PI(long[m], long[m + 1]), f, fh, path(g, PI, 0), rough(g, PI, 60)])
            else:
                la, lo = map(float, at.split(','))
                it.append([uid('i', L['k'], en), en, hi, *PI(lo, la), f, fh])
        layers.append(dict(k=L['k'], en=L['en'], hi=L['hi'], type='line' if L['k'] == 'river' else 'dot', items=it))
    india = dict(id='india', w=W, h=H, near=path([r for _, g in d['near'] for r in g], PI, 1), lakes=path(d['lakes'], PI, 1), layers=layers,
                 lines=[[f'M0 {PI(0, 23.4366)[1]}m{-W} 0H{2 * W}', 'Tropic of Cancer', 'कर्क रेखा', W - 1350, PI(0, 23.4366)[1]],
                        [f'M{PI(82.5, 0)[0]} {-H}V{2 * H}', '82°30\' E', '82°30\' पू.', PI(82.5, 0)[0], H - 60]])

    # World: Miller projection
    def PW(lo, la):
        la = max(-76, min(83.6, la))
        y = lambda v: 1.25 * math.log(math.tan(math.pi / 4 + .4 * math.radians(v)))
        return round((lo + 180) * 50), round((y(83.6) - y(la)) * 50 * 180 / math.pi)
    W, H = PW(180, -75)
    ct, rest = {}, []
    nm = lambda k: COUNTRY[k][0] or k
    THE = {'Netherlands', 'United States of America', 'United Kingdom', 'United Arab Emirates', 'Central African Republic', 'Dominican Republic'}
    # a neighbour that is met through a far-off or disputed part
    VIA = {('Brazil', 'France'): ('French Guiana (France)', 'फ़्रेंच गयाना (फ़्रांस)'), ('Suriname', 'France'): ('French Guiana (France)', 'फ़्रेंच गयाना (फ़्रांस)'),
           ('Albania', 'Serbia'): ('Serbia (Kosovo)', 'सर्बिया (कोसोवो)'), ('Mauritania', 'Morocco'): ('Western Sahara (shown inside Morocco)', 'पश्चिमी सहारा (मोरक्को के भीतर दिखाया गया)')}
    for c in d['countries']:
        n = c['n']
        if n not in COUNTRY:
            rest += c['g']
            continue
        nb = NEAR.get(n)
        if nb is None:
            nb = [k for k, v in sorted(c['nb'].items(), key=lambda x: nm(x[0]) if x[0] in COUNTRY else x[0]) if v > .06 and k in COUNTRY]
        sea = SEAS.get(n)
        if sea is None:
            sea = []
            for s in c['sea']:
                s = PART.get(s, s)
                if s not in sea and s in SEA_HI:
                    sea.append(s)
            if 'Gulf of Guinea' in sea and 'Atlantic Ocean' in sea:
                sea.remove('Atlantic Ocean')
        en, h = [], []
        if nb:
            en.append(f'Land border with {join([VIA.get((n, k), [("the " if k in THE else "") + nm(k)])[0] for k in nb], 0)}.'); h.append(f'{join([VIA.get((n, k), (0, COUNTRY[k][1]))[1] for k in nb], 1)} से स्थल सीमा।')
        else:
            en.append('No land border.'); h.append('कोई स्थल सीमा नहीं।')
        if sea:
            en.append(f'Coast on the {join(sea, 0)}.'.replace('the Strait of Malacca and South', 'the Strait of Malacca and the South')); h.append(f'तट: {join([SEA_HI[s] for s in sea], 1)}।')
        else:
            en.append('Landlocked.'); h.append('भू-आबद्ध (समुद्र तट नहीं)।')
        on = [(e, x) for _, v, e, x in LAT if crosses(c['g'], v)]
        if on and n not in ('Indonesia', 'Morocco'):
            en.append(f'{join([e for e, _ in on], 0)} cross{"es" if len(on) == 1 else ""} it.'.replace('the ', 'The ', 1)); h.append(f'{join([x for _, x in on], 1)} इससे गुज़रती {"है" if len(on) == 1 else "हैं"}।')
        if n in NOTE:
            en.append(NOTE[n][0]); h.append(NOTE[n][1])
        ct.setdefault(REGION.get(c['c'], 'am'), []).append([uid('w', 'country', nm(n)), nm(n), COUNTRY[n][1], *PW(*AT.get(n, c['at'])), ' '.join(en), ' '.join(h), path(c['g'], PW, 1), int(c['area'] < 2.6)])
    missing = set(COUNTRY) - {c['n'] for c in d['countries']}
    if missing:
        raise SystemExit(f'atlas: not in the outlines: {missing}')
    layers = [dict(k=k, en=en, hi=hi, type='area', items=sorted(ct[k], key=lambda x: x[1])) for k, en, hi in
              (('asia', 'Asia: countries', 'एशिया: देश'), ('africa', 'Africa: countries', 'अफ़्रीका: देश'), ('europe', 'Europe: countries', 'यूरोप: देश'),
               ('am', 'Americas and Oceania: countries', 'अमेरिका और ओशिआनिया: देश'))]
    wr = json.loads((SRC / 'wroutes.json').read_text(encoding='utf-8'))   # courses of rivers, made by tools/atlas_wroutes.py
    for L in places('world.txt'):
        if not any(at[:3] in ('NE:', 'PTS') for _, _, at, _, _ in L['items']):
            layers.append(dict(k=L['k'], en=L['en'], hi=L['hi'], type='dot', items=[
                [uid('w', L['k'], en), en, hi, *PW(*map(float, at.split(',')[::-1])), f, fh] for en, hi, at, f, fh in L['items']]))
            continue
        it, cur = [], 0
        for en, hi, at, f, fh in L['items']:
            kind = ''
            if at.startswith('NE:'):
                g = wr[en]
            elif at.startswith('PTS:'):     # a line drawn by hand in the direction of flow: PTS:w:, PTS:c: or PTS:: then lat,lon;lat,lon ...
                kind, pts = at[4:].split(':', 1)      # kind: w warm current, c cold current, nothing for a river drawn by hand
                g = [[v for q in part.split(';') for v in map(float, q.split(',')[::-1])] for part in pts.split('/')]   # / starts a new piece, as at the date line
                cur = cur or int(bool(kind))
            else:
                raise SystemExit(f'atlas: {en} in a layer of lines needs NE: or PTS:')
            long = max(g, key=len)
            m = len(long) // 4 * 2 if not kind else len(long) // 2 // 2 * 2
            it.append([uid('w', L['k'], en), en, hi, *PW(long[m], long[m + 1]), f, fh, path(g, PW, 0), rough(g, PW, 40)] + ([kind] if kind else []))
        layers.append(dict(k=L['k'], en=L['en'], hi=L['hi'], type='line', items=it, **({'cur': 1} if cur else {})))
    y = lambda v: PW(0, v)[1]
    world = dict(id='world', w=W, h=H, near=path(rest, PW, 1), lakes=path(d['wlakes'], PW, 1), rivers=path([r for v in d['wrivers'].values() for r in v], PW, 0), layers=layers,
                 lines=[[f'M0 {y(v)}H{W}', e[4:], h, 80, y(v)] for _, v, e, h in LAT] + [[f'M{PW(0, 0)[0]} 0V{H}', 'Prime Meridian', 'प्रधान मध्याह्न रेखा', PW(0, 0)[0], H - 120]])
    return india, world


AT = {'Equatorial Guinea': (10.4, 1.6), 'New Zealand': (170.6, -44.0)}   # a point on the land itself
REGION = {'Asia': 'asia', 'Africa': 'africa', 'Europe': 'europe'}
SMALLST = {'Chandigarh', 'Delhi', 'Goa', 'Puducherry', 'Lakshadweep', 'Sikkim', 'Dadra and Nagar Haveli and Daman and Diu', 'Andaman & Nicobar', 'Tripura'}
LABEL = {'Puducherry': (79.79, 11.93), 'Dadra and Nagar Haveli and Daman and Diu': (73.02, 20.2), 'Lakshadweep': (72.64, 10.57), 'Andaman & Nicobar': (92.85, 12.4),
         'Gujarat': (71.5, 22.7), 'Maharashtra': (75.6, 19.3), 'Kerala': (76.45, 10.4), 'West Bengal': (87.8, 23.6), 'Assam': (92.8, 26.35), 'Madhya Pradesh': (77.9, 23.4), 'Uttar Pradesh': (80.6, 27.2),
         'Andhra Pradesh': (78.9, 15.2), 'Tamil Nadu': (78.3, 11.0), 'Odisha': (84.4, 20.5), 'Karnataka': (75.9, 14.6), 'Ladakh': (77.3, 34.4), 'Jammu & Kashmir': (74.7, 33.6), 'Haryana': (76.2, 29.2)}

if __name__ == '__main__':
    for m in make():
        s = json.dumps(m, ensure_ascii=False, separators=(',', ':'))
        print(m['id'], m['w'], m['h'], len(s) // 1024, 'KB', {L['k']: len(L['items']) for L in m['layers']})
        for L in m['layers']:
            for i in L['items'] if L['type'] == 'area' else []:
                print('  ', i[1], '|', i[5], '|', i[6])
