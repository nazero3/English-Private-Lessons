"""Pearson adult BrE course placement, Test 1 Form A and Test 2 Form A.

Classroom reproduction of the 2019 papers the school supplied. Listening is
omitted: those items need the recordings, which were not attached. The stored
`number` still matches the paper, so each paper starts at 21. A sitting shows
1, 2, 3… for the level the student picked; it does not show this paper number.

`correct` is a letter. It stays in this module. A finished report may name
the right option in plain text; the letter is not a response field while the
sitting is open.
"""

from __future__ import annotations


def _item(
    paper: int,
    section: str,
    number: int,
    prompt: str,
    options: tuple[str, str, str, str],
    correct: str,
    passage_id: str | None = None,
) -> dict:
    return {
        "id": f"t{paper}-{number}",
        "paper": paper,
        "section": section,
        "number": number,
        "prompt": prompt,
        "options": options,
        "correct": correct,
        "passage_id": passage_id,
    }


def _g(paper: int, number: int, prompt: str, options: tuple[str, str, str, str], correct: str) -> dict:
    return _item(paper, "grammar", number, prompt, options, correct)


def _v(paper: int, number: int, prompt: str, options: tuple[str, str, str, str], correct: str) -> dict:
    return _item(paper, "vocabulary", number, prompt, options, correct)


def _r(
    paper: int,
    number: int,
    prompt: str,
    options: tuple[str, str, str, str],
    correct: str,
    passage_id: str,
) -> dict:
    return _item(paper, "reading", number, prompt, options, correct, passage_id)


