#!/usr/bin/env python3
"""
16-bit shaded pixel art sprite generator for the Pokemon Ubuntu Theme.
Uses multi-tone highlights, midtones, and shadows for authentic GBA/DS-era sprites.
"""

from gi.repository import GdkPixbuf

# 16-bit Palette (multi-tone shading)
PALETTE = {
    ".": (0, 0, 0, 0),          # Transparent
    "K": (20, 22, 34, 255),     # Dark outline
    # Reds (Pokeball / Porygon / Sunny)
    "r": (160, 28, 36, 255),    # Red shadow
    "R": (224, 52, 56, 255),    # Red mid
    "h": (252, 128, 120, 255),  # Red highlight
    # Whites & Grays
    "g": (172, 182, 200, 255),  # White shadow
    "W": (244, 246, 250, 255),  # White
    "S": (72, 80, 102, 255),    # Slate dark
    # Yellows / Golds (Pikachu / Solrock / Lunatone)
    "o": (196, 128, 24, 255),   # Gold shadow
    "Y": (248, 208, 48, 255),   # Gold mid
    "y": (255, 242, 148, 255),  # Gold highlight
    # Oranges (Solrock)
    "O": (236, 118, 36, 255),   # Orange mid
    # Pinks (Jigglypuff / Porygon)
    "p": (212, 124, 152, 255),  # Pink shadow
    "P": (248, 176, 198, 255),  # Pink mid
    "q": (255, 218, 232, 255),  # Pink highlight
    # Cyans / Blues (Porygon / Castform Rainy / Eyes)
    "c": (36, 132, 188, 255),   # Cyan shadow
    "C": (68, 196, 244, 255),   # Cyan mid
    "l": (168, 236, 255, 255),  # Cyan highlight
    "B": (44, 72, 138, 255),    # Deep blue
    # Greens
    "G": (72, 196, 108, 255),   # Emerald
}

POKEBALL_16 = [
    ".....KKKKKK.....",
    "...KKhRRRRRKK...",
    "..KhRRRRRRRRRK..",
    ".KhRRWWRRRRRRRK.",
    ".KRRWWWWRRRRRrK.",
    "KRRRRRRRRRRRrrRK",
    "KRRRRRRRRRrrrrRK",
    "KKKKKKSSSSKKKKKK",
    "KKKKKSWSSWSKKKKK",
    "KWWWWKWWWWKWWWWK",
    "KWWWWKKKKKKWWWWK",
    ".KWWWWWWWWWWggK.",
    ".KWWWWWWWWggggK.",
    "..KWWWWWWggggK..",
    "...KKggggggKK...",
    ".....KKKKKK.....",
]

SOLROCK_16 = [
    ".......KK.......",
    "..KK..KOYK..KK..",
    "..KYK.KYYK.KYK..",
    "...KKKOOOOOKKK..",
    ".KKOOyYYYYYYOKK.",
    "KOOOyYYKYYKYYOOK",
    "KOOYYYKYYYKYYOOK",
    ".KOOYYYYYYYYOOK.",
    "KOOYYKYOOYKYOOOK",
    "KOOOYKOOOOYKOOOK",
    ".KKOOOOOOOOOOKK.",
    "...KKKOOOOOKKK..",
    "..KYK.KYYK.KYK..",
    "..KK..KOYK..KK..",
    ".......KK.......",
    "................",
]

LUNATONE_16 = [
    "......KKKK......",
    "....KKyYYYKK....",
    "...KyYYYYYYoK...",
    "..KyYYYKKKooK...",
    ".KyYYYK...KK....",
    ".KYYYK..........",
    "KYYRYK..........",
    "KYYYYK..........",
    "KYYYYK..........",
    ".KYYYK..........",
    ".KYYYoK...KK....",
    "..KoooYKKKooK...",
    "...KoooooooK....",
    "....KKooooKK....",
    "......KKKK......",
    "................",
]

JIGGLYPUFF_16 = [
    "..KK........KK..",
    ".KPpK..KK..KpPK.",
    ".KPPKKqPPqKKPPK.",
    "..KPPqPPPPqPPK..",
    ".KqPPPPPPPPPPpK.",
    "KqPPKCKPPKCKPPpK",
    "KPPPKlKPPKlKPPpK",
    "KPPPPPPPPPPPPppK",
    "KPPPPPKKKKPPPppK",
    "KPPPPPKrrKPPPppK",
    ".KPPPPKKKKPPppK.",
    ".KPPPPPPPPpppK..",
    "..KKpPPPPppKK...",
    "...KPK....KPK...",
    "...KK......KK...",
    "................",
]

