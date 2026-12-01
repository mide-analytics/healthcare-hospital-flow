"""NHS identity colour system (verified against england.nhs.uk/nhsidentity/identity-guidelines/colours, 1 Dec 2026).
Single source of truth for Power BI (theme, report, measures), Tableau, the page backgrounds and the EDA figures.
NHS Blue and white dominate; greens support; warm yellow / orange / red are highlights and are used only for
RAG status against a target (red = breach)."""
NHS_BLUE = "#005EB8"        # primary series, nav rail, headline numbers
NHS_DARK_BLUE = "#003087"   # titles, banner gradient, KPI values
NHS_BRIGHT_BLUE = "#0072CE"
NHS_LIGHT_BLUE = "#41B6E6"  # series 2
NHS_AQUA_BLUE = "#00A9CE"   # series 3
NHS_AQUA_GREEN = "#00A499"  # series 4
NHS_GREEN = "#009639"       # RAG green (on / better than target)
NHS_WARM_YELLOW = "#FFB81C" # RAG amber (within tolerance)
NHS_ORANGE = "#ED8B00"      # RAG amber-dark / watch
NHS_RED = "#DA291C"         # RAG red - breaches only
NHS_DARK_GREY = "#425563"   # secondary text
NHS_MID_GREY = "#768692"    # axis text, non-highlighted bars
NHS_PALE_GREY = "#E8EDEE"   # page background
WHITE = "#FFFFFF"
TEXT = "#212B32"            # body text (NHS service manual text colour)
BORDER = "#D8DDE0"          # card borders / gridlines (NHS service-manual border grey)
GRID = "#E8EDEE"
GREY_BAR = "#AEB7BD"        # non-highlighted bars (tint of NHS Mid Grey)
TINT_BLUE = "#E6EFF8"       # 10% NHS Blue tint (table bands, icon circles)
TINT_LIGHT_BLUE = "#D9F0FA" # 20% NHS Light Blue tint
RADIUS = 12
FONT = "Segoe UI"           # Frutiger is the NHS typeface; Segoe UI / Arial are the agreed digital fall-backs

CATEGORICAL = [NHS_BLUE, NHS_LIGHT_BLUE, NHS_AQUA_GREEN, NHS_DARK_BLUE, NHS_AQUA_BLUE, NHS_MID_GREY, NHS_BRIGHT_BLUE,
               NHS_DARK_GREY, GREY_BAR, TINT_LIGHT_BLUE]
SEQ_BLUE = [TINT_BLUE, NHS_LIGHT_BLUE, NHS_DARK_BLUE]
RAG = {"green": NHS_GREEN, "amber": NHS_WARM_YELLOW, "red": NHS_RED}
