# -*- coding: utf-8 -*-

"""
===========================================================
        GENERATEUR DE RAPPORT DE PROJET UNIVERSITAIRE

        BOUSSEKAR Abderrahmane
        Groupe 02

        Université Yahia Farès de Médéa
        Module : Systèmes d'exploitation

Installation :
    python -m pip install reportlab

Exécution :
    python generate_report.py
===========================================================
"""

from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import cm
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Paragraph, Table, TableStyle


# =========================================================
# 1. CONFIGURATION GENERALE
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

OUTPUT_FILE = BASE_DIR / "Rapport_BOUSSEKAR_Abderrahmane_G02.pdf"

STUDENT = "BOUSSEKAR Abderrahmane"
GROUP = "02"

UNIVERSITY = "UNIVERSITÉ YAHIA FARÈS DE MÉDÉA"
FACULTY = "Faculté des Sciences"
DEPARTMENT = "Département d'Informatique"

SPECIALITY = "Systèmes Informatiques"
MODULE = "Systèmes d'exploitation"

# Modifier si nécessaire.
ACADEMIC_YEAR = "2026 / 2027"

# Laisser vide si le nom de l'enseignant n'est pas connu.
TEACHER = ""

LOGO = BASE_DIR / "logo.png"

WIDTH, HEIGHT = A4

LEFT = 3 * cm
RIGHT = 2.5 * cm
TOP = 2.5 * cm
BOTTOM = 2.5 * cm

CONTENT_WIDTH = WIDTH - LEFT - RIGHT

FONT = "Times-Roman"
BOLD = "Times-Bold"
ITALIC = "Times-Italic"
CODE_FONT = "Courier"


# =========================================================
# 2. STYLES
# =========================================================

BODY_STYLE = ParagraphStyle(
    "Body",
    fontName=FONT,
    fontSize=12,
    leading=18,
    alignment=TA_JUSTIFY,
    firstLineIndent=20,
    spaceAfter=8,
    textColor=colors.black,
)

LIST_STYLE = ParagraphStyle(
    "List",
    fontName=FONT,
    fontSize=12,
    leading=17,
    leftIndent=18,
    firstLineIndent=-10,
    alignment=TA_JUSTIFY,
)

HEADING_STYLE = ParagraphStyle(
    "Heading",
    fontName=BOLD,
    fontSize=14,
    leading=19,
    textColor=colors.black,
)

SUBHEADING_STYLE = ParagraphStyle(
    "Subheading",
    fontName=BOLD,
    fontSize=12,
    leading=17,
    textColor=colors.black,
)

CAPTION_STYLE = ParagraphStyle(
    "Caption",
    fontName=ITALIC,
    fontSize=10.5,
    leading=14,
    alignment=TA_CENTER,
)

CELL_STYLE = ParagraphStyle(
    "Cell",
    fontName=FONT,
    fontSize=10.5,
    leading=14,
)

CELL_HEADER_STYLE = ParagraphStyle(
    "CellHeader",
    fontName=BOLD,
    fontSize=10.5,
    leading=14,
)


# =========================================================
# 3. CREATION DU DOCUMENT
# =========================================================

