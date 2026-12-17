
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QFrame,
    QLabel,
    QPushButton,
    QComboBox,
    QLineEdit,
    QTextEdit,
    QTableWidget,
    QTableWidgetItem,
    QMessageBox,
    QHeaderView,
    QSplitter,
    QScrollArea,
    QSizePolicy,
)

from PySide6.QtCore import Qt

from database.db import get_connection
from ui.odontogram_widget import OdontogramWidget


class OdontogramPage(QWidget):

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

    def __init__(self):
        super().__init__()

        self.current_patient_id = None
        self.current_tooth = "11"
        self.current_surface = "O"

        self.build_interface()
        self.load_patients()

    # ==================================
    # INTERFACE
    # ==================================

    def build_interface(self):

        page_layout = QVBoxLayout(self)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.setSpacing(0)

        # الصفحة بالكامل قابلة للتمرير
        self.page_scroll = QScrollArea()
        self.page_scroll.setWidgetResizable(True)
        self.page_scroll.setFrameShape(QFrame.NoFrame)
        self.page_scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )
        self.page_scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )

        self.content_widget = QWidget()
        self.content_widget.setMinimumWidth(880)
        self.content_widget.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Minimum
        )

        main_layout = QVBoxLayout(self.content_widget)
        main_layout.setContentsMargins(15, 15, 15, 15)
        main_layout.setSpacing(10)

        heading = QLabel("مخطط الأسنان التفاعلي")
        heading.setObjectName("PageTitle")

        description = QLabel(
            "تسجيل ومتابعة الحالات الإكلينيكية لكل سن "
            "ولكل سطح من أسطح الأسنان."
        )
        description.setObjectName("Muted")

        main_layout.addWidget(heading)
        main_layout.addWidget(description)

        # ==================================
        # PATIENT SELECTION
        # ==================================

        patient_card = QFrame()
        patient_card.setObjectName("ContentCard")

        patient_layout = QHBoxLayout(patient_card)
        patient_layout.setContentsMargins(12, 10, 12, 10)
        patient_layout.setSpacing(10)

        patient_label = QLabel("المريض:")

        self.patient_combo = QComboBox()
        self.patient_combo.setMinimumHeight(40)
        self.patient_combo.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed
        )

        self.patient_combo.currentIndexChanged.connect(
            self.on_patient_changed
        )

        patient_layout.addWidget(patient_label)
        patient_layout.addWidget(self.patient_combo, 1)

        main_layout.addWidget(patient_card)

        # ==================================
        # DENTITION SELECTOR
        # ==================================

        dentition_layout = QHBoxLayout()
        dentition_layout.setSpacing(10)

        dentition_label = QLabel("نوع الأسنان:")

        self.dentition_combo = QComboBox()
        self.dentition_combo.setMinimumHeight(36)

        self.dentition_combo.addItem(
            "الأسنان الدائمة",
            "permanent"
        )

        self.dentition_combo.addItem(
            "الأسنان اللبنية",
            "primary"
        )

        self.dentition_combo.currentIndexChanged.connect(
            self.on_dentition_changed
        )

        dentition_layout.addWidget(dentition_label)
        dentition_layout.addWidget(self.dentition_combo)
        dentition_layout.addStretch()

        main_layout.addLayout(dentition_layout)

        # ==================================
        # MAIN SPLITTER
        # ==================================

        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.setMinimumHeight(380)

        # ==================================
        # ODONTOGRAM DRAWING
        # ==================================

        chart_card = QFrame()
        chart_card.setObjectName("ContentCard")
        chart_card.setMinimumWidth(560)
        chart_card.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding
        )

        chart_layout = QVBoxLayout(chart_card)
        chart_layout.setContentsMargins(8, 8, 8, 8)
        chart_layout.setSpacing(0)

        self.odontogram = OdontogramWidget()
        self.odontogram.setMinimumSize(540, 340)
        self.odontogram.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Expanding
        )

        self.odontogram.tooth_selected.connect(
            self.on_tooth_selected
        )

        self.odontogram.surface_selected.connect(
            self.on_surface_selected
        )

        chart_layout.addWidget(self.odontogram)

        # ==================================
        # CLINICAL CONTROLS
        # ==================================

        controls_card = QFrame()
        controls_card.setObjectName("ContentCard")
        controls_card.setMinimumWidth(300)
        controls_card.setSizePolicy(
            QSizePolicy.Preferred,
            QSizePolicy.Expanding
        )

        controls_layout = QVBoxLayout(controls_card)
        controls_layout.setContentsMargins(15, 15, 15, 15)
        controls_layout.setSpacing(10)

        controls_title = QLabel("التسجيل الإكلينيكي")
        controls_title.setObjectName("SectionTitle")

        controls_layout.addWidget(controls_title)

        self.selected_tooth_label = QLabel(
            "السن المحدد: 11"
        )
        self.selected_tooth_label.setObjectName("PageTitle")

        controls_layout.addWidget(
            self.selected_tooth_label
        )

        # ==================================
        # FORM
        # ==================================

        form = QFormLayout()
        form.setSpacing(12)
        form.setLabelAlignment(Qt.AlignRight)
        form.setFieldGrowthPolicy(
            QFormLayout.AllNonFixedFieldsGrow
        )

        self.surface_combo = QComboBox()
        self.surface_combo.setMinimumHeight(36)

        self.surface_combo.addItem(
            "السن بالكامل",
            "TOOTH"
        )

        self.surface_combo.addItem(
            "Mesial - M",
            "M"
        )

        self.surface_combo.addItem(
            "Distal - D",
            "D"
        )

        self.surface_combo.addItem(
            "Buccal - B",
            "B"
        )

        self.surface_combo.addItem(
            "Lingual - L",
            "L"
        )

        self.surface_combo.addItem(
            "Occlusal - O",
            "O"
        )

        self.surface_combo.currentIndexChanged.connect(
            self.on_surface_combo_changed
        )

        form.addRow(
            "الجزء المحدد:",
            self.surface_combo
        )

        self.condition_combo = QComboBox()
        self.condition_combo.setMinimumHeight(36)

        for code, title in self.CONDITIONS.items():
            self.condition_combo.addItem(title, code)

        form.addRow(
            "الحالة:",
            self.condition_combo
        )

        self.dentist_name = QLineEdit()
        self.dentist_name.setMinimumHeight(36)
        self.dentist_name.setPlaceholderText(
            "اسم الطبيب المعالج"
        )

        form.addRow(
            "الطبيب:",
            self.dentist_name
        )

        controls_layout.addLayout(form)

        notes_title = QLabel("ملاحظات إكلينيكية")
        notes_title.setObjectName("SectionTitle")

        controls_layout.addWidget(notes_title)

        self.notes = QTextEdit()
        self.notes.setMinimumHeight(90)
        self.notes.setMaximumHeight(130)
        self.notes.setPlaceholderText(
            "اكتب تفاصيل التشخيص أو حالة السطح..."
        )

        controls_layout.addWidget(self.notes)

        self.save_button = QPushButton(
            "حفظ الحالة الإكلينيكية"
        )
        self.save_button.setMinimumHeight(42)

        self.save_button.clicked.connect(
            self.save_record
        )

        controls_layout.addWidget(self.save_button)

        self.clear_button = QPushButton(
            "إعادة تعيين الحقول"
        )
        self.clear_button.setMinimumHeight(38)

        self.clear_button.clicked.connect(
            self.clear_form
        )

        controls_layout.addWidget(self.clear_button)
        controls_layout.addStretch()

        splitter.addWidget(chart_card)
        splitter.addWidget(controls_card)

        splitter.setStretchFactor(0, 7)
        splitter.setStretchFactor(1, 3)

        splitter.setSizes([650, 330])

        main_layout.addWidget(splitter)

        # ==================================
        # HISTORY TABLE
        # ==================================

        history_card = QFrame()
        history_card.setObjectName("ContentCard")
        history_card.setMinimumHeight(190)

        history_layout = QVBoxLayout(history_card)
        history_layout.setContentsMargins(12, 10, 12, 10)
        history_layout.setSpacing(8)

        history_title = QLabel(
            "سجل التغييرات الأخيرة"
        )
        history_title.setObjectName("SectionTitle")

        history_layout.addWidget(history_title)

        self.history_table = QTableWidget()
        self.history_table.setColumnCount(5)

        self.history_table.setHorizontalHeaderLabels([
            "التاريخ",
            "السن",
            "السطح",
            "الحالة الجديدة",
            "الطبيب"
        ])

        self.history_table.setEditTriggers(
            QTableWidget.NoEditTriggers
        )

        self.history_table.setSelectionBehavior(
            QTableWidget.SelectRows
        )

        self.history_table.setAlternatingRowColors(True)
        self.history_table.setMinimumHeight(125)
        self.history_table.setMaximumHeight(180)

        self.history_table.verticalHeader().setVisible(False)

        self.history_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        history_layout.addWidget(self.history_table)

        main_layout.addWidget(history_card)

        # ==================================
        # STATUS
        # ==================================

        self.status_label = QLabel(
            "اختر مريضاً لعرض مخطط أسنانه."
        )
        self.status_label.setObjectName("Muted")

        main_layout.addWidget(self.status_label)

        main_layout.addStretch()

        self.page_scroll.setWidget(self.content_widget)
        page_layout.addWidget(self.page_scroll)

    # ==================================
    # PATIENTS
    # ==================================

    def load_patients(self):

        self.patient_combo.blockSignals(True)
        self.patient_combo.clear()

        with get_connection() as connection:

            patients = connection.execute("""
                SELECT id, patient_code, full_name
                FROM patients
                WHERE is_active = 1
                ORDER BY full_name
            """).fetchall()

        for patient in patients:

            self.patient_combo.addItem(
                f"{patient['patient_code']} - {patient['full_name']}",
                patient["id"]
            )

        self.patient_combo.blockSignals(False)

        if self.patient_combo.count():

            self.patient_combo.setCurrentIndex(0)
            self.on_patient_changed(0)

        else:

            self.current_patient_id = None

            self.status_label.setText(
                "لا توجد ملفات مرضى نشطة."
            )

    def on_patient_changed(self, index):

        if index < 0:
            return

        patient_id = self.patient_combo.currentData()

        if patient_id is None:
            return

        self.current_patient_id = patient_id

        self.load_odontogram()
        self.load_history()

        self.status_label.setText(
            "تم تحميل مخطط الأسنان للمريض المحدد."
        )

    # ==================================
    # DENTITION
    # ==================================

    def on_dentition_changed(self, index):

        dentition = self.dentition_combo.currentData()

        if not dentition:
            return

        self.odontogram.set_dentition(dentition)

        self.current_tooth = (
            "11" if dentition == "permanent" else "51"
        )

        self.current_surface = "O"

        self.surface_combo.blockSignals(True)
        self.surface_combo.setCurrentIndex(5)
        self.surface_combo.blockSignals(False)

        if self.current_patient_id:
            self.load_odontogram()

        self.update_selected_tooth()

    # ==================================
    # TOOTH SELECTION
    # ==================================

    def on_tooth_selected(self, tooth):

        self.current_tooth = str(tooth)
        self.current_surface = "O"

        # عند اختيار سن جديد نبدأ بالسطح الإطباقي
        self.surface_combo.blockSignals(True)

        surface_index = self.surface_combo.findData("O")

        if surface_index >= 0:
            self.surface_combo.setCurrentIndex(surface_index)

        self.surface_combo.blockSignals(False)

        self.update_selected_tooth()
        self.load_selected_record()

    def on_surface_selected(self, tooth, surface):

        self.current_tooth = str(tooth)
        self.current_surface = surface

        surface_index = self.surface_combo.findData(
            surface
        )

        self.surface_combo.blockSignals(True)

        if surface_index >= 0:
            self.surface_combo.setCurrentIndex(
                surface_index
            )

        self.surface_combo.blockSignals(False)

        self.update_selected_tooth()
        self.load_selected_record()

    def on_surface_combo_changed(self, index):

        surface = self.surface_combo.currentData()

        if not surface:
            return

        self.current_surface = surface

        if surface != "TOOTH":

            self.odontogram.selected_surface = surface
            self.odontogram.update()

        self.load_selected_record()

    def update_selected_tooth(self):

        self.selected_tooth_label.setText(
            f"السن المحدد: {self.current_tooth}"
        )

    # ==================================
    # LOAD RECORDS
    # ==================================

    def load_odontogram(self):

        if not self.current_patient_id:
            return

        dentition = self.dentition_combo.currentData()

        with get_connection() as connection:

            records = connection.execute("""
                SELECT
                    tooth_number,
                    surface_code,
                    condition,
                    notes
                FROM odontogram_records
                WHERE patient_id = ?
                AND dentition = ?
            """, (
                self.current_patient_id,
                dentition
            )).fetchall()

        self.odontogram.tooth_conditions.clear()
        self.odontogram.surface_conditions.clear()

        for record in records:

            tooth = str(record["tooth_number"])
            surface = record["surface_code"]
            condition = record["condition"]

            if surface == "TOOTH":

                self.odontogram.set_tooth_condition(
                    tooth,
                    condition
                )

            else:

                self.odontogram.set_surface_condition(
                    tooth,
                    surface,
                    condition
                )

        self.odontogram.update()
        self.load_selected_record()

    def load_selected_record(self):

        if not self.current_patient_id:
            return

        dentition = self.dentition_combo.currentData()

        with get_connection() as connection:

            record = connection.execute("""
                SELECT condition, notes, dentist_name
                FROM odontogram_records
                WHERE patient_id = ?
                AND dentition = ?
                AND tooth_number = ?
                AND surface_code = ?
            """, (
                self.current_patient_id,
                dentition,
                self.current_tooth,
                self.current_surface
            )).fetchone()

        if not record:

            self.condition_combo.setCurrentIndex(0)
            self.notes.clear()
            self.dentist_name.clear()

            return

        condition_index = self.condition_combo.findData(
            record["condition"]
        )

        if condition_index >= 0:

            self.condition_combo.setCurrentIndex(
                condition_index
            )

        self.notes.setPlainText(
            record["notes"] or ""
        )

        self.dentist_name.setText(
            record["dentist_name"] or ""
        )

    # ==================================
    # SAVE RECORD
    # ==================================

    def save_record(self):

        if not self.current_patient_id:

            QMessageBox.warning(
                self,
                "تنبيه",
                "يجب اختيار مريض أولاً."
            )

            return

        dentition = self.dentition_combo.currentData()
        tooth = self.current_tooth
        surface = self.current_surface

        condition = self.condition_combo.currentData()
        notes = self.notes.toPlainText().strip()
        dentist = self.dentist_name.text().strip()

        if not condition:
            return

        try:

            with get_connection() as connection:

                old_record = connection.execute("""
                    SELECT condition, notes, dentist_name
                    FROM odontogram_records
                    WHERE patient_id = ?
                    AND dentition = ?
                    AND tooth_number = ?
                    AND surface_code = ?
                """, (
                    self.current_patient_id,
                    dentition,
                    tooth,
                    surface
                )).fetchone()

                old_condition = (
                    old_record["condition"]
                    if old_record else None
                )

                old_notes = (
                    old_record["notes"]
                    if old_record else None
                )

                old_dentist = (
                    old_record["dentist_name"]
                    if old_record else None
                )

                if (
                    old_record
                    and old_condition == condition
                    and (old_notes or "") == notes
                    and (old_dentist or "") == dentist
                ):

                    QMessageBox.information(
                        self,
                        "معلومات",
                        "لا توجد تغييرات جديدة لحفظها."
                    )

                    return

                connection.execute("""
                    INSERT INTO odontogram_records (
                        patient_id,
                        dentition,
                        tooth_number,
                        surface_code,
                        condition,
                        notes,
                        dentist_name,
                        updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)

                    ON CONFLICT(
                        patient_id,
                        dentition,
                        tooth_number,
                        surface_code
                    )
                    DO UPDATE SET
                        condition = excluded.condition,
                        notes = excluded.notes,
                        dentist_name = excluded.dentist_name,
                        updated_at = CURRENT_TIMESTAMP
                """, (
                    self.current_patient_id,
                    dentition,
                    tooth,
                    surface,
                    condition,
                    notes,
                    dentist
                ))

                connection.execute("""
                    INSERT INTO odontogram_history (
                        patient_id,
                        dentition,
                        tooth_number,
                        surface_code,
                        old_condition,
                        new_condition,
                        old_notes,
                        new_notes,
                        dentist_name
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    self.current_patient_id,
                    dentition,
                    tooth,
                    surface,
                    old_condition,
                    condition,
                    old_notes,
                    notes,
                    dentist
                ))

                connection.execute("""
                    INSERT INTO audit_log (
                        action,
                        module,
                        record_id,
                        details
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    "UPDATE" if old_record else "CREATE",
                    "ODONTOGRAM",
                    self.current_patient_id,
                    f"Tooth {tooth}, surface {surface}, "
                    f"condition {condition}"
                ))

            self.load_odontogram()
            self.load_history()

            self.status_label.setText(
                f"تم حفظ حالة السن {tooth} بنجاح."
            )

            QMessageBox.information(
                self,
                "تم الحفظ",
                "تم حفظ الحالة الإكلينيكية بنجاح."
            )

        except Exception as error:

            QMessageBox.critical(
                self,
                "خطأ",
                f"تعذر حفظ البيانات:\n{error}"
            )

    # ==================================
    # HISTORY
    # ==================================

    def load_history(self):

        if not self.current_patient_id:
            return

        with get_connection() as connection:

            records = connection.execute("""
                SELECT
                    changed_at,
                    tooth_number,
                    surface_code,
                    new_condition,
                    dentist_name
                FROM odontogram_history
                WHERE patient_id = ?
                ORDER BY id DESC
                LIMIT 50
            """, (
                self.current_patient_id,
            )).fetchall()

        self.history_table.setRowCount(0)

        for row_index, record in enumerate(records):

            self.history_table.insertRow(row_index)

            surface = record["surface_code"]

            surface_name = (
                "السن بالكامل"
                if surface == "TOOTH"
                else self.odontogram.SURFACES.get(
                    surface,
                    surface
                )
            )

            condition = self.CONDITIONS.get(
                record["new_condition"],
                record["new_condition"]
            )

            values = [
                record["changed_at"] or "",
                record["tooth_number"],
                surface_name,
                condition,
                record["dentist_name"] or ""
            ]

            for column, value in enumerate(values):

                item = QTableWidgetItem(str(value))
                item.setTextAlignment(Qt.AlignCenter)

                self.history_table.setItem(
                    row_index,
                    column,
                    item
                )

    # ==================================
    # CLEAR FORM
    # ==================================

    def clear_form(self):

        self.condition_combo.setCurrentIndex(0)
        self.notes.clear()
        self.dentist_name.clear()
