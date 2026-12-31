"""Names for a child, from the child's own birth star and birth numbers.

The model offered girls' names for a boy, made up their meanings and wrote one
name six times. So the names, who they are for and what they mean are kept
here, and the engine picks: first by the letter of the star's quarter, then by
the star's other letters, then by the Moon sign's, always in a spelling whose
number suits the birth date.
"""

from __future__ import annotations

import re
from typing import Any

from loguru import logger

from app.services.ai import personal

#: sound | m/f | English | Bengali | Hindi | meaning en | bn | hi
_ROWS = """
a|m|Aarav|আরভ|आरव|peaceful|শান্ত|शांत
a|m|Arjun|অর্জুন|अर्जुन|bright, the Pandava hero|উজ্জ্বল, পাণ্ডব বীর|उज्ज्वल, पांडव वीर
a|m|Aditya|আদিত্য|आदित्य|the Sun|সূর্য|सूर्य
a|m|Amit|অমিত|अमित|boundless|অসীম|असीम
a|f|Ananya|অনন্যা|अनन्या|unlike any other|অতুলনীয়া|अद्वितीय
a|f|Aditi|অদিতি|अदिति|boundless, mother of the gods|অসীম, দেবমাতা|असीम, देवमाता
a|f|Anjali|অঞ্জলি|अंजलि|an offering|নিবেদন|भेंट, अर्पण
i|m|Ishaan|ঈশান|ईशान|Lord Shiva, the north-east|শিব, উত্তর-পূর্ব দিক|शिव, उत्तर-पूर्व दिशा
i|m|Indrajit|ইন্দ্রজিৎ|इंद्रजीत|one who conquered Indra|ইন্দ্রকে যিনি জয় করেছেন|इंद्र को जीतने वाला
i|f|Indira|ইন্দিরা|इंदिरा|Goddess Lakshmi|দেবী লক্ষ্মী|देवी लक्ष्मी
i|f|Isha|ঈশা|ईशा|Goddess Durga|দেবী দুর্গা|देवी दुर्गा
u|m|Uday|উদয়|उदय|rising|উদয়, উন্নতি|उदय, उन्नति
u|m|Utkarsh|উৎকর্ষ|उत्कर्ष|excellence|শ্রেষ্ঠত্ব|श्रेष्ठता
u|f|Uma|উমা|उमा|Goddess Parvati|দেবী পার্বতী|देवी पार्वती
u|f|Urvi|উর্বী|उर्वी|the Earth|পৃথিবী|पृथ्वी
e|m|Ekansh|একাংশ|एकांश|whole|সম্পূর্ণ|संपूर्ण
e|m|Eklavya|একলব্য|एकलव्य|the devoted archer|একনিষ্ঠ তীরন্দাজ|एकनिष्ठ धनुर्धर
e|f|Ekta|একতা|एकता|unity|ঐক্য|एकता
e|f|Esha|এষা|एषा|desire|ইচ্ছা|इच्छा
o|m|Omkar|ওঙ্কার|ओंकार|the sacred sound Om|পবিত্র ওঁ ধ্বনি|पवित्र ॐ ध्वनि
o|m|Ojas|ওজস|ओजस|vigour|তেজ, শক্তি|तेज, शक्ति
o|f|Ojasvi|ওজস্বী|ओजस्वी|full of vigour|তেজোময়ী|तेजस्वी
va|m|Varun|বরুণ|वरुण|the god of water|জলের দেবতা|जल के देवता
va|m|Vansh|বংশ|वंश|lineage|বংশধারা|वंश, कुल
va|f|Vandana|বন্দনা|वंदना|worship|আরাধনা|आराधना
va|f|Varsha|বর্ষা|वर्षा|rain|বৃষ্টি|बारिश
vi|m|Vivek|বিবেক|विवेक|discernment|বিচারবুদ্ধি|सही-गलत की समझ
vi|m|Vikram|বিক্রম|विक्रम|valour|পরাক্রম|पराक्रम
vi|m|Vihaan|বিহান|विहान|dawn|ভোর|भोर
vi|f|Vidya|বিদ্যা|विद्या|knowledge|জ্ঞান|ज्ञान
vi|f|Vinita|বিনীতা|विनीता|humble|নম্র|विनम्र
ve|m|Vedant|বেদান্ত|वेदांत|the essence of the Vedas|বেদের সার|वेदों का सार
ve|m|Ved|বেদ|वेद|sacred knowledge|পবিত্র জ্ঞান|पवित्र ज्ञान
ve|f|Vedika|বেদিকা|वेदिका|an altar|যজ্ঞবেদি|यज्ञवेदी
ka|m|Kartik|কার্তিক|कार्तिक|the god Kartikeya|দেবসেনাপতি কার্তিক|देव कार्तिकेय
ka|m|Kalyan|কল্যাণ|कल्याण|welfare|মঙ্গল|मंगल, भलाई
ka|f|Kavya|কাব্যা|काव्या|poetry|কবিতা|कविता
ka|f|Kamala|কমলা|कमला|Goddess Lakshmi, of the lotus|দেবী লক্ষ্মী, পদ্মাসনা|देवी लक्ष्मी, कमल वाली
ki|m|Kishore|কিশোর|किशोर|youthful|তরুণ|युवा
ki|m|Kiran|কিরণ|किरण|a ray of light|আলোর রশ্মি|प्रकाश की किरण
ki|f|Kirti|কীর্তি|कीर्ति|fame|সুনাম|यश
ku|m|Kunal|কুণাল|कुणाल|lotus|পদ্ম|कमल
ku|m|Kushal|কুশল|कुशल|skilful|দক্ষ|निपुण
ku|f|Kumud|কুমুদ|कुमुद|water lily|শাপলা ফুল|कुमुदिनी
ku|f|Kusum|কুসুম|कुसुम|flower|ফুল|फूल
gha|m|Ghanshyam|ঘনশ্যাম|घनश्याम|Krishna, dark as a cloud|মেঘবরণ শ্রীকৃষ্ণ|मेघवर्ण श्रीकृष्ण
chha|f|Chhavi|ছবি|छवि|image, radiance|প্রতিচ্ছবি, শোভা|छवि, शोभा
chha|f|Chhaya|ছায়া|छाया|shade|ছায়া|छाया
ke|m|Keshav|কেশব|केशव|Lord Krishna|শ্রীকৃষ্ণ|श्रीकृष्ण
ke|m|Kedar|কেদার|केदार|Lord Shiva|ভগবান শিব|भगवान शिव
ke|f|Ketaki|কেতকী|केतकी|a fragrant flower|সুগন্ধি কেয়া ফুল|सुगंधित केवड़े का फूल
ko|f|Komal|কোমল|कोमल|tender|নরম, স্নিগ্ধ|मृदु
ko|f|Kokila|কোকিলা|कोकिला|the cuckoo|কোকিল|कोयल
ha|m|Harsh|হর্ষ|हर्ष|joy|আনন্দ|आनंद
ha|m|Hari|হরি|हरि|Lord Vishnu|ভগবান বিষ্ণু|भगवान विष्णु
ha|f|Harshita|হর্ষিতা|हर्षिता|joyful|আনন্দিতা|आनंदित
hi|m|Himanshu|হিমাংশু|हिमांशु|the Moon|চাঁদ|चंद्रमा
hi|m|Hitesh|হিতেশ|हितेश|one who wishes others well|যে সবার ভালো চায়|सबका भला चाहने वाला
hi|f|Himani|হিমানী|हिमानी|snow, Goddess Parvati|তুষার, দেবী পার্বতী|बर्फ, देवी पार्वती
he|m|Hemant|হেমন্ত|हेमंत|the season before winter|হেমন্ত ঋতু|हेमंत ऋतु
he|f|Hema|হেমা|हेमा|gold|সোনা|सोना
he|f|Hemlata|হেমলতা|हेमलता|a golden creeper|সোনালি লতা|सुनहरी लता
da|m|Daksh|দক্ষ|दक्ष|capable|পারদর্শী|निपुण
da|m|Darshan|দর্শন|दर्शन|vision|দৃষ্টি, দর্শন|दृष्टि, दर्शन
da|f|Daya|দয়া|दया|compassion|করুণা|करुणा
da|f|Damini|দামিনী|दामिनी|lightning|বিদ্যুৎ|बिजली
di|m|Deepak|দীপক|दीपक|lamp|প্রদীপ|दीया
di|m|Divyansh|দিব্যাংশ|दिव्यांश|a part of the divine|ঈশ্বরের অংশ|ईश्वर का अंश
di|f|Diya|দিয়া|दीया|lamp|প্রদীপ|दीपक
di|f|Disha|দিশা|दिशा|direction|দিক, পথ|दिशा, राह
di|f|Divya|দিব্যা|दिव्या|divine|স্বর্গীয়|अलौकिक
du|m|Durgesh|দুর্গেশ|दुर्गेश|Lord Shiva|ভগবান শিব|भगवान शिव
du|m|Dushyant|দুষ্মন্ত|दुष्यंत|a king in the Mahabharata|মহাভারতের এক রাজা|महाभारत के एक राजा
du|f|Durga|দুর্গা|दुर्गा|Goddess Durga|দেবী দুর্গা|देवी दुर्गा
de|m|Dev|দেব|देव|god|দেবতা|देवता
de|m|Devansh|দেবাংশ|देवांश|a part of god|দেবতার অংশ|देवता का अंश
de|f|Devika|দেবিকা|देविका|little goddess|ছোট দেবী|छोटी देवी
de|f|Devi|দেবী|देवी|goddess|দেবী|देवी
do|f|Dola|দোলা|दोला|a swing|দোলনা|झूला
ma|m|Madhav|মাধব|माधव|Lord Krishna|শ্রীকৃষ্ণ|श्रीकृष्ण
ma|m|Manav|মানব|मानव|human|মানুষ|मनुष्य
ma|m|Manish|মনীশ|मनीष|lord of the mind|মনের অধিপতি|मन का स्वामी
ma|f|Manisha|মনীষা|मनीषा|wisdom|প্রজ্ঞা|बुद्धि
ma|f|Madhuri|মাধুরী|माधुरी|sweetness|মধুরতা|मिठास
ma|f|Malati|মালতী|मालती|a fragrant creeper flower|সুগন্ধি মালতী ফুল|सुगंधित मालती फूल
mi|m|Mihir|মিহির|मिहिर|the Sun|সূর্য|सूर्य
mi|m|Milan|মিলন|मिलन|union|মিলন|मेल
mi|f|Mira|মীরা|मीरा|the devotee of Krishna|কৃষ্ণভক্ত মীরা|कृष्ण भक्त मीरा
mi|f|Mitali|মিতালি|मिताली|friendship|বন্ধুত্ব|मित्रता
mu|m|Mukul|মুকুল|मुकुल|bud|কুঁড়ি|कली
mu|m|Mukund|মুকুন্দ|मुकुंद|Lord Vishnu, who frees|মুক্তিদাতা বিষ্ণু|मुक्तिदाता विष्णु
mu|f|Mukta|মুক্তা|मुक्ता|pearl|মুক্তো|मोती
me|m|Megh|মেঘ|मेघ|cloud|মেঘ|बादल
me|f|Medha|মেধা|मेधा|intellect|বুদ্ধি|बुद्धि
me|f|Megha|মেঘা|मेघा|cloud|মেঘ|बादल
mo|m|Mohan|মোহন|मोहन|charming, Krishna|মনোমুগ্ধকর, শ্রীকৃষ্ণ|मनमोहक, श्रीकृष्ण
mo|m|Mohit|মোহিত|मोहित|enchanted|মুগ্ধ|मुग्ध
mo|f|Mohini|মোহিনী|मोहिनी|enchanting|মনোমুগ্ধকর|मनमोहक
ta|m|Tarun|তরুণ|तरुण|young|তরুণ|युवा
ta|m|Tapan|তপন|तपन|the Sun|সূর্য|सूर्य
ta|m|Tanmay|তন্ময়|तन्मय|absorbed, devoted|একাগ্র|तल्लीन
ta|f|Tara|তারা|तारा|star|নক্ষত্র|सितारा
ta|f|Tanvi|তন্বী|तन्वी|slender, delicate|কোমল গড়নের|सुकुमार
ti|m|Tilak|তিলক|तिलक|the auspicious forehead mark|কপালের শুভ চিহ্ন|माथे का शुभ चिह्न
ti|m|Tirtha|তীর্থ|तीर्थ|a holy place|পবিত্র স্থান|पवित्र स्थान
ti|f|Titli|তিতলি|तितली|butterfly|প্রজাপতি|तितली
ti|f|Tista|তিস্তা|तीस्ता|the river Teesta|তিস্তা নদী|तीस्ता नदी
tu|m|Tushar|তুষার|तुषार|snow, frost|তুষার|हिम, पाला
tu|f|Tulsi|তুলসী|तुलसी|holy basil|পবিত্র তুলসী|पवित्र तुलसी
te|m|Tejas|তেজস|तेजस|radiance|দীপ্তি|तेज, चमक
te|f|Tejaswini|তেজস্বিনী|तेजस्विनी|radiant|দীপ্তিময়ী|तेजस्वी
to|f|Toya|তোয়া|तोया|water|জল|जल
pa|m|Parth|পার্থ|पार्थ|Arjuna|অর্জুন|अर्जुन
pa|m|Pavan|পবন|पवन|wind|বাতাস|हवा
pa|f|Padma|পদ্মা|पद्मा|lotus, Lakshmi|পদ্ম, দেবী লক্ষ্মী|कमल, देवी लक्ष्मी
pa|f|Pallavi|পল্লবী|पल्लवी|new leaf|নতুন পাতা|नई पत्ती
pi|m|Piyush|পীযূষ|पीयूष|nectar|অমৃত|अमृत
pi|m|Pinaki|পিনাকী|पिनाकी|Lord Shiva with his bow|ধনুকধারী শিব|धनुषधारी शिव
pi|f|Piyali|পিয়ালী|पियाली|of the piyal tree|পিয়াল গাছ|पियाल वृक्ष
pu|m|Pulkit|পুলকিত|पुलकित|full of joy|আনন্দিত|आनंदित
pu|m|Puneet|পুনীত|पुनीत|pure|পবিত্র|पवित्र
pu|f|Puja|পূজা|पूजा|worship|আরাধনা|आराधना
pu|f|Purnima|পূর্ণিমা|पूर्णिमा|full moon|পূর্ণিমা|पूरा चाँद
sha|m|Shantanu|শান্তনু|शांतनु|a king in the Mahabharata|মহাভারতের এক রাজা|महाभारत के एक राजा
sha|m|Shashank|শশাঙ্ক|शशांक|the Moon|চাঁদ|चंद्रमा
sha|m|Sharad|শরদ|शरद|autumn|শরৎ ঋতু|शरद ऋतु
sha|f|Shanti|শান্তি|शांति|peace|শান্তি|शांति
sha|f|Shalini|শালিনী|शालिनी|modest|নম্র, শালীন|शालीन
na|m|Nakul|নকুল|नकुल|one of the Pandavas|এক পাণ্ডব|एक पांडव
na|m|Naman|নমন|नमन|salutation|প্রণাম|प्रणाम
na|m|Navin|নবীন|नवीन|new|নতুন|नया
na|f|Nandini|নন্দিনী|नंदिनी|daughter, giver of joy|কন্যা, আনন্দদায়িনী|बेटी, आनंद देने वाली
na|f|Namrata|নম্রতা|नम्रता|humility|বিনয়|विनम्रता
na|f|Nayana|নয়না|नयना|with lovely eyes|সুন্দর চোখ যার|सुंदर आँखों वाली
ra|m|Ravi|রবি|रवि|the Sun|সূর্য|सूर्य
ra|m|Rajat|রজত|रजत|silver|রুপো|चाँदी
ra|m|Raghav|রাঘব|राघव|Lord Rama|শ্রীরাম|श्रीराम
ra|f|Radhika|রাধিকা|राधिका|Radha|শ্রীরাধা|श्रीराधा
ra|f|Rachana|রচনা|रचना|creation|সৃষ্টি|सृजन
ri|m|Rishi|ঋষি|ऋषि|sage|মুনি|मुनि
ri|m|Ritesh|ঋতেশ|ऋतेश|lord of truth|সত্যের অধিপতি|सत्य का स्वामी
ri|f|Riddhi|ঋদ্ধি|ऋद्धि|prosperity|সমৃদ্ধি|समृद्धि
ri|f|Ritu|ঋতু|ऋतु|season|ঋতু|मौसम
ru|m|Rudra|রুদ্র|रुद्र|Lord Shiva|ভগবান শিব|भगवान शिव
ru|m|Rupak|রূপক|रूपक|a likeness, a drama|উপমা, নাট্যরূপ|उपमा, नाटक
ru|f|Rupa|রূপা|रूपा|beauty|সৌন্দর্য|सुंदरता
ru|f|Ruchi|রুচি|रुचि|taste, interest|রুচি, আগ্রহ|पसंद, लगन
re|f|Revati|রেবতী|रेवती|the star Revati|রেবতী নক্ষত্র|रेवती नक्षत्र
re|f|Renuka|রেণুকা|रेणुका|the mother of Parashurama|পরশুরামের মা|परशुराम की माता
ro|m|Rohan|রোহন|रोहन|rising|যে উপরে ওঠে|ऊपर उठने वाला
ro|m|Rohit|রোহিত|रोहित|red, as the rising Sun|উদীয়মান সূর্যের লাল|उगते सूर्य सा लाल
ro|f|Rohini|রোহিণী|रोहिणी|the star Rohini|রোহিণী নক্ষত্র|रोहिणी नक्षत्र
ro|f|Roshni|রোশনি|रोशनी|light|আলো|प्रकाश
ni|m|Nikhil|নিখিল|निखिल|whole|সমগ্র|संपूर्ण
ni|m|Nirmal|নির্মল|निर्मल|pure|বিশুদ্ধ|शुद्ध
ni|m|Neel|নীল|नील|blue|নীল|नीला
ni|f|Nivedita|নিবেদিতা|निवेदिता|dedicated|উৎসর্গীকৃতা|समर्पित
ni|f|Nilima|নীলিমা|नीलिमा|the blue of the sky|আকাশের নীল|आकाश का नीलापन
nu|f|Nupur|নূপুর|नूपुर|anklet|পায়ের নূপুর|पायल
nu|f|Nutan|নূতন|नूतन|new|নতুন|नया
ne|f|Neha|নেহা|नेहा|affection|স্নেহ|स्नेह
ne|f|Netra|নেত্রা|नेत्रा|eye|চোখ|आँख
ya|m|Yash|যশ|यश|fame|সুনাম|कीर्ति
ya|m|Yashwant|যশবন্ত|यशवंत|famous|যশস্বী|यशस्वी
ya|f|Yamini|যামিনী|यामिनी|night|রাত্রি|रात
ya|f|Yashoda|যশোদা|यशोदा|the foster mother of Krishna|শ্রীকৃষ্ণের পালক মা|श्रीकृष्ण की पालक माता
yu|m|Yuvraj|যুবরাজ|युवराज|prince|রাজপুত্র|राजकुमार
yu|m|Yug|যুগ|युग|an age|কাল, যুগ|काल, युग
yu|f|Yuthika|যূথিকা|यूथिका|jasmine|জুঁই ফুল|जूही का फूल
yo|m|Yogesh|যোগেশ|योगेश|lord of yoga|যোগের অধিপতি|योग के स्वामी
yo|m|Yogendra|যোগেন্দ্র|योगेंद्र|king of yoga|যোগীদের রাজা|योगियों के राजा
yo|m|Yogiraj|যোগীরাজ|योगीराज|the greatest of yogis|শ্রেষ্ঠ যোগী|श्रेष्ठ योगी
yo|f|Yogita|যোগিতা|योगिता|devoted to yoga|যোগে নিবিষ্টা|योग में लीन
yo|f|Yogamaya|যোগমায়া|योगमाया|the divine power|দৈবী শক্তি|दैवी शक्ति
bha|m|Bhaskar|ভাস্কর|भास्कर|the Sun|সূর্য|सूर्य
bha|m|Bharat|ভরত|भरत|the brother of Rama|শ্রীরামের ভাই|श्रीराम के भाई
bha|m|Bhavesh|ভবেশ|भवेश|lord of the world, Shiva|জগতের অধিপতি শিব|जगत के स्वामी शिव
bha|f|Bhavna|ভাবনা|भावना|feeling|অনুভূতি|अनुभूति
bha|f|Bharati|ভারতী|भारती|Goddess Saraswati|দেবী সরস্বতী|देवी सरस्वती
bha|f|Bhavya|ভব্যা|भव्या|grand|মহিমাময়ী|भव्य
bhi|m|Bhishma|ভীষ্ম|भीष्म|the elder of the Mahabharata|মহাভারতের পিতামহ|महाभारत के पितामह
bhu|m|Bhuvan|ভুবন|भुवन|the world|জগৎ|संसार
bhu|m|Bhupen|ভূপেন|भूपेन|king|রাজা|राजा
bhu|f|Bhumi|ভূমি|भूमि|the Earth|পৃথিবী|पृथ्वी
bhu|f|Bhumika|ভূমিকা|भूमिका|foundation, role|ভিত্তি, ভূমিকা|आधार, भूमिका
dha|m|Dhananjay|ধনঞ্জয়|धनंजय|Arjuna, winner of wealth|অর্জুন, ধনজয়ী|अर्जुन, धन जीतने वाला
dha|m|Dhaval|ধবল|धवल|white, pure|শুভ্র|श्वेत, उजला
dha|f|Dhara|ধারা|धारा|a stream|স্রোত|प्रवाह
dha|f|Dhanya|ধন্যা|धन्या|blessed|আশীর্বাদধন্যা|सौभाग्यशाली
pha|m|Phanindra|ফণীন্দ্র|फणींद्र|the serpent king Shesha|নাগরাজ শেষ|नागराज शेष
pha|f|Phalguni|ফাল্গুনী|फाल्गुनी|of the month of Phalgun|ফাল্গুন মাসের|फाल्गुन मास की
bho|m|Bholanath|ভোলানাথ|भोलानाथ|Lord Shiva|ভগবান শিব|भगवान शिव
ja|m|Jay|জয়|जय|victory|জয়|विजय
ja|m|Jayant|জয়ন্ত|जयंत|victorious|বিজয়ী|विजयी
ja|f|Jaya|জয়া|जया|victory, Durga|জয়, দেবী দুর্গা|विजय, देवी दुर्गा
ja|f|Janki|জানকী|जानकी|Sita|সীতা|सीता
ja|f|Jahnavi|জাহ্নবী|जाह्नवी|the Ganga|গঙ্গা|गंगा
ji|m|Jitendra|জিতেন্দ্র|जितेंद्र|master of the senses|ইন্দ্রিয়জয়ী|इंद्रियों को जीतने वाला
ji|m|Jishnu|জিষ্ণু|जिष्णु|victorious|বিজয়ী|विजयी
ji|f|Jigyasa|জিজ্ঞাসা|जिज्ञासा|curiosity|জানার ইচ্ছা|जानने की इच्छा
khu|m|Khushal|খুশাল|खुशाल|happy|সুখী|सुखी
khu|f|Khushi|খুশি|खुशी|happiness|আনন্দ|आनंद
ga|m|Gagan|গগন|गगन|sky|আকাশ|आकाश
ga|m|Ganesh|গণেশ|गणेश|Lord Ganesha|ভগবান গণেশ|भगवान गणेश
ga|m|Gaurav|গৌরব|गौरव|honour|সম্মান|सम्मान
ga|f|Gargi|গার্গী|गार्गी|the learned woman of the Vedas|বেদের বিদুষী নারী|वेदों की विदुषी
ga|f|Gayatri|গায়ত্রী|गायत्री|the goddess of the mantra|মন্ত্রের দেবী|मंत्र की देवी
ga|f|Gauri|গৌরী|गौरी|Goddess Parvati|দেবী পার্বতী|देवी पार्वती
gi|m|Girish|গিরিশ|गिरीश|Shiva, lord of the mountains|পর্বতের অধিপতি শিব|पर्वतों के स्वामी शिव
gi|f|Girija|গিরিজা|गिरिजा|Goddess Parvati|দেবী পার্বতী|देवी पार्वती
gi|f|Gita|গীতা|गीता|the sacred song|পবিত্র গীতা|पवित्र गीता
gu|f|Gunjan|গুঞ্জন|गुंजन|the humming of bees|মৌমাছির গুনগুন|भौंरों की गुनगुन
go|m|Gopal|গোপাল|गोपाल|Lord Krishna|শ্রীকৃষ্ণ|श्रीकृष्ण
go|m|Govind|গোবিন্দ|गोविंद|Lord Krishna|শ্রীকৃষ্ণ|श्रीकृष्ण
go|f|Gopika|গোপিকা|गोपिका|a devotee of Krishna|কৃষ্ণের ভক্ত গোপী|कृष्ण की भक्त गोपी
sa|m|Sagar|সাগর|सागर|sea|সমুদ্র|समुद्र
sa|m|Sanjay|সঞ্জয়|संजय|victorious|বিজয়ী|विजयी
sa|m|Samir|সমীর|समीर|breeze|মৃদু বাতাস|मंद हवा
sa|f|Sandhya|সন্ধ্যা|संध्या|evening|সন্ধ্যা|शाम
sa|f|Sakshi|সাক্ষী|साक्षी|witness|সাক্ষী|गवाह
sa|f|Saraswati|সরস্বতী|सरस्वती|the goddess of learning|বিদ্যার দেবী|विद्या की देवी
si|m|Siddharth|সিদ্ধার্থ|सिद्धार्थ|one who has reached the goal|লক্ষ্যে সফল|लक्ष्य पाने वाला
si|f|Siddhi|সিদ্ধি|सिद्धि|accomplishment|সাফল্য|सफलता
si|f|Sita|সীতা|सीता|the wife of Rama|শ্রীরামের পত্নী|श्रीराम की पत्नी
su|m|Suraj|সুরজ|सूरज|the Sun|সূর্য|सूर्य
su|m|Sujay|সুজয়|सुजय|a good victory|শুভ জয়|शुभ विजय
su|m|Subhash|সুভাষ|सुभाष|well-spoken|মধুরভাষী|मधुर बोलने वाला
su|f|Suchitra|সুচিত্রা|सुचित्रा|a beautiful picture|সুন্দর ছবি|सुंदर चित्र
su|f|Sunita|সুনীতা|सुनीता|of good conduct|সুশীলা|अच्छे आचरण वाली
so|m|Soham|সোহম|सोहम|I am That, the Self|আমিই সেই, আত্মস্বরূপ|मैं वही हूँ, आत्मस्वरूप
so|m|Somnath|সোমনাথ|सोमनाथ|Shiva, lord of the Moon|চন্দ্রের অধিপতি শিব|चंद्र के स्वामी शिव
so|f|Sonali|সোনালী|सोनाली|golden|সোনার মতো|सुनहरी
jha|m|Jhankar|ঝংকার|झंकार|a ringing sound|সুরেলা ধ্বনি|मधुर ध्वनि
jha|f|Jharna|ঝর্ণা|झरना|waterfall|জলপ্রপাত|जलप्रपात
che|m|Chetan|চেতন|चेतन|conscious|সচেতন|सचेत
che|f|Chetana|চেতনা|चेतना|awareness|চৈতন্য|जागरूकता
cha|m|Chandan|চন্দন|चंदन|sandalwood|চন্দন কাঠ|चंदन की लकड़ी
cha|f|Chandni|চাঁদনি|चाँदनी|moonlight|চাঁদের আলো|चाँद की रोशनी
cha|f|Charulata|চারুলতা|चारुलता|a beautiful creeper|সুন্দর লতা|सुंदर लता
chi|m|Chinmay|চিন্ময়|चिन्मय|pure consciousness|শুদ্ধ চৈতন্য|शुद्ध चैतन्य
chi|m|Chirag|চিরাগ|चिराग|lamp|প্রদীপ|दीपक
chi|f|Chitra|চিত্রা|चित्रा|picture, the star Chitra|ছবি, চিত্রা নক্ষত্র|चित्र, चित्रा नक्षत्र
la|m|Lakshya|লক্ষ্য|लक्ष्य|aim|লক্ষ্য|उद्देश्य
la|m|Lalit|ললিত|ललित|graceful|সুন্দর, সুকুমার|सुंदर, सुकुमार
la|f|Lavanya|লাবণ্যা|लावण्या|grace|লাবণ্য|सौंदर्य
la|f|Lakshmi|লক্ষ্মী|लक्ष्मी|the goddess of wealth|সম্পদের দেবী|धन की देवी
la|f|Lata|লতা|लता|creeper|লতা|बेल
li|f|Lila|লীলা|लीला|divine play|ঈশ্বরের খেলা|ईश्वर की लीला
li|f|Lipi|লিপি|लिपि|script|লেখা|लिखावट
le|f|Lekha|লেখা|लेखा|writing|লেখা|लेखन
lo|m|Lokesh|লোকেশ|लोकेश|lord of the world|জগতের অধিপতি|जगत के स्वामी
lo|f|Lopamudra|লোপামুদ্রা|लोपामुद्रा|the wife of sage Agastya|ঋষি অগস্ত্যের পত্নী|ऋषि अगस्त्य की पत्नी
"""  # noqa: E501