class Report:

    def __init__(self, filename):

        self.filename = filename

        self.pdf = canvas.Canvas(
            str(filename),
            pagesize=A4
        )

        self.pdf.setTitle(
            "Simulation du problème Producteur-Consommateur"
        )

        self.pdf.setAuthor(STUDENT)

        self.pdf.setSubject(
            "Rapport de projet - Systèmes d'exploitation"
        )

        self.page_number = 0
        self.current_header = ""
        self.y = HEIGHT - TOP

        self.toc = []
        self.figures = []
        self.tables = []

        self.figure_number = 0
        self.table_number = 0

        self.started = False

    # -----------------------------------------------------
    # Gestion des pages
    # -----------------------------------------------------

    def new_page(self, header=None, chapter=False):

        if self.started:
            self.pdf.showPage()

        self.started = True
        self.page_number += 1

        if header is not None:
            self.current_header = header

        self.y = HEIGHT - TOP

        if not chapter:

            self.pdf.setFont(ITALIC, 10)

            self.pdf.setFillColor(
                colors.HexColor("#555555")
            )

            self.pdf.drawRightString(
                WIDTH - RIGHT,
                HEIGHT - 42,
                self.current_header
            )

            self.pdf.setLineWidth(0.5)

            self.pdf.line(
                LEFT,
                HEIGHT - 49,
                WIDTH - RIGHT,
                HEIGHT - 49
            )

        self.pdf.setFillColor(colors.black)

        self.pdf.setLineWidth(0.5)

        self.pdf.line(
            LEFT,
            49,
            WIDTH - RIGHT,
            49
        )

        self.pdf.setFont(ITALIC, 9)

        self.pdf.drawString(
            LEFT,
            34,
            STUDENT + " - Groupe " + GROUP
        )

        self.pdf.setFont(FONT, 10)

        self.pdf.drawRightString(
            WIDTH - RIGHT,
            34,
            str(self.page_number)
        )

    def ensure_space(self, needed):

        if self.y - needed < BOTTOM:
            self.new_page()

    def space(self, value=10):

        self.y -= value

    # -----------------------------------------------------
    # Paragraphes
    # -----------------------------------------------------

    def paragraph(self, text):

        p = Paragraph(
            escape(text),
            BODY_STYLE
        )

        _, height = p.wrap(
            CONTENT_WIDTH,
            HEIGHT
        )

        self.ensure_space(height + 10)

        p.drawOn(
            self.pdf,
            LEFT,
            self.y - height
        )

        self.y -= height + 10

    def bullet(self, text):

        p = Paragraph(
            "- " + escape(text),
            LIST_STYLE
        )

        _, height = p.wrap(
            CONTENT_WIDTH - 8,
            HEIGHT
        )

        self.ensure_space(height + 5)

        p.drawOn(
            self.pdf,
            LEFT + 8,
            self.y - height
        )

        self.y -= height + 5

    def bullets(self, items):

        for item in items:
            self.bullet(item)

        self.space(7)

    # -----------------------------------------------------
    # Titres
    # -----------------------------------------------------

    def heading(self, text, toc=True):

        p = Paragraph(
            escape(text),
            HEADING_STYLE
        )

        _, height = p.wrap(
            CONTENT_WIDTH,
            HEIGHT
        )

        self.ensure_space(height + 62)

        self.y -= 6

        if toc:
            self.toc.append(
                (1, text, self.page_number)
            )

        p.drawOn(
            self.pdf,
            LEFT,
            self.y - height
        )

        self.y -= height + 9

    def subheading(self, text, toc=True):

        p = Paragraph(
            escape(text),
            SUBHEADING_STYLE
        )

        _, height = p.wrap(
            CONTENT_WIDTH,
            HEIGHT
        )

        self.ensure_space(height + 55)

        self.y -= 5

        if toc:
            self.toc.append(
                (2, text, self.page_number)
            )

        p.drawOn(
            self.pdf,
            LEFT,
            self.y - height
        )

        self.y -= height + 8

    def chapter(self, number, title):

        heading = f"Chapitre {number} : {title}"

        self.new_page(
            header=heading,
            chapter=True
        )

        self.toc.append(
            (0, heading, self.page_number)
        )

        self.pdf.setFont(BOLD, 19)

        self.pdf.drawString(
            LEFT,
            HEIGHT / 2 + 35,
            heading
        )

        self.pdf.setLineWidth(1)

        self.pdf.line(
            LEFT - 15,
            HEIGHT / 2 + 10,
            WIDTH - RIGHT + 15,
            HEIGHT / 2 + 10
        )

        self.new_page(header=heading)

    def main_title(self, title):

        self.new_page(header=title)

        self.toc.append(
            (0, title, self.page_number)
        )

        self.pdf.setFont(BOLD, 18)

        self.pdf.drawCentredString(
            WIDTH / 2,
            self.y - 15,
            title
        )

        self.y -= 35

        self.pdf.setLineWidth(0.8)

        self.pdf.line(
            LEFT,
            self.y,
            WIDTH - RIGHT,
            self.y
        )

        self.y -= 25

    # -----------------------------------------------------
    # Tableaux
    # -----------------------------------------------------

    def table(self, data, caption=None, widths=None):

        formatted_data = []

        for i, row in enumerate(data):

            style = (
                CELL_HEADER_STYLE
                if i == 0
                else CELL_STYLE
            )

            formatted_data.append([
                Paragraph(escape(str(cell)), style)
                for cell in row
            ])

        if widths is None:
            widths = [
                CONTENT_WIDTH / len(data[0])
            ] * len(data[0])

        table = Table(
            formatted_data,
            colWidths=widths,
            repeatRows=1
        )

        table.setStyle(TableStyle([

            ("BACKGROUND", (0, 0), (-1, 0),
             colors.HexColor("#E7E7E7")),

            ("TEXTCOLOR", (0, 0), (-1, -1),
             colors.black),

            ("GRID", (0, 0), (-1, -1),
             0.5, colors.black),

            ("VALIGN", (0, 0), (-1, -1),
             "MIDDLE"),

            ("LEFTPADDING", (0, 0), (-1, -1), 7),

            ("RIGHTPADDING", (0, 0), (-1, -1), 7),

            ("TOPPADDING", (0, 0), (-1, -1), 6),

            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),

        ]))

        _, height = table.wrap(
            CONTENT_WIDTH,
            HEIGHT
        )

        self.ensure_space(height + 50)

        table.drawOn(
            self.pdf,
            LEFT,
            self.y - height
        )

        self.y -= height + 8

        if caption:

            self.table_number += 1

            label = (
                f"Tableau {self.table_number} : "
                f"{caption}"
            )

            self.tables.append(
                (label, self.page_number)
            )

            self.caption(label)

        self.space(7)

    # -----------------------------------------------------
    # Code source
    # -----------------------------------------------------

    def code(self, source):

        lines = source.strip("\n").split("\n")

        font_size = 9

        max_width = max(
            self.pdf.stringWidth(
                line,
                CODE_FONT,
                font_size
            )
            for line in lines
        )

        if max_width > CONTENT_WIDTH - 24:
            font_size *= (
                (CONTENT_WIDTH - 24) / max_width
            )

        line_height = max(11, font_size + 4)

        box_height = (
            len(lines) * line_height + 22
        )

        self.ensure_space(box_height + 18)

        self.pdf.setFillColor(
            colors.HexColor("#F5F5F5")
        )

        self.pdf.setStrokeColor(
            colors.HexColor("#888888")
        )

        self.pdf.setLineWidth(0.5)

        self.pdf.rect(
            LEFT,
            self.y - box_height,
            CONTENT_WIDTH,
            box_height,
            fill=1,
            stroke=1
        )

        self.pdf.setFillColor(colors.black)
        self.pdf.setStrokeColor(colors.black)

        self.pdf.setFont(
            CODE_FONT,
            font_size
        )

        text_y = self.y - 16

        for line in lines:

            self.pdf.drawString(
                LEFT + 12,
                text_y,
                line
            )

            text_y -= line_height

        self.y -= box_height + 15

    # -----------------------------------------------------
    # Figures et images
    # -----------------------------------------------------

    def caption(self, text):

        p = Paragraph(
            escape(text),
            CAPTION_STYLE
        )

        _, height = p.wrap(
            CONTENT_WIDTH,
            HEIGHT
        )

        self.ensure_space(height + 5)

        p.drawOn(
            self.pdf,
            LEFT,
            self.y - height
        )

        self.y -= height + 9

    def figure_caption(self, text):

        self.figure_number += 1

        label = (
            f"Figure {self.figure_number} : {text}"
        )

        self.figures.append(
            (label, self.page_number)
        )

        self.caption(label)

    def image(self, filename, caption):

        path = BASE_DIR / filename

        if not path.exists():
            return False

        try:

            img = ImageReader(str(path))
            iw, ih = img.getSize()

            ratio = min(
                CONTENT_WIDTH / iw,
                300 / ih
            )

            w = iw * ratio
            h = ih * ratio

            self.ensure_space(h + 45)

            x = LEFT + (CONTENT_WIDTH - w) / 2

            self.pdf.drawImage(
                img,
                x,
                self.y - h,
                width=w,
                height=h,
                preserveAspectRatio=True,
                mask="auto"
            )

            self.y -= h + 10

            self.figure_caption(caption)

            return True

        except Exception as exc:

            print(
                f"Image ignorée : {filename} ({exc})"
            )

            return False

    # -----------------------------------------------------
    # Outils de dessin
    # -----------------------------------------------------

    def box(self, x, y, w, h, text,
            fill="#F1F1F1", size=10):

        self.pdf.setFillColor(
            colors.HexColor(fill)
        )

        self.pdf.setStrokeColor(colors.black)

        self.pdf.setLineWidth(0.8)

        self.pdf.roundRect(
            x, y, w, h,
            5,
            fill=1,
            stroke=1
        )

        self.pdf.setFillColor(colors.black)

        self.pdf.setFont(BOLD, size)

        self.pdf.drawCentredString(
            x + w / 2,
            y + h / 2 - size / 3,
            text
        )

    def arrow(self, x1, y1, x2, y2):

        import math

        self.pdf.setStrokeColor(colors.black)

        self.pdf.setLineWidth(0.9)

        self.pdf.line(
            x1, y1,
            x2, y2
        )

        angle = math.atan2(
            y2 - y1,
            x2 - x1
        )

        for delta in (-0.45, 0.45):

            self.pdf.line(
                x2,
                y2,
                x2 - 7 * math.cos(angle + delta),
                y2 - 7 * math.sin(angle + delta)
            )

    # -----------------------------------------------------
    # Diagramme Producteur-Consommateur
    # -----------------------------------------------------

    def producer_diagram(self):

        self.ensure_space(245)

        x = LEFT
        y = self.y - 105
        c = self.pdf

        c.setFont(BOLD, 11)

        c.drawCentredString(
            x + 40,
            y + 83,
            "Producteurs"
        )

        c.drawCentredString(
            x + CONTENT_WIDTH / 2,
            y + 83,
            "Tampon partagé"
        )

        c.drawCentredString(
            x + CONTENT_WIDTH - 40,
            y + 83,
            "Consommateurs"
        )

        prod_y = [y + 40, y, y - 40]

        for i, py in enumerate(prod_y):

            self.box(
                x + 10,
                py,
                60,
                26,
                f"P{i + 1}",
                "#DCEEDB"
            )

            self.arrow(
                x + 70,
                py + 13,
                x + 138,
                y + 13
            )

        start = x + 140
        slot_width = (
            CONTENT_WIDTH - 280
        ) / 6

        for i in range(6):

            c.setFillColor(
                colors.HexColor(
                    "#DCE8F4"
                    if i < 3
                    else "#FFFFFF"
                )
            )

            c.rect(
                start + i * slot_width,
                y - 4,
                slot_width,
                35,
                fill=1,
                stroke=1
            )

            c.setFillColor(colors.black)

            if i < 3:

                c.setFont(BOLD, 10)

                c.drawCentredString(
                    start + (i + 0.5) * slot_width,
                    y + 10,
                    str(i + 1)
                )

        for i, cy in enumerate(
            [y + 22, y - 22]
        ):

            self.arrow(
                x + CONTENT_WIDTH - 140,
                y + 13,
                x + CONTENT_WIDTH - 70,
                cy + 13
            )

            self.box(
                x + CONTENT_WIDTH - 70,
                cy,
                60,
                26,
                f"C{i + 1}",
                "#FFF0BC"
            )

        self.box(
            x + CONTENT_WIDTH / 2 - 120,
            y - 81,
            70,
            24,
            "mutex"
        )

        self.box(
            x + CONTENT_WIDTH / 2 - 35,
            y - 81,
            70,
            24,
            "empty"
        )

        self.box(
            x + CONTENT_WIDTH / 2 + 50,
            y - 81,
            70,
            24,
            "full"
        )

        self.y -= 204

        self.figure_caption(
            "Principe du problème Producteur-Consommateur."
        )

    # -----------------------------------------------------
    # Diagramme d'architecture
    # -----------------------------------------------------

    def architecture_diagram(self):

        self.ensure_space(345)

        cx = LEFT + CONTENT_WIDTH / 2
        y = self.y - 35

        self.box(
            cx - 70, y,
            140, 32,
            "Utilisateur"
        )

        self.arrow(
            cx, y,
            cx, y - 27
        )

        self.box(
            cx - 70, y - 60,
            140, 32,
            "main.py"
        )

        self.arrow(
            cx, y - 60,
            cx, y - 87
        )

        self.box(
            cx - 70, y - 120,
            140, 32,
            "gui.py",
            "#E3EAF3"
        )

        self.arrow(
            cx - 35, y - 120,
            cx - 110, y - 165
        )

        self.arrow(
            cx + 35, y - 120,
            cx + 110, y - 165
        )

        self.box(
            cx - 185, y - 200,
            150, 35,
            "simulation.py",
            "#E0EEDF"
        )

        self.box(
            cx + 35, y - 200,
            150, 35,
            "chatbot.py",
            "#F6E9CD"
        )

        self.box(
            cx - 70, y - 265,
            140, 32,
            "test_core.py"
        )

        self.arrow(
            cx - 45, y - 233,
            cx - 110, y - 200
        )

        self.arrow(
            cx + 45, y - 233,
            cx + 110, y - 200
        )

        self.y -= 315

        self.figure_caption(
            "Architecture générale de l'application."
        )

    # -----------------------------------------------------
    # Diagramme de classes simplifié
    # -----------------------------------------------------

    def class_diagram(self):

        self.ensure_space(340)

        cx = LEFT + CONTENT_WIDTH / 2
        y = self.y - 35

        self.box(
            cx - 65,
            y,
            130,
            30,
            "App",
            "#E6E6E6"
        )

        self.arrow(
            cx - 25, y,
            cx - 108, y - 49
        )

        self.arrow(
            cx + 25, y,
            cx + 108, y - 49
        )

        self.box(
            cx - 195,
            y - 85,
            170,
            36,
            "Simulation"
        )

        self.box(
            cx + 25,
            y - 85,
            170,
            36,
            "LocalAssistant"
        )

        boxes = [
            (LEFT, "Process"),
            (LEFT + 112, "Semaphore"),
            (LEFT + 224, "KnowledgeBase"),
            (LEFT + 336, "CommandParser")
        ]

        for index, (bx, label) in enumerate(boxes):

            self.box(
                bx,
                y - 175,
                98,
                34,
                label,
                "#F3F3F3",
                9
            )

            source_x = (
                cx - 110
                if index < 2
                else cx + 110
            )

            self.arrow(
                source_x,
                y - 85,
                bx + 49,
                y - 141
            )

        self.box(
            LEFT,
            y - 250,
            98,
            32,
            "Item"
        )

        self.arrow(
            LEFT + 49,
            y - 175,
            LEFT + 49,
            y - 218
        )

        self.y -= 300

        self.figure_caption(
            "Diagramme simplifié des principales classes."
        )

    # -----------------------------------------------------
    # Diagramme du tampon circulaire
    # -----------------------------------------------------

    def buffer_diagram(self):

        self.ensure_space(200)

        c = self.pdf

        start = LEFT + 35
        y = self.y - 92

        slot = (CONTENT_WIDTH - 70) / 6

        for i in range(6):

            x = start + i * slot

            c.setFillColor(
                colors.HexColor(
                    "#E2EAF4"
                    if i < 3
                    else "#FFFFFF"
                )
            )

            c.rect(
                x, y,
                slot, 45,
                fill=1,
                stroke=1
            )

            c.setFillColor(colors.black)

            c.setFont(FONT, 10)

            c.drawCentredString(
                x + slot / 2,
                y + 54,
                str(i)
            )

            if i < 3:

                c.setFont(BOLD, 13)

                c.drawCentredString(
                    x + slot / 2,
                    y + 17,
                    str(i + 1)
                )

        self.arrow(
            start + slot / 2,
            y - 30,
            start + slot / 2,
            y
        )

        self.arrow(
            start + 3.5 * slot,
            y - 30,
            start + 3.5 * slot,
            y
        )

        c.setFont(BOLD, 11)

        c.drawCentredString(
            start + slot / 2,
            y - 43,
            "out"
        )

        c.drawCentredString(
            start + 3.5 * slot,
            y - 43,
            "in"
        )

        self.y -= 155

        self.figure_caption(
            "Tampon circulaire de six cases contenant trois éléments."
        )

    # -----------------------------------------------------
    # Sauvegarde
    # -----------------------------------------------------

    def save(self):

        self.pdf.save()


# =========================================================
# 4. CONTENU DU RAPPORT
# =========================================================

