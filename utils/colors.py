# utils/colors.py

BG = (10, 10, 10) # #0A0A0A
GROUND = (26, 26, 26) # #1A1A1A
GROUND_EDGE = (42, 42, 42) # #2A2A2A
PANEL_BG = (17, 17, 17) # #111111
PANEL_BORDER = (34, 34, 34) # #222222
HUD_TEXT = (170, 170, 170) # #AAAAAA
HUD_ACCENT = (0, 229, 160) # #00E5A0

SPECIES_COLORS = [
    (0, 229, 160),    #00E5A0
    (123, 97, 255),   #7B61FF
    (255, 107, 107),  #FF6B6B
    (255, 217, 61),   #FFD93D
    (78, 205, 196),   #4ECDC4
    (255, 140, 200),  #FF8CC8
    (168, 230, 207),  #A8E6CF
    (255, 154, 60)    #FF9A3C
]

def get_species_color(species_id):
    return SPECIES_COLORS[species_id % len(SPECIES_COLORS)]

INPUT_NODE = (55, 138, 221)   # #378ADD
HIDDEN_NODE = (127, 119, 221) # #7F77DD
OUTPUT_NODE = (239, 159, 39)  # #EF9F27

WEIGHT_POS = (0, 229, 160)    # #00E5A0
WEIGHT_NEG = (255, 71, 87)    # #FF4757