NAMES = [dict(zip(("sound", "sex", "en", "bn", "hi", "m_en", "m_bn", "m_hi"), r.split("|"), strict=True)) for r in _ROWS.strip().splitlines()]


def _sound(syllable: str) -> str:
    s = syllable.lower()
    return {"dhad": "dha"}.get(s) or s.replace("ee", "i").replace("oo", "u").replace("aa", "a")


def _letters(star: int, pada: int) -> list[tuple[str, list[str]]]:
    """Where to look, nearest first: the quarter, the star, the Moon sign."""
    from app.services.astrology.kundli_matching_service import NAKSHATRA_SYLLABLES

    every = [_sound(x) for row in NAKSHATRA_SYLLABLES for x in row]
    at = star * 4 + pada - 1
    sign = at // 9 * 9
    return [("quarter", [every[at]]), ("star", every[star * 4 : star * 4 + 4]), ("sign", every[sign : sign + 9])]


def _fitting(rows: list[dict[str, str]], born: str, used: set[str]) -> list[dict[str, Any]]:
    """`rows` whose number suits, or that have a same-sounding spelling that does."""
    out = []
    for i in range(0, len(rows), 15):
        batch = {r["en"]: r for r in rows[i : i + 15]}
        for c in personal.check_names(list(batch), born, "en", respell=True):
            row = batch[c.get("usual_spelling") or c["name"]]
            if c["suitable"] and row["en"] not in used:
                out.append({**row, "spelling": c["name"], "total": c["total"], "root": c["root"], "changed": "usual_spelling" in c})
    return sorted(out, key=lambda r: r["changed"])


