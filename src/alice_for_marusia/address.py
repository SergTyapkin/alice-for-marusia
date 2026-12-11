"""Russian IPv4 pronunciation, including offline speech building blocks."""

UNITS = "ноль один два три четыре пять шесть семь восемь девять десять одиннадцать двенадцать тринадцать четырнадцать пятнадцать шестнадцать семнадцать восемнадцать девятнадцать".split()
TENS = [
    "",
    "",
    "двадцать",
    "тридцать",
    "сорок",
    "пятьдесят",
    "шестьдесят",
    "семьдесят",
    "восемьдесят",
    "девяносто",
]
HUNDREDS = [
    "",
    "сто",
    "двести",
    "триста",
    "четыреста",
    "пятьсот",
    "шестьсот",
    "семьсот",
    "восемьсот",
    "девятьсот",
]


def number_words(value):
    value = int(value)
    if not 0 <= value <= 999:
        raise ValueError("Unsupported address number")
    words = [HUNDREDS[value // 100]] if value >= 100 else []
    rest = value % 100
    if rest >= 20:
        words.append(TENS[rest // 10])
        rest %= 10
    if rest or not words:
        words.append(UNITS[rest])
    return words


# Small reusable vocabulary instead of 256 separate octet recordings.
NUMBER_PROMPTS = {
    f"number-{n}": " ".join(number_words(n))
    for n in [*range(20), *range(20, 100, 10), *range(100, 1000, 100)]
}


def address_parts(address):
    host, separator, port = address.partition(":")
    octets = host.split(".")
    if len(octets) != 4 or any(not p.isdecimal() or int(p) > 255 for p in octets):
        raise ValueError("Expected IPv4 address")
    parts = []
    for index, octet in enumerate(octets):
        if index:
            parts.append(("digit-dot", "точка"))
        for word in number_words(octet):
            key = next(k for k, text in NUMBER_PROMPTS.items() if text == word)
            parts.append((key, word))
    if separator:
        parts.append(("digit-colon", "двоеточие"))
        for word in number_words(port):
            key = next(k for k, text in NUMBER_PROMPTS.items() if text == word)
            parts.append((key, word))
    return parts


def address_text(address):
    return " ".join(word for _, word in address_parts(address))