def write_report(r):

    # =====================================================
    # INTRODUCTION GENERALE
    # =====================================================

    r.main_title("Introduction générale")

    r.paragraph(
        "Les systèmes d'exploitation jouent un rôle important "
        "dans le fonctionnement d'un ordinateur. Ils permettent "
        "de gérer les ressources matérielles et logicielles, "
        "ainsi que l'exécution des différents processus."
    )

    r.paragraph(
        "Lorsque plusieurs processus s'exécutent de manière "
        "concurrente, ils peuvent avoir besoin d'accéder à une "
        "même ressource. Si ces accès ne sont pas correctement "
        "organisés, plusieurs problèmes peuvent apparaître, "
        "comme la perte de données ou le blocage des processus."
    )

    r.paragraph(
        "Dans le cadre du module de systèmes d'exploitation, "
        "nous avons étudié plusieurs mécanismes permettant de "
        "résoudre ces problèmes, notamment les sémaphores, "
        "l'exclusion mutuelle et les sections critiques."
    )

    r.paragraph(
        "Cependant, il n'est pas toujours facile de comprendre "
        "le fonctionnement de ces mécanismes uniquement à "
        "partir des algorithmes présentés pendant les cours."
    )

    r.paragraph(
        "C'est dans ce contexte que s'inscrit notre projet. "
        "Il consiste à réaliser une application interactive "
        "qui permet de visualiser le problème classique du "
        "Producteur-Consommateur en utilisant les sémaphores."
    )

    r.paragraph(
        "L'application permet de suivre les différentes étapes "
        "de la simulation, de modifier le nombre de producteurs "
        "et de consommateurs, de changer leurs vitesses et "
        "d'observer les valeurs des sémaphores."
    )

    r.paragraph(
        "Nous avons également intégré un assistant "
        "conversationnel qui permet de poser des questions "
        "sur la synchronisation et de contrôler l'application "
        "à l'aide de commandes en langage naturel."
    )

    r.paragraph(
        "Pour réaliser cette application, nous avons utilisé "
        "le langage Python et la bibliothèque Tkinter pour "
        "la création de l'interface graphique."
    )

    r.paragraph(
        "Ce rapport est organisé en trois chapitres. Le premier "
        "présente les notions théoriques nécessaires. Le "
        "deuxième est consacré à l'analyse et à la conception. "
        "Enfin, le troisième chapitre présente la réalisation "
        "de l'application et les tests prévus."
    )

    # =====================================================
    # CHAPITRE I
    # =====================================================

    r.chapter("I", "Étude de l'existant")

    r.heading("1.1 Introduction")

    r.paragraph(
        "Avant de commencer la réalisation de notre application, "
        "il est nécessaire de présenter les différentes notions "
        "liées à la synchronisation des processus."
    )

    r.paragraph(
        "Dans ce chapitre, nous allons expliquer les problèmes "
        "qui peuvent apparaître lors de l'accès à une ressource "
        "partagée, ainsi que les mécanismes permettant de "
        "les résoudre."
    )

    r.heading("1.2 Les systèmes d'exploitation")

    r.paragraph(
        "Un système d'exploitation est un ensemble de programmes "
        "qui permet de gérer les ressources d'un ordinateur et "
        "d'assurer la communication entre les applications et "
        "le matériel."
    )

    r.paragraph(
        "Parmi les principales fonctions d'un système "
        "d'exploitation, nous pouvons citer :"
    )

    r.bullets([
        "La gestion des processus.",
        "La gestion de la mémoire.",
        "La gestion des fichiers.",
        "La gestion des périphériques.",
        "La gestion des ressources partagées.",
        "La synchronisation des processus."
    ])

    r.heading("1.3 Les processus et les threads")

    r.paragraph(
        "Un processus est un programme en cours d'exécution. "
        "Il possède un ensemble de ressources nécessaires à "
        "son fonctionnement, notamment un espace mémoire et "
        "un contexte d'exécution."
    )

    r.paragraph(
        "Un thread représente une unité d'exécution à "
        "l'intérieur d'un processus. Plusieurs threads peuvent "
        "partager certaines ressources appartenant au même "
        "processus."
    )

    r.paragraph(
        "Dans notre application, les producteurs et les "
        "consommateurs sont représentés par des processus "
        "simulés. Chaque processus possède un nom, une vitesse, "
        "un état et une activité."
    )

    r.subheading("1.3.1 Les états des processus")

    r.paragraph(
        "Pendant son exécution, un processus peut passer par "
        "plusieurs états. Notre simulateur utilise trois états "
        "principaux et une indication supplémentaire pour "
        "représenter la possession du mutex."
    )

    r.table(
        [
            ["État", "Couleur", "Signification"],
            ["Running", "Vert",
             "Le processus a exécuté une instruction."],
            ["Ready", "Gris",
             "Le processus est prêt à être exécuté."],
            ["Blocked", "Jaune",
             "Le processus attend un sémaphore."],
            ["Section critique", "Bordure rouge",
             "Le processus possède le mutex."]
        ],
        "Représentation des états des processus.",
        [105, 100, CONTENT_WIDTH - 205]
    )

    r.heading("1.4 La programmation concurrente")

    r.paragraph(
        "La programmation concurrente consiste à organiser "
        "plusieurs tâches dont les exécutions peuvent se "
        "chevaucher dans le temps."
    )

    r.paragraph(
        "Cette méthode permet de mieux organiser l'utilisation "
        "des ressources disponibles. Cependant, lorsque "
        "plusieurs tâches utilisent les mêmes données, des "
        "problèmes de synchronisation peuvent apparaître."
    )

    r.paragraph(
        "Dans notre simulateur, l'ordre d'exécution des "
        "processus est modifié aléatoirement à chaque unité "
        "de temps. Cela permet de représenter différents "
        "entrelacements d'instructions."
    )

    r.heading("1.5 Les problèmes de synchronisation")

    r.subheading("1.5.1 Les ressources partagées")

    r.paragraph(
        "Une ressource partagée est une ressource pouvant "
        "être utilisée par plusieurs processus. Il peut "
        "s'agir d'un fichier, d'une imprimante, d'une variable "
        "ou d'une zone mémoire."
    )

    r.paragraph(
        "Dans notre projet, la principale ressource partagée "
        "est le tampon dans lequel les producteurs déposent "
        "les éléments et les consommateurs les récupèrent."
    )

    r.subheading("1.5.2 La section critique")

    r.paragraph(
        "Une section critique est une partie d'un programme "
        "dans laquelle un processus accède à une ressource "
        "partagée qui nécessite une protection."
    )

    r.paragraph(
        "Dans notre application, l'insertion et le retrait "
        "d'un élément sont réalisés dans une section critique "
        "protégée par le mutex."
    )

    r.code("""
Début

    Section d'entrée
        Wait(mutex)

    Section critique
        Accès à la ressource partagée

    Section de sortie
        Signal(mutex)

    Section restante

Fin
""")

    r.paragraph(
        "Une solution correcte au problème de la section "
        "critique doit prendre en considération l'exclusion "
        "mutuelle, la progression et l'attente bornée."
    )

    r.subheading("1.5.3 Les conditions de compétition")

    r.paragraph(
        "Une condition de compétition, appelée également "
        "Race Condition, apparaît lorsque le résultat dépend "
        "de l'ordre d'exécution de plusieurs processus."
    )

    r.paragraph(
        "Prenons l'exemple de deux producteurs qui souhaitent "
        "déposer un élément dans la même case du tampon. Si "
        "les deux producteurs lisent le même indice avant sa "
        "modification, ils peuvent écrire dans la même case."
    )

    r.paragraph(
        "Dans ce cas, l'un des éléments risque d'être perdu. "
        "Pour éviter ce problème, nous utilisons un sémaphore "
        "binaire appelé mutex."
    )

    r.subheading("1.5.4 L'exclusion mutuelle")

    r.paragraph(
        "L'exclusion mutuelle est un mécanisme permettant de "
        "garantir qu'un seul processus à la fois accède à une "
        "section critique donnée."
    )

    r.paragraph(
        "Lorsqu'un producteur ou un consommateur possède le "
        "mutex, les autres processus qui souhaitent accéder "
        "au tampon doivent attendre sa libération."
    )

    r.subheading("1.5.5 L'interblocage")

    r.paragraph(
        "L'interblocage, appelé Deadlock, est une situation "
        "dans laquelle plusieurs processus restent bloqués "
        "en attendant des événements qui dépendent les uns "
        "des autres."
    )

    r.paragraph(
        "Dans le problème Producteur-Consommateur, un "
        "interblocage peut apparaître lorsqu'un producteur "
        "prend le mutex avant de vérifier la disponibilité "
        "d'une place dans le tampon."
    )

    r.paragraph(
        "Si le tampon est plein, le producteur reste en "
        "attente tout en conservant le mutex. Le consommateur "
        "ne peut alors pas accéder au tampon pour libérer "
        "une place."
    )

    r.paragraph(
        "Pour éviter cette situation, notre programme effectue "
        "d'abord l'opération wait(empty) ou wait(full), puis "
        "l'opération wait(mutex)."
    )

    r.subheading("1.5.6 La famine")

    r.paragraph(
        "La famine, ou Starvation, correspond à une situation "
        "dans laquelle un processus reste en attente pendant "
        "une durée indéfinie alors que les autres processus "
        "continuent leur exécution."
    )

    r.paragraph(
        "Pour limiter ce problème, notre simulateur utilise "
        "des files d'attente de type FIFO. Le premier processus "
        "bloqué sur un sémaphore est le premier réveillé "
        "lorsqu'une unité devient disponible."
    )

    r.heading("1.6 Les sémaphores")

    r.paragraph(
        "Un sémaphore est un mécanisme de synchronisation "
        "qui permet de contrôler l'accès à une ressource ou "
        "d'organiser la communication entre plusieurs processus."
    )

    r.paragraph(
        "Dans notre application, un sémaphore est représenté "
        "par une valeur entière et une file d'attente contenant "
        "les processus bloqués."
    )

    r.subheading("1.6.1 Les sémaphores binaires")

    r.paragraph(
        "Un sémaphore binaire possède deux valeurs possibles : "
        "0 et 1. Dans notre projet, il est utilisé pour assurer "
        "l'exclusion mutuelle lors de l'accès au tampon."
    )

    r.subheading("1.6.2 Les sémaphores compteurs")

    r.paragraph(
        "Un sémaphore compteur permet de représenter un nombre "
        "de ressources disponibles. Dans notre projet, les "
        "sémaphores empty et full permettent de gérer les "
        "autorisations d'insertion et de retrait."
    )

    r.subheading("1.6.3 Les opérations Wait et Signal")

    r.paragraph(
        "Les deux opérations principales utilisées pour "
        "manipuler un sémaphore sont les suivantes :"
    )

    r.bullets([
        "Wait (P) : demander une unité de ressource. Si aucune "
        "unité n'est disponible, le processus est bloqué.",

        "Signal (V) : libérer une unité de ressource ou réveiller "
        "un processus qui se trouve dans la file d'attente."
    ])

    r.table(
        [
            ["Sémaphore", "Initialisation", "Rôle"],
            ["mutex", "1", "Protection de la section critique."],
            ["empty", "N", "Autorisations d'insertion."],
            ["full", "0", "Autorisations de retrait."]
        ],
        "Initialisation des trois sémaphores.",
        [100, 105, CONTENT_WIDTH - 205]
    )

    r.paragraph(
        "La variable N représente la capacité maximale du "
        "tampon partagé."
    )

    r.heading("1.7 Le problème Producteur-Consommateur")

    r.paragraph(
        "Le problème Producteur-Consommateur est un problème "
        "classique de synchronisation. Il représente plusieurs "
        "processus qui communiquent à travers une zone de "
        "stockage temporaire de taille limitée."
    )

    r.bullets([
        "Les producteurs génèrent les éléments.",
        "Le tampon partagé stocke temporairement les éléments.",
        "Les consommateurs récupèrent et utilisent les éléments."
    ])

    r.producer_diagram()

    r.paragraph(
        "Lorsqu'aucune place n'est disponible, les producteurs "
        "doivent attendre. De la même manière, les consommateurs "
        "doivent attendre lorsqu'aucun élément ne peut être "
        "retiré."
    )

    r.heading("1.8 Problématique")

    r.paragraph(
        "Pendant les séances de cours, le fonctionnement des "
        "sémaphores est généralement présenté sous forme "
        "d'algorithmes. Il devient parfois difficile de suivre "
        "l'évolution des variables lorsque plusieurs processus "
        "interviennent en même temps."
    )

    r.paragraph(
        "La problématique de notre projet est donc la suivante : "
        "comment réaliser une application interactive permettant "
        "de comprendre et de visualiser la synchronisation "
        "des producteurs et des consommateurs à l'aide "
        "des sémaphores ?"
    )

    r.heading("1.9 Objectifs du projet")

    r.bullets([
        "Simuler le fonctionnement des producteurs et des consommateurs.",
        "Visualiser les différentes opérations des sémaphores.",
        "Comprendre le rôle de la section critique.",
        "Observer les processus bloqués.",
        "Modifier les paramètres de la simulation.",
        "Permettre une exécution étape par étape.",
        "Intégrer un assistant conversationnel.",
        "Contrôler la simulation par des commandes en langage naturel."
    ])

    r.heading("1.10 Conclusion")

    r.paragraph(
        "Dans ce chapitre, nous avons présenté les principales "
        "notions liées à la synchronisation des processus. Nous "
        "avons également expliqué le problème Producteur-"
        "Consommateur et le rôle des sémaphores utilisés "
        "pour le résoudre."
    )

    r.paragraph(
        "Le chapitre suivant sera consacré à l'analyse des "
        "besoins et à la conception de notre application."
    )

    # =====================================================
    # CHAPITRE II
    # =====================================================

    r.chapter("II", "Analyse et conception")

    r.heading("2.1 Introduction")

    r.paragraph(
        "Après avoir présenté les notions théoriques "
        "nécessaires, nous allons maintenant étudier les "
        "besoins de notre application et définir son "
        "organisation générale."
    )

    r.paragraph(
        "Cette étape permet de déterminer les différentes "
        "fonctionnalités à réaliser avant de passer à "
        "la programmation."
    )

    r.heading("2.2 Analyse des besoins")

    r.subheading("2.2.1 Besoins fonctionnels")

    r.paragraph(
        "L'application doit permettre à l'utilisateur "
        "d'effectuer les opérations suivantes :"
    )

    r.bullets([
        "Démarrer et mettre en pause la simulation.",
        "Réinitialiser la simulation.",
        "Avancer étape par étape.",
        "Modifier le nombre de producteurs.",
        "Modifier le nombre de consommateurs.",
        "Changer la taille du tampon.",
        "Régler la vitesse des processus.",
        "Observer les valeurs des sémaphores.",
        "Consulter l'historique des événements.",
        "Poser des questions à l'assistant.",
        "Envoyer des commandes en langage naturel."
    ])

    r.subheading("2.2.2 Besoins non fonctionnels")

    r.bullets([
        "Simplicité : proposer une interface facile à utiliser.",

        "Lisibilité : utiliser des couleurs permettant de "
        "distinguer les états des processus.",

        "Portabilité : fonctionner sur les systèmes disposant "
        "de Python et de Tkinter.",

        "Autonomie : permettre une utilisation sans connexion Internet.",

        "Maintenabilité : organiser le programme en plusieurs modules.",

        "Réactivité : éviter que le traitement des messages "
        "bloque l'interface graphique."
    ])

    r.heading("2.3 Architecture générale de l'application")

    r.paragraph(
        "Pour faciliter la réalisation du projet, nous avons "
        "séparé le programme en plusieurs modules. Chaque "
        "module possède une responsabilité précise."
    )

    r.architecture_diagram()

    r.paragraph(
        "Le fichier main.py représente le point d'entrée de "
        "l'application. Il permet de créer la fenêtre "
        "principale et de démarrer le programme."
    )

    r.paragraph(
        "Le fichier gui.py assure la communication entre "
        "l'utilisateur, le moteur de simulation et l'assistant."
    )

    r.paragraph(
        "Le fichier simulation.py contient les mécanismes de "
        "synchronisation et les programmes des producteurs "
        "et des consommateurs."
    )

    r.paragraph(
        "Le fichier chatbot.py est responsable de "
        "l'interprétation des messages, tandis que le fichier "
        "test_core.py contient les tests unitaires."
    )

    r.heading("2.4 Cas d'utilisation")

    r.paragraph(
        "Le principal acteur de notre application est "
        "l'utilisateur. Celui-ci peut interagir directement "
        "avec le simulateur à l'aide des boutons ou utiliser "
        "l'assistant intégré."
    )

    r.table(
        [
            ["Cas d'utilisation", "Description"],
            ["Démarrer",
             "Lancer l'exécution automatique de la simulation."],
            ["Mettre en pause",
             "Suspendre temporairement les nouvelles instructions."],
            ["Configurer",
             "Modifier les paramètres du simulateur."],
            ["Observer",
             "Consulter les processus et les sémaphores."],
            ["Avancer",
             "Exécuter une nouvelle étape de simulation."],
            ["Interroger",
             "Poser une question à l'assistant."],
            ["Commander",
             "Modifier la simulation par une phrase."],
            ["Réinitialiser",
             "Recommencer avec la configuration actuelle."]
        ],
        "Principaux cas d'utilisation.",
        [135, CONTENT_WIDTH - 135]
    )

    r.heading("2.5 Diagramme de classes")

    r.paragraph(
        "Notre application utilise la programmation orientée "
        "objet. Les classes permettent de regrouper les "
        "attributs et les méthodes correspondant à chaque "
        "partie du projet."
    )

    r.class_diagram()

    r.table(
        [
            ["Classe", "Responsabilité"],
            ["App", "Gestion de l'interface graphique."],
            ["Simulation", "Gestion du moteur de simulation."],
            ["Process", "Représentation d'un processus."],
            ["Semaphore", "Gestion des opérations Wait et Signal."],
            ["Item", "Représentation d'un élément produit."],
            ["Op", "Représentation d'une instruction."],
            ["LocalAssistant", "Traitement local des messages."],
            ["CommandParser", "Analyse des commandes."],
            ["KnowledgeBase", "Gestion des connaissances."],
            ["Reply", "Représentation d'une réponse."]
        ],
        "Principales classes du projet.",
        [135, CONTENT_WIDTH - 135]
    )

    r.heading("2.6 Séquence de production et de consommation")

    r.paragraph(
        "Le tableau suivant présente les différentes étapes "
        "d'un cycle de production et de consommation dans "
        "une situation où les ressources nécessaires sont "
        "disponibles."
    )

    r.table(
        [
            ["Étape", "Producteur", "Consommateur"],
            ["1", "Produire un élément", "-"],
            ["2", "wait(empty)", "-"],
            ["3", "wait(mutex)", "-"],
            ["4", "Insérer un élément", "-"],
            ["5", "signal(mutex)", "-"],
            ["6", "signal(full)", "-"],
            ["7", "-", "wait(full)"],
            ["8", "-", "wait(mutex)"],
            ["9", "-", "Retirer un élément"],
            ["10", "-", "signal(mutex)"],
            ["11", "-", "signal(empty)"],
            ["12", "-", "Consommer l'élément"]
        ],
        "Exemple de séquence d'exécution.",
        [
            55,
            (CONTENT_WIDTH - 55) / 2,
            (CONTENT_WIDTH - 55) / 2
        ]
    )

    r.paragraph(
        "Cette séquence représente un exemple simplifié. Dans "
        "la simulation, les instructions de plusieurs "
        "producteurs et consommateurs peuvent s'entrelacer."
    )

    r.heading("2.7 Conception du tampon circulaire")

    r.paragraph(
        "Pour stocker les éléments produits, nous avons "
        "utilisé un tampon circulaire de taille limitée."
    )

    r.paragraph(
        "Deux indices permettent de gérer ce tampon. Le premier "
        "indique la position de la prochaine insertion et le "
        "deuxième représente la position du prochain retrait."
    )

    r.bullets([
        "in_idx : indice de la prochaine insertion.",
        "out_idx : indice du prochain retrait."
    ])

    r.buffer_diagram()

    r.paragraph(
        "Après chaque insertion, l'indice est calculé de "
        "la manière suivante :"
    )

    r.code("""
self.in_idx = (slot + 1) % self.buffer_size
""")

    r.paragraph(
        "Après chaque retrait, nous utilisons le même principe :"
    )

    r.code("""
self.out_idx = (slot + 1) % self.buffer_size
""")

    r.paragraph(
        "L'utilisation de l'opérateur modulo permet de revenir "
        "à la première case lorsque la dernière case est "
        "atteinte."
    )

    r.paragraph(
        "Par exemple, pour un tampon de six cases, si l'indice "
        "est égal à 5, sa prochaine valeur sera égale à "
        "(5 + 1) modulo 6, c'est-à-dire 0."
    )

    r.heading("2.8 Algorithme du producteur")

    r.paragraph(
        "Le producteur est chargé de générer un élément et "
        "de le déposer dans le tampon partagé."
    )

    r.code("""
Algorithme Producteur

Début

    Tant que vrai faire

        Produire_element()

        Wait(empty)
        Wait(mutex)

        Inserer_element()

        Signal(mutex)
        Signal(full)

    Fin Tant que

Fin
""")

    r.paragraph(
        "Le producteur vérifie d'abord la disponibilité d'une "
        "place avant de demander l'accès à la section critique."
    )

    r.paragraph(
        "Une fois l'insertion terminée, il libère le mutex "
        "et signale qu'un nouvel élément est disponible."
    )

    r.heading("2.9 Algorithme du consommateur")

    r.paragraph(
        "Le consommateur réalise l'opération inverse. Il doit "
        "attendre qu'un élément soit disponible avant de "
        "pouvoir accéder au tampon."
    )

    r.code("""
Algorithme Consommateur

Début

    Tant que vrai faire

        Wait(full)
        Wait(mutex)

        Retirer_element()

        Signal(mutex)
        Signal(empty)

        Consommer_element()

    Fin Tant que

Fin
""")

    r.paragraph(
        "Après le retrait de l'élément, le consommateur "
        "libère le mutex et signale qu'une nouvelle place "
        "est disponible pour les producteurs."
    )

    r.paragraph(
        "La consommation de l'élément est réalisée en dehors "
        "de la section critique afin de ne pas conserver le "
        "mutex plus longtemps que nécessaire."
    )

    r.heading("2.10 Conception de l'assistant intelligent")

    r.paragraph(
        "L'assistant intégré possède deux fonctions "
        "principales. La première consiste à répondre aux "
        "questions concernant les systèmes d'exploitation. "
        "La deuxième permet de contrôler les paramètres "
        "de la simulation."
    )

    r.paragraph(
        "Lorsqu'un utilisateur envoie un message, l'assistant "
        "essaie de déterminer s'il s'agit d'une question "
        "ou d'une commande."
    )

    r.code("""
             Message utilisateur
                     |
                     v
             Analyse du message
                     |
          +----------+----------+
          |                     |
          v                     v
       Question              Commande
          |                     |
          v                     v
   Base de connaissances    Analyse du texte
   Etat du simulateur           |
          |                     v
          |              Commande structurée
          |                     |
          v                     v
      Explication       Modification des paramètres
          |                     |
          +----------+----------+
                     |
                     v
              Réponse affichée
""")

    r.figure_caption(
        "Principe de fonctionnement de l'assistant local."
    )

    r.paragraph(
        "Cette organisation permet de séparer l'analyse "
        "du message de l'exécution de la commande. C'est "
        "l'interface graphique qui applique finalement les "
        "modifications demandées."
    )

    r.heading("2.11 Conclusion")

    r.paragraph(
        "Dans ce chapitre, nous avons défini les besoins de "
        "notre application et présenté son architecture "
        "générale. Nous avons également étudié les principales "
        "classes, le fonctionnement du tampon circulaire et "
        "les algorithmes utilisés pour assurer la synchronisation."
    )

    r.paragraph(
        "Dans le chapitre suivant, nous allons présenter "
        "la réalisation de ces différentes parties en Python."
    )

    # =====================================================
    # CHAPITRE III
    # =====================================================

    r.chapter("III", "Réalisation")

    r.heading("3.1 Introduction")

    r.paragraph(
        "Dans cette partie, nous allons présenter les outils "
        "utilisés pour développer notre application ainsi que "
        "les principales étapes de sa réalisation."
    )

    r.paragraph(
        "Nous allons également expliquer certaines parties "
        "du code source afin de mieux comprendre le "
        "fonctionnement du simulateur et de l'assistant intégré."
    )

    r.heading("3.2 Environnement de développement")

    r.subheading("3.2.1 Python")

    r.paragraph(
        "Python est un langage de programmation de haut niveau "
        "permettant de développer différents types d'applications."
    )

    r.paragraph(
        "Nous avons choisi ce langage pour sa syntaxe simple "
        "et la disponibilité de plusieurs bibliothèques "
        "permettant de réaliser une interface graphique, "
        "de manipuler des structures de données et "
        "d'effectuer des tests unitaires."
    )

    r.paragraph(
        "Notre projet utilise Python 3.9 ou une version "
        "supérieure."
    )

    r.subheading("3.2.2 Tkinter")

    r.paragraph(
        "Tkinter est une bibliothèque permettant de réaliser "
        "des interfaces graphiques en Python. Elle est utilisée "
        "dans notre projet pour créer les différents composants "
        "de l'application."
    )

    r.bullets([
        "La fenêtre principale.",
        "Les boutons de contrôle.",
        "Les curseurs de vitesse.",
        "Les zones de saisie.",
        "Le journal des événements.",
        "L'espace de discussion.",
        "Les animations graphiques."
    ])

    r.paragraph(
        "Le composant Canvas est utilisé pour dessiner les "
        "processus, les cases du tampon, les sémaphores et "
        "les éléments en mouvement."
    )

    r.subheading("3.2.3 Bibliothèques utilisées")

    r.table(
        [
            ["Bibliothèque", "Utilisation"],
            ["tkinter", "Création de l'interface graphique."],
            ["ttk", "Composants graphiques."],
            ["random", "Ordre d'exécution des processus."],
            ["collections", "Files d'attente FIFO."],
            ["dataclasses", "Structures de données."],
            ["enum", "Définition des états."],
            ["threading", "Traitement des messages en arrière-plan."],
            ["queue", "Communication avec l'interface."],
            ["re", "Analyse des commandes."],
            ["json", "Manipulation des données structurées."],
            ["time", "Gestion des animations."],
            ["unittest", "Tests unitaires."],
            ["urllib.request", "Communication avec le service optionnel."]
        ],
        "Bibliothèques utilisées dans l'application.",
        [125, CONTENT_WIDTH - 125]
    )

    r.paragraph(
        "L'application principale utilise uniquement des "
        "bibliothèques de la bibliothèque standard de Python. "
        "Aucune installation supplémentaire n'est nécessaire "
        "pour son fonctionnement local si Tkinter est disponible."
    )

    r.heading("3.3 Organisation du projet")

    r.paragraph(
        "Notre projet est composé de cinq fichiers Python. "
        "Cette organisation permet de séparer les différentes "
        "parties du programme."
    )

    r.code("""
Producer_Consumer_Project/
|
+-- main.py
+-- simulation.py
+-- gui.py
+-- chatbot.py
+-- test_core.py
""")

    r.figure_caption(
        "Organisation des fichiers du projet."
    )

    r.table(
        [
            ["Fichier", "Description"],
            ["main.py", "Lancement de l'application."],
            ["simulation.py", "Moteur de simulation et synchronisation."],
            ["gui.py", "Interface graphique et animations."],
            ["chatbot.py", "Assistant conversationnel."],
            ["test_core.py", "Tests unitaires."]
        ],
        "Description des fichiers du projet.",
        [125, CONTENT_WIDTH - 125]
    )

    r.paragraph(
        "Le lancement de l'application s'effectue à l'aide "
        "de la commande suivante :"
    )

    r.code("""
python main.py
""")

    r.paragraph(
        "Le fichier principal contient les instructions "
        "nécessaires à la création et au lancement de "
        "l'interface graphique."
    )

    r.code("""
from gui import App

def main() -> None:
    App().run()

if __name__ == "__main__":
    main()
""")

    r.heading("3.4 Implémentation des sémaphores")

    r.paragraph(
        "Pour représenter les sémaphores, nous avons créé "
        "une classe appelée Semaphore dans le fichier "
        "simulation.py."
    )

    r.code("""
class Semaphore:

    def __init__(self, name, value):

        self.name = name
        self.initial = value
        self.value = value
        self.queue = deque()
""")

    r.paragraph(
        "Chaque sémaphore possède un nom, une valeur initiale, "
        "une valeur actuelle et une file d'attente."
    )

    r.subheading("3.4.1 Implémentation de l'opération Wait")

    r.code("""
def wait(self, proc):

    if self.value > 0:

        self.value -= 1
        return True

    self.queue.append(proc)

    return False
""")

    r.paragraph(
        "Lorsque la valeur du sémaphore est supérieure à zéro, "
        "elle est décrémentée et le processus peut continuer "
        "son exécution."
    )

    r.paragraph(
        "Dans le cas contraire, le processus est ajouté à "
        "la file d'attente. Le moteur de simulation modifie "
        "alors son état pour indiquer qu'il est bloqué."
    )

    r.subheading("3.4.2 Implémentation de l'opération Signal")

    r.code("""
def signal(self):

    if self.queue:
        return self.queue.popleft()

    self.value += 1

    return None
""")

    r.paragraph(
        "Si un processus se trouve dans la file d'attente, "
        "le premier processus est retiré afin d'être réveillé "
        "par le moteur de simulation."
    )

    r.paragraph(
        "Sinon, la valeur du sémaphore est incrémentée. "
        "L'utilisation de la méthode popleft() permet de "
        "respecter l'ordre FIFO."
    )

    r.heading("3.5 Implémentation du moteur de simulation")

    r.paragraph(
        "Le moteur de simulation représente la partie "
        "principale de notre application. Il est responsable "
        "de l'exécution des processus, de la gestion du "
        "tampon et des opérations de synchronisation."
    )

    r.subheading("3.5.1 Initialisation des sémaphores")

    r.code("""
self.mutex = Semaphore("mutex", 1)

self.empty = Semaphore(
    "empty",
    self.buffer_size
)

self.full = Semaphore("full", 0)
""")

    r.table(
        [
            ["Paramètre", "Valeur initiale"],
            ["Nombre de producteurs", "3"],
            ["Nombre de consommateurs", "2"],
            ["Taille du tampon", "6"],
            ["Vitesse des producteurs", "0,5"],
            ["Vitesse des consommateurs", "0,5"],
            ["Vitesse de l'horloge", "x1"],
            ["mutex", "1"],
            ["empty", "6"],
            ["full", "0"]
        ],
        "Configuration initiale du simulateur.",
        [255, CONTENT_WIDTH - 255]
    )

    r.subheading("3.5.2 Gestion du temps")

    r.paragraph(
        "Le fonctionnement du simulateur est organisé sous "
        "forme d'unités de temps appelées ticks."
    )

    r.paragraph(
        "À chaque tick, l'ordre des processus est mélangé "
        "aléatoirement à l'aide des instructions suivantes :"
    )

    r.code("""
order = list(self.procs)

self.rng.shuffle(order)
""")

    r.paragraph(
        "Chaque processus non bloqué peut exécuter au maximum "
        "une instruction pendant un tick."
    )

    r.subheading("3.5.3 Gestion de la vitesse")

    r.paragraph(
        "La vitesse est gérée grâce à une variable appelée "
        "credit. Cette variable augmente en fonction de la "
        "vitesse du processus."
    )

    r.code("""
p.credit += p.speed

if p.credit + 1e-9 < 1.0:

    p.state = PState.READY
    continue

p.credit -= 1.0

self._execute(p)
""")

    r.paragraph(
        "Par exemple, un processus ayant une vitesse de 0,5 "
        "peut généralement exécuter une instruction tous les "
        "deux ticks lorsqu'il n'est pas bloqué."
    )

    r.table(
        [
            ["Vitesse", "Fréquence théorique hors blocage"],
            ["1,0", "Une instruction par tick."],
            ["0,5", "Une instruction tous les deux ticks."],
            ["0,25", "Une instruction tous les quatre ticks."],
            ["0,1", "Une instruction tous les dix ticks."]
        ],
        "Relation entre la vitesse et l'exécution.",
        [100, CONTENT_WIDTH - 100]
    )

    r.subheading("3.5.4 Utilisation des générateurs Python")

    r.paragraph(
        "Pour représenter les programmes des producteurs et "
        "des consommateurs, nous avons utilisé les générateurs "
        "Python et l'instruction yield."
    )

    r.paragraph(
        "Cette méthode permet de suspendre un programme après "
        "chaque instruction et de reprendre son exécution "
        "ultérieurement."
    )

    r.code("""
yield Op(
    "wait",
    "wait(empty)",
    self.empty
)

yield Op(
    "wait",
    "wait(mutex)",
    self.mutex
)

yield Op(
    "work",
    "INSERT item #{item} into buffer",
    fn=lambda: self._insert(p)
)

yield Op(
    "signal",
    "signal(mutex)",
    self.mutex
)

yield Op(
    "signal",
    "signal(full)",
    self.full
)
""")

    r.paragraph(
        "Grâce à cette organisation, l'utilisateur peut "
        "observer séparément chaque opération réalisée par "
        "un producteur ou un consommateur."
    )

    r.heading("3.6 Réalisation de l'interface graphique")

    r.paragraph(
        "L'interface graphique constitue la partie visible "
        "de notre application. Elle est organisée de manière "
        "à permettre à l'utilisateur de contrôler la simulation "
        "et d'observer son fonctionnement."
    )

    r.bullets([
        "La barre de contrôle.",
        "La zone de simulation.",
        "Le journal des événements.",
        "La zone de discussion avec l'assistant."
    ])

    r.image(
        "interface.png",
        "Interface principale de l'application."
    )

    r.subheading("3.6.1 Barre de contrôle")

    r.table(
        [
            ["Bouton", "Fonction"],
            ["Play", "Démarrer ou reprendre la simulation."],
            ["Pause", "Suspendre l'exécution."],
            ["Step", "Effectuer une nouvelle étape."],
            ["Reset", "Réinitialiser la simulation."],
            ["Apply", "Appliquer une nouvelle configuration."]
        ],
        "Fonction des boutons de contrôle.",
        [100, CONTENT_WIDTH - 100]
    )

    r.subheading("3.6.2 Paramètres de configuration")

    r.paragraph(
        "L'utilisateur peut modifier plusieurs paramètres "
        "à partir des curseurs et des zones de saisie "
        "présents dans la barre supérieure."
    )

    r.table(
        [
            ["Paramètre", "Minimum", "Maximum"],
            ["Producteurs", "1", "6"],
            ["Consommateurs", "1", "6"],
            ["Taille du tampon", "1", "16"],
            ["Vitesse d'un processus", "0,1", "1,0"],
            ["Vitesse de l'horloge", "x0,25", "x4"]
        ],
        "Limites des paramètres de configuration.",
        [225, 105, CONTENT_WIDTH - 330]
    )

    r.paragraph(
        "La modification du nombre de producteurs, du nombre "
        "de consommateurs ou de la capacité du tampon provoque "
        "une réinitialisation de la simulation."
    )

    r.subheading("3.6.3 Zone de simulation")

    r.paragraph(
        "Les producteurs sont placés dans la partie gauche "
        "de la fenêtre. Les consommateurs sont placés dans "
        "la partie droite, tandis que le tampon et les "
        "sémaphores se trouvent au centre."
    )

    r.paragraph(
        "Lorsqu'un élément est inséré ou retiré, une animation "
        "permet de suivre son déplacement."
    )

    r.image(
        "simulation.png",
        "Simulation des producteurs et des consommateurs."
    )

    r.paragraph(
        "Les couleurs utilisées permettent à l'utilisateur "
        "de reconnaître rapidement l'état de chaque processus."
    )

    r.bullets([
        "Vert : processus en exécution.",
        "Jaune : processus bloqué.",
        "Gris : processus prêt.",
        "Bordure rouge : processus possédant le mutex."
    ])

    r.subheading("3.6.4 Journal des événements")

    r.paragraph(
        "Le journal des événements permet de suivre les "
        "différentes instructions exécutées pendant la "
        "simulation."
    )

    r.paragraph(
        "Voici un exemple illustratif du type d'informations "
        "qui peuvent être affichées :"
    )

    r.code("""
[t=   2] C1: wait(full) -> BLOCKED
[t=   2] P1: item produced (1/1)
[t=   4] P1: wait(empty) -> passes
[t=   6] P1: wait(mutex) -> passes
[t=   8] P1: INSERT item #1 into buffer
[t=  10] P1: signal(mutex) -> mutex=1
[t=  12] P1: signal(full) -> wakes up C1
""")

    r.figure_caption(
        "Exemple illustratif du journal des événements."
    )

    r.paragraph(
        "Ce journal est particulièrement utile pour comprendre "
        "pourquoi un processus est bloqué ou comment il a été "
        "réveillé."
    )

    r.heading("3.7 Réalisation de l'assistant intelligent")

    r.paragraph(
        "L'une des fonctionnalités de notre projet est "
        "l'intégration d'un assistant conversationnel "
        "permettant à l'utilisateur de communiquer avec "
        "le simulateur."
    )

    r.paragraph(
        "L'assistant est implémenté dans le fichier "
        "chatbot.py. Il peut répondre à des questions "
        "théoriques et interpréter certaines commandes."
    )

    r.image(
        "chatbot.png",
        "Exemple d'utilisation de l'assistant intégré."
    )

    r.subheading("3.7.1 Base de connaissances")

    r.paragraph(
        "Nous avons intégré une base de connaissances "
        "contenant plusieurs notions étudiées dans le "
        "module de systèmes d'exploitation."
    )

    r.bullets([
        "Les sémaphores.",
        "Les sections critiques.",
        "Les ressources partagées.",
        "Les conditions de compétition.",
        "L'exclusion mutuelle.",
        "L'interblocage.",
        "La famine.",
        "Le tampon circulaire.",
        "Les opérations Wait et Signal.",
        "Le problème Producteur-Consommateur."
    ])

    r.paragraph(
        "L'assistant local recherche les mots-clés présents "
        "dans la question et sélectionne la réponse la plus "
        "pertinente selon un système de scores."
    )

    r.subheading("3.7.2 Analyse des commandes")

    r.paragraph(
        "Pour reconnaître les commandes, nous avons utilisé "
        "les expressions régulières de la bibliothèque re."
    )

    r.paragraph(
        "Par exemple, l'utilisateur peut envoyer la phrase "
        "suivante :"
    )

    r.code("""
Slow down the producer threads and increase
the speed of the consumer threads.
""")

    r.paragraph(
        "L'assistant transforme ce message en deux commandes "
        "structurées :"
    )

    r.code("""
[
    {
        "action": "scale_speed",
        "target": "producers",
        "factor": 0.6
    },

    {
        "action": "scale_speed",
        "target": "consumers",
        "factor": 1.6
    }
]
""")

    r.paragraph(
        "Avec une vitesse initiale de 0,5, les nouvelles "
        "vitesses demandées sont calculées de la manière "
        "suivante :"
    )

    r.bullets([
        "Producteurs : 0,5 x 0,6 = 0,30.",
        "Consommateurs : 0,5 x 1,6 = 0,80."
    ])

    r.subheading("3.7.3 Exemples de commandes")

    r.table(
        [
            ["Commande", "Action correspondante"],
            ["Play", "Démarrer la simulation."],
            ["Pause", "Mettre en pause."],
            ["Reset", "Réinitialiser."],
            ["Add two producers", "Ajouter deux producteurs."],
            ["Set the buffer size to 8",
             "Modifier la taille du tampon."],
            ["Make P1 faster", "Accélérer le producteur P1."],
            ["Step 5 times", "Effectuer cinq étapes."],
            ["Why is C1 blocked?",
             "Expliquer l'état du consommateur C1."],
            ["What is a semaphore?",
             "Expliquer la notion de sémaphore."]
        ],
        "Exemples de commandes de l'assistant.",
        [195, CONTENT_WIDTH - 195]
    )

    r.subheading("3.7.4 Consultation de l'état de la simulation")

    r.paragraph(
        "L'assistant peut également consulter l'état actuel "
        "de la simulation grâce à la méthode snapshot()."
    )

    r.code("""
state = self.sim.snapshot()
""")

    r.paragraph(
        "Cette méthode permet de récupérer plusieurs "
        "informations :"
    )

    r.bullets([
        "Le temps actuel.",
        "Le contenu du tampon.",
        "Les valeurs des sémaphores.",
        "Les processus bloqués.",
        "Les vitesses des processus.",
        "Le nombre d'éléments produits et consommés.",
        "Les statistiques de débordement."
    ])

    r.paragraph(
        "L'assistant peut ainsi expliquer la situation d'un "
        "processus en utilisant les informations disponibles "
        "au moment où le message est envoyé."
    )

    r.subheading("3.7.5 Mode hors ligne et mode en ligne")

    r.paragraph(
        "Notre application dispose d'un assistant local qui "
        "fonctionne sans connexion Internet. Celui-ci utilise "
        "une base de connaissances et des règles d'analyse "
        "du langage."
    )

    r.paragraph(
        "Un deuxième mode optionnel permet d'utiliser un "
        "service conversationnel en ligne lorsqu'il est "
        "configuré."
    )

    r.paragraph(
        "En cas d'indisponibilité du service distant, le "
        "programme revient automatiquement au mode local."
    )

    r.subheading("3.7.6 Communication avec l'interface")

    r.paragraph(
        "Le traitement des messages est réalisé dans un "
        "thread séparé afin d'éviter de bloquer la fenêtre "
        "principale pendant l'attente d'une réponse."
    )

    r.code("""
threading.Thread(
    target=self._worker,
    args=(text, state),
    daemon=True
).start()
""")

    r.paragraph(
        "La réponse est ensuite placée dans une file de "
        "communication. L'interface récupère cette réponse "
        "et applique les commandes demandées."
    )

    r.heading("3.8 Fonctionnement de l'application")

    r.paragraph(
        "Pour illustrer le fonctionnement du simulateur, "
        "nous pouvons considérer trois scénarios."
    )

    r.subheading("3.8.1 Premier scénario : tampon vide")

    r.paragraph(
        "Au démarrage de l'application, le tampon est vide "
        "et aucune insertion n'a encore été réalisée."
    )

    r.code("""
Tampon : [ - ][ - ][ - ][ - ][ - ][ - ]

mutex = 1
empty = 6
full  = 0
""")

    r.paragraph(
        "Lorsqu'un consommateur exécute wait(full), il ne "
        "peut pas continuer puisque la valeur du sémaphore "
        "est égale à zéro."
    )

    r.paragraph(
        "Il est donc placé dans la file d'attente du "
        "sémaphore full jusqu'à ce qu'un producteur "
        "signale la disponibilité d'un élément."
    )

    r.subheading(
        "3.8.2 Deuxième scénario : tampon partiellement rempli"
    )

    r.paragraph(
        "Après l'insertion de plusieurs éléments et la fin "
        "des opérations de synchronisation correspondantes, "
        "nous pouvons obtenir l'état suivant :"
    )

    r.code("""
Tampon : [ 1 ][ 2 ][ 3 ][ - ][ - ][ - ]

mutex = 1
empty = 3
full  = 3
""")

    r.paragraph(
        "Dans cette situation, les producteurs et les "
        "consommateurs peuvent demander l'accès au tampon. "
        "Le mutex permet de protéger les opérations "
        "d'insertion et de retrait."
    )

    r.subheading("3.8.3 Troisième scénario : tampon plein")

    r.code("""
Tampon : [ 1 ][ 2 ][ 3 ][ 4 ][ 5 ][ 6 ]

mutex = 1
empty = 0
full  = 6
""")

    r.paragraph(
        "Un producteur souhaitant insérer un nouvel élément "
        "doit attendre qu'un consommateur libère une place "
        "et exécute signal(empty)."
    )

    r.paragraph(
        "Ces trois scénarios permettent de comprendre le rôle "
        "des sémaphores compteurs."
    )

    r.paragraph(
        "Il faut également noter que les valeurs de empty "
        "et full peuvent temporairement différer du nombre "
        "de cases réellement libres ou occupées lorsqu'un "
        "processus a réservé une ressource sans avoir "
        "terminé son opération."
    )

    r.heading("3.9 Tests et validation")

    r.paragraph(
        "Pour vérifier le fonctionnement de notre application, "
        "nous avons préparé plusieurs tests unitaires dans "
        "le fichier test_core.py."
    )

    r.paragraph(
        "Ces tests utilisent la bibliothèque unittest et "
        "concernent principalement les sémaphores, le "
        "moteur de simulation et l'assistant local."
    )

    r.subheading("3.9.1 Tests du moteur de simulation")

    r.table(
        [
            ["Test", "Résultat attendu"],
            ["Gestion FIFO",
             "Réveiller le premier processus bloqué."],
            ["Exclusion mutuelle",
             "Un processus au maximum dans la section critique."],
            ["Tampon plein",
             "Possibilité de blocage des producteurs."],
            ["Tampon vide",
             "Possibilité de blocage des consommateurs."],
            ["Débordement",
             "Aucun dépassement de capacité."],
            ["Sous-débordement",
             "Aucun retrait d'une case vide."],
            ["Exécution par étape",
             "Au moins une instruction exécutée."],
            ["Vitesses",
             "Respect des limites autorisées."],
            ["Reconfiguration",
             "Conservation des vitesses existantes."]
        ],
        "Tests prévus pour le moteur de simulation.",
        [145, CONTENT_WIDTH - 145]
    )

    r.subheading("3.9.2 Vérification de l'exclusion mutuelle")

    r.paragraph(
        "L'un des tests les plus importants consiste à "
        "vérifier que plusieurs processus ne se trouvent "
        "pas simultanément dans la section critique."
    )

    r.code("""
self.assertLessEqual(
    sum(p.in_cs for p in sim.procs),
    1
)
""")

    r.paragraph(
        "Le programme contient également une vérification "
        "du nombre de débordements et de sous-débordements."
    )

    r.code("""
self.assertEqual(
    (sim.overflows, sim.underflows),
    (0, 0)
)
""")

    r.paragraph(
        "Le test des configurations aléatoires prévoit "
        "15 simulations de 2 000 ticks chacune, soit un "
        "total de 30 000 ticks."
    )

    r.subheading("3.9.3 Tests de l'assistant")

    r.bullets([
        "Vérifier la reconnaissance des commandes simples.",
        "Reconnaître plusieurs commandes dans une même phrase.",
        "Identifier correctement les paramètres demandés.",
        "Distinguer une question d'une commande.",
        "Récupérer une explication depuis la base de connaissances."
    ])

    r.paragraph(
        "Les huit méthodes de test présentes dans le fichier "
        "peuvent être exécutées à l'aide de la commande suivante :"
    )

    r.code("""
python -m unittest -v
""")

    r.paragraph(
        "Les vérifications présentées correspondent aux "
        "résultats attendus. Les résultats effectifs sont "
        "obtenus après l'exécution des tests."
    )

    r.image(
        "tests.png",
        "Résultats de l'exécution des tests unitaires."
    )

    r.heading("3.10 Difficultés et limites")

    r.subheading("3.10.1 Gestion de l'exécution concurrente")

    r.paragraph(
        "Il est nécessaire de pouvoir suivre chaque instruction "
        "sans que tous les processus terminent immédiatement "
        "leur travail."
    )

    r.paragraph(
        "Pour cela, nous avons utilisé des générateurs Python "
        "et un système d'exécution par unités de temps."
    )

    r.subheading("3.10.2 Synchronisation des animations")

    r.paragraph(
        "Les déplacements des éléments doivent correspondre "
        "aux opérations réalisées sur le tampon."
    )

    r.paragraph(
        "Nous avons utilisé une liste d'animations et un "
        "système permettant de suivre les insertions en cours "
        "afin d'éviter l'affichage prématuré des éléments "
        "dans les cases."
    )

    r.subheading("3.10.3 Limites de l'application")

    r.bullets([
        "Le nombre de producteurs est limité à six.",

        "Le nombre de consommateurs est limité à six.",

        "La capacité maximale du tampon est de seize cases.",

        "L'assistant local ne reconnaît pas toutes les "
        "formulations possibles.",

        "L'interface graphique et les explications de "
        "l'assistant sont principalement en anglais.",

        "Les producteurs et les consommateurs sont simulés "
        "et ne correspondent pas à de véritables threads "
        "système exécutés en parallèle."
    ])

    r.paragraph(
        "Cette dernière limitation est liée à l'objectif "
        "pédagogique du projet. La simulation permet de "
        "contrôler précisément l'ordre des instructions "
        "et de mieux observer les mécanismes de synchronisation."
    )

    r.heading("3.11 Améliorations possibles")

    r.paragraph(
        "Plusieurs améliorations peuvent être proposées "
        "pour les prochaines versions de notre application."
    )

    r.bullets([
        "Ajouter une interface en français et en arabe.",

        "Intégrer le problème des lecteurs et rédacteurs.",

        "Intégrer le problème des philosophes.",

        "Ajouter un graphique montrant l'évolution du "
        "remplissage du tampon.",

        "Permettre l'enregistrement des résultats de "
        "la simulation.",

        "Ajouter un mode permettant de comparer une exécution "
        "synchronisée et une exécution non synchronisée.",

        "Améliorer la compréhension des commandes par "
        "l'assistant local.",

        "Comparer le simulateur avec une implémentation "
        "utilisant de véritables threads."
    ])

    r.heading("3.12 Conclusion")

    r.paragraph(
        "Dans ce chapitre, nous avons présenté les outils "
        "utilisés pour réaliser notre application ainsi que "
        "les principales parties du programme."
    )

    r.paragraph(
        "Nous avons expliqué l'implémentation des sémaphores, "
        "le fonctionnement du moteur de simulation, la "
        "réalisation de l'interface graphique et l'intégration "
        "de l'assistant conversationnel."
    )

    r.paragraph(
        "Nous avons également présenté les tests unitaires "
        "permettant de vérifier plusieurs propriétés "
        "importantes du simulateur."
    )

    # =====================================================
    # CONCLUSION GENERALE
    # =====================================================

    r.main_title("Conclusion générale")

    r.paragraph(
        "Dans le cadre de ce projet, nous avons réalisé une "
        "application interactive permettant de simuler le "
        "problème Producteur-Consommateur en utilisant les "
        "sémaphores."
    )

    r.paragraph(
        "L'objectif principal était de mettre en pratique "
        "les notions étudiées dans le module de systèmes "
        "d'exploitation, notamment la synchronisation des "
        "processus, l'exclusion mutuelle et la gestion "
        "des ressources partagées."
    )

    r.paragraph(
        "La réalisation de cette application nous a permis "
        "de mieux comprendre le rôle des trois sémaphores "
        "mutex, empty et full. Elle nous a également permis "
        "de comprendre l'importance de l'ordre des opérations "
        "Wait et Signal pour éviter les problèmes d'interblocage."
    )

    r.paragraph(
        "L'utilisation d'une interface graphique facilite "
        "l'observation du comportement des producteurs et "
        "des consommateurs. Grâce aux différentes couleurs "
        "et aux animations, l'utilisateur peut suivre les "
        "changements d'état et identifier les processus bloqués."
    )

    r.paragraph(
        "L'intégration d'un assistant conversationnel constitue "
        "également une partie intéressante de notre travail. "
        "Elle permet à l'utilisateur de poser des questions "
        "sur les notions étudiées et de modifier les paramètres "
        "de la simulation sans utiliser directement les "
        "boutons de l'interface."
    )

    r.paragraph(
        "Sur le plan de la programmation, ce projet nous a "
        "permis d'approfondir nos connaissances en Python, "
        "notamment la programmation orientée objet, les "
        "générateurs, les interfaces graphiques et les "
        "tests unitaires."
    )

    r.paragraph(
        "Enfin, notre application peut encore être améliorée "
        "en ajoutant d'autres problèmes classiques de "
        "synchronisation et de nouvelles fonctionnalités "
        "pédagogiques."
    )

    # =====================================================
    # BIBLIOGRAPHIE
    # =====================================================

    r.main_title("Bibliographie et webographie")

    references = [

        "[1] Abraham Silberschatz, Peter B. Galvin et Greg "
        "Gagne, Operating System Concepts, 10e édition, "
        "Wiley, 2018.",

        "[2] Andrew S. Tanenbaum et Herbert Bos, Modern "
        "Operating Systems, 4e édition, Pearson, 2014.",

        "[3] Allen B. Downey, The Little Book of Semaphores, "
        "2e édition.",

        "[4] Documentation officielle de Python, "
        "interface graphique Tkinter.",

        "https://docs.python.org/3/library/tkinter.html",

        "[5] Documentation officielle de Python, "
        "module collections.",

        "https://docs.python.org/3/library/collections.html",

        "[6] Documentation officielle de Python, "
        "module threading.",

        "https://docs.python.org/3/library/threading.html",

        "[7] Documentation officielle de Python, "
        "module unittest.",

        "https://docs.python.org/3/library/unittest.html",

        "[8] Documentation officielle de Python, "
        "expressions régulières.",

        "https://docs.python.org/3/library/re.html",

        "[9] Code source du projet : main.py, gui.py, "
        "simulation.py, chatbot.py et test_core.py."
    ]

    for reference in references:

        r.paragraph(reference)

        r.space(5)