def pick(child: dict[str, Any], said: str = "", want: int = 10) -> dict[str, Any]:
    """The names for this child. `said` is what was already offered, to skip."""
    from app.services.ai import feature_tools
    from app.services.astrology.client_nakshatra_rules import NAKSHATRA_NAMES

    born = personal._birth_date(child)
    used = {n["en"] for n in NAMES if re.search(rf"\d\. \*\*(?:[^*(]+\()?{n['en']}\)?\*\*", said)}
    out: dict[str, Any] = {"born": born, "names": []}
    stages: list[tuple[str, list[str]]] = [("number", [])]
    if "hour" in child:
        parsed = feature_tools._birth({}, child)
        star = feature_tools._nakshatra(parsed, "en")
        index = [str(n) for n in NAKSHATRA_NAMES].index(star["nakshatra"])
        out |= {"star": index, "pada": int(star["pada"]), "place": parsed["place"]}
        stages = _letters(index, int(star["pada"]))
        out["letter"] = stages[0][1][0].capitalize()
    sexes = {"male": ["m"], "female": ["f"]}.get(child.get("gender", ""), ["m", "f"])
    for sex in sexes:
        got: list[dict[str, Any]] = []
        room = want // len(sexes)
        for stage, letters in stages:
            rows = [n for n in NAMES if n["sex"] == sex and (not letters or n["sound"] in letters) and n not in got]
            fresh = [r for r in _fitting(rows, born, used) if r["en"] not in {g["en"] for g in got}]
            if stage == "number":  # one of each sound, not ten names in A
                seen: set[str] = set()
                fresh = [r for r in fresh if not (r["sound"][0] in seen or seen.add(r["sound"][0]))]
            got += [{**r, "stage": stage} for r in fresh][: room - len(got)]
            if len(got) >= room:
                break
        out["names"] += got
    return out