PASSAGES: dict[str, dict[str, str]] = {
    "t1-parking": {
        "id": "t1-parking",
        "title": "Email about parking",
        "text": (
            "From: Parking office\n"
            "To: All workers in building 45\n\n"
            "Starting tomorrow, the office car park will close for two weeks. "
            "We need to fix the car park floor. We will also draw new lines to add "
            "twenty more parking spaces.\n\n"
            "For the next two weeks, you can park your car in the car park on the "
            "corner of High and 1st Street. It is the car park next to the Crowne Plaza "
            "Hotel. Show your company ID card, and you can park for free.\n\n"
            "You can also park on High Street from 9 am to 5 pm. But please "
            "remember, you cannot park on 1st Street. If you have any questions, "
            "please call the parking office at 020-9809-9090."
        ),
    },
    "t1-cornwall": {
        "id": "t1-cornwall",
        "title": "A page from a website about Cornwall",
        "text": (
            "I have lived and worked in Cornwall for most of my life. It is a very special place, "
            "and I am lucky to have spent most of my life in this beautiful area. I enjoy sharing "
            "with you my favourite places to go in Cornwall. My goal with this website is to give "
            "you helpful information about our community.\n\n"
            "MUSEUMS: There are more than 70 museums in Cornwall. This page gives you a list of "
            "all the museums, their addresses, phone numbers, the times they open and close, and "
            "ticket prices.\n\n"
            "SLEEP: You can find a list of all the hotels in the area on this page. There is also "
            "a list of private houses to rent. You can look through all the listings and make "
            "reservations directly on this page.\n\n"
            "SWIM: This page includes information about all the beaches in the area. Most beaches "
            "are great for swimming, but some are dangerous — so read the rules on this page "
            "carefully. You can also find information about parking, food, and activities here.\n\n"
            "I invite you to check back often as I share new information for the season. I hope "
            "you have a wonderful time during your visit to Cornwall."
        ),
    },
    "t1-wright": {
        "id": "t1-wright",
        "title": "Wilbur and Orville Wright",
        "text": (
            "Wilbur and Orville Wright were the American inventors of the first aeroplane. "
            "Wilbur was the older of the two brothers, and they always had a close relationship. "
            "Their father, Milton Wright, often travelled for work, and he liked to bring back "
            "small toys for his children. When Wilbur was 11 years old, Milton brought a model "
            "aeroplane for his boys. The plane was made of wood and paper, and the brothers loved "
            "playing with it.\n\n"
            "As adults, Wilbur and Orville continued to be interested in mechanics and the "
            "technology behind how things work. In the 1890s, bicycles became popular in the "
            "country. The brothers were good at fixing bicycles and began selling their own "
            "designs. They also studied the work of German flyer Otto Lilienthal. But when "
            "Lilienthal died in a flying accident, the brothers decided to start their own "
            "experiments with flying. They studied birds and how they used their wings to control "
            "their flying. They used a similar idea to invent their first plane, and on "
            "17 December 1903, they succeeded. They flew the plane in the air for 59 seconds.\n\n"
            "Many people, however, did not believe the brothers really flew an aeroplane. It had "
            "never been done before, and the American people didn't think flying was possible. "
            "At that time, Europe was more open to new ideas. So, the brothers moved to Europe in "
            "1908 and spent the next few years trying to sell their aeroplanes. It took Wilbur and "
            "Orville many years after their first flight to become famous, but their first "
            "59-second flight changed the history of the world forever."
        ),
    },
    "t2-bikes": {
        "id": "t2-bikes",
        "title": "Bike share programme",
        "text": (
            "Starting next week, a new bike share programme will be available in the city centre. "
            "Passes are £365 for the year, £15 for a week, and £5 for a day. To sign up for the "
            "yearly pass, register online and you will receive a personal key card in the post. "
            "You can purchase weekly and daily passes online or at any of our bike stations with "
            "a credit or debit card. PIN codes will be provided for these passes.\n\n"
            "Please note that there is a one-hour time limit on bike usage at all times. After "
            "one hour, you will be charged £2 for each additional hour until the bike is returned. "
            "Bikes can be returned to any station, as long as there is available docking space. "
            "You can check bike or docking space availability on our website or download our app "
            "so you can access the information on your mobile phones.\n\n"
            "We have partnered with several bike shops around town that offer discounts on safety "
            "items such as glasses, night lights, and helmets. Please be safe and don't forget to "
            "wear your helmets. Show your bike pass or PIN code for in-store discounts."
        ),
    },
    "t2-flats": {
        "id": "t2-flats",
        "title": "Two flat reviews",
        "text": (
            "B. Thomas (2 days ago)\n"
            "We have been living in the Essex Flats for about six months now. The biggest problem "
            "we have are the floors, as you can hear your neighbour's every step. You will not "
            "just hear every step. You can feel it, too! At first we thought they just moved in "
            "and the noise would stop once they settle in, but it is never-ending. We finally had "
            "to ask our upstairs neighbour to try to be quieter, but she said that she can hear "
            "her upstairs neighbour as well. That is when we realised it must be the flooring. "
            "I can't work from home, and we can't even sleep because of sudden noises in the "
            "middle of the night. Our entire flat shakes. I have lived in various flats throughout "
            "the London area, and I have never experienced such constant disruption. Only consider "
            "living here if you will be living on the top floor. Otherwise, it's a nice spacious "
            "flat in a convenient location near the town centre.\n\n"
            "J. Miller (one month ago)\n"
            "Although the bedrooms and living area are quite big, the kitchen is rather small. "
            "It's difficult to move around when there's more than one person in the room. My "
            "roommate and I enjoy cooking together, so this is a problem for us. There's some "
            "issue with the car park, and people who park on the lower level have a white "
            "substance falling on their cars. The windows don't quite close completely, so we "
            "feel air coming through the cracks. This doesn't help with our air conditioning and "
            "central heating bills. We hear our upstairs neighbours constantly. As if that weren't "
            "enough, we hear our downstairs neighbours as well. I'm currently enjoying the musical "
            "tastes of the residents below us. Tonight's selection is Miles Davis's classic "
            '"So What." Needless to say, we are not happy.'
        ),
    },
    "t2-ando": {
        "id": "t2-ando",
        "title": "Tadao Ando",
        "text": (
            "Tadao Ando is a well-known Japanese architect whose style is marked by a clean "
            "minimal look. His work can often be recognised by a sense of simplicity and focuses "
            "on inner feeling rather than outward appearance. Having been exposed to the religious "
            "culture of Buddhism in Japan, Ando became aware of relating architecture to "
            "spirituality and nature. In order to practise the idea of simplicity, Ando's "
            "architecture is mostly constructed with concrete and just a few other materials such "
            "as glass and steel.\n\n"
            "A remarkable fact about Ando is that he is a self-taught architect. He was first "
            "inspired by the work of architect Frank Lloyd Wright when he saw the Imperial Hotel "
            "on a trip to Tokyo in high school. After high school, Ando worked for a brief period "
            "as a professional boxer. He eventually decided to leave his boxing career to pursue "
            "architecture by taking evening classes to learn drawing and interior design. He "
            "visited buildings designed by renowned architects around the world before returning "
            "to Osaka in 1968 to establish his own design studio. Despite his self-taught "
            "educational background, Ando went on to receive the Pritzker Prize in 1995, widely "
            "recognised as architecture's highest award. He has won other top awards in "
            "architecture, including the Praemium Imperiale, the Gold Medal of the Royal Institute "
            "of British Architects, and the Gold Medal of the American Institute of Architects.\n\n"
            "Ando has designed everything from homes to churches to museums. Some of his "
            "best-known works include the Church of Light in Osaka, the Water Temple in Awaji "
            "Island, the Hill of Buddha Temple in Sapporo, and the Punta Della Dogana Museum in "
            "Venice. No matter what kind of building he is designing, Ando uses the same approach. "
            "To him, each space is a residence that houses a heart and a spirit. His only job is "
            "to make that sentiment visible, which has always been his guiding philosophy."
        ),
    },
}


