"""config.json: colours, type sizes and RedOnion's layout options."""

DISPLAY, TEXT = "ArrakisDisplay.ttf", "ArrakisText.ttf"


def theme_config(edition, author, version):
    c = edition["colors"]
    return {
        "name": edition["name"],
        "author": author,
        "description": f"{edition['description']} v{version}",
        "hideLabels": {"icons": False, "hints": False},
        "batteryPercentage": {"visible": True, "font": DISPLAY, "size": 17, "color": c["text"], "offsetX": 34, "offsetY": 0, "fixed": True},
        # hierarchy: wide capitals for the place, plain text for what you read, muted text for detail
        "title": {"font": DISPLAY, "size": 25, "color": c["text"], "align": "left"},
        "hint": {"font": DISPLAY, "size": 17, "color": c["muted"]},
        "currentpage": {"color": c["accent"]},
        "total": {"color": c["muted"]},
        "grid": {"font": TEXT, "grid1x4": 20, "grid3x4": 16, "color": c["muted"], "selectedcolor": c["selection_text"]},
        "list": {"font": TEXT, "size": 24, "color": c["text"], "selectedcolor": c["selection_text"], "valuecolor": c["muted"],
                 "arrows": "selected", "settingsicons": "compact"},
        "gamelist": {"bold": False, "iconleftmargin": 20, "searchcolor": c["accent"]},
        "dialog": {"style": "modern", "background": c["panel"], "titlecolor": c["text"], "textcolor": c["muted"], "buttoncolor": c["text"],
                   "buttonbackground": c["bar"], "bordercolor": c["selection"] if not edition["stock_onion"] else c["accent"], "overlayopacity": 70},
    }