_KNOWN = (
    personal._NAME | personal._CHILD | personal._SUGGEST | personal._MORE | personal._FILLER | personal._SELF
    | personal._BOY | personal._GIRL
    | {personal.retrieval.normalise(w) for w in "dao daw den din de debe debo bolo bolun dekhao give show me please ar do doo aur dijiye batao bataiye sujhao দাও দিন দেখাও বলো বলুন আর दो दीजिए बताओ बताइए दिखाओ सुझाओ".split()}
)  # fmt: skip


def answer(turns: list[str], replies: list[str], lang: str) -> dict[str, Any] | None:
    """Names for the child in this chat; ``None`` when that is not what is asked.

    A question about one given name ("Yogesh kemon?") stays with the model.
    """
    child = personal.child_from_chat(turns)
    if child is None or lang not in personal.LANGS:
        return None
    if not personal.parse_birth(turns[-1]) and any(
        w not in _KNOWN and not re.fullmatch(r"\d+(?:ta|ti|টা|টি)?", w) for w in personal._words(turns[-1])
    ):
        return None
    try:
        got = pick(child, "\n".join(replies))
    except Exception as exc:  # noqa: BLE001 - the model can still answer
        logger.warning("Child names failed, leaving it to the model: {}", exc)
        return None
    return personal._done(_write(got, child, lang), "names", lang, "calculate_numerology_tool")