ITEMS: list[dict] = [
    # Test 1 — Grammar
    _g(1, 21, "______ me at the restaurant after work.", ("Meet", "Meeting", "Will meet", "To meet"), "a"),
    _g(1, 22, "A: ______ you live?\nB: I live in Jamestown.", ("Where", "Where is", "Where do", "Where does"), "c"),
    _g(1, 23, "I need to buy ______ bread. Can we stop at the shop?", ("any", "some", "many", "much"), "b"),
    _g(1, 24, "The view is beautiful ______ the evening.", ("on", "at", "in", "to"), "c"),
    _g(1, 25, "We enjoy ______ family dinner on Sunday evenings.", ("have", "had", "to have", "having"), "d"),
    _g(1, 26, "I ______ TV when you called.", ("watch", "watched", "am watching", "was watching"), "d"),
    _g(
        1,
        27,
        "I spoke to ______ hotel manager about the problem with our room.",
        ("the", "a", "some", "any"),
        "a",
    ),
    _g(1, 28, "______ two libraries in the city.", ("They are", "There is", "It is", "There are"), "d"),
    _g(
        1,
        29,
        "A: Do you want something to drink?\nB: I ______ a cup of tea please.",
        ("like", "can like", "could like", "would like"),
        "d",
    ),
    _g(
        1,
        30,
        "I ______ early tomorrow morning.",
        ("am going to wake up", "wake up", "woke up", "was waking up"),
        "a",
    ),
    _g(
        1,
        31,
        "______ the rain, they moved the concert inside.",
        ("Despite", "Because of", "However", "Even though"),
        "b",
    ),
    _g(1, 32, "The cinema is ______ Hudson Street.", ("on", "in", "between", "under"), "a"),
    _g(1, 33, "I ______ John at the party yesterday.", ("see", "saw", "was seeing", "have seen"), "b"),
    _g(
        1,
        34,
        "This test is ______ than the last test.",
        ("easy", "easier", "easiest", "the easiest"),
        "b",
    ),
    _g(
        1,
        35,
        "Ben ______ right now. He is at the library.",
        ("doesn't work", "didn't work", "isn't working", "wasn't working"),
        "c",
    ),
    _g(
        1,
        36,
        "I don't know anyone ______ lives here. Do you?",
        ("who", "when", "where", "which"),
        "a",
    ),
    _g(
        1,
        37,
        "Can you bring me ______ jeans behind you?",
        ("that", "this", "those", "these"),
        "c",
    ),
    _g(
        1,
        38,
        "Did you ______ to the football match last night?",
        ("go", "went", "have gone", "were going"),
        "a",
    ),
    _g(
        1,
        39,
        "We have ten science teachers. All the ______ offices are on the second floor.",
        ("teacher", "teachers", "teacher's", "teachers'"),
        "d",
    ),
    _g(
        1,
        40,
        "A: ______ you go to London?\nB: I went last year.",
        ("Why did", "When did", "When were", "Where were"),
        "b",
    ),
    _g(
        1,
        41,
        "You've met Jonas before, ______?",
        ("have you", "haven't you", "did you", "didn't you"),
        "b",
    ),
    _g(
        1,
        42,
        "I have a lot of meetings this morning, so let's meet ______ lunch.",
        ("on", "in", "after", "before"),
        "c",
    ),
    _g(
        1,
        43,
        "We have ______ food for the party, but we need more drinks.",
        ("too", "too much", "too many", "enough"),
        "d",
    ),
    _g(
        1,
        44,
        "John loves this coffee shop and comes here every day. He ______ gets his coffee here.",
        ("always", "never", "rarely", "sometimes"),
        "a",
    ),
    _g(
        1,
        45,
        "Elizabeth loves to travel. She ______ more than twenty countries.",
        ("visits", "visited", "has visited", "is visiting"),
        "c",
    ),
    _g(
        1,
        46,
        "I ______ drive you to the airport. It's no problem at all.",
        ("may", "must", "could", "would"),
        "c",
    ),
    _g(1, 47, "I want to visit ______.", ("South Pole", "a South Pole", "the South Pole", "this South Pole"), "c"),
    _g(
        1,
        48,
        "Mark lived in Rome and Milan, so he speaks Italian very ______.",
        ("good", "well", "better", "best"),
        "b",
    ),
    _g(
        1,
        49,
        "A: Did you get the job in Bogota?\nB: Yes! I ______ move there next month.",
        ("can", "will", "would", "might"),
        "b",
    ),
    _g(
        1,
        50,
        "Chinese ______ in many communities in London.",
        ("speaks", "spoke", "is spoken", "has spoken"),
        "c",
    ),
    # Test 1 — Vocabulary
    _v(1, 51, "I spent too much ______ at the library. I'm late for dinner!", ("time", "minute", "clock", "watch"), "a"),
    _v(
        1,
        52,
        "I like taking black and white ______ with my camera.",
        ("notes", "breaks", "calls", "photographs"),
        "d",
    ),
    _v(
        1,
        53,
        "Cathy ______ to take the job in Boston.",
        ("thought", "decided", "began", "completed"),
        "b",
    ),
    _v(
        1,
        54,
        "There are a lot of cars downtown, and ______ is really bad around high street.",
        ("weather", "traffic", "tourist", "health"),
        "b",
    ),
    _v(
        1,
        55,
        "Let's go home this ______ so we can have Sunday dinner with mom and dad.",
        ("day", "hour", "tomorrow", "weekend"),
        "d",
    ),
    _v(1, 56, "Food and art are part of people's ______.", ("culture", "religion", "laws", "ideas"), "a"),
    _v(
        1,
        57,
        "I didn't know the meaning of the word, so I ______.",
        ("told", "wrote", "moved", "guessed"),
        "d",
    ),
    _v(
        1,
        58,
        "A: Hi, Greg. I'd like to ______ you to my friend, Phil.\nB: Hi, Phil. I'm Greg.",
        ("meet", "invite", "introduce", "remember"),
        "c",
    ),
    _v(
        1,
        59,
        "Be safe, and don't walk around at night in ______ areas.",
        ("unusual", "familiar", "exciting", "dangerous"),
        "d",
    ),
    _v(
        1,
        60,
        "______, the website doesn't accept credit card payments.",
        ("Likely", "Rarely", "Suddenly", "Unfortunately"),
        "d",
    ),
    _v(
        1,
        61,
        "A: Do you know why Tim is late?\nB: It's ______ he missed his train.",
        ("early", "possible", "difficult", "sure"),
        "b",
    ),
    _v(
        1,
        62,
        "This report is full of ______. We can't use it.",
        ("plans", "mistakes", "accidents", "appointments"),
        "b",
    ),
    _v(
        1,
        63,
        "He wants to study ______ so he can work with computers.",
        ("politics", "science", "history", "technology"),
        "d",
    ),
    _v(
        1,
        64,
        "John ______ lost his job, so he is looking for a new one.",
        ("usually", "recently", "immediately", "regularly"),
        "b",
    ),
    _v(
        1,
        65,
        "I live on one end of high street, and Sue lives on the ______ end.",
        ("opposite", "correct", "wrong", "front"),
        "a",
    ),
    _v(
        1,
        66,
        "It's not ______ to bring money. We paid for everything already.",
        ("fair", "normal", "necessary", "appropriate"),
        "c",
    ),
    _v(
        1,
        67,
        "Are you ______ to go? We have to leave now or we'll be late.",
        ("easy", "angry", "ready", "busy"),
        "c",
    ),
    _v(1, 68, "I don't like driving. I ______ the train.", ("need", "prefer", "suggest", "schedule"), "b"),
    _v(
        1,
        69,
        "It's so hot today! What's the ______?",
        ("season", "noise", "environment", "temperature"),
        "d",
    ),
    _v(
        1,
        70,
        "The police arrested the man because he tried to ______ five million dollars from his company.",
        ("steal", "protect", "return", "earn"),
        "a",
    ),
    # Test 1 — Reading
    _r(
        1,
        71,
        "What is this message about?",
        ("A new car park", "Street parking rules", "Car park changes", "New parking prices"),
        "c",
        "t1-parking",
    ),
    _r(
        1,
        72,
        "Where can people park for the next two weeks?",
        (
            "The new office car park",
            "The car park on High and 1st Street",
            "The Crowne Plaza Hotel car park",
            "High Street after 5 pm",
        ),
        "b",
        "t1-parking",
    ),
    _r(
        1,
        73,
        "How can people park for free?",
        (
            "By showing a company ID card",
            "By parking on 1st Street",
            "By calling the parking office",
            "By using the Crowne Plaza car park",
        ),
        "a",
        "t1-parking",
    ),
    _r(
        1,
        74,
        "Why did the writer make this website?",
        (
            "To help Cornwall visitors",
            "To talk about Cornwall rules",
            "To rent his house in Cornwall",
            "To talk about his life in Cornwall",
        ),
        "a",
        "t1-cornwall",
    ),
    _r(
        1,
        75,
        "What information can you find on this website?",
        ("Art", "Boats", "Hotels", "Weather"),
        "c",
        "t1-cornwall",
    ),
    _r(
        1,
        76,
        "What does the writer say about beaches?",
        ("Read the rules.", "Some are closed.", "There is no parking.", "There is no swimming."),
        "a",
        "t1-cornwall",
    ),
    _r(
        1,
        77,
        "What first made the Wright brothers interested in flying?",
        ("Birds", "A toy", "A bicycle", "Machines"),
        "b",
        "t1-wright",
    ),
    _r(
        1,
        78,
        "What was one job the brothers had?",
        (
            "Inventing new technology",
            "Working for their father",
            "Making bicycle designs",
            "Writing about flying",
        ),
        "c",
        "t1-wright",
    ),
    _r(
        1,
        79,
        "How did the brothers invent their first plane?",
        (
            "They studied birds' wings.",
            "They used their bicycle designs.",
            "They copied popular technology.",
            "They used their first model aeroplane.",
        ),
        "a",
        "t1-wright",
    ),
    _r(
        1,
        80,
        "Why did the brothers move to Europe?",
        (
            "They always wanted to live in Europe.",
            "They wanted to become famous around the world.",
            "They knew a German flyer who could help them.",
            "They believed they could sell their planes in Europe.",
        ),
        "d",
        "t1-wright",
    ),
    # Test 2 — Grammar
    _g(
        2,
        21,
        "They ______ a lot of time together recently.",
        ("had spent", "will spend", "were spending", "have been spending"),
        "d",
    ),
    _g(
        2,
        22,
        "You ______ have seen Brian yesterday. He's out of town for work this week.",
        ("could", "couldn't", "should", "shouldn't"),
        "b",
    ),
    _g(
        2,
        23,
        "When I lived in London, I ______ pick up a coffee and muffin on my way to work every morning.",
        ("would", "should", "must", "might"),
        "a",
    ),
    _g(
        2,
        24,
        "They haven't been to the market, ______?",
        ("have they", "haven't they", "did they", "didn't they"),
        "a",
    ),
    _g(
        2,
        25,
        "The plane ______ for takeoff yet.",
        ("has cleared", "hasn't cleared", "has to be cleared", "hasn't been cleared"),
        "d",
    ),
    _g(
        2,
        26,
        "That was ______ sandwich. I'm so full!",
        ("so big", "very big", "such big", "such a big"),
        "d",
    ),
    _g(
        2,
        27,
        "I ______ have waited so long to start this project. Now I don't have enough time.",
        ("can't", "couldn't", "wouldn't", "shouldn't"),
        "d",
    ),
    _g(
        2,
        28,
        "He ______ hungry. He ate the entire pizza by himself.",
        ("may be", "must be", "could have", "must have been"),
        "d",
    ),
    _g(
        2,
        29,
        "The information is not only incomplete ______ inaccurate.",
        ("also", "but also", "moreover", "in addition"),
        "b",
    ),
    _g(
        2,
        30,
        "Everyone ______ the party by the time Rebecca showed up. She was two hours late!",
        ("left", "has left", "had left", "had been left"),
        "c",
    ),
    _g(
        2,
        31,
        "______ home at 5 pm today, so I can call you then.",
        ("I work", "I have walked", "I'll be walking", "I've been walking"),
        "c",
    ),
    _g(
        2,
        32,
        "You can't wear shoes in the house. Please ______.",
        ("take off them", "take them off", "them off take", "them take off"),
        "b",
    ),
    _g(
        2,
        33,
        "Sushi Lounge is closer to the office. ______, Haru Sushi has better food.",
        ("However", "As a result", "In addition", "Therefore"),
        "a",
    ),
    _g(
        2,
        34,
        "If you ______ more, your vocabulary would be better.",
        ("will read", "had read", "have read", "are reading"),
        "b",
    ),
    _g(
        2,
        35,
        "Please don't touch the plates. They are ______.",
        ("hotter", "the hottest", "extremely hot", "extreme heat"),
        "c",
    ),
    _g(
        2,
        36,
        "The Jazz Fest is a festival ______ every year.",
        ("happens", "to happen", "it happens", "that happens"),
        "d",
    ),
    _g(
        2,
        37,
        "We have ______ money left, so we're going to shop some more.",
        ("few", "a few", "little", "a little"),
        "d",
    ),
    _g(
        2,
        38,
        "By the time we stopped for petrol, we ______ driving for almost four hours.",
        ("were", "will be", "had been", "have been"),
        "c",
    ),
    _g(
        2,
        39,
        "He was late, ______ was unusual.",
        ("why", "when", "which", "where"),
        "c",
    ),
    _g(
        2,
        40,
        "By this time tomorrow, I ______ in Paris and checked into the hotel.",
        ("will be arrived", "will have arrived", "will be arriving", "have been arriving"),
        "b",
    ),
    _g(
        2,
        41,
        "If we ______ earlier, we wouldn't have missed the plane!",
        ("left", "leave", "had left", "were leaving"),
        "c",
    ),
    _g(
        2,
        42,
        "I wish ______ harder when I was at university.",
        ("I study", "I'll study", "I'd studied", "I'm studying"),
        "c",
    ),
    _g(
        2,
        43,
        "The package will ______ by the time you get home.",
        ("deliver", "be delivered", "be delivering", "have been delivered"),
        "d",
    ),
    _g(
        2,
        44,
        "The picture ______ by a famous artist.",
        ("painted", "was painted", "was painting", "has painted"),
        "b",
    ),
    _g(
        2,
        45,
        "Sara told me she ______ feeling well. She went home to rest.",
        ("isn't", "wasn't", "hasn't", "hadn't"),
        "b",
    ),
    _g(
        2,
        46,
        "We've ______ milk. Do you have time to go to the shop?",
        ("run off", "run out", "run in to", "run out of"),
        "d",
    ),
    _g(
        2,
        47,
        "I ______ in Rome when I met Maurizio.",
        ("live", "lived", "was living", "am living"),
        "c",
    ),
    _g(
        2,
        48,
        "My dream is ______ in London one day.",
        ("live", "to live", "like to live", "have to live"),
        "b",
    ),
    _g(
        2,
        49,
        "This is the watch ______ on my twentieth birthday.",
        (
            "my grandfather gives me",
            "my grandfather gave me",
            "when my grandfather gave me",
            "how my grandfather gives me",
        ),
        "b",
    ),
    _g(
        2,
        50,
        "Anthony ______ to be a doctor, but he decided to study business instead.",
        ("plans", "will plan", "was planning", "has planned"),
        "c",
    ),
    # Test 2 — Vocabulary
    _v(
        2,
        51,
        "I've never seen a painting like this before. It's very ______.",
        ("usual", "unique", "regular", "appropriate"),
        "b",
    ),
    _v(
        2,
        52,
        "The jazz festival is a(n) ______ event and happens every March.",
        ("current", "standard", "temporary", "annual"),
        "d",
    ),
    _v(
        2,
        53,
        "I did well on the interview. I feel ______ I got the job.",
        ("patient", "excited", "confident", "uncomfortable"),
        "c",
    ),
    _v(
        2,
        54,
        "Welcome! It's your first time here, right? Let me show you ______.",
        ("up", "off", "around", "out"),
        "c",
    ),
    _v(
        2,
        55,
        "Paul is rich, so he can ______ to buy nice things.",
        ("afford", "earn", "spend", "invest"),
        "a",
    ),
    _v(
        2,
        56,
        "My visa was ______, and my passport is ready. I'm going to China next week.",
        ("approved", "enabled", "offered", "advised"),
        "a",
    ),
    _v(
        2,
        57,
        "This place looks ______. I think I've been here before.",
        ("domestic", "familiar", "common", "urban"),
        "b",
    ),
    _v(
        2,
        58,
        "Could you ______ me your car for a few days?",
        ("lend", "owe", "borrow", "permit"),
        "a",
    ),
    _v(
        2,
        59,
        "A: Do you know where Tom is?\nB: I'm sure he'll be here ______.",
        ("eventually", "occasionally", "immediately", "frequently"),
        "a",
    ),
    _v(
        2,
        60,
        "I'm so tired. I ______ slept last night.",
        ("actually", "hardly", "carefully", "practically"),
        "b",
    ),
    _v(
        2,
        61,
        "Kim is working out, eating right, and making great ______ to keep a healthy lifestyle.",
        ("stress", "purpose", "effort", "performance"),
        "c",
    ),
    _v(
        2,
        62,
        "Many scientists spoke at the international ______ about the environment.",
        ("business", "announcement", "conference", "report"),
        "c",
    ),
    _v(
        2,
        63,
        "______ enjoy the big end-of-season sales.",
        ("Applicants", "Consumers", "Researchers", "Representatives"),
        "b",
    ),
    _v(
        2,
        64,
        "It is my ______ to take care of my parents.",
        ("trust", "promise", "obligation", "guarantee"),
        "c",
    ),
    _v(
        2,
        65,
        "Don't forget to ______ the light when you leave the room.",
        ("turn up", "turn in", "turn off", "turn over"),
        "c",
    ),
    _v(
        2,
        66,
        "The car accident wasn't my ______. The other driver hit me.",
        ("fault", "charge", "complaint", "disadvantage"),
        "a",
    ),
    _v(
        2,
        67,
        "The white sneakers ______ started on social media when a famous singer wore them.",
        ("law", "habit", "trend", "tradition"),
        "c",
    ),
    _v(
        2,
        68,
        "I pay a £5.99 monthly ______ to watch movies on this website.",
        ("fee", "price", "pound", "money"),
        "a",
    ),
    _v(
        2,
        69,
        "Tom loves golf! This golf bag is a(n) ______ gift.",
        ("ideal", "ordinary", "typical", "original"),
        "a",
    ),
    _v(
        2,
        70,
        "Sophia is a very ______ coach. She will lead the team to victory.",
        ("polite", "capable", "generous", "practical"),
        "b",
    ),
    # Test 2 — Reading
    _r(
        2,
        71,
        "Which of the following statements is true?",
        (
            "Bike passes cost £2 per hour.",
            "Key cards are available upon request.",
            "Discounts are available for daily passes.",
            "Bike passes can be purchased at bike stations.",
        ),
        "d",
        "t2-bikes",
    ),
    _r(
        2,
        72,
        "What is one rule for bike sharing?",
        (
            "You must wear a helmet.",
            "Bikes must be returned every hour.",
            "You must download the app to pay.",
            "Bikes must be returned to the same station.",
        ),
        "a",
        "t2-bikes",
    ),
    _r(
        2,
        73,
        "What is the community's attitude towards the bike share programme?",
        (
            "The community thinks bike share programmes are expensive.",
            "There are not enough participants for the bike share programme.",
            "The community doesn't support bike share programmes.",
            "Bike safety is important to the community.",
        ),
        "d",
        "t2-bikes",
    ),
    _r(
        2,
        74,
        "What is a common problem at the Essex Flats?",
        ("The neighbours", "The size", "The floors", "The location"),
        "a",
        "t2-flats",
    ),
    _r(
        2,
        75,
        "Why does J. Miller mention windows?",
        (
            "To talk about flat design",
            "To describe a special feature",
            "To illustrate a problem",
            "To explain how to keep warm",
        ),
        "c",
        "t2-flats",
    ),
    _r(
        2,
        76,
        "Which statement is most likely true based on the reviews?",
        (
            "B. Thomas enjoys the flat's location.",
            "B. Thomas doesn't mind the parking issues.",
            "J. Smith enjoys spending time in her kitchen.",
            "J. Smith has a more positive opinion of the flat.",
        ),
        "a",
        "t2-flats",
    ),
    _r(
        2,
        77,
        "What is a distinguishing feature of Ando's work?",
        ("Complex design", "Use of concrete", "Physical beauty", "Relation to Japan"),
        "b",
        "t2-ando",
    ),
    _r(
        2,
        78,
        "What is significant about the fact that Ando received the Pritzker Prize?",
        (
            "Ando has had no formal education in architecture.",
            "Ando doesn't believe there should be prizes in architecture.",
            "It is the highest award in architecture.",
            "It is given to only a few architects.",
        ),
        "c",
        "t2-ando",
    ),
    _r(
        2,
        79,
        "What is one of Ando's best-known works?",
        (
            "The Imperial Hotel",
            "The Church of Light",
            "The Praemium Imperiale",
            "The Royal Institute of British Architects",
        ),
        "b",
        "t2-ando",
    ),
    _r(
        2,
        80,
        "What is the main influence in Ando's work?",
        (
            "Works of famous architects",
            "Teachings in interior design",
            "His former boxing career",
            "His spiritual beliefs",
        ),
        "d",
        "t2-ando",
    ),
]