JIGGLYPUFF_SING_16 = [
    "..KK........KK..",
    ".KPpK..KK..KpPK.",
    ".KPPKKqPPqKKPPK.",
    "..KPPqPPPPqPPK..",
    ".KqPPPPPPPPPPpK.",
    "KqPPKKKPPKKKPPpK",
    "KPPPPPPPPPPPPPpK",
    "KPPPPPKKKKPPPppK",
    "KPPPPPKrrKPPPppK",
    "KPPPPPKrrKPPPppK",
    ".KPPPPKKKKPPppK.",
    ".KPPPKSSSKpppK..",
    "..KKpKWWWKpKK...",
    "...KPK.K.KPK....",
    "...KK..K..KK....",
    "................",
]

PORYGON_16 = [
    "......KKKK......",
    ".....KCCCCK.....",
    "....KCllllCK....",
    "...KCCKWWKCCK...",
    "..KRRRRKWWKRRK..",
    ".KRRRRRRRRRRrK..",
    "KRRRRRRRRRRRrrK.",
    ".KKKKKRRRRKKKK..",
    "...KKCCCCCCKK...",
    "..KCllCCCCccCK..",
    ".KCCllCCCCcccCK.",
    ".KCCCCCCCCcccCK.",
    "..KKCCCCCCCCKK..",
    "...KRRK..KRRK...",
    "..KrrK....KrrK..",
    "..KKK......KKK..",
]

PIKACHU_16 = [
    ".KK..........KK.",
    ".KYK........KYK.",
    ".KyYK......KyYK.",
    "..KyYKKKKKKyYK..",
    "..KyyyyyyyyYYK..",
    ".KyyKyyyyyyKYYK.",
    ".KyRyyyyyyyyRYK.",
    "..KyyyyyyyyYYK..",
    "...KKyyyyYYKK...",
    "..KyyyyYYYYYYK..",
    ".KyyyyYYYYYYoK..",
    ".KyyYYYYYYYYoK.K",
    "..KKYYYYYYooKKYK",
    "...KYYKKYYKKoYK.",
    "...KKK..KKKKKK..",
    "................",
]

CASTFORM_NORMAL_16 = [
    "......KKKK......",
    ".....KWWWWK.....",
    "....KWWggWWK....",
    "...KWWWWWWWWK...",
    "..KWWKWWWWKWWK..",
    "..KWWKWWWWKWWK..",
    "...KWWWWWWWWK...",
    "....KKWWWWKK....",
    "...KWWggggWWK...",
    "..KWWggggggWWK..",
    "...KKggggggKK...",
    ".....KKKKKK.....",
    "................",
    "................",
    "................",
    "................",
]

CASTFORM_SUNNY_16 = [
    "..Y..........Y..",
    "...Y..KKKK..Y...",
    "....KKhRRRKK....",
    "..YKhRRRRRRRYK..",
    "...KRKRRRRKRK...",
    "..KhRRRRRRRRrK..",
    "Y.KRRRRRRRRRrK.Y",
    "...KRRRRRRRrrK..",
    "....KKrrrrKK....",
    "...KyyYYYYyyK...",
    "..Y.KKYYYYKK.Y..",
    "......KKKK......",
    "................",
    "................",
    "................",
    "................",
]

CASTFORM_RAINY_16 = [
    "......KKKK......",
    ".....KllllK.....",
    "....KlCCCCCK....",
    "...KCCCCCCCCK...",
    "..KCCKWWWWKCCK..",
    "..KCCCCCCCCccK..",
    "...KCCCCCCccK...",
    "....KKccccKK....",
    "...KBBBBBBBBK...",
    "..KBBBBBBBBBBK..",
    "...KKBBBBBBKK...",
    ".....KKKKKK.....",
    "..C..........C..",
    ".......C........",
    "................",
    "................",
]

CASTFORM_SNOWY_16 = [
    ".....KKKKKK.....",
    "...KKWWWWWWKK...",
    "..KWWllCCllWWK..",
    ".KWWCCCCCCCCWWK.",
    ".KWCWKWWWWKWCWK.",
    ".KWCCCCCCCCccWK.",
    "..KCCCCCCCCccK..",
    "...KKccccccKK...",
    "..KWWWWggggWWK..",
    "...KKggggggKK...",
    ".....KKKKKK.....",
    "..W..........W..",
    ".......W........",
    "................",
    "................",
    "................",
]


def grid_to_pixbuf(grid, scale=3):
    h = len(grid)
    w = len(grid[0])
    pixels = bytearray()
    for row in grid:
        for ch in row:
            r, g, b, a = PALETTE.get(ch, (0, 0, 0, 0))
            pixels.extend([r, g, b, a])

    pb = GdkPixbuf.Pixbuf.new_from_data(
        bytes(pixels),
        GdkPixbuf.Colorspace.RGB,
        True,
        8,
        w,
        h,
        w * 4,
    )
    if scale > 1:
        pb = pb.scale_simple(w * scale, h * scale, GdkPixbuf.InterpType.NEAREST)
    return pb