# =========================================================
# 5. PAGE DE GARDE
# =========================================================

def draw_cover(c):

    def center(text, y, size=12, font=FONT):

        c.setFillColor(colors.black)
        c.setFont(font, size)

        c.drawCentredString(
            WIDTH / 2,
            y,
            text
        )

    center(
        "RÉPUBLIQUE ALGÉRIENNE DÉMOCRATIQUE ET POPULAIRE",
        HEIGHT - 53,
        11,
        BOLD
    )

    center(
        "MINISTÈRE DE L'ENSEIGNEMENT SUPÉRIEUR",
        HEIGHT - 79,
        11,
        BOLD
    )

    center(
        "ET DE LA RECHERCHE SCIENTIFIQUE",
        HEIGHT - 95,
        11,
        BOLD
    )

    center(
        UNIVERSITY,
        HEIGHT - 126,
        13,
        BOLD
    )

    # Logo de l'université.

    logo_drawn = False

    if LOGO.exists():

        try:

            image = ImageReader(str(LOGO))

            iw, ih = image.getSize()

            scale = min(
                95 / iw,
                95 / ih
            )

            w = iw * scale
            h = ih * scale

            c.drawImage(
                image,
                (WIDTH - w) / 2,
                HEIGHT - 234 + (95 - h) / 2,
                width=w,
                height=h,
                preserveAspectRatio=True,
                mask="auto"
            )

            logo_drawn = True

        except Exception as exc:

            print("Logo ignoré :", exc)

    if not logo_drawn:

        c.setLineWidth(0.7)

        c.line(
            WIDTH / 2 - 65,
            HEIGHT - 184,
            WIDTH / 2 + 65,
            HEIGHT - 184
        )

    center(
        FACULTY,
        HEIGHT - 260,
        13,
        BOLD
    )

    center(
        DEPARTMENT,
        HEIGHT - 282,
        12,
        BOLD
    )

    center(
        "Rapport de projet",
        HEIGHT - 330,
        21,
        BOLD
    )

    center(
        "Licence en Informatique",
        HEIGHT - 361,
        15,
        BOLD
    )

    center(
        "Spécialité : " + SPECIALITY,
        HEIGHT - 397,
        12
    )

    center(
        "Module : " + MODULE,
        HEIGHT - 420,
        12
    )

    center(
        "Thème",
        HEIGHT - 465,
        15,
        BOLD
    )

    # Cadre du thème.

    border_x = 48
    border_y = HEIGHT - 572

    c.setLineWidth(1.1)

    c.rect(
        border_x,
        border_y,
        WIDTH - 2 * border_x,
        87,
        stroke=1,
        fill=0
    )

    center(
        "Conception et réalisation d'un simulateur interactif",
        HEIGHT - 509,
        14,
        BOLD
    )

    center(
        "du problème Producteur-Consommateur utilisant",
        HEIGHT - 532,
        14,
        BOLD
    )

    center(
        "les sémaphores et un assistant intelligent",
        HEIGHT - 555,
        14,
        BOLD
    )

    c.setFont(BOLD, 13)

    c.drawString(
        80,
        HEIGHT - 624,
        "Réalisé par :"
    )

    c.setFont(FONT, 13)

    c.drawString(
        80,
        HEIGHT - 649,
        STUDENT
    )

    c.drawString(
        80,
        HEIGHT - 672,
        "Groupe : " + GROUP
    )

    if TEACHER:

        c.setFont(BOLD, 13)

        c.drawString(
            WIDTH / 2 + 28,
            HEIGHT - 624,
            "Encadré par :"
        )

        c.setFont(FONT, 12)

        c.drawString(
            WIDTH / 2 + 28,
            HEIGHT - 649,
            TEACHER
        )

    c.setLineWidth(0.7)

    c.line(
        100,
        95,
        WIDTH - 100,
        95
    )

    center(
        "Année universitaire : " + ACADEMIC_YEAR,
        65,
        12,
        BOLD
    )

    c.showPage()