def _write(got: dict[str, Any], child: dict[str, Any], lang: str) -> str:
    from app.services.astrology.client_nakshatra_rules import NAKSHATRA_NAMES

    tri = personal._tri
    a = personal._correction("Name", got["born"], lang, 1)
    day = f"{child['day']:02d}-{child['month']:02d}-{child['year']}"
    lines = [
        tri(
            lang,
            f"Born on {day}: birth number {a.mulank}, destiny number {a.bhagyank}.",
            f"জন্ম তারিখ {day}: মূলাঙ্ক {a.mulank}, ভাগ্যাঙ্ক {a.bhagyank}।",
            f"जन्म तिथि {day}: मूलांक {a.mulank}, भाग्यांक {a.bhagyank}।",
        )
    ]
    if "star" in got:
        star = personal.localize_terms(str(NAKSHATRA_NAMES[got["star"]]), lang)
        lines[0] += tri(
            lang,
            f" The birth star is **{star}**, pada {got['pada']}, so the lucky first sound is **{got['letter']}**.",
            f" জন্ম নক্ষত্র **{star}**, {got['pada']} নম্বর পদ, তাই নামের শুভ প্রথম অক্ষর **{got['letter']}**।",
            f" जन्म नक्षत्र **{star}**, चरण {got['pada']}, इसलिए नाम का शुभ पहला अक्षर **{got['letter']}** है।",
        )
        if not child.get("place"):
            lines.append(tri(lang, "No place was given, so Kolkata was used.", "জায়গা লেখা ছিল না, তাই কলকাতা ধরা হয়েছে।", "स्थान नहीं लिखा था, इसलिए कोलकाता माना गया है।"))
    else:
        lines.append(
            tri(
                lang,
                "Without the time of birth the first letter cannot be found, so these are chosen by number alone. Send the time and place for the right letter.",
                "জন্মের সময় ছাড়া শুভ প্রথম অক্ষর বের করা যায় না, তাই এগুলি শুধু সংখ্যা মিলিয়ে বাছা। সময় ও জায়গা লিখলে সঠিক অক্ষরের নাম দেব।",
                "जन्म समय के बिना शुभ पहला अक्षर नहीं निकलता, इसलिए ये केवल अंक से चुने गए हैं। समय और स्थान लिखें तो सही अक्षर के नाम दूँगा।",
            )
        )
    if not got["names"]:
        lines.append(
            tri(
                lang, "There are no more names in our list that fit both the letter and the number.",
                "আমাদের তালিকায় অক্ষর ও সংখ্যা দুটোই মেলে এমন আর কোনো নাম নেই।",
                "हमारी सूची में अक्षर और अंक दोनों से मेल खाता और कोई नाम नहीं है।",
            )
        )  # fmt: skip
        return "\n\n".join(lines)
    heads = {
        "quarter": tri(lang, "Beginning with {l}", "{l} দিয়ে শুরু", "{l} से शुरू"),
        "star": tri(lang, "With the other letters of the same star", "একই নক্ষত্রের অন্য অক্ষর", "उसी नक्षत्र के अन्य अक्षर"),
        "sign": tri(lang, "With the letters of the same Moon sign", "একই রাশির অক্ষর", "उसी राशि के अक्षर"),
        "number": tri(lang, "Matched by number", "সংখ্যা মিলিয়ে", "अंक से मेल"),
    }
    both, n, last = len({r["sex"] for r in got["names"]}) > 1, 0, None
    block: list[str] = []
    for r in got["names"]:
        head = heads[r["stage"]].format(l=got.get("letter", ""))
        if both:
            head = tri(lang, *(("Boy", "ছেলে", "लड़का") if r["sex"] == "m" else ("Girl", "মেয়ে", "लड़की"))) + ": " + head
        if head != last:
            block.append(("\n" if block else "") + f"**{head}**\n")
            last = head
        n += 1
        shown = r["en"] if lang == "en" else f"{r[lang]} ({r['en']})"
        spell = tri(lang, f", write it **{r['spelling']}**", f", লিখবেন **{r['spelling']}**", f", लिखें **{r['spelling']}**") if r["changed"] else ""
        block.append(f"{n}. **{shown}**: {r['m_' + lang]}{spell} → {r['total']} ({r['root']})")
    lines.append("\n".join(block))
    lines.append(
        tri(
            lang,
            "The number after each arrow is the name's total and root; all of them suit this birth date.",
            "তীরের পরের সংখ্যাটি নামের যোগফল ও মূল সংখ্যা; সবগুলিই এই জন্ম তারিখের সাথে মানানসই।",
            "तीर के बाद की संख्या नाम का योग और मूलांक है; ये सभी इस जन्म तिथि के अनुकूल हैं।",
        )
    )
    return "\n\n".join(lines)