def validate_bank() -> None:
    """Fail at import if a paper was shortened or an id collided."""
    if len(ITEMS) != 120:
        raise RuntimeError(f"placement bank has {len(ITEMS)} items, expected 120")
    ids = [item["id"] for item in ITEMS]
    if len(set(ids)) != len(ids):
        raise RuntimeError("duplicate placement item id")
    for paper in (1, 2):
        rows = [item for item in ITEMS if item["paper"] == paper]
        counts: dict[str, int] = {}
        for row in rows:
            counts[row["section"]] = counts.get(row["section"], 0) + 1
            if row["correct"] not in {"a", "b", "c", "d"} or len(row["options"]) != 4:
                raise RuntimeError(f"bad options on {row['id']}")
            if row["passage_id"] and row["passage_id"] not in PASSAGES:
                raise RuntimeError(f"missing passage for {row['id']}")
            if row["section"] == "reading" and not row["passage_id"]:
                raise RuntimeError(f"reading item {row['id']} has no passage")
        expected = {"grammar": 30, "vocabulary": 20, "reading": 10}
        if counts != expected:
            raise RuntimeError(f"paper {paper} counts {counts}")
        numbers = [item["number"] for item in rows]
        if numbers != list(range(21, 81)):
            raise RuntimeError(f"paper {paper} numbers are not 21–80 in order")


validate_bank()

BY_ID: dict[str, dict] = {item["id"]: item for item in ITEMS}