# =========================================================
# 6. TABLE DES MATIERES AUTOMATIQUE
# =========================================================

def draw_contents(c, toc, figures, tables):

    y = HEIGHT - 85
    front_page = 0

    def start_page(title):

        nonlocal y, front_page

        front_page += 1

        c.setFont(BOLD, 18)

        c.drawString(
            LEFT,
            HEIGHT - 77,
            title
        )

        c.setLineWidth(0.8)

        c.line(
            LEFT,
            HEIGHT - 91,
            WIDTH - RIGHT,
            HEIGHT - 91
        )

        y = HEIGHT - 120

    def finish_page():

        roman = [
            "i", "ii", "iii", "iv", "v",
            "vi", "vii", "viii", "ix", "x"
        ]

        page_label = (
            roman[front_page - 1]
            if front_page <= len(roman)
            else str(front_page)
        )

        c.setFont(FONT, 10)

        c.drawCentredString(
            WIDTH / 2,
            37,
            page_label
        )

        c.showPage()

    def entry(text, page, level=1):

        nonlocal y

        if level == 0:

            font = BOLD
            size = 11.5
            indent = 0
            gap = 23

        elif level == 1:

            font = FONT
            size = 10.8
            indent = 12
            gap = 18

        else:

            font = FONT
            size = 10
            indent = 27
            gap = 16

        x = LEFT + indent
        right_x = WIDTH - RIGHT

        max_text_width = right_x - x - 42

        words = text.split()

        lines = []
        line = ""

        for word in words:

            candidate = (
                line + " " + word
            ).strip()

            if (
                c.stringWidth(
                    candidate, font, size
                ) > max_text_width
                and line
            ):

                lines.append(line)
                line = word

            else:

                line = candidate

        if line:
            lines.append(line)

        c.setFont(font, size)

        for i, line in enumerate(lines):

            c.drawString(
                x,
                y,
                line
            )

            if i < len(lines) - 1:
                y -= 13

        last_line = lines[-1]

        text_width = c.stringWidth(
            last_line,
            font,
            size
        )

        dot_width = c.stringWidth(
            ".",
            FONT,
            10
        )

        dots_start = x + text_width + 5

        dots_end = right_x - 24

        dot_count = max(
            0,
            int((dots_end - dots_start) / dot_width)
        )

        c.setFont(FONT, 10)

        c.drawString(
            dots_start,
            y,
            "." * dot_count
        )

        c.setFont(font, size)

        c.drawRightString(
            right_x,
            y,
            str(page)
        )

        y -= gap

    # Table des matières.

    start_page("Table des matières")

    for level, text, page in toc:

        if y < 100:

            finish_page()

            start_page(
                "Table des matières (suite)"
            )

        entry(
            text,
            page,
            level
        )

    finish_page()

    # Liste des figures.

    start_page("Liste des figures")

    for text, page in figures:

        if y < 100:

            finish_page()

            start_page(
                "Liste des figures (suite)"
            )

        entry(text, page, 1)

    # Liste des tableaux.

    if y < 210:

        finish_page()

        start_page("Liste des tableaux")

    else:

        y -= 30

        c.setFont(BOLD, 17)

        c.drawString(
            LEFT,
            y,
            "Liste des tableaux"
        )

        y -= 15

        c.line(
            LEFT,
            y,
            WIDTH - RIGHT,
            y
        )

        y -= 27

    for text, page in tables:

        if y < 100:

            finish_page()

            start_page(
                "Liste des tableaux (suite)"
            )

        entry(text, page, 1)

    finish_page()


