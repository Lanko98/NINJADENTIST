
from PySide6.QtWidgets import QWidget
from PySide6.QtCore import Qt, Signal, QRectF, QPointF
from PySide6.QtGui import (
    QPainter,
    QColor,
    QPen,
    QFont,
    QPainterPath,
)


class OdontogramWidget(QWidget):

    tooth_selected = Signal(str)
    surface_selected = Signal(str, str)

    # مساحة الرسم الافتراضية التي سيتم تحجيمها تلقائياً
    DESIGN_WIDTH = 1000
    DESIGN_HEIGHT = 560

    COLORS = {
        "Healthy": "#FFFFFF",
        "Caries": "#E85D5D",
        "Restoration": "#3994D6",
        "RCT": "#9875D5",
        "Crown": "#D6A642",
        "Implant": "#25A99A",
        "Missing": "#AAB4C0",
        "Fracture": "#F29A45",
    }

    CONDITIONS = {
        "Healthy": "سليم",
        "Caries": "تسوس",
        "Restoration": "حشو",
        "RCT": "علاج جذور",
        "Crown": "تاج",
        "Implant": "زرعة",
        "Missing": "مفقود",
        "Fracture": "كسر",
    }

    SURFACES = {
        "M": "Mesial",
        "D": "Distal",
        "B": "Buccal",
        "L": "Lingual",
        "O": "Occlusal",
    }

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setMinimumSize(560, 340)
        self.setSizePolicy(
            self.sizePolicy().Policy.Expanding,
            self.sizePolicy().Policy.Expanding
        )

        self.setMouseTracking(True)

        self.selected_tooth = "11"
        self.selected_surface = "O"
        self.dentition = "permanent"

        self.tooth_conditions = {}
        self.surface_conditions = {}

        self.tooth_rects = {}
        self.surface_rects = {}

        self.hovered_tooth = None

        self._paint_scale = 1.0
        self._paint_offset_x = 0.0
        self._paint_offset_y = 0.0

        self.setStyleSheet("""
            background-color: #F3F6FA;
        """)

    # ==================================
    # PUBLIC METHODS
    # ==================================

    def set_tooth_condition(self, tooth, condition):
        self.tooth_conditions[str(tooth)] = condition
        self.update()

    def set_surface_condition(self, tooth, surface, condition):
        key = (str(tooth), surface)
        self.surface_conditions[key] = condition
        self.update()

    def set_selected_tooth(self, tooth):
        self.selected_tooth = str(tooth)
        self.tooth_selected.emit(self.selected_tooth)
        self.update()

    def set_dentition(self, dentition):

        if dentition not in ("permanent", "primary"):
            return

        self.dentition = dentition

        self.selected_tooth = (
            "11" if dentition == "permanent" else "51"
        )

        self.selected_surface = "O"

        self.tooth_selected.emit(self.selected_tooth)
        self.update()

    # ==================================
    # TOOTH DATA
    # ==================================

    def get_teeth(self):

        if self.dentition == "permanent":

            upper = [
                "18", "17", "16", "15",
                "14", "13", "12", "11",
                "21", "22", "23", "24",
                "25", "26", "27", "28",
            ]

            lower = [
                "48", "47", "46", "45",
                "44", "43", "42", "41",
                "31", "32", "33", "34",
                "35", "36", "37", "38",
            ]

        else:

            upper = [
                "55", "54", "53", "52", "51",
                "61", "62", "63", "64", "65",
            ]

            lower = [
                "85", "84", "83", "82", "81",
                "71", "72", "73", "74", "75",
            ]

        return upper, lower

    def get_tooth_type(self, tooth):

        position = int(str(tooth)[1])

        if position in (1, 2):
            return "incisor"

        if position == 3:
            return "canine"

        if position in (4, 5):
            return "premolar"

        return "molar"

    # ==================================
    # RESPONSIVE PAINTING
    # ==================================

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)

        painter.fillRect(
            self.rect(),
            QColor("#F3F6FA")
        )

        scale_x = self.width() / self.DESIGN_WIDTH
        scale_y = self.height() / self.DESIGN_HEIGHT

        self._paint_scale = min(scale_x, scale_y)

        rendered_width = (
            self.DESIGN_WIDTH * self._paint_scale
        )

        rendered_height = (
            self.DESIGN_HEIGHT * self._paint_scale
        )

        self._paint_offset_x = (
            self.width() - rendered_width
        ) / 2

        self._paint_offset_y = (
            self.height() - rendered_height
        ) / 2

        painter.translate(
            self._paint_offset_x,
            self._paint_offset_y
        )

        painter.scale(
            self._paint_scale,
            self._paint_scale
        )

        self.tooth_rects.clear()
        self.surface_rects.clear()

        chart_width = 680

        self.draw_chart(
            painter,
            chart_width,
            self.DESIGN_HEIGHT
        )

        self.draw_details_panel(
            painter,
            chart_width,
            self.DESIGN_WIDTH,
            self.DESIGN_HEIGHT
        )

    def map_mouse_position(self, position):

        scale = max(self._paint_scale, 0.0001)

        return QPointF(
            (position.x() - self._paint_offset_x) / scale,
            (position.y() - self._paint_offset_y) / scale
        )

    # ==================================
    # DRAW DENTAL CHART
    # ==================================

    def draw_chart(self, painter, chart_width, height):

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#FFFFFF"))

        painter.drawRoundedRect(
            QRectF(15, 15, chart_width - 25, height - 30),
            16,
            16
        )

        painter.setPen(QColor("#172B46"))
        painter.setFont(QFont("Segoe UI", 15, QFont.Bold))

        painter.drawText(
            QRectF(30, 25, chart_width - 60, 35),
            Qt.AlignCenter,
            "DENTAL CHART"
        )

        upper, lower = self.get_teeth()
        center_x = chart_width / 2

        self.draw_arch(
            painter, upper, center_x, 105, 225, True
        )

        self.draw_arch(
            painter, lower, center_x, 340, 460, False
        )

        painter.setPen(QColor("#8998A8"))
        painter.setFont(QFont("Segoe UI", 9))

        painter.drawText(
            QRectF(20, 72, chart_width - 40, 25),
            Qt.AlignCenter,
            "UPPER ARCH"
        )

        painter.drawText(
            QRectF(20, 465, chart_width - 40, 25),
            Qt.AlignCenter,
            "LOWER ARCH"
        )

        painter.setPen(QPen(QColor("#DCE4EC"), 1))

        painter.drawLine(
            QPointF(center_x, 80),
            QPointF(center_x, height - 75)
        )

    # ==================================
    # DRAW ARCH
    # ==================================

    def draw_arch(
        self,
        painter,
        teeth,
        center_x,
        center_y,
        edge_y,
        upper
    ):

        count = len(teeth)

        spacing = min(
            38,
            (680 * 0.88) / count
        )

        start_x = center_x - (
            (count - 1) * spacing / 2
        )

        for index, tooth in enumerate(teeth):

            x = start_x + index * spacing

            ratio = abs(
                index - (count - 1) / 2
            ) / max(1, (count - 1) / 2)

            y = center_y + (
                (edge_y - center_y) * ratio
            )

            self.draw_tooth(
                painter,
                tooth,
                x,
                y,
                upper
            )

    # ==================================
    # DRAW INDIVIDUAL TOOTH
    # ==================================

    def draw_tooth(self, painter, tooth, x, y, upper):

        tooth_type = self.get_tooth_type(tooth)

        dimensions = {
            "incisor": (28, 39),
            "canine": (30, 43),
            "premolar": (33, 42),
            "molar": (36, 43),
        }

        tooth_width, tooth_height = dimensions[tooth_type]

        rect = QRectF(
            x - tooth_width / 2,
            y - tooth_height / 2,
            tooth_width,
            tooth_height
        )

        self.tooth_rects[tooth] = rect

        condition = self.tooth_conditions.get(
            tooth,
            "Healthy"
        )

        fill = QColor(
            self.COLORS.get(condition, "#FFFFFF")
        )

        if tooth == self.selected_tooth:
            border = QColor("#267F8B")
            border_width = 3
        elif tooth == self.hovered_tooth:
            border = QColor("#267F8B")
            border_width = 2
        else:
            border = QColor("#A9B8C8")
            border_width = 1.3

        painter.setPen(QPen(border, border_width))
        painter.setBrush(fill)

        path = QPainterPath()

        if tooth_type == "incisor":

            path.addRoundedRect(rect, 7, 7)

        elif tooth_type == "canine":

            path.moveTo(x, y - tooth_height / 2)

            path.cubicTo(
                x + 15, y - 8,
                x + 13, y + 15,
                x, y + tooth_height / 2
            )

            path.cubicTo(
                x - 13, y + 15,
                x - 15, y - 8,
                x, y - tooth_height / 2
            )

        elif tooth_type == "premolar":

            path.addRoundedRect(rect, 10, 10)

        else:

            path.addRoundedRect(rect, 12, 12)

        painter.drawPath(path)

        painter.setPen(QPen(QColor("#D6DEE7"), 1))
        painter.setBrush(Qt.NoBrush)

        inner = rect.adjusted(7, 8, -7, -8)

        painter.drawRoundedRect(inner, 5, 5)

        if tooth == self.selected_tooth:

            painter.setPen(QColor("#172B46"))
            painter.setFont(
                QFont("Segoe UI", 9, QFont.Bold)
            )

        else:

            painter.setPen(QColor("#53677D"))
            painter.setFont(QFont("Segoe UI", 8))

        label_rect = QRectF(
            x - 18,
            rect.bottom() + 3,
            36,
            18
        )

        painter.drawText(
            label_rect,
            Qt.AlignCenter,
            tooth
        )

    # ==================================
    # DETAILS PANEL
    # ==================================

    def draw_details_panel(
        self,
        painter,
        chart_width,
        width,
        height
    ):

        panel_x = chart_width
        panel_width = width - chart_width

        panel = QRectF(
            panel_x + 10,
            15,
            panel_width - 25,
            height - 30
        )

        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("#FFFFFF"))

        painter.drawRoundedRect(panel, 16, 16)

        painter.setPen(QColor("#172B46"))
        painter.setFont(QFont("Segoe UI", 13, QFont.Bold))

        painter.drawText(
            QRectF(
                panel.left() + 15,
                35,
                panel.width() - 30,
                30
            ),
            Qt.AlignCenter,
            "SELECTED TOOTH"
        )

        painter.setPen(QColor("#267F8B"))
        painter.setFont(QFont("Segoe UI", 28, QFont.Bold))

        painter.drawText(
            QRectF(
                panel.left() + 15,
                70,
                panel.width() - 30,
                55
            ),
            Qt.AlignCenter,
            self.selected_tooth
        )

        painter.setPen(QColor("#75869A"))
        painter.setFont(QFont("Segoe UI", 9))

        painter.drawText(
            QRectF(
                panel.left() + 15,
                125,
                panel.width() - 30,
                25
            ),
            Qt.AlignCenter,
            "Select a tooth surface"
        )

        self.draw_surface_selector(
            painter,
            panel,
            height
        )

    # ==================================
    # FIVE SURFACES
    # ==================================

    def draw_surface_selector(self, painter, panel, height):

        center_x = panel.center().x()

        center_y = min(
            panel.top() + 290,
            height * 0.56
        )

        button_width = 76
        button_height = 57

        positions = {
            "B": (center_x, center_y - 80),
            "M": (center_x - 88, center_y),
            "O": (center_x, center_y),
            "D": (center_x + 88, center_y),
            "L": (center_x, center_y + 80),
        }

        for surface, (x, y) in positions.items():

            rect = QRectF(
                x - button_width / 2,
                y - button_height / 2,
                button_width,
                button_height
            )

            self.surface_rects[surface] = rect

            selected = surface == self.selected_surface

            condition = self.surface_conditions.get(
                (self.selected_tooth, surface),
                "Healthy"
            )

            fill = QColor(
                self.COLORS.get(condition, "#FFFFFF")
            )

            if selected:
                border = QColor("#267F8B")
                border_width = 3
            else:
                border = QColor("#D4DEE8")
                border_width = 1.3

            painter.setPen(QPen(border, border_width))
            painter.setBrush(fill)

            painter.drawRoundedRect(rect, 9, 9)

            painter.setPen(QColor("#172B46"))
            painter.setFont(
                QFont("Segoe UI", 13, QFont.Bold)
            )

            painter.drawText(
                QRectF(
                    rect.left(),
                    rect.top() + 5,
                    rect.width(),
                    24
                ),
                Qt.AlignCenter,
                surface
            )

            painter.setFont(QFont("Segoe UI", 7))
            painter.setPen(QColor("#53677D"))

            painter.drawText(
                QRectF(
                    rect.left(),
                    rect.top() + 29,
                    rect.width(),
                    19
                ),
                Qt.AlignCenter,
                self.SURFACES[surface]
            )

        painter.setPen(QColor("#267F8B"))
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))

        painter.drawText(
            QRectF(
                panel.left() + 10,
                center_y + 125,
                panel.width() - 20,
                25
            ),
            Qt.AlignCenter,
            "Selected: " + self.SURFACES[
                self.selected_surface
            ]
        )

        condition = self.tooth_conditions.get(
            self.selected_tooth,
            "Healthy"
        )

        painter.setPen(QColor("#53677D"))
        painter.setFont(QFont("Segoe UI", 9))

        painter.drawText(
            QRectF(
                panel.left() + 10,
                center_y + 155,
                panel.width() - 20,
                25
            ),
            Qt.AlignCenter,
            "Tooth status: " + self.CONDITIONS.get(
                condition,
                condition
            )
        )

    # ==================================
    # MOUSE INTERACTION
    # ==================================

    def mousePressEvent(self, event):

        if event.button() != Qt.LeftButton:
            return

        position = self.map_mouse_position(
            event.position()
        )

        for tooth, rect in self.tooth_rects.items():

            if rect.adjusted(-5, -5, 5, 22).contains(position):

                self.selected_tooth = tooth
                self.selected_surface = "O"

                self.tooth_selected.emit(tooth)
                self.update()
                return

        for surface, rect in self.surface_rects.items():

            if rect.contains(position):

                self.selected_surface = surface

                self.surface_selected.emit(
                    self.selected_tooth,
                    surface
                )

                self.update()
                return

    # ==================================
    # HOVER INTERACTION
    # ==================================

    def mouseMoveEvent(self, event):

        position = self.map_mouse_position(
            event.position()
        )

        hovered = None

        for tooth, rect in self.tooth_rects.items():

            if rect.adjusted(-5, -5, 5, 22).contains(position):
                hovered = tooth
                break

        if hovered != self.hovered_tooth:

            self.hovered_tooth = hovered

            self.setCursor(
                Qt.PointingHandCursor
                if hovered else Qt.ArrowCursor
            )

            self.update()

    def leaveEvent(self, event):

        self.hovered_tooth = None
        self.update()

        super().leaveEvent(event)


        self.hovered_tooth = None
        self.update()

        super().leaveEvent(event)
