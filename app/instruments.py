"""DOES English Study 2 and the existing BFI-44. IDs do not depend on screen position."""
BFI_ITEMS = [
    ("is talkative",                                "E+"),   # 1
    ("tends to find fault with others",             "A-"),   # 2
    ("does a thorough job",                         "C+"),   # 3
    ("is depressed, blue",                          "N+"),   # 4
    ("is original, comes up with new ideas",        "O+"),   # 5
    ("is reserved",                                 "E-"),   # 6
    ("is helpful and unselfish with others",        "A+"),   # 7
    ("can be somewhat careless",                    "C-"),   # 8
    ("is relaxed, handles stress well",             "N-"),   # 9
    ("is curious about many different things",      "O+"),   # 10
    ("is full of energy",                           "E+"),   # 11
    ("starts quarrels with others",                 "A-"),   # 12
    ("is a reliable worker",                        "C+"),   # 13
    ("can be tense",                                "N+"),   # 14
    ("is ingenious, a deep thinker",                "O+"),   # 15
    ("generates a lot of enthusiasm",               "E+"),   # 16
    ("has a forgiving nature",                      "A+"),   # 17
    ("tends to be disorganized",                    "C-"),   # 18
    ("worries a lot",                               "N+"),   # 19
    ("has an active imagination",                   "O+"),   # 20
    ("tends to be quiet",                           "E-"),   # 21
    ("is generally trusting",                       "A+"),   # 22
    ("tends to be lazy",                            "C-"),   # 23
    ("is emotionally stable, not easily upset",     "N-"),   # 24
    ("is inventive",                                "O+"),   # 25
    ("has an assertive personality",                "E+"),   # 26
    ("can be cold and aloof",                       "A-"),   # 27
    ("perseveres until the task is finished",       "C+"),   # 28
    ("can be moody",                                "N+"),   # 29
    ("values artistic, aesthetic experiences",      "O+"),   # 30
    ("is sometimes shy, inhibited",                 "E-"),   # 31
    ("is considerate and kind to almost everyone",  "A+"),   # 32
    ("does things efficiently",                     "C+"),   # 33
    ("remains calm in tense situations",            "N-"),   # 34
    ("prefers work that is routine",                "O-"),   # 35
    ("is outgoing, sociable",                       "E+"),   # 36
    ("is sometimes rude to others",                 "A-"),   # 37
    ("makes plans and follows through with them",   "C+"),   # 38
    ("gets nervous easily",                         "N+"),   # 39
    ("likes to reflect, play with ideas",           "O+"),   # 40
    ("has few artistic interests",                  "O-"),   # 41
    ("likes to cooperate with others",              "A+"),   # 42
    ("is easily distracted",                        "C-"),   # 43
    ("is sophisticated in art, music, or literature", "O+"), # 44
]

# Gubler et al., Table 2, https://doi.org/10.1080/00223891.2024.2405536
DOES = [
    ("During a walk, I notice sounds around me clearly.", "S"),  # 1
    ("The moods of other people are highly contagious to me.", "E"),  # 2
    ("Events where I am exposed to multiple impressions overwhelm me.", "O"),  # 3
    ("It is difficult for me to switch off mentally.", "D"),  # 4
    ("I clearly perceive the kind of textiles I wear on my skin.", "S"),  # 5
    ("I am intensely moved by deep conversations.", "E"),  # 6
    ("I often feel exhausted after being out with a lot of people.", "O"),  # 7
    ("I have intense thoughts about situations that I will experience in the future.", "D"),  # 8
    ("I am aware when the light in a room is glaring or bright.", "S"),  # 9
    ("When others quarrel, it greatly affects me.", "E"),  # 10
    ("When there is a lot going on around me, I am easily overwhelmed.", "O"),  # 11
    ("After experiencing something positive or negative, I think about what happened for a long time.", "D"),  # 12
    ("I notice slight differences in temperature quickly.", "S"),  # 13
    ("Emotional film scenes touch me deeply.", "E"),  # 14
    ("I am very disturbed by sounds that occur at the same time.", "O"),  # 15
    ("I spend a lot of time thinking about everyday experiences.", "D"),  # 16
    ("I can perceive smells very clearly.", "S"),  # 17
    ("When I listen to beautiful music, I can become completely absorbed in it.", "E"),  # 18
    ("I often find odors like perfume or strong food smells unbearable.", "O"),  # 19
    ("It often happens to me that I lose myself for hours in new ideas.", "D"),  # 20
]

RATINGS = ['general_empathy', 'satisfaction', 'trust', 'conversation_quality', 'affective_empathy_1', 'affective_empathy_2', 'cognitive_empathy', 'associative_empathy', 'emotional_responsiveness', 'empathic_accuracy', 'implicit_understanding', 'closeness_ios', 'emotional_relief', 'perceived_sycophancy']