# =========================================================
# 7. GENERATION FINALE DU PDF EN DEUX PASSES
# =========================================================

def generate_pdf():

    import io

    print("=" * 60)

    print("GENERATION DU RAPPORT UNIVERSITAIRE")

    print("=" * 60)

    print("Etudiant :", STUDENT)

    print("Groupe   :", GROUP)

    print()

    # Première passe :
    # calcul de la pagination du contenu.

    print("[1/3] Calcul de la pagination...")

    memory = io.BytesIO()

    first_pass = Report.__new__(Report)

    first_pass.filename = None

    first_pass.pdf = canvas.Canvas(
        memory,
        pagesize=A4
    )

    first_pass.page_number = 0
    first_pass.current_header = ""
    first_pass.y = HEIGHT - TOP

    first_pass.toc = []
    first_pass.figures = []
    first_pass.tables = []

    first_pass.figure_number = 0
    first_pass.table_number = 0

    first_pass.started = False

    write_report(first_pass)

    first_pass.save()

    # Deuxième passe :
    # création du document définitif.

    print("[2/3] Création de la page de garde...")

    final = Report(OUTPUT_FILE)

    draw_cover(final.pdf)

    draw_contents(
        final.pdf,
        first_pass.toc,
        first_pass.figures,
        first_pass.tables
    )

    print("[3/3] Création des chapitres et des figures...")

    write_report(final)

    if final.toc != first_pass.toc:

        print(
            "Attention : la pagination a changé "
            "entre les deux passes."
        )

    final.save()

    memory.close()

    print()

    print("=" * 60)

    print("PDF GENERE AVEC SUCCES")

    print("=" * 60)

    print()

    print("Fichier :", OUTPUT_FILE)

    print(
        "Pages numérotées :",
        final.page_number
    )

    print(
        "Nombre de figures :",
        final.figure_number
    )

    print(
        "Nombre de tableaux :",
        final.table_number
    )

    print()

    print("Le rapport est disponible dans votre dossier.")


if __name__ == "__main__":

    generate_pdf()
